"""Summarizer agent — extracts executive summary and topic tags from a transcript."""

import logging
import time
from typing import Any

from backend.core.llm import call_llm, parse_json_response

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a meeting summarizer. Given a meeting transcript, produce:\n"
    "1. A concise executive summary (5-8 sentences) capturing the key outcomes,\n"
    "   decisions made, and next steps.\n"
    "2. A list of 3-6 main topic tags discussed.\n"
    "\n"
    "Respond with ONLY valid JSON — no other text:\n"
    '{"summary": "...", "topics": ["...", "..."]}\n'
    "\n"
    "Example output:\n"
    "{\n"
    '  "summary": "The team reviewed Q3 targets and agreed to shift focus to '
    "enterprise accounts. Marketing will launch a new campaign by August 15. "
    "Engineering confirmed the API redesign is on track for September. Two open "
    'risks were flagged: vendor pricing and contractor availability.",\n'
    '  "topics": ["Q3 Targets", "Enterprise Strategy", "API Redesign", '
    '"Marketing Campaign"]\n'
    "}\n"
    "\n"
    "Rules:\n"
    "- Every claim must be directly supported by the transcript\n"
    "- Topics should be short noun phrases (2-4 words each)\n"
    "- Do not invent information not present in the transcript"
)


def run_summarizer(transcript: str) -> dict[str, Any]:
    """Run the summarizer agent on a transcript.

    Returns:
        Dict with keys ``summary`` (str) and ``topics`` (list[str]).
        On parse failure returns first 500 chars of transcript as summary.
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
        log.exception("Summarizer: LLM call or JSON parse failed — using fallback")
        elapsed = time.time() - start
        log.info("Summarizer completed in %.1fs (fallback)", elapsed)
        return {"summary": transcript[:500], "topics": []}

    result = _validate(result, transcript)

    elapsed = time.time() - start
    log.info(
        "Summarizer completed in %.1fs — %d-char summary, %d topics",
        elapsed,
        len(result["summary"]),
        len(result["topics"]),
    )
    return result


def _validate(result: Any, transcript: str) -> dict[str, Any]:
    """Ensure the result matches the expected schema."""
    if not isinstance(result, dict):
        return {"summary": transcript[:500], "topics": []}

    summary = result.get("summary")
    if not isinstance(summary, str) or not summary:
        summary = transcript[:500]

    topics = result.get("topics")
    if not isinstance(topics, list):
        topics = []
    topics = [str(t) for t in topics if isinstance(t, str) and t.strip()]

    return {"summary": summary, "topics": topics}
