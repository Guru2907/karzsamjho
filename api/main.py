"""KarzSamjho API. Every route in the CLAUDE.md contract exists here.

Checks are real (A7): photo, text or voice note -> extract -> maths -> verdict -> lender -> voice.
Stored in SQLite (A3, db.py). Cases and events are real with a hash chain (F2); the evidence PDF
comes from evidence.py (F3); verify recomputes the chain (F4). The lender check adds RBI's list,
the NBFC list and the cancelled-registration warning (C1, C3).

Run:  uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
"""
import hashlib
import hmac
import secrets
import itertools
import json
import threading
from contextlib import asynccontextmanager
from datetime import datetime
import logging
import re
import statistics
import time
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response

from api.core import (cache, config, db, evidence, extract, fallback, harass, lender, limits, maths, next_step, speak,
                      verdict)
from api.core.config import ensure_dirs
from api.core.schemas import (Case, CaseIn, ChatLangIn, ChatState, CheckResult, CloseIn, Event, EventIn, PhoneIn, Stats,
                              VerifyResult)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
for noisy in ("httpx", "httpx2", "google_genai.models"):
    logging.getLogger(noisy).setLevel(logging.WARNING)   # httpx logs URLs
log = logging.getLogger("api")

@asynccontextmanager
async def _lifespan(_app):
    """Create the tables when the server starts (A3; db.py also does it on first use).
    Postgres (Neon) when DATABASE_URL is set, else the SQLite file (D58)."""
    db.init_db()
    log.info("database ready: %s", db.describe())
    yield
    db.close_pools()


