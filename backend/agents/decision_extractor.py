"""Decision Extractor agent — identifies decisions made during a meeting."""

import logging
import time
from typing import Any

from backend.core.llm import call_llm, parse_json_response

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a decision extractor. Given a meeting transcript, identify every "
    "decision that was explicitly made or agreed upon.\n"
    "\n"
    "Respond with ONLY a valid JSON array — no other text:\n"
    '[{"decision": "...", "context": "...", "approx_timestamp": "..."}]\n'
    "\n"
    "Example output:\n"
    "[\n"
    "  {\n"
    '    "decision": "Adopt PostgreSQL instead of MongoDB for the new service",\n'
    '    "context": "Team compared query patterns and decided relational fits better",\n'
    '    "approx_timestamp": "12:30"\n'
    "  },\n"
    "  {\n"
    '    "decision": "Push launch date to March 15",\n'
    '    "context": "QA needs two more weeks for regression testing",\n'
    '    "approx_timestamp": "18:45"\n'
    "  }\n"
    "]\n"
    "\n"
    "Rules:\n"
    "- Only include decisions that were explicitly agreed upon, not proposals\n"
    "- context: briefly explain the discussion that led to the decision\n"
    "- approx_timestamp: use the timestamp from the transcript if available, else null\n"
    "- If no decisions were made, return an empty array []\n"
    "- Do not invent decisions not present in the transcript"
)


def run_decision_extractor(transcript: str) -> list[dict]:
    """Run the decision extractor agent on a transcript.

    Returns:
        List of dicts with keys: decision, context, approx_timestamp.
        On failure returns an empty list (never fabricates decisions).
    """
    start = time.time()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Meeting transcript:\n\n{transcript}"},
    ]

    try:
        raw = call_llm(messages)
        result = parse_json_response(raw)
    except Exception:
        log.exception("DecisionExtractor: LLM call or JSON parse failed")
        elapsed = time.time() - start
        log.info("DecisionExtractor completed in %.1fs (failure — empty list)", elapsed)
        return []

    result = _validate(result)

    elapsed = time.time() - start
    log.info(
        "DecisionExtractor completed in %.1fs — found %d decisions",
        elapsed,
        len(result),
    )
    return result


def _validate(result: Any) -> list[dict]:
    """Ensure each item matches the expected schema."""
    if not isinstance(result, list):
        return []

    validated: list[dict] = []
    for item in result:
        if not isinstance(item, dict):
            continue
        decision = item.get("decision")
        if not isinstance(decision, str) or not decision.strip():
            continue
        validated.append({
            "decision": decision,
            "context": item.get("context") or None,
            "approx_timestamp": item.get("approx_timestamp") or None,
        })
    return validated
