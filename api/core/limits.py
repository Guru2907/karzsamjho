"""Usage limits without a login (D62). Who is asking is a Telegram chat (the bot sends its scrambled
chat key) or, for the web app, a network address (kept only scrambled). Counts live in the database
(db.py), so a server restart does not reset them. Every limit is a setting in config.py.

Why: Groq's free plan reads about 80 photos a day for the WHOLE app, so one person could use up
everyone's day. A repeated photo is free (cache) and never comes here.

If the counter itself fails (database trouble) the check is allowed: a limit must never be the
reason a borrower gets no answer.
"""
import hashlib
import logging
import threading
import time
from collections import deque
from dataclasses import dataclass

from api.core import config, db

log = logging.getLogger("limits")

# Hindi lines the person sees as they are (never an error code).
MSG_DAY = "Aaj ki limit poori ho gayi. Kal dobara bhejo."
MSG_MINUTE = "Thoda ruko. Ek minute baad dobara bhejo."
MSG_WEB_DAY = "Aaj bahut saare check ho chuke hain. Kal dobara koshish karo, ya Telegram bot par bhejo."
MSG_CODES = "Bahut baar galat code likha gaya. Ek ghante baad dobara koshish karo."
MSG_CASES = "Aaj naye case ki limit poori ho gayi. Kal dobara koshish karo."
MSG_EVENTS = "Is case mein aaj bahut entries ho chuki hain. Kal dobara likho."

WEB = "web"                              # the shared counter for every web caller together


class OverLimit(Exception):
    """A limit is reached. api/main.py turns it into HTTP 429 {code: "LIMIT", text_hi}."""

    def __init__(self, text_hi: str):
        super().__init__(text_hi)
        self.text_hi = text_hi


@dataclass(frozen=True)
class Caller:
    who: str                             # "tg:<chat key>" or "ip:<scrambled address>"
    web: bool                            # True for everyone who is not our Telegram bot


def caller(address: str, chat_key: str | None = None, from_bot: bool = False) -> Caller:
    """from_bot: the call carried the bot's key (api.main.is_bot), so its chat key can be trusted.
    Anyone else is known by network address, stored only as a scrambled value (never the address)."""
    if from_bot:
        return Caller(f"tg:{chat_key or 'bot'}", web=False)
    salted = f"{config.settings.bot_key}|{address or 'unknown'}".encode()
    return Caller("ip:" + hashlib.sha256(salted).hexdigest()[:20], web=True)


def today() -> str:
    return db.now_ist()[:10]             # the day changes at midnight IST


def this_hour() -> str:
    return db.now_ist()[:13]


# ---------------------------------------------------------------- counters that fail open
_cleaned = {"day": ""}


def _take(who: str, period: str, kind: str, limit: int) -> bool:
    """One more for `who` if under `limit`. Database trouble -> allowed (logged)."""
    try:
        if _cleaned["day"] != today():   # once a day: forget counts from before yesterday
            _cleaned["day"] = today()
            db.usage_forget_before(db.day_before(today()))
        return db.usage_take(who, period, kind, limit)
    except Exception as exc:
        log.warning("usage counter failed (%s): allowed", type(exc).__name__)
        return True


def _give_back(who: str, period: str, kind: str) -> None:
    try:
        db.usage_add(who, period, kind, -1)
    except Exception as exc:
        log.warning("usage counter failed (%s)", type(exc).__name__)


def _count(who: str, period: str, kind: str) -> int:
    try:
        return db.usage_count(who, period, kind)
    except Exception as exc:
        log.warning("usage counter failed (%s): allowed", type(exc).__name__)
        return 0


# ---------------------------------------------------------------- per minute (memory is enough for a minute)
_recent: dict[str, deque] = {}
_recent_lock = threading.Lock()


def _minute_count(who: str, now: float) -> int:
    times = _recent.get(who)
    while times and now - times[0] >= 60:
        times.popleft()
    return len(times) if times else 0


def _minute_note(who: str, now: float) -> None:
    if len(_recent) > 5000:              # never grows without end
        for key in [k for k, v in _recent.items() if not v or now - v[-1] >= 60]:
            del _recent[key]
    _recent.setdefault(who, deque()).append(now)


# ---------------------------------------------------------------- the rules
def check(who: Caller, kind: str) -> None:
    """Called just before an AI reads a NEW offer. kind: "ai" (photo or voice note) or "text" (SMS).
    Raises OverLimit; otherwise the check is counted."""
    s, day = config.settings, today()
    if kind != "ai":
        if not _take(who.who, day, "text", s.limit_text_per_day):
            log.info("limit: %s text checks today", who.who[:11])
            raise OverLimit(MSG_DAY)
        return
    now = time.monotonic()
    with _recent_lock:
        if _minute_count(who.who, now) >= s.limit_ai_per_minute:
            log.info("limit: %s photo/voice checks this minute", who.who[:11])
            raise OverLimit(MSG_MINUTE)
        if not _take(who.who, day, "ai", s.limit_ai_per_day):
            log.info("limit: %s photo/voice checks today", who.who[:11])
            raise OverLimit(MSG_DAY)
        if who.web and not _take(WEB, day, "ai", s.limit_web_ai_per_day):
            _give_back(who.who, day, "ai")                   # he did not get his check: do not count it
            log.info("limit: the web's shared photo/voice checks today")
            raise OverLimit(MSG_WEB_DAY)
        _minute_note(who.who, now)
    log.info("usage: %s counted one photo/voice check", who.who[:11])


def code_try(who: Caller) -> None:
    """Before looking up a case code: too many wrong ones this hour -> wait (even with a right code)."""
    if _count(who.who, this_hour(), "badcode") >= config.settings.limit_wrong_codes_per_hour:
        log.info("limit: %s wrong case codes this hour", who.who[:11])
        raise OverLimit(MSG_CODES)


def wrong_code(who: Caller) -> None:
    try:
        db.usage_add(who.who, this_hour(), "badcode", 1)
    except Exception as exc:
        log.warning("usage counter failed (%s)", type(exc).__name__)


def new_case(who: Caller) -> None:
    if not _take(who.who, today(), "case", config.settings.limit_cases_per_day):
        log.info("limit: %s new cases today", who.who[:11])
        raise OverLimit(MSG_CASES)


def new_event(case_id: str) -> None:
    if not _take(f"case:{case_id}", today(), "event", config.settings.limit_events_per_case_per_day):
        log.info("limit: events today on one case")
        raise OverLimit(MSG_EVENTS)
