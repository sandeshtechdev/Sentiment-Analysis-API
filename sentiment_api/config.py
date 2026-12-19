"""All settings come from environment variables (12-factor style)."""
import os


def _int(name, default):
    return int(os.getenv(name, default))


class Config:
    MAX_TEXT_LEN = _int("MAX_TEXT_LEN", 5000)
    MAX_BATCH = _int("MAX_BATCH", 100)
    MAX_CSV_ROWS = _int("MAX_CSV_ROWS", 5000)
    MAX_CONTENT_LENGTH = _int("MAX_UPLOAD_BYTES", 2 * 1024 * 1024)
    CACHE_SIZE = _int("CACHE_SIZE", 2048)
    RATE_LIMIT = _int("RATE_LIMIT", 60)          # requests ...
    RATE_WINDOW = _int("RATE_WINDOW", 60)        # ... per this many seconds, per client
    API_KEY = os.getenv("API_KEY") or None       # set to require X-API-Key header
    DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "vader")
    TRUST_PROXY = os.getenv("TRUST_PROXY", "0") == "1"   # behind nginx / Render / Heroku
    JSON_SORT_KEYS = False
