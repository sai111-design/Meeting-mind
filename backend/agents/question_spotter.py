"""Question Spotter agent — identifies unresolved questions from a meeting."""

import logging
import time
from typing import Any

from backend.core.llm import call_llm, parse_json_response

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a question spotter. Given a meeting transcript, identify open "
    "questions — questions that were raised but NOT clearly answered or "
    "resolved during the meeting.\n"
    "\n"
    "Respond with ONLY a valid JSON array — no other text:\n"
    '[{"question": "...", "raised_by": "..."}]\n'
    "\n"
    "Example output:\n"
    "[\n"
    "  {\n"
    '    "question": "Do we need to hire a dedicated DevOps engineer for the migration?",\n'
    '    "raised_by": "Tom"\n'
    "  },\n"
    "  {\n"
    '    "question": "What is the budget ceiling for the new analytics tool?",\n'
    '    "raised_by": null\n'
    "  }\n"
    "]\n"
    "\n"
    "Rules:\n"
    "- Only include questions that remain UNRESOLVED at the end of the meeting\n"
    "- Do not include questions that were raised and then answered\n"
    "- raised_by: person's name if identifiable, otherwise null\n"
    "- If no open questions exist, return an empty array []\n"
    "- Do not invent questions not present in the transcript"
)


def run_question_spotter(transcript: str) -> list[dict]:
    """Run the question spotter agent on a transcript.

    Returns:
        List of dicts with keys: question, raised_by.
        On failure returns an empty list.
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
        log.exception("QuestionSpotter: LLM call or JSON parse failed")
        elapsed = time.time() - start
        log.info("QuestionSpotter completed in %.1fs (failure — empty list)", elapsed)
        return []

    result = _validate(result)

    elapsed = time.time() - start
    log.info(
        "QuestionSpotter completed in %.1fs — found %d open questions",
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
        question = item.get("question")
        if not isinstance(question, str) or not question.strip():
            continue

        raised_by = item.get("raised_by")
        if not isinstance(raised_by, str) or not raised_by.strip():
            raised_by = None

        validated.append({
            "question": question,
            "raised_by": raised_by,
        })
    return validated
