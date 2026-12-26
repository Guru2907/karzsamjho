"""D62: usage limits without a login. No internet; the readers are the fakes from test_pipeline."""
import asyncio
import dataclasses
from types import SimpleNamespace

import httpx
import pytest

import bot.main as bot
from api.core import config, db, limits
from api.tests.test_bot import FakeUpdate, fake_cases_api, fake_check_api, log_update
from api.tests.test_cases import fake_label, log_event, new_case           # noqa: F401 (fake_label is a fixture)
from api.tests.test_pipeline import ROW1, SMS_REPLY, env, photo_reader, text_reader   # noqa: F401 (env is a fixture)

CHAT_A, CHAT_B = "aa" * 20, "bb" * 20


def limit(monkeypatch, **numbers):
    monkeypatch.setattr(config, "settings", dataclasses.replace(config.settings, **numbers))


def photo(client, n, **headers):
    """Photo number n (each n is a different picture, so never a cache hit)."""
    return client.post("/api/checks", files={"image": ("ad.jpg", b"\xff\xd8 photo %d" % n, "image/jpeg")},
                       data={"lang": "hi"}, headers=headers)


def from_phone(n):
    return {"X-Forwarded-For": f"10.0.0.{n}"}


def refused(r, text_hi):
    return r.status_code == 429 and r.json() == {"detail": {"code": "LIMIT", "text_hi": text_hi}}


# ---------------------------------------------------------------- new photo checks: so many a day per person
def test_one_phone_gets_its_daily_photo_checks_then_the_hindi_line(client, env, monkeypatch):
    limit(monkeypatch, limit_ai_per_day=2)
    photo_reader(monkeypatch, ROW1)
    assert photo(client, 1).status_code == 200 and photo(client, 2).status_code == 200
    assert refused(photo(client, 3), limits.MSG_DAY)
    assert photo(client, 3, **from_phone(7)).status_code == 200        # another phone has its own count


def test_a_repeated_photo_is_free_and_never_counts(client, env, monkeypatch):
    limit(monkeypatch, limit_ai_per_day=2)
    photo_reader(monkeypatch, ROW1)
    first = photo(client, 1).json()
    for _ in range(5):                                                  # the same picture again and again
        again = photo(client, 1).json()
        assert again["cached"] is True and again["id"] == first["id"]
    assert photo(client, 2).status_code == 200                         # still his 2nd, not his 7th
    assert refused(photo(client, 3), limits.MSG_DAY)
    assert photo(client, 1).json()["cached"] is True                   # over the limit, old photos still answer


def test_a_voice_note_counts_like_a_photo(client, env, monkeypatch):
    limit(monkeypatch, limit_ai_per_day=1)
    photo_reader(monkeypatch, ROW1)
    assert photo(client, 1).status_code == 200
    r = client.post("/api/checks", files={"audio": ("voice.ogg", b"OggS fake", "audio/ogg")}, data={"lang": "hi"})
    assert refused(r, limits.MSG_DAY)                                   # refused before Whisper is called


def test_the_count_starts_again_the_next_day(client, env, monkeypatch):
    limit(monkeypatch, limit_ai_per_day=1)
    photo_reader(monkeypatch, ROW1)
    assert photo(client, 1).status_code == 200 and refused(photo(client, 2), limits.MSG_DAY)
    monkeypatch.setattr(limits, "today", lambda: "2099-01-02")
    assert photo(client, 2).status_code == 200


def test_too_many_in_one_minute_must_wait_a_minute(client, env, monkeypatch):
    limit(monkeypatch, limit_ai_per_minute=2)
    photo_reader(monkeypatch, ROW1)
    assert photo(client, 1).status_code == 200 and photo(client, 2).status_code == 200
    assert refused(photo(client, 3), limits.MSG_MINUTE)
    assert db.usage_count(limits.caller("testclient").who, limits.today(), "ai") == 2   # the refused one is not counted
    for times in limits._recent.values():                              # a minute later
        for i in range(len(times)):
            times[i] -= 61
    assert photo(client, 3).status_code == 200


# ---------------------------------------------------------------- SMS checks have their own, bigger count
def test_text_checks_have_their_own_daily_count(client, env, monkeypatch):
    limit(monkeypatch, limit_text_per_day=2, limit_ai_per_day=1)
    text_reader(monkeypatch, SMS_REPLY)
    for n in (1, 2):
        assert client.post("/api/checks", json={"text": f"Loan Rs 5000 fee Rs 500 repay Rs 5600 in 7 days {n}"}).status_code == 200
    assert refused(client.post("/api/checks", json={"text": "Loan Rs 5000 fee Rs 500 repay Rs 5600 in 7 days 3"}),
                   limits.MSG_DAY)
    photo_reader(monkeypatch, ROW1)
    assert photo(client, 1).status_code == 200                         # texts did not use up his photos


