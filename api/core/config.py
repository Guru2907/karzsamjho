"""Settings for the whole app. Read from .env; defaults match CLAUDE.md.

Rules: model names, timeouts and thresholds live here, never hard-coded elsewhere.
Never print or log the key values.
"""
import hashlib
import hmac
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def _s(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _f(name: str, default: float) -> float:
    try:
        return float(_s(name) or default)
    except ValueError:
        return default


def _i(name: str, default: int) -> int:
    try:
        return int(_s(name) or default)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # Keys (never print these)
    telegram_bot_token: str = field(default_factory=lambda: _s("TELEGRAM_BOT_TOKEN"), repr=False)
    gemini_api_key: str = field(default_factory=lambda: _s("GEMINI_API_KEY"), repr=False)
    groq_api_key: str = field(default_factory=lambda: _s("GROQ_API_KEY"), repr=False)

    # Models
    groq_vision_model: str = field(default_factory=lambda: _s("GROQ_VISION_MODEL", "qwen/qwen3.8-27b"))
    gemini_model: str = field(default_factory=lambda: _s("GEMINI_MODEL", "gemini-3.5-flash-lite"))
    groq_text_model: str = field(default_factory=lambda: _s("GROQ_TEXT_MODEL", "openai/gpt-oss-20b"))
    groq_stt_model: str = field(default_factory=lambda: _s("GROQ_STT_MODEL", "whisper-large-v3-turbo"))
    tts_voice_hi: str = field(default_factory=lambda: _s("TTS_VOICE_HI", "hi-IN-SwaraNeural"))
    tts_voice_bn: str = field(default_factory=lambda: _s("TTS_VOICE_BN", "bn-IN-TanishaaNeural"))  # D7, D32
    tts_voice_mr: str = field(default_factory=lambda: _s("TTS_VOICE_MR", "mr-IN-AarohiNeural"))    # D7, D32

    # Timeouts, in seconds
    vision_timeout_s: float = field(default_factory=lambda: _f("VISION_TIMEOUT_S", 6))
    read_timeout_s: float = field(default_factory=lambda: _f("READ_TIMEOUT_S", 12))
    text_timeout_s: float = field(default_factory=lambda: _f("TEXT_TIMEOUT_S", 5))
    tts_timeout_s: float = field(default_factory=lambda: _f("TTS_TIMEOUT_S", 6))
    stt_timeout_s: float = field(default_factory=lambda: _f("STT_TIMEOUT_S", 8))

    # Storage
    db_path: str = field(default_factory=lambda: _s("DB_PATH", "./karzsamjho.db"))
    # D58: Postgres (Neon) when set; the SQLite file above when empty. A secret: never logged or printed.
    database_url: str = field(default_factory=lambda: _s("DATABASE_URL"), repr=False)
    # Local copy of RBI's directory of digital lending apps (C1, G4); never fetched live.
    rbi_dla_path: str = field(default_factory=lambda: _s("RBI_DLA_PATH", str(ROOT / "api" / "data" / "rbi_dla.csv")))
    # RBI's NBFC list and the cancelled-registration list (C3, D51); built by scripts/build_ledger.py.
    rbi_nbfc_path: str = field(default_factory=lambda: _s("RBI_NBFC_PATH", str(ROOT / "api" / "data" / "rbi_nbfc.csv")))
    watch_list_path: str = field(default_factory=lambda: _s("WATCH_LIST_PATH", str(ROOT / "api" / "data" / "watch_list.csv")))
    cache_dir: str = field(default_factory=lambda: _s("CACHE_DIR", "./cache"))
    audio_dir: str = field(default_factory=lambda: _s("AUDIO_DIR", "./audio"))
    voice_enabled: bool = field(default_factory=lambda: _s("VOICE_ENABLED", "true").lower() == "true")
    api_url: str = field(default_factory=lambda: _s("API_URL", "http://localhost:8000"))

    # Our own thresholds (NOT RBI limits). See CLAUDE.md "The Decide rules".
    band_costly_apr: float = 36.0        # apr_simple >= this -> COSTLY
    band_very_costly_apr: float = 100.0  # apr_simple > this -> VERY_COSTLY
    short_loan_days: int = 30            # upfront fee on a loan this short -> VERY_COSTLY
    crosscheck_tolerance_rs: float = 1.0
    # Sanity rule: repaying more than this many times the loan means a number was misread
    # (a reader dropped "हज़ार" and returned 50 for "50 हज़ार"): those numbers become unverified.
    implausible_repay_ratio: float = 10.0
    lender_found_score: int = 92
    lender_similar_score: int = 80
    h1_earliest_hour: int = 8            # contact before 08:00 breaks H1
    h1_latest_hour: int = 19             # contact after 19:00 breaks H1
    h6_calls_per_day: int = 5            # our threshold; label it as ours
    # D61: the biggest photo, voice note and text one check may carry. Bigger is refused before any AI call.
    max_check_image_bytes: int = 12 * 1024 * 1024   # the app sends the camera file as it is
    max_check_audio_bytes: int = 2 * 1024 * 1024    # a 60 s Telegram voice note is about 0.3 MB
    max_check_text_chars: int = 2000                # an SMS offer is short

    # D62: usage limits without a login (api/core/limits.py). "One person" is one Telegram chat, or one
    # network address for the web app. Ours, set from Groq's free plan (about 80 photo reads a day in all).
    limit_ai_per_day: int = field(default_factory=lambda: _i("LIMIT_AI_PER_DAY", 10))        # new photo/voice checks, one person
    limit_ai_per_minute: int = field(default_factory=lambda: _i("LIMIT_AI_PER_MINUTE", 3))   # same, in any one minute
    limit_text_per_day: int = field(default_factory=lambda: _i("LIMIT_TEXT_PER_DAY", 30))    # SMS checks, one person
    limit_web_ai_per_day: int = field(default_factory=lambda: _i("LIMIT_WEB_AI_PER_DAY", 40))  # every web caller together
    limit_wrong_codes_per_hour: int = field(default_factory=lambda: _i("LIMIT_WRONG_CODES_PER_HOUR", 10))
    limit_cases_per_day: int = field(default_factory=lambda: _i("LIMIT_CASES_PER_DAY", 10))  # new cases, one person
    limit_events_per_case_per_day: int = field(default_factory=lambda: _i("LIMIT_EVENTS_PER_CASE_PER_DAY", 50))

    @property
    def bot_key(self) -> str:
        """What the bot sends as X-Bot-Key so the API knows a call is from our bot (D61). Made from the
        bot token, which the bot and the API both have, so there is no extra setting. "" without a token:
        the bot-only routes then stay closed. A secret: never print or log it."""
        if not self.telegram_bot_token:
            return ""
        return hmac.new(self.telegram_bot_token.encode(), b"bot-api", hashlib.sha256).hexdigest()

    def tts_voice(self, lang: str) -> str:
        """The edge-tts voice for a language: "hi" (default), "bn" or "mr" (D7). Anything else -> Hindi."""
        return {"bn": self.tts_voice_bn, "mr": self.tts_voice_mr}.get(lang, self.tts_voice_hi)


LANGS = ("hi", "bn", "mr")               # languages the voice can speak (D32); the card stays Hinglish

settings = Settings()


def ensure_dirs() -> None:
    """Create the cache and audio folders if they are missing."""
    Path(settings.cache_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.audio_dir).mkdir(parents=True, exist_ok=True)
