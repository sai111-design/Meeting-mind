"""Central configuration — loads all environment variables from .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
DATABASE_URL: str = os.getenv("DATABASE_URL", "")
WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "base")
CORS_ORIGIN: str = os.getenv("CORS_ORIGIN", "http://localhost:5173")
UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")


def cors_allow_credentials(origin: str) -> bool:
    """Whether CORS credentials may be allowed for a given allowed-origin value.

    A wildcard origin (`*`) must NOT be paired with credentials: Starlette
    reflects the caller's Origin on credentialed requests, which effectively
    grants any website credentialed cross-origin access. Only allow
    credentials when a concrete origin is configured.
    """
    return origin != "*"


# Computed once at import from the active CORS_ORIGIN.
CORS_ALLOW_CREDENTIALS: bool = cors_allow_credentials(CORS_ORIGIN)


def has_llm_keys() -> bool:
    """True if at least one LLM provider key is configured.

    Drives the no-AI fallback: when this is False the extraction pipeline
    uses the rule-based basic extractor instead of calling Groq/Gemini.
    """
    return bool(GROQ_API_KEY or GOOGLE_API_KEY)

# .mp4 included because Safari's MediaRecorder produces audio/mp4 (AAC) —
# faster-whisper decodes it via PyAV the same as m4a.
ALLOWED_EXTENSIONS: set[str] = {".wav", ".mp3", ".m4a", ".mp4", ".webm", ".ogg", ".flac"}
MAX_FILE_SIZE_MB: int = 100

upload_path = Path(UPLOAD_DIR)
upload_path.mkdir(parents=True, exist_ok=True)
