"""Background task — runs the meeting processing pipeline."""

import logging
import time

from backend.agents.pipeline import run_extraction_pipeline
from backend.core.event_bus import broadcast
from backend.db.queries import (
    get_meeting,
    get_transcript,
    insert_action_items,
    insert_decisions,
    insert_questions,
    insert_segments,
    insert_summary,
    insert_transcript,
    mark_meeting_failed,
    update_meeting_status,
)
from backend.transcription.whisper_engine import TranscriptionError, transcribe_audio

log = logging.getLogger(__name__)


def process_meeting(meeting_id: int) -> None:
    """Run the full processing pipeline for a meeting.

    Stages: transcription -> extraction -> review -> persist -> complete.
    On failure at any stage, status is set to "failed" and partial results are kept.
    """
    log.info("Starting processing for meeting %d", meeting_id)

    meeting = get_meeting(meeting_id)
    if meeting is None:
        log.error("Meeting %d not found — aborting processing", meeting_id)
        return

    try:
        _run_transcription(meeting_id, meeting["audio_path"])
    except TranscriptionError as exc:
        log.exception("Transcription failed for meeting %d", meeting_id)
        reason = f"Transcription: {exc}"
        mark_meeting_failed(meeting_id, reason)
        broadcast(meeting_id, {"stage": "transcribing", "status": "error", "detail": reason})
        return
    except Exception as exc:
        log.exception("Transcription failed for meeting %d", meeting_id)
        reason = f"Transcription: {type(exc).__name__}: {exc}"
        mark_meeting_failed(meeting_id, reason)
        broadcast(meeting_id, {"stage": "transcribing", "status": "error", "detail": reason})
        return

    try:
        _run_extraction_and_persist(meeting_id)
    except Exception as exc:
        log.exception("Extraction/review failed for meeting %d", meeting_id)
        reason = f"Extraction: {type(exc).__name__}: {exc}"
        mark_meeting_failed(meeting_id, reason)
        broadcast(meeting_id, {"stage": "extracting", "status": "error", "detail": reason})


def _run_transcription(meeting_id: int, audio_path: str) -> None:
    """Transcribe audio and persist the transcript + segments."""
    update_meeting_status(meeting_id, "transcribing")
    broadcast(meeting_id, {"stage": "transcribing", "status": "running", "detail": "Processing audio..."})

    result = transcribe_audio(audio_path)

    insert_transcript(meeting_id, result["full_text"])
    insert_segments(meeting_id, result["segments"])
    log.info(
        "Stored transcript (%d chars) and %d segments for meeting %d",
        len(result["full_text"]),
        len(result["segments"]),
        meeting_id,
    )

    update_meeting_status(meeting_id, "transcribed")
    broadcast(meeting_id, {"stage": "transcribing", "status": "done", "detail": None})


def _run_extraction_and_persist(meeting_id: int) -> None:
    """Fetch transcript, run the extraction pipeline, and persist all results."""
    transcript_row = get_transcript(meeting_id)
    if transcript_row is None:
        log.error("No transcript found for meeting %d — skipping extraction", meeting_id)
        reason = "No transcript was produced — transcription returned empty"
        mark_meeting_failed(meeting_id, reason)
        broadcast(meeting_id, {"stage": "extracting", "status": "error", "detail": reason})
        return

    transcript_text = transcript_row["full_text"]
    pipeline_start = time.time()

    def on_status(status: str) -> None:
        update_meeting_status(meeting_id, status)

    def on_event(event: dict) -> None:
        broadcast(meeting_id, event)

    results = run_extraction_pipeline(transcript_text, on_status=on_status, on_event=on_event)

    # --- Persist insights ---
    _persist_results(meeting_id, results)

    elapsed = time.time() - pipeline_start
    log.info(
        "Extraction + review + persist completed in %.1fs for meeting %d "
        "(confidence=%s, rerun=%s)",
        elapsed,
        meeting_id,
        results.get("confidence", "unknown"),
        results.get("rerun_occurred", False),
    )

    update_meeting_status(meeting_id, "complete")

    detail = _build_completion_detail(results)
    broadcast(meeting_id, {"stage": "complete", "status": "done", "detail": detail})
    log.info("Processing complete for meeting %d", meeting_id)


def _build_completion_detail(results: dict) -> str:
    """Build a human-readable detail string for the completion event."""
    parts: list[str] = []
    n_decisions = len(results.get("decisions", []))
    n_actions = len(results.get("action_items", []))
    n_questions = len(results.get("questions", []))
    if n_decisions:
        parts.append(f"{n_decisions} decision{'s' if n_decisions != 1 else ''}")
    if n_actions:
        parts.append(f"{n_actions} action item{'s' if n_actions != 1 else ''}")
    if n_questions:
        parts.append(f"{n_questions} open question{'s' if n_questions != 1 else ''}")
    return ", ".join(parts) + " extracted" if parts else "Processing complete"


def _persist_results(meeting_id: int, results: dict) -> None:
    """Persist pipeline results to the database.

    Maps extractor field names (approx_timestamp) to DB column names (approx_ts).
    """
    # --- Summary ---
    summary = results.get("summary", "")
    topics = results.get("topics", [])
    if summary:
        try:
            insert_summary(meeting_id, summary, topics)
            log.info("Persisted summary (%d chars, %d topics) for meeting %d",
                     len(summary), len(topics), meeting_id)
        except Exception:
            log.exception("Failed to persist summary for meeting %d", meeting_id)

    # --- Decisions ---
    decisions = results.get("decisions", [])
    if decisions:
        mapped = [
            {
                "decision": d["decision"],
                "context": d.get("context"),
                "approx_ts": d.get("approx_timestamp") or d.get("approx_ts"),
            }
            for d in decisions
        ]
        try:
            insert_decisions(meeting_id, mapped)
            log.info("Persisted %d decisions for meeting %d", len(mapped), meeting_id)
        except Exception:
            log.exception("Failed to persist decisions for meeting %d", meeting_id)

    # --- Action items ---
    action_items = results.get("action_items", [])
    if action_items:
        mapped = [
            {
                "task": a["task"],
                "owner": a.get("owner"),
                "due": a.get("due"),
                "approx_ts": a.get("approx_timestamp") or a.get("approx_ts"),
            }
            for a in action_items
        ]
        try:
            insert_action_items(meeting_id, mapped)
            log.info("Persisted %d action items for meeting %d", len(mapped), meeting_id)
        except Exception:
            log.exception("Failed to persist action items for meeting %d", meeting_id)

    # --- Questions ---
    questions = results.get("questions", [])
    if questions:
        mapped = [
            {
                "question": q["question"],
                "raised_by": q.get("raised_by"),
            }
            for q in questions
        ]
        try:
            insert_questions(meeting_id, mapped)
            log.info("Persisted %d questions for meeting %d", len(mapped), meeting_id)
        except Exception:
            log.exception("Failed to persist questions for meeting %d", meeting_id)
