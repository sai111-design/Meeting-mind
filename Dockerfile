# Hugging Face Spaces deployment — single-container image that bundles the
# Vite-built React frontend and the FastAPI backend behind one port.
#
# Spaces:
#   - app_port = 8000 (set in the README YAML header)
#   - secrets:   GROQ_API_KEY, GOOGLE_API_KEY
#   - storage:   ephemeral; the app falls back to SQLite at ./data/meetingmind.db
#                so a separate Postgres service is not required.

# ---------- frontend build ----------
# node:20-slim (Debian/glibc) is more compatible than alpine for prebuilt
# native binaries like esbuild/rollup. Avoids the musl-specific rollup
# native-binary path entirely.
FROM node:20-slim AS frontend

WORKDIR /app

COPY frontend/package*.json ./

# Workaround for npm bug #4828: lockfiles can have platform-specific gaps in
# Rollup's optional native binaries (`@rollup/rollup-linux-x64-*`). When the
# lockfile is generated on Windows but the build runs on Linux, `npm ci`
# refuses to install the missing optional dep and Vite's build fails with
# "Cannot find module @rollup/rollup-linux-x64-*". Removing the lockfile and
# running `npm install` lets npm pick the right native binary for the
# build platform.
RUN rm -f package-lock.json \
    && npm install --include=optional --no-audit --no-fund

COPY frontend/ ./
RUN npm run build


# ---------- backend build (compile wheels + warm Whisper model) ----------
FROM python:3.11-slim AS backend-build

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --prefix=/install --only-binary=:all: -r requirements.txt

# Warm the Whisper model so the first request isn't slowed by an HF Hub
# download. The model lives in the standard HF cache and is copied forward.
# `pip install --prefix=/install` only deposits packages under
# /install/lib/python3.11/site-packages — it does NOT copy the Python
# interpreter to /install/bin. Run the system python and point PYTHONPATH at
# the prefix so it can import faster_whisper.
ENV HF_HOME=/root/.cache/huggingface
RUN PYTHONPATH=/install/lib/python3.11/site-packages python -c \
    "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"


# ---------- runtime ----------
FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/root/.cache/huggingface \
    UPLOAD_DIR=/data/uploads \
    SQLITE_PATH=/data/meetingmind.db \
    WHISPER_MODEL=base \
    CORS_ORIGIN=* \
    PORT=8000

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Bring in Python deps + warm Whisper cache from the build stage.
COPY --from=backend-build /install /usr/local
COPY --from=backend-build /root/.cache/huggingface /root/.cache/huggingface

# Backend source.
COPY backend /app/backend
COPY conftest.py /app/conftest.py

# Bundled frontend assets served from the same FastAPI process.
COPY --from=frontend /app/dist /app/frontend_dist

# Writable working dirs — HF Spaces gives the container an ephemeral writable
# filesystem; we put both the SQLite DB and uploaded audio under /data.
RUN mkdir -p /data/uploads && chmod -R 777 /data

EXPOSE 8000

# `backend.hf_main` (created below) mounts the static SPA at "/" and serves
# the API at /api and /ws.
CMD ["python", "-m", "uvicorn", "backend.hf_main:app", "--host", "0.0.0.0", "--port", "8000"]