# ---------------------------------------------------------------- Telegram chats, and the web's share
def test_each_telegram_chat_has_its_own_count(client, env, bot, monkeypatch):
    limit(monkeypatch, limit_ai_per_day=1)
    photo_reader(monkeypatch, ROW1)
    assert photo(client, 1, **bot, **{"X-Chat-Key": CHAT_A}).status_code == 200
    assert refused(photo(client, 2, **bot, **{"X-Chat-Key": CHAT_A}), limits.MSG_DAY)
    assert photo(client, 2, **bot, **{"X-Chat-Key": CHAT_B}).status_code == 200      # same server, another chat


def test_a_chat_key_without_the_bot_key_is_not_believed(client, env, monkeypatch):
    """Anyone can type an X-Chat-Key header. Without the bot key it changes nothing: he is counted by address."""
    limit(monkeypatch, limit_ai_per_day=1)
    photo_reader(monkeypatch, ROW1)
    assert photo(client, 1, **{"X-Chat-Key": CHAT_A}).status_code == 200
    assert refused(photo(client, 2, **{"X-Chat-Key": CHAT_B}), limits.MSG_DAY)
    assert refused(photo(client, 3, **{"X-Chat-Key": CHAT_B, "X-Bot-Key": "guess"}), limits.MSG_DAY)


def test_the_web_shares_a_daily_total_and_telegram_keeps_its_own(client, env, bot, monkeypatch):
    limit(monkeypatch, limit_web_ai_per_day=2, limit_ai_per_day=5)
    photo_reader(monkeypatch, ROW1)
    assert photo(client, 1, **from_phone(1)).status_code == 200
    assert photo(client, 2, **from_phone(2)).status_code == 200
    assert refused(photo(client, 3, **from_phone(3)), limits.MSG_WEB_DAY)             # a 3rd phone: the web's day is used up
    assert db.usage_count(limits.caller("10.0.0.3").who, limits.today(), "ai") == 0   # and it cost him nothing
    assert photo(client, 4, **bot, **{"X-Chat-Key": CHAT_A}).status_code == 200       # Raju in Telegram still gets his card
    assert db.usage_count(limits.WEB, limits.today(), "ai") == 2                       # Telegram never touches the web's share


def test_addresses_are_never_stored_as_they_are(client, env, monkeypatch):
    photo_reader(monkeypatch, ROW1)
    assert photo(client, 1, **from_phone(9)).status_code == 200
    with db._db() as conn:
        stored = [r["who"] for r in conn.execute("SELECT who FROM usage_counts").fetchall()]
    assert stored and not any("10.0.0.9" in who for who in stored)


def test_a_broken_counter_never_stops_a_check(client, env, monkeypatch):
    def broken(*args, **kwargs):
        raise OSError("database is away")
    monkeypatch.setattr(db, "usage_take", broken)
    photo_reader(monkeypatch, ROW1)
    assert photo(client, 1).status_code == 200


# ---------------------------------------------------------------- wrong case codes (P7)
def test_too_many_wrong_codes_in_an_hour_must_wait(client, monkeypatch):
    limit(monkeypatch, limit_wrong_codes_per_hour=3)
    case = new_case(client)
    assert client.get(f"/api/cases/code/{case['code']}").status_code == 200           # a right code costs nothing
    for guess in ("11111111", "22222222", "33"):
        assert client.get(f"/api/cases/code/{guess}").status_code == 404
    assert refused(client.get("/api/cases/code/44444444"), limits.MSG_CODES)
    assert refused(client.get(f"/api/cases/code/{case['code']}"), limits.MSG_CODES)   # now even the right one waits
    assert client.get(f"/api/cases/code/{case['code']}", headers=from_phone(5)).status_code == 200   # another phone is fine
    assert client.get(f"/api/cases/{case['id']}").status_code == 200                  # a case already open stays open
    monkeypatch.setattr(limits, "this_hour", lambda: "2099-01-02T10")                 # the next hour
    assert client.get(f"/api/cases/code/{case['code']}").status_code == 200


# ---------------------------------------------------------------- new cases, and entries on one case
def test_new_cases_are_limited_per_person_per_day(client, monkeypatch):
    limit(monkeypatch, limit_cases_per_day=2)
    assert new_case(client)["id"] and new_case(client)["id"]
    body = {"borrower_name": "Raju", "lender_name": "QuickCash"}
    assert refused(client.post("/api/cases", json=body), limits.MSG_CASES)
    assert client.post("/api/cases", json=body, headers=from_phone(4)).status_code == 200


def test_entries_on_one_case_are_limited_per_day(client, fake_label, monkeypatch):
    limit(monkeypatch, limit_events_per_case_per_day=2)
    one, other = new_case(client), new_case(client)
    for hour in ("10", "11"):
        assert log_event(client, one["id"], f"2026-11-13T{hour}:00:00+05:30").status_code == 200
    assert refused(log_event(client, one["id"], "2026-11-13T12:00:00+05:30"), limits.MSG_EVENTS)
    assert len(client.get(f"/api/cases/{one['id']}").json()["events"]) == 2           # the refused one is not stored
    assert client.get(f"/api/cases/{one['id']}/verify").json() == {"ok": True}        # and the chain is whole
    assert log_event(client, other["id"], "2026-11-13T12:00:00+05:30").status_code == 200


