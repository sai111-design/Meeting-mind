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

ALLOWED_EXTENSIONS: set[str] = {".wav", ".mp3", ".m4a", ".webm", ".ogg", ".flac"}
MAX_FILE_SIZE_MB: int = 100

upload_path = Path(UPLOAD_DIR)
upload_path.mkdir(parents=True, exist_ok=True)
