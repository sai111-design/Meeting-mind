# ---------- builder ----------
# Compiles wheels and pre-downloads the Whisper model in a fat layer so the
# final image stays focused on runtime artifacts only.
FROM python:3.11-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# System deps needed for the CTranslate2 / PyAV / psycopg wheels to compile or
# resolve their bundled binaries.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --prefix=/install --only-binary=:all: -r requirements.txt

# Warm the Whisper "base" model into the standard HF cache so the runtime
# image ships with the weights baked in — no first-request download stall.
ENV HF_HOME=/root/.cache/huggingface
RUN /install/bin/python -c \
    "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"


# ---------- runtime ----------
FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/root/.cache/huggingface \
    WHISPER_MODEL=base

# libpq is required at runtime for psycopg's binary wheels to talk to Postgres.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Bring in installed Python packages and the cached Whisper model from the
# builder layer (no recompilation, no re-download).
COPY --from=builder /install /usr/local
COPY --from=builder /root/.cache/huggingface /root/.cache/huggingface

# Copy the backend package itself. (The .dockerignore at repo root keeps
# build artifacts, uploads/, and tests/ out of the image.)
COPY . /app/backend

# Volume for uploaded audio. Mounted as a bind mount by docker-compose so files
# survive container restarts.
VOLUME ["/app/uploads"]

EXPOSE 8000

# Single Uvicorn worker — Whisper holds the model in process memory, so a
# multi-worker setup would multiply RAM. Free-tier deploys stay single-worker.
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
