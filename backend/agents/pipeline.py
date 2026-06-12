"""Extraction pipeline — runs four agents + Reviewer quality gate."""

import logging
import time
from collections.abc import Callable
from typing import Any

from backend.agents.action_extractor import run_action_extractor
from backend.agents.basic_extractor import run_basic_pipeline
from backend.agents.decision_extractor import run_decision_extractor
from backend.agents.question_spotter import run_question_spotter
from backend.agents.reviewer import run_reviewer
from backend.agents.summarizer import run_summarizer
from backend.core.config import has_llm_keys

log = logging.getLogger(__name__)

MAX_TRANSCRIPT_CHARS = 100_000
MAX_REVIEW_LOOPS = 1

RERUN_DISPATCH: dict[str, Callable[[str], list[dict] | dict]] = {
    "decisions": run_decision_extractor,
    "actions": run_action_extractor,
    "questions": run_question_spotter,
}

RERUN_KEY_MAP: dict[str, str] = {
    "decisions": "decisions",
    "actions": "action_items",
    "questions": "questions",
}


def run_extraction_pipeline(
    transcript: str,
    on_status: Callable[[str], None] | None = None,
    on_event: Callable[[dict], None] | None = None,
) -> dict[str, Any]:
    """Run the full extraction + review pipeline on a transcript.

    Sequence:
        1. Four extraction agents (sequential)
        2. Reviewer quality gate
        3. If Reviewer requests a re-run, re-run ONE extractor and review again (max 1 loop)

    Args:
        transcript: Meeting transcript text.
        on_status: Optional callback for DB status updates (e.g. "extracting", "reviewing").
        on_event: Optional callback for granular WebSocket events (per-agent progress).

    Returns:
        Dict with keys: summary, topics, decisions, action_items, questions,
        confidence, rerun_occurred.
    """
    pipeline_start = time.time()

    if len(transcript) > MAX_TRANSCRIPT_CHARS:
        log.warning(
            "Transcript truncated from %d to %d chars",
            len(transcript),
            MAX_TRANSCRIPT_CHARS,
        )
        transcript = transcript[:MAX_TRANSCRIPT_CHARS]

    # --- No-AI fallback: rule-based extraction when no LLM key is configured ---
    # The app advertises that it works out of the box without any API keys;
    # this is what makes that promise true (instead of the agents all failing
    # and returning empty insights).
    if not has_llm_keys():
        log.info("No LLM API keys configured — running BASIC (no-AI) extraction")
        if on_status:
            on_status("extracting")
        if on_event:
            on_event({
                "stage": "extracting", "status": "running",
                "detail": "Running basic extraction (no AI keys configured)...",
            })
        return run_basic_pipeline(transcript)

    # --- Phase 1: Extraction ---
    if on_status:
        on_status("extracting")

    extractions = _run_all_extractors(transcript, on_event=on_event)

    # --- Phase 2: Review ---
    if on_status:
        on_status("reviewing")
    if on_event:
        on_event({"stage": "reviewing", "status": "running", "detail": "Validating extractions..."})

    reviewed = _run_review_with_rerun(transcript, extractions, on_event=on_event)

    pipeline_elapsed = time.time() - pipeline_start
    log.info(
        "Pipeline complete in %.1fs — confidence=%s, rerun_occurred=%s",
        pipeline_elapsed,
        reviewed["confidence"],
        reviewed["rerun_occurred"],
    )

    return reviewed


