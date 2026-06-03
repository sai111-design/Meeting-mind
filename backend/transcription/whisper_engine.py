"""On-device transcription via faster-whisper (CTranslate2, CPU int8)."""

import logging
import time
from pathlib import Path

from faster_whisper import WhisperModel

from backend.core.config import WHISPER_MODEL

log = logging.getLogger(__name__)

_model: WhisperModel | None = None


class TranscriptionError(Exception):
    """Raised when audio transcription fails."""


def get_model() -> WhisperModel:
    """Return the singleton WhisperModel, loading it on first call."""
    global _model
    if _model is not None:
        return _model

    log.info("Loading Whisper model '%s' (device=cpu, compute_type=int8)…", WHISPER_MODEL)
    start = time.perf_counter()
    _model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    elapsed = time.perf_counter() - start
    log.info("Whisper model loaded in %.1fs", elapsed)
    return _model


def transcribe_audio(audio_path: str) -> dict:
    """Transcribe an audio file and return full text + timestamped segments.

    Returns:
        {"full_text": str, "segments": [{"start_s": float, "end_s": float, "text": str}]}
    """
    path = Path(audio_path)
    if not path.exists():
        raise TranscriptionError(f"Audio file not found: {audio_path}")

    model = get_model()
    log.info("Transcribing %s", path.name)
    start = time.perf_counter()

    try:
        segments_gen, info = model.transcribe(
            str(path),
            beam_size=5,
            vad_filter=True,
        )
    except Exception as exc:
        raise TranscriptionError(f"Whisper failed on {path.name}: {exc}") from exc

    segments = []
    texts = []
    for seg in segments_gen:
        segments.append({
            "start_s": round(seg.start, 2),
            "end_s": round(seg.end, 2),
            "text": seg.text.strip(),
        })
        texts.append(seg.text.strip())

    elapsed = time.perf_counter() - start
    full_text = " ".join(texts)

    log.info(
        "Transcription complete: %.1fs audio, %d segments, took %.1fs (%.1fx realtime)",
        info.duration,
        len(segments),
        elapsed,
        info.duration / elapsed if elapsed > 0 else 0,
    )

    return {"full_text": full_text, "segments": segments}
