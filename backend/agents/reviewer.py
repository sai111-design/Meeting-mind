"""Reviewer agent — quality gate that verifies grounding of extracted insights."""

import json
import logging
import time
from typing import Any

from backend.core.llm import call_llm, parse_json_response

log = logging.getLogger(__name__)

VALID_RERUN_CATEGORIES = {"decisions", "actions", "questions"}

SYSTEM_PROMPT = (
    "You are a quality-review agent for a meeting-analysis pipeline. You receive "
    "a meeting transcript and the outputs of four extraction agents (Summarizer, "
    "Decision Extractor, Action-Item Extractor, Question Spotter).\n"
    "\n"
    "Your job is to verify GROUNDING: for each extracted item, check whether it "
    "is directly supported by a specific passage in the transcript. If you cannot "
    "find supporting text, REMOVE the item entirely.\n"
    "\n"
    "Step-by-step:\n"
    "1. SUMMARY — Read the summary and check every claim against the transcript. "
    "Rewrite the summary to remove any unsupported statements. Keep only topics "
    "that are actually discussed in the transcript.\n"
    "2. DECISIONS — For each decision, find the passage where it was agreed upon. "
    "Remove any decision that was merely proposed but not confirmed, or that does "
    "not appear in the transcript at all.\n"
    "3. ACTION ITEMS — For each task, find the passage where someone committed to "
    "it. Verify that owner and due are explicitly stated (not invented). If owner "
    "or due cannot be found in the transcript, set them to null.\n"
    "4. QUESTIONS — For each question, find the passage where it was raised. "
    "Remove questions that were actually answered during the meeting, and remove "
    "any that do not appear in the transcript.\n"
    "\n"
    "After reviewing, assess overall confidence:\n"
    '- "high" — all or nearly all items are clearly grounded, nothing removed\n'
    '- "medium" — most items are grounded but a few borderline items were removed\n'
    '- "low" — significant items had to be removed; at least one category is '
    "poorly extracted\n"
    "\n"
    "If one category's extractions are particularly poor (more than half the items "
    'removed), set "rerun" to that category name so the pipeline can re-extract. '
    'Valid rerun values: "decisions", "actions", "questions", or null. '
    "Only request ONE re-run at most. Set null if all categories are acceptable.\n"
    "\n"
    "Respond with ONLY valid JSON — no other text:\n"
    "{\n"
    '  "summary": {"summary": "...", "topics": ["..."]},\n'
    '  "decisions": [{"decision": "...", "context": "...", "approx_timestamp": "..."}],\n'
    '  "action_items": [{"task": "...", "owner": "...", "due": "...", "approx_timestamp": "..."}],\n'
    '  "questions": [{"question": "...", "raised_by": "..."}],\n'
    '  "confidence": "high",\n'
    '  "rerun": null\n'
    "}\n"
    "\n"
    "Rules:\n"
    "- Preserve the exact JSON structure of each item — do not add or rename fields\n"
    "- If a category has zero grounded items, return an empty array for it\n"
    "- Do not add NEW items — only keep or remove what was extracted\n"
    "- The summary may be shortened but must not introduce new claims"
)


def run_reviewer(transcript: str, extractions: dict[str, Any]) -> dict[str, Any]:
    """Review all extraction outputs for grounding against the transcript.

    Args:
        transcript: The original meeting transcript.
        extractions: Dict with keys: summary, topics, decisions, action_items, questions.

    Returns:
        Dict with reviewed outputs + confidence and optional rerun field.
        On failure, returns extractions unchanged with confidence="medium".
    """
    start = time.time()

    user_content = _build_user_message(transcript, extractions)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    try:
        raw = call_llm(messages)
        result = parse_json_response(raw)
    except Exception:
        log.exception("Reviewer: LLM call or JSON parse failed — passing extractions through")
        elapsed = time.time() - start
        log.info("Reviewer completed in %.1fs (failure — passthrough)", elapsed)
        return _passthrough(extractions)

    result = _validate(result, extractions)

    elapsed = time.time() - start
    log.info(
        "Reviewer completed in %.1fs — confidence=%s, rerun=%s",
        elapsed,
        result["confidence"],
        result["rerun"],
    )
    return result


def _build_user_message(transcript: str, extractions: dict[str, Any]) -> str:
    """Build the user message with transcript and all extraction outputs."""
    sections = [
        "=== MEETING TRANSCRIPT ===",
        transcript,
        "",
        "=== EXTRACTED SUMMARY ===",
        json.dumps(
            {"summary": extractions.get("summary", ""), "topics": extractions.get("topics", [])},
            indent=2,
        ),
        "",
        "=== EXTRACTED DECISIONS ===",
        json.dumps(extractions.get("decisions", []), indent=2),
        "",
        "=== EXTRACTED ACTION ITEMS ===",
        json.dumps(extractions.get("action_items", []), indent=2),
        "",
        "=== EXTRACTED QUESTIONS ===",
        json.dumps(extractions.get("questions", []), indent=2),
    ]
    return "\n".join(sections)


def _passthrough(extractions: dict[str, Any]) -> dict[str, Any]:
    """Return extractions unchanged when the Reviewer itself fails."""
    return {
        "summary": {
            "summary": extractions.get("summary", ""),
            "topics": extractions.get("topics", []),
        },
        "decisions": extractions.get("decisions", []),
        "action_items": extractions.get("action_items", []),
        "questions": extractions.get("questions", []),
        "confidence": "medium",
        "rerun": None,
    }


def _validate(result: Any, extractions: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalise the Reviewer output."""
    if not isinstance(result, dict):
        return _passthrough(extractions)

    # --- Summary ---
    summary_data = result.get("summary", {})
    if not isinstance(summary_data, dict):
        summary_data = {"summary": extractions.get("summary", ""), "topics": extractions.get("topics", [])}
    summary_text = summary_data.get("summary", "")
    if not isinstance(summary_text, str) or not summary_text.strip():
        summary_text = extractions.get("summary", "")
    topics = summary_data.get("topics", [])
    if not isinstance(topics, list):
        topics = extractions.get("topics", [])
    topics = [str(t) for t in topics if isinstance(t, str) and t.strip()]

    # --- Decisions ---
    decisions = result.get("decisions", [])
    if not isinstance(decisions, list):
        decisions = extractions.get("decisions", [])
    decisions = [
        d for d in decisions
        if isinstance(d, dict) and isinstance(d.get("decision"), str) and d["decision"].strip()
    ]

    # --- Action items ---
    action_items = result.get("action_items", [])
    if not isinstance(action_items, list):
        action_items = extractions.get("action_items", [])
    action_items = [
        a for a in action_items
        if isinstance(a, dict) and isinstance(a.get("task"), str) and a["task"].strip()
    ]

    # --- Questions ---
    questions = result.get("questions", [])
    if not isinstance(questions, list):
        questions = extractions.get("questions", [])
    questions = [
        q for q in questions
        if isinstance(q, dict) and isinstance(q.get("question"), str) and q["question"].strip()
    ]

    # --- Confidence ---
    confidence = result.get("confidence", "medium")
    if confidence not in ("high", "medium", "low"):
        confidence = "medium"

    # --- Rerun ---
    rerun = result.get("rerun")
    if rerun is not None and rerun not in VALID_RERUN_CATEGORIES:
        rerun = None

    return {
        "summary": {"summary": summary_text, "topics": topics},
        "decisions": decisions,
        "action_items": action_items,
        "questions": questions,
        "confidence": confidence,
        "rerun": rerun,
    }