def test_a_bad_entry_does_not_use_up_the_case_limit(client, fake_label, monkeypatch):
    limit(monkeypatch, limit_events_per_case_per_day=1)
    case = new_case(client)
    assert log_event(client, case["id"], "not a time").status_code == 422
    assert log_event(client, case["id"], "2026-11-13T10:00:00+05:30").status_code == 200


# ---------------------------------------------------------------- the counter itself (db.py)
def test_usage_take_stops_exactly_at_the_limit():
    assert [db.usage_take("tg:x", "2026-12-27", "ai", 3) for _ in range(5)] == [True, True, True, False, False]
    assert db.usage_count("tg:x", "2026-12-27", "ai") == 3
    assert db.usage_take("tg:x", "2026-12-28", "ai", 3) is True                       # another day
    assert db.usage_take("tg:y", "2026-12-27", "ai", 3) is True                       # another person
    assert db.usage_take("tg:x", "2026-12-27", "text", 3) is True                     # another kind
    assert db.usage_take("tg:z", "2026-12-27", "ai", 0) is False                      # a limit of 0 = closed


def test_usage_add_gives_back_but_never_below_zero():
    db.usage_add("ip:x", "2026-12-27", "ai", 2)
    db.usage_add("ip:x", "2026-12-27", "ai", -1)
    assert db.usage_count("ip:x", "2026-12-27", "ai") == 1
    db.usage_add("ip:x", "2026-12-27", "ai", -5)
    db.usage_add("ip:new", "2026-12-27", "ai", -1)
    assert db.usage_count("ip:x", "2026-12-27", "ai") == 0 and db.usage_count("ip:new", "2026-12-27", "ai") == 0


def test_old_counts_are_forgotten():
    for period in ("2026-12-25", "2026-12-25T23", "2026-12-26", "2026-12-27T01"):
        db.usage_add("ip:x", period, "ai")
    db.usage_forget_before(db.day_before("2026-12-27"))
    with db._db() as conn:
        left = sorted(r["period"] for r in conn.execute("SELECT period FROM usage_counts").fetchall())
    assert left == ["2026-12-26", "2026-12-27T01"]


def test_limits_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("LIMIT_AI_PER_DAY", "25")
    monkeypatch.setenv("LIMIT_WEB_AI_PER_DAY", "not a number")
    fresh = config.Settings()
    assert fresh.limit_ai_per_day == 25 and fresh.limit_web_ai_per_day == 40          # a bad value -> the default


# ---------------------------------------------------------------- the bot: names its chat, shows the Hindi line
def with_token(monkeypatch):
    monkeypatch.setattr(bot, "settings", dataclasses.replace(bot.settings, telegram_bot_token="123:made-up-token"))


class FakePhoto:
    async def get_file(self):
        class File:
            async def download_as_bytearray(self):
                return bytearray(b"\xff\xd8 offer")
        return File()


def photo_update(chat_id=42):
    update = FakeUpdate()
    update.message.photo = [FakePhoto()]
    update.effective_chat = SimpleNamespace(id=chat_id)
    return update


def test_bot_names_its_chat_on_every_check(monkeypatch):
    with_token(monkeypatch)
    posts = fake_check_api(monkeypatch, httpx.Response(429, json={"detail": {"code": "LIMIT", "text_hi": limits.MSG_DAY}}))
    one, two = photo_update(42), photo_update(43)
    asyncio.run(bot.on_photo(one, None)); asyncio.run(bot.on_photo(two, None))
    keys = [kwargs["headers"]["X-Chat-Key"] for _, kwargs in posts]
    assert keys == [bot.chat_key(one), bot.chat_key(two)] and keys[0] != keys[1]
    assert "42" not in keys[0]                                                         # scrambled, never the chat id


def test_bot_shows_the_limit_line_not_an_error(monkeypatch):
    with_token(monkeypatch)
    fake_check_api(monkeypatch, httpx.Response(429, json={"detail": {"code": "LIMIT", "text_hi": limits.MSG_DAY}}))
    update = photo_update()
    asyncio.run(bot.on_photo(update, None))
    assert update.message.sent == [("text", limits.MSG_DAY)]


def limit_api(monkeypatch, refuse):
    """A fake API that answers 429 with a Hindi line to POSTs whose address ends with `refuse`."""
    class Client:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url):
            return httpx.Response(200, json={"lang": None, "case_id": None, "code": None, "has_phone": False})

        async def post(self, url, json=None, **kwargs):
            if url.endswith(refuse):
                text_hi = limits.MSG_CASES if refuse == "/cases" else limits.MSG_EVENTS
                return httpx.Response(429, json={"detail": {"code": "LIMIT", "text_hi": text_hi}})
            return httpx.Response(200, json={"id": "case_0001", "code": "48217731"})
    monkeypatch.setattr(bot, "_http", Client)


@pytest.mark.parametrize("refuse, line", [("/events", limits.MSG_EVENTS), ("/cases", limits.MSG_CASES)])
def test_bot_shows_the_limit_line_when_logging_a_threat(monkeypatch, refuse, line):
    limit_api(monkeypatch, refuse)
    update = log_update()
    asyncio.run(bot.on_forward(update, SimpleNamespace(chat_data={})))
    assert update.message.sent == [("text", line)]
