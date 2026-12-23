import os
import secrets

DEFAULT_TIMEOUT: int = int(os.getenv("DEFAULT_TIMEOUT", "20"))
MAX_WORKERS: int = int(os.getenv("MAX_WORKERS", "6"))
MAX_RESULTS_PER_SOURCE: int = int(os.getenv("MAX_RESULTS_PER_SOURCE", "50"))
FUZZY_THRESHOLD: float = float(os.getenv("FUZZY_THRESHOLD", "0.82"))

# Frontend origins allowed to call the API with cookies (comma-separated).
CORS_ORIGINS: list[str] = os.getenv(
    "CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000"
).split(",")

DATABASE_PATH: str = os.getenv("DATABASE_PATH", "data/app.db")
PRODUCTION: bool = os.getenv("APP_ENV", "").lower() == "production"

if PRODUCTION and not os.getenv("SECRET_KEY"):
    raise RuntimeError("SECRET_KEY must be set when APP_ENV=production")

# No public fallback: without SECRET_KEY, sessions reset on every restart.
SECRET_KEY: str = os.getenv("SECRET_KEY") or secrets.token_hex(32)