def _run_all_extractors(
    transcript: str,
    on_event: Callable[[dict], None] | None = None,
) -> dict[str, Any]:
    """Run all four extraction agents, catching failures individually."""
    agent_times: dict[str, float] = {}

    def _emit(detail: str) -> None:
        if on_event:
            on_event({"stage": "extracting", "status": "running", "detail": detail})

    # --- Summarizer ---
    summary_data: dict[str, Any] = {"summary": "", "topics": []}
    try:
        _emit("Running Summarizer agent...")
        log.info("Running Summarizer agent")
        t0 = time.time()
        summary_data = run_summarizer(transcript)
        agent_times["summarizer"] = time.time() - t0
    except Exception:
        log.exception("Summarizer agent failed")

    # --- Decision Extractor ---
    decisions: list[dict] = []
    try:
        _emit("Running Decision Extractor agent...")
        log.info("Running DecisionExtractor agent")
        t0 = time.time()
        decisions = run_decision_extractor(transcript)
        agent_times["decision_extractor"] = time.time() - t0
    except Exception:
        log.exception("DecisionExtractor agent failed")

    # --- Action-Item Extractor ---
    action_items: list[dict] = []
    try:
        _emit("Running Action-Item Extractor agent...")
        log.info("Running ActionExtractor agent")
        t0 = time.time()
        action_items = run_action_extractor(transcript)
        agent_times["action_extractor"] = time.time() - t0
    except Exception:
        log.exception("ActionExtractor agent failed")

    # --- Question Spotter ---
    questions: list[dict] = []
    try:
        _emit("Running Question Spotter agent...")
        log.info("Running QuestionSpotter agent")
        t0 = time.time()
        questions = run_question_spotter(transcript)
        agent_times["question_spotter"] = time.time() - t0
    except Exception:
        log.exception("QuestionSpotter agent failed")

    for name, elapsed in agent_times.items():
        log.info("Agent %s took %.1fs", name, elapsed)

    return {
        "summary": summary_data.get("summary", ""),
        "topics": summary_data.get("topics", []),
        "decisions": decisions,
        "action_items": action_items,
        "questions": questions,
    }


def _run_review_with_rerun(
    transcript: str,
    extractions: dict[str, Any],
    on_event: Callable[[dict], None] | None = None,
) -> dict[str, Any]:
    """Run the Reviewer, and re-run one extractor if requested (max 1 loop)."""
    review_count = 0
    rerun_occurred = False

    # First review pass
    log.info("Running Reviewer agent (pass 1)")
    t0 = time.time()
    reviewed = run_reviewer(transcript, extractions)
    log.info("Reviewer pass 1 took %.1fs", time.time() - t0)

    # Re-run loop (bounded)
    rerun_category = reviewed.get("rerun")
    if rerun_category and review_count < MAX_REVIEW_LOOPS:
        log.info("Reviewer requested re-run of '%s'", rerun_category)
        if on_event:
            on_event({"stage": "reviewing", "status": "running",
                       "detail": f"Re-running {rerun_category} extractor..."})

        runner = RERUN_DISPATCH.get(rerun_category)
        result_key = RERUN_KEY_MAP.get(rerun_category)

        if runner and result_key:
            try:
                log.info("Re-running %s extractor", rerun_category)
                t0 = time.time()
                new_result = runner(transcript)
                log.info("Re-run of %s took %.1fs", rerun_category, time.time() - t0)

                # Merge the re-run result into extractions
                merged = {
                    "summary": reviewed["summary"].get("summary", ""),
                    "topics": reviewed["summary"].get("topics", []),
                    "decisions": reviewed["decisions"],
                    "action_items": reviewed["action_items"],
                    "questions": reviewed["questions"],
                }
                merged[result_key] = new_result

                # Second review pass
                log.info("Running Reviewer agent (pass 2)")
                t0 = time.time()
                reviewed = run_reviewer(transcript, merged)
                log.info("Reviewer pass 2 took %.1fs", time.time() - t0)
                rerun_occurred = True

            except Exception:
                log.exception("Re-run of %s failed — using first review result", rerun_category)
        else:
            log.warning("Unknown rerun category '%s' — skipping", rerun_category)

    # Flatten the output for the processor
    summary_data = reviewed.get("summary", {})
    if isinstance(summary_data, dict):
        summary_text = summary_data.get("summary", "")
        topics = summary_data.get("topics", [])
    else:
        summary_text = ""
        topics = []

    return {
        "summary": summary_text,
        "topics": topics,
        "decisions": reviewed.get("decisions", []),
        "action_items": reviewed.get("action_items", []),
        "questions": reviewed.get("questions", []),
        "confidence": reviewed.get("confidence", "medium"),
        "rerun_occurred": rerun_occurred,
    }