app = FastAPI(title="KarzSamjho API", version="2.0.0", lifespan=_lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
ensure_dirs()


# ---------------------------------------------------------------- checks (real, stored in SQLite, A3)
# The database (db.py) is the source of truth. CHECKS is only a fast in-memory copy of this
# run's results; a restart empties it and every read falls back to the database.
CHECKS: dict[str, dict] = {}          # check id -> CheckResult dict
SAFE_ID = re.compile(r"^chk_\d{4,}$")


def _first_free_id() -> int:
    """Continue after the highest check id on disk (database, cached results and MP3s), so a
    new check after a restart never reuses an id or overwrites the MP3 of an old one."""
    numbers = [int(r["id"][4:]) for r in cache.all_results()
               if isinstance(r.get("id"), str) and SAFE_ID.match(r["id"])]
    numbers.append(db.max_check_number())
    audio = Path(config.settings.audio_dir)
    if audio.is_dir():
        numbers += [int(p.stem[4:]) for p in audio.glob("chk_*.mp3") if SAFE_ID.match(p.stem)]
    return max(numbers, default=0) + 1


_ids = None                           # started on first use, so loading this file never opens the database


def _new_check_id() -> str:
    global _ids
    if _ids is None:
        _ids = itertools.count(_first_free_id())
    return f"chk_{next(_ids):04d}"


async def _from_cache(key: str, start: float, lang: str = "hi") -> dict | None:
    """A repeated photo: the stored result, no AI call. Makes the MP3 again only if it is gone
    (edge-tts is not an AI reader), in the same language (D7: never a Hindi MP3 for bn / mr)."""
    hit = cache.get(key)
    if hit is None:
        return None
    try:
        result = CheckResult.model_validate(hit).model_dump()
    except ValueError:
        return None                                   # an old or broken entry is a miss
    mp3 = Path(config.settings.audio_dir) / f"{result['id']}.mp3"
    if config.settings.voice_enabled and (not result["audio_url"] or not mp3.is_file()):
        result["audio_url"] = await speak.make_audio(result["id"], result["speech_text_hi"], lang)
        result["engines"]["speak"] = "edge-tts" if result["audio_url"] else None
        cache.put(key, result)
    result.update(cached=True, seconds=round(time.perf_counter() - start, 1))
    CHECKS[result["id"]] = result
    db.save_check(result, key, "cache", replace=False, lang=lang)    # keeps the first stored answer
    log.info("check %s: cache hit, no AI call, seconds=%s", result["id"], result["seconds"])
    return result

# The card's ONE next step comes from next_step.next_step (C2); its "do not pay first" text is there.
# B9: the offer asks for money BEFORE the loan (advance-fee fraud). Fixed text, filled by code.
PAY_FIRST_WARNING = ("Savdhaan! Yeh offer loan dene se pehle aapse {amount} rupaye maang raha hai. "
                     "Loan se pehle paise maangna dhokha ho sakta hai. Paise mat bhejo.")
# The same warning in the voice's own language and script (bn / mr voices cannot read Hinglish).
# Drafts: a native speaker approves them like the D7 sentences (D32).
PAY_FIRST_WARNINGS = {
    "hi": PAY_FIRST_WARNING,
    "bn": ("সাবধান! এই অফার লোন দেওয়ার আগেই আপনার কাছ থেকে {amount} টাকা চাইছে। "
           "লোনের আগে টাকা চাওয়া প্রতারণা হতে পারে। টাকা পাঠাবেন না।"),
    "mr": ("सावधान! ही ऑफर कर्ज देण्याआधीच तुमच्याकडून {amount} रुपये मागत आहे. "
           "कर्जाआधी पैसे मागणे फसवणूक असू शकते. पैसे पाठवू नका."),
}
NUMBER_ORDER = ("in_hand", "repay_total", "tenure_days", "extra", "per_day", "apr_simple")


def _lang(value) -> str:
    """The voice language asked for: "hi", "bn" or "mr" (D7, D33). Anything else -> "hi"."""
    lang = str(value or "hi").strip().lower()
    return lang if lang in config.LANGS else "hi"


def _no_card(code: str, text_hi: str) -> HTTPException:
    """The agreed 'no card' answer (D26): 422 with a Hindi message the user sees as it is."""
    return HTTPException(422, {"code": code, "text_hi": text_hi})


def is_bot(request: Request) -> bool:
    """Is this call from our own Telegram bot? It sends X-Bot-Key (config.Settings.bot_key, D61)."""
    key = config.settings.bot_key
    sent = request.headers.get("x-bot-key", "")
    return bool(key) and hmac.compare_digest(sent.encode(), key.encode())


def _caller(request: Request) -> limits.Caller:
    """Who is asking, for the usage limits (D62). Our bot: the Telegram chat it names in X-Chat-Key
    (trusted only with the bot key). Anyone else: the network address, as the first proxy saw it."""
    from_bot = is_bot(request)
    chat = request.headers.get("x-chat-key", "")
    address = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    if not address and request.client:
        address = request.client.host
    return limits.caller(address, chat if from_bot and _CHAT_KEY.match(chat) else None, from_bot)


@app.exception_handler(limits.OverLimit)
async def _over_limit(request: Request, exc: limits.OverLimit):
    """A usage limit is reached: 429 with a Hindi line the person sees as it is (D62)."""
    return JSONResponse({"detail": {"code": "LIMIT", "text_hi": exc.text_hi}}, status_code=429)


def bot_only(request: Request) -> None:
    """Routes only the bot needs (its memory per chat, the borrower's shared number) are closed to
    everyone else (D61). A page in a browser cannot hold a secret; the bot is a server, so it can."""
    if not is_bot(request):
        raise HTTPException(403, "Only the KarzSamjho bot can use this.")


async def run_check(image: bytes | None = None, text: str | None = None,
                    audio: bytes | None = None, lang: str = "hi", source: str = "api",
                    who: limits.Caller | None = None) -> dict:
    """One check, start to finish. The AI only reads; every number below is plain Python.
    A voice note (audio, D6) is read like a pasted SMS: no cache, no second reading.
    who: the caller, for the usage limits (D62). A repeated photo is answered before they count."""
    start = time.perf_counter()
    key = cache.image_key(image, lang) if image is not None else None
    if key:
        hit = await _from_cache(key, start, lang)
        if hit:
            return hit
    if who is not None:                  # an AI is about to read a NEW offer: count it, or stop here
        await run_in_threadpool(limits.check, who, "text" if image is None and audio is None else "ai")
    try:
        if image is not None:
            read = await run_in_threadpool(extract.extract_from_image, image)
        elif audio is not None:
            read = await run_in_threadpool(extract.extract_from_voice, audio, lang)   # D8
        else:
            read = await run_in_threadpool(extract.extract_from_text, text)
    except extract.NotALoan as exc:
        raise _no_card("NOT_A_LOAN", exc.text_hi)
    except extract.Unreadable as exc:
        raise _no_card("UNREADABLE", exc.text_hi)

    disputed: list[str] = []
    problems = maths.cross_check(read["fields"])
    if problems and image is not None:
        # The sums do not add up: the OTHER reader reads the photo again (B6). Fields the two
        # disagree on are disputed. For text there is no second reader; fill_gaps then
        # treats every sum that does not add up as unverified.
        log.info("cross-check: sums do not add up for %s; second reading", problems)
        read, disputed = await run_in_threadpool(extract.second_reading, image, read, problems)
        log.info("second reading by %s: disputed %s", read["engines"]["second_read"], disputed)
    engines = read["engines"]
    # Disputed values are set aside before any maths. A sum that still fails after that
    # means the ad contradicts itself (fill_gaps then marks those numbers unverified too).
    fields = {k: None if k in disputed else v for k, v in read["fields"].items()}
    still_wrong = maths.cross_check(fields)

    numbers = maths.compute(maths.fill_gaps(fields, disputed))
    numbers = {k: numbers[k] for k in NUMBER_ORDER}
    fees = None if "fees" in disputed or "fees" in still_wrong else fields["fees"]
    result_verdict = verdict.decide(numbers, fees)

    check_id = _new_check_id()
    sentence = speak.speech_text(numbers, lang)          # bn / mr: that language's sentence (D7)
    # C1 (D37): is the app / lender in RBI's directory? Name from the ad, plus any link in the SMS.
    lender_result = lender.match_lender(fields["app_name"] or fields["lender_name"], text)
    say_lender = getattr(speak, "lender_sentence", None)          # C4 (Siddeshwar): spoken too
    lender_line = say_lender(lender_result, lang) if say_lender else None
    if lender_line:
        sentence = sentence + " " + lender_line
    pay_first = fields.get("pay_first")
    if pay_first:                                    # B9: the warning comes first, then the numbers
        warning = PAY_FIRST_WARNINGS.get(lang, PAY_FIRST_WARNING)    # same language as the voice
        sentence = warning.format(amount=int(round(pay_first))) + " " + sentence
    audio_url = await speak.make_audio(check_id, sentence, lang)
    # Names shown as "couldn't verify": every unverified number, plus any raw field that was
    # disputed or contradicts itself, unless the card still has a verified number of that name.
    unverified = sorted({k for k, v in numbers.items() if v["status"] == "unverified"}
                        | {k for k in set(disputed) | set(still_wrong)
                           if k not in numbers or numbers[k]["status"] == "unverified"})

    result = {
        "id": check_id,
        "verdict": result_verdict,
        "numbers": numbers,
        "unverified": unverified,
        "lender": lender_result,
        "next_step": next_step.next_step(result_verdict, lender_result.get("match"), pay_first,
                                         lender_result.get("warning")),  # C2, D51
        "speech_text_hi": sentence,
        "audio_url": audio_url,
        "engines": {"read": engines["read"], "second_read": engines["second_read"],
                    "speak": "edge-tts" if audio_url else None,
                    "listen": engines.get("listen")},
        "seconds": round(time.perf_counter() - start, 1),
        "cached": False,
    }
    CheckResult.model_validate(result)        # the contract shape, checked before anyone sees it
    CHECKS[check_id] = result
    db.save_check(result, key, source, lang=lang)    # A3: survives a restart (on Neon, a redeploy too)
    if key:
        try:
            cache.put(key, result)            # photos only (A4); a failed write never stops the answer
        except OSError as exc:
            log.warning("cache write failed for %s: %s", check_id, type(exc).__name__)
    log.info("check %s: verdict=%s read=%s seconds=%s audio=%s", check_id, result_verdict,
             engines["read"], result["seconds"], bool(audio_url))
    return result


def _short_text(value) -> str:
    """The pasted offer as text. Longer than an SMS offer can be (config, D61): refused, no AI call."""
    text = str(value)
    if len(text) > config.settings.max_check_text_chars:
        raise _no_card("TOO_BIG", extract.MSG_BAD_TEXT)
    return text


@app.post("/api/checks", response_model=CheckResult)
async def create_check(request: Request):
    """Form field `image` (a photo), `audio` (a voice note) or `text`, or JSON {text}; plus lang, source."""
    content_type = request.headers.get("content-type", "")
    s = config.settings
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > s.max_check_image_bytes + 64 * 1024:   # + room for the form itself
        raise _no_card("TOO_BIG", extract.MSG_BAD_PHOTO)                              # refused before it is read
    if content_type.startswith(("multipart/form-data", "application/x-www-form-urlencoded")):
        form = await request.form()
        lang = _lang(form.get("lang"))
        source = str(form.get("source") or "api")[:20]
        upload = form.get("image")
        if upload is not None and hasattr(upload, "read"):
            image = await upload.read()
            if not image:
                raise _no_card("UNREADABLE", extract.MSG_BAD_PHOTO)
            if len(image) > s.max_check_image_bytes:
                raise _no_card("TOO_BIG", extract.MSG_BAD_PHOTO)
            return await run_check(image=image, lang=lang, source=source, who=_caller(request))
        voice = form.get("audio")                     # a Telegram voice note, OGG (D6, D33)
        if voice is not None and hasattr(voice, "read"):
            audio = await voice.read()
            if not audio:
                raise _no_card("UNREADABLE", extract.MSG_BAD_VOICE)
            if len(audio) > s.max_check_audio_bytes:
                raise _no_card("TOO_BIG", extract.MSG_BAD_VOICE)
            return await run_check(audio=audio, lang=lang, source=source, who=_caller(request))
        if form.get("text"):
            return await run_check(text=_short_text(form["text"]), lang=lang, source=source, who=_caller(request))
        raise HTTPException(422, "Send a form field named 'image', 'audio' or 'text'.")
    if content_type.startswith("application/json"):
        body = await request.json()
        if not isinstance(body, dict) or not body.get("text"):
            raise HTTPException(422, "Send JSON like {\"text\": \"...\"}.")
        return await run_check(text=_short_text(body["text"]), lang=_lang(body.get("lang")),
                               source=str(body.get("source") or "api")[:20], who=_caller(request))
    raise HTTPException(415, "Send multipart form data (image) or JSON (text).")


# There is no "list every check" (removed in D61): nothing used it, and it showed every check to anyone.
@app.get("/api/checks/{check_id}", response_model=CheckResult)
def get_check(check_id: str):
    result = CHECKS.get(check_id) or db.get_check(check_id)
    if result is None:
        raise HTTPException(404, "Check not found.")
    return result


@app.get("/api/audio/{check_id}.mp3")
async def get_audio(check_id: str):
    """The check's MP3. If the file is gone (Render's disk is wiped on a restart; the check itself is
    in the database, D58), it is made again from the stored sentence, in the check's own language.
    edge-tts only speaks the stored sentence: no AI reader is called."""
    if not SAFE_ID.match(check_id):
        raise HTTPException(404, "No audio for this check.")
    path = Path(config.settings.audio_dir) / f"{check_id}.mp3"
    if not path.is_file():
        result = CHECKS.get(check_id) or await run_in_threadpool(db.get_check, check_id)
        lang = await run_in_threadpool(db.check_lang, check_id)
        if not result or not await speak.make_audio(check_id, result.get("speech_text_hi") or "", lang):
            raise HTTPException(404, "No audio for this check.")
    return FileResponse(path, media_type="audio/mpeg", filename=f"{check_id}.mp3")


# ---------------------------------------------------------------- cases and events (real, F2)
_chain_lock = threading.Lock()        # one event at a time per process, so the chain never forks


def event_hash(prev_hash: str, event: dict) -> str:
    """hash = SHA-256(prev_hash + the event's fields), fields as compact sorted JSON (CLAUDE.md, F2).
    F4 (verify) recomputes exactly this, so any later edit to a stored event breaks the chain.
    D60: the threat type and the photos' SHA-256 are covered too, only when present (evidence.hash_fields),
    so older events keep their hashes."""
    body = json.dumps(evidence.hash_fields(event), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256((prev_hash + body).encode("utf-8")).hexdigest()


def _ist(at: str) -> datetime:
    """An ISO time; a time without a zone is taken as IST."""
    when = datetime.fromisoformat(at.replace("Z", "+00:00"))
    return when if when.tzinfo else when.replace(tzinfo=db.IST)


def _lender_match(case: dict) -> str | None:
    """F5: is this case's lender in RBI's directory? The linked check already knows (C1); otherwise
    the case's lender name is checked now. None = not checked (e.g. no RBI list loaded)."""
    if case.get("check_id"):
        check = CHECKS.get(case["check_id"]) or db.get_check(case["check_id"])
        match = ((check or {}).get("lender") or {}).get("match")
        if match:
            return match
    return lender.match_lender(case.get("lender_name"))["match"]


def _with_day(case: dict) -> dict:
    """Adds the day counter (day 1 = the day the case was opened, IST) and the one complaint route
    that fits this lender (F5, next_step.complaint_route). The evidence PDF prints this route."""
    opened = _ist(case["opened_at"]).astimezone(db.IST).date()
    until = _ist(case["closed_at"]).astimezone(db.IST).date() if case.get("closed_at") else datetime.now(db.IST).date()
    day = (until - opened).days + 1                       # D60: the counter stops on the day it was closed
    route = case.get("route") or next_step.complaint_route(_lender_match(case), day)
    return {**case, "day": day, "route": route}


def _rules(event: dict, calls_that_day: int) -> list[str]:
    """Siddeshwar's harass.label (F1), plus the rule the helper's threat type adds (D60: a type only ever
    ADDS a rule). If labelling fails, the event is still stored so the record and its chain are never lost."""
    added = harass.type_rules(event.get("threat_type"))
    label = getattr(harass, "label", None)
    if label is None:
        log.warning("harass.label not available yet (F1): event stored without text rules")
        return sorted(added)
    try:
        return sorted(set(label(event, calls_that_day)) | added)
    except NotImplementedError:
        log.warning("harass.label not built yet (F1): event stored without text rules")
        return sorted(added)
    except Exception as exc:                                  # never lose the evidence itself
        log.warning("harass.label failed (%s): event stored without text rules", type(exc).__name__)
        return sorted(added)


@app.post("/api/cases", response_model=Case)
def create_case(body: CaseIn, request: Request):
    """A new case with its own 8-digit code (D59). The phone is masked here, so even a client that
    sends the full number never gets it stored. There is no "list every case": find one by its code.
    One person opens only so many a day (D62)."""
    limits.new_case(_caller(request))
    return _with_day(db.create_case(
        body.borrower_name, body.lender_name, body.check_id,
        borrower_phone=evidence.mask_phone(body.borrower_phone),
        source="telegram" if body.telegram_chat else "app", telegram_chat=body.telegram_chat))


@app.get("/api/cases/code/{code}", response_model=Case)
def get_case_by_code(code: str, request: Request):
    """The helper types the borrower's code ("4821 7730" or "48217730"). Too many wrong codes in
    an hour from one person and the door waits, so a code cannot be found by trying them all (D62)."""
    who = _caller(request)
    limits.code_try(who)
    digits = re.sub(r"\D", "", code)
    case = db.get_case_by_code(digits) if len(digits) == 8 else None
    if case is None:
        limits.wrong_code(who)
        raise HTTPException(404, {"code": "NO_CASE", "text_hi": "Yeh code nahi mila. Dobara dekh kar likho."})
    return _with_day(case)


@app.put("/api/cases/{case_id}/phone", response_model=Case, dependencies=[Depends(bot_only)])
def set_case_phone(case_id: str, body: PhoneIn):
    """The borrower shared his number (Telegram's own button): stored masked, last 4 digits only."""
    masked = evidence.mask_phone(body.borrower_phone)
    if masked is None:
        raise HTTPException(422, {"code": "BAD_PHONE", "text_hi": "Number sahi nahi hai."})
    if not db.set_case_phone(case_id, masked):
        raise HTTPException(404, "Case not found.")
    return _with_day(db.get_case(case_id))


_CHAT_KEY = re.compile(r"^[0-9a-f]{32,64}$")
_LANGS = {"hi", "bn", "mr"}


@app.get("/api/telegram/{chat_key}", response_model=ChatState, dependencies=[Depends(bot_only)])
def get_chat(chat_key: str):
    """What the bot remembers about a chat (its /bhasha language and its case), so a bot restart
    forgets nothing (D59). chat_key is a scrambled form of the chat, made by the bot with a secret."""
    if not _CHAT_KEY.match(chat_key):
        raise HTTPException(404, "Unknown chat.")
    case = db.case_for_chat(chat_key)
    return {"lang": db.chat_lang(chat_key), "case_id": case and case["id"], "code": case and case["code"],
            "has_phone": bool(case and case.get("borrower_phone")), "closed": bool(case and case.get("closed_at"))}


@app.put("/api/telegram/{chat_key}", response_model=ChatState, dependencies=[Depends(bot_only)])
def set_chat(chat_key: str, body: ChatLangIn):
    if not _CHAT_KEY.match(chat_key) or body.lang not in _LANGS:
        raise HTTPException(422, "Unknown chat or language.")
    db.set_chat_lang(chat_key, body.lang)
    return get_chat(chat_key)


@app.get("/api/cases/{case_id}", response_model=Case)
def get_case(case_id: str):
    case = db.get_case(case_id)
    if case is None:
        raise HTTPException(404, "Case not found.")
    return _with_day(case)


MAX_PHOTOS = 3
MAX_PHOTO_BYTES = 12 * 1024 * 1024
CLOSED = {"code": "CASE_CLOSED", "text_hi": "Yeh case band ho chuka hai. Naye message ke liye naya case kholo."}


@app.post("/api/cases/{case_id}/events", response_model=Event)
async def add_event(case_id: str, request: Request):
    """Log one threat / message / call: rules H1-H6 (F1), then hash-chained storage (F2).
    JSON {at, channel, contacted, text, threat_type?} as before (the bot), or a form with the same fields
    plus up to 3 `photos` (the app, D60). A closed case takes no new events (409)."""
    photos_raw: list[bytes] = []
    if (request.headers.get("content-type") or "").startswith("multipart/form-data"):
        form = await request.form()
        fields = {k: form.get(k) for k in ("at", "channel", "contacted", "text", "threat_type")}
        for item in form.getlist("photos"):
            if hasattr(item, "read"):
                data = await item.read()
                if data:
                    photos_raw.append(data)
        try:
            body = EventIn(**{k: v for k, v in fields.items() if v is not None})
        except ValueError:
            raise HTTPException(422, {"code": "BAD_EVENT", "text_hi": "Jaankari poori nahi hai. Dobara bhejo."})
    else:
        try:
            body = EventIn(**(await request.json()))
        except ValueError:
            raise HTTPException(422, {"code": "BAD_EVENT", "text_hi": "Jaankari poori nahi hai. Dobara bhejo."})
    return await run_in_threadpool(_log_event, case_id, body, photos_raw)


def _log_event(case_id: str, body: EventIn, photos_raw: list[bytes]) -> dict:
    case = db.get_case(case_id)
    if case is None:
        raise HTTPException(404, "Case not found.")
    if case.get("closed_at"):
        raise HTTPException(409, CLOSED)
    try:
        when = _ist(body.at)
    except ValueError:
        raise HTTPException(422, {"code": "BAD_TIME", "text_hi": "Samay sahi nahi hai. Dobara bhejo."})
    threat_type = (body.threat_type or "").strip().lower() or None
    if threat_type and threat_type not in harass.THREAT_TYPES:
        raise HTTPException(422, {"code": "BAD_TYPE", "text_hi": "Dhamki ka prakar sahi nahi hai."})
    if len(photos_raw) > MAX_PHOTOS or any(len(r) > MAX_PHOTO_BYTES for r in photos_raw):
        raise HTTPException(422, {"code": "TOO_MANY_PHOTOS", "text_hi": "Zyada se zyada 3 photo, har ek 12 MB tak."})
    photos = []
    for raw in photos_raw:
        try:
            data = evidence.clean_photo(raw)
        except ValueError:
            raise HTTPException(422, {"code": "BAD_PHOTO", "text_hi": "Yeh photo khul nahi rahi. Doosri photo lagao."})
        photos.append({"id": "pho_" + secrets.token_hex(8), "sha256": hashlib.sha256(data).hexdigest(), "data": data})
    event = {"at": when.isoformat(timespec="seconds"), "channel": body.channel.strip().lower(),
             "contacted": body.contacted.strip().lower(), "text": body.text, "threat_type": threat_type,
             "photos": [{"id": p["id"], "sha256": p["sha256"]} for p in photos]}
    limits.new_event(case_id)                # so many a day on one case (D62); raises the 429
    with _chain_lock:
        # calls on that date INCLUDING this one (H6 counts the call being logged now)
        calls = db.calls_on(case_id, event["at"][:10]) + (1 if event["channel"] == "call" else 0)
        event["rules"] = _rules(event, calls)
        prev = db.last_event_hash(case_id)
        stored = db.add_event(case_id, {**event, "prev_hash": prev, "hash": event_hash(prev, event)}, photos)
    log.info("case %s: event %s rules=%s type=%s photos=%d", case_id, stored["id"], stored["rules"],
             threat_type, len(photos))
    return stored


@app.get("/api/cases/{case_id}/photos/{photo_id}.jpg")
def get_photo(case_id: str, photo_id: str):
    """One evidence photo. Only through its case's secret id (D60)."""
    data = db.get_photo(case_id, photo_id)
    if data is None:
        raise HTTPException(404, "Photo not found.")
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


@app.post("/api/cases/{case_id}/close", response_model=Case)
def close_case(case_id: str, body: CloseIn):
    """Close a case for good (D60): no new threats after this; the record, PDF and verify stay.
    A new threat afterwards goes into a NEW case (the bot does this by itself)."""
    reason = body.reason.strip().lower()
    if reason not in evidence.CLOSE_REASONS:
        raise HTTPException(422, {"code": "BAD_REASON", "text_hi": "Band karne ka kaaran chuno."})
    note = (body.note or "").strip()[:300] or None
    result = db.close_case(case_id, reason, note)
    if result is None:
        raise HTTPException(404, "Case not found.")
    if result == "already":
        raise HTTPException(409, {"code": "ALREADY_CLOSED", "text_hi": "Yeh case pehle se band hai."})
    log.info("case %s: closed (%s)", case_id, reason)
    return _with_day(db.get_case(case_id))


@app.get("/api/cases/{case_id}/evidence.pdf")
def evidence_pdf(case_id: str):
    """The case as Siddeshwar's English evidence PDF (F3): timeline, rules, hashes, masked numbers,
    complaint draft. Built fresh from the database on every request, so it always has every event."""
    case = db.get_case(case_id)
    if case is None:
        raise HTTPException(404, "Case not found.")
    photos = {ph["id"]: db.get_photo(case_id, ph["id"]) for ev in case["events"] for ph in ev.get("photos") or []}
    pdf = evidence.build_pdf(_with_day(case), photos={k: v for k, v in photos.items() if v})
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{case_id}_evidence.pdf"'})


def chain_ok(events: list[dict]) -> bool:
    """F4: every event links to the one before it (the first to 64 zeros) and its hash still matches
    its stored fields. Any hand edit, deletion or reordering of a stored event makes this False."""
    prev = db.GENESIS_HASH
    for ev in events:
        if ev.get("prev_hash") != prev or ev.get("hash") != event_hash(prev, ev):
            return False
        prev = ev["hash"]
    return True


@app.get("/api/cases/{case_id}/verify", response_model=VerifyResult)
def verify_case(case_id: str):
    """Recompute the whole chain from what is stored (F4). The evidence PDF points readers here."""
    case = db.get_case(case_id)
    if case is None:
        raise HTTPException(404, "Case not found.")
    ok = chain_ok(case["events"]) and photos_ok(case_id, case["events"])
    if not ok:
        log.warning("verify: case %s chain BROKEN (a stored event or photo was changed)", case_id)
    return {"ok": ok}


def photos_ok(case_id: str, events: list[dict]) -> bool:
    """D60: every stored photo still has the fingerprint its event's hash covers (a swapped picture whose
    stored fingerprint was left alone is caught here; one whose fingerprint was changed, by chain_ok)."""
    for ev in events:
        for ph in ev.get("photos") or []:
            data = db.get_photo(case_id, ph["id"])
            if data is None or hashlib.sha256(data).hexdigest() != ph["sha256"]:
                return False
    return True


# ---------------------------------------------------------------- stats, health
@app.get("/api/stats", response_model=Stats)
def stats():
    """From every stored check (A3), not just since the last restart."""
    checks = db.check_summaries()
    extra = sum(c["extra"] or 0 for c in checks if c["verdict"] in ("COSTLY", "VERY_COSTLY"))
    seconds = [c["seconds"] for c in checks if c["seconds"] is not None]
    return {"checks": len(checks),
            "median_seconds": statistics.median(seconds) if seconds else 0,
            "extra_rupees_flagged": extra}


@app.get("/api/health")
def health(fresh: bool = False):
    """Is each part working right now (A5)? Keys are shown only as set / not set, never their values.
    engines: a free live ping of Groq, Gemini and edge-tts (cached 60 s; ?fresh=true to re-check)."""
    s = config.settings
    try:
        stored, database = len(db.check_summaries()), "up"
    except Exception as exc:                                  # the API still answers if the file is broken
        stored, database = None, f"down ({type(exc).__name__})"
    engines = fallback.ping(force=fresh)
    return {
        "api": "up",
        "groq_key": bool(s.groq_api_key),
        "gemini_key": bool(s.gemini_api_key),
        "telegram_key": bool(s.telegram_bot_token),
        "voice": s.voice_enabled,
        "sample_data": False,
        "database": database,
        "checks_stored": stored,
        "engines": engines,
        "can_read_photos": engines["groq"]["up"] or engines["gemini"]["up"],
        "can_speak": s.voice_enabled and engines["edge-tts"]["up"],
    }
