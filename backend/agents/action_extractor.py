"""Action-Item Extractor agent — identifies tasks assigned during a meeting."""

import logging
import time
from typing import Any

from backend.core.llm import call_llm, parse_json_response

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are an action-item extractor. Given a meeting transcript, identify "
    "every task, to-do, or action item that was assigned or committed to.\n"
    "\n"
    "Respond with ONLY a valid JSON array — no other text:\n"
    '[{"task": "...", "owner": "...", "due": "...", "approx_timestamp": "..."}]\n'
    "\n"
    "Example output:\n"
    "[\n"
    "  {\n"
    '    "task": "Send revised proposal to Acme Corp",\n'
    '    "owner": "Sarah",\n'
    '    "due": "Friday",\n'
    '    "approx_timestamp": "05:20"\n'
    "  },\n"
    "  {\n"
    '    "task": "Investigate slow dashboard queries",\n'
    '    "owner": null,\n'
    '    "due": null,\n'
    '    "approx_timestamp": "14:00"\n'
    "  }\n"
    "]\n"
    "\n"
    "Rules:\n"
    "- Include both explicitly assigned tasks and voluntary commitments\n"
    "- CRITICAL: owner MUST be null when no person is explicitly named as responsible\n"
    "- CRITICAL: due MUST be null when no deadline is explicitly stated\n"
    "- NEVER invent an owner or due date — only extract what is stated\n"
    "- approx_timestamp: use the timestamp from the transcript if available, else null\n"
    "- If no action items exist, return an empty array []\n"
    "- Do not invent tasks not discussed in the transcript"
)


def run_action_extractor(transcript: str) -> list[dict]:
    """Run the action-item extractor agent on a transcript.

    Returns:
        List of dicts with keys: task, owner, due, approx_timestamp.
        owner and due are null when not explicitly stated.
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
        log.exception("ActionExtractor: LLM call or JSON parse failed")
        elapsed = time.time() - start
        log.info("ActionExtractor completed in %.1fs (failure — empty list)", elapsed)
        return []

    result = _validate(result)

    elapsed = time.time() - start
    log.info(
        "ActionExtractor completed in %.1fs — found %d action items",
        elapsed,
        len(result),
    )
    return result


def _validate(result: Any) -> list[dict]:
    """Ensure each item matches the expected schema.

    Forces owner and due to None when they are empty strings,
    preventing fabricated values from leaking through.
    """
    if not isinstance(result, list):
        return []

    validated: list[dict] = []
    for item in result:
        if not isinstance(item, dict):
            continue
        task = item.get("task")
        if not isinstance(task, str) or not task.strip():
            continue

        owner = item.get("owner")
        if not isinstance(owner, str) or not owner.strip():
            owner = None

        due = item.get("due")
        if not isinstance(due, str) or not due.strip():
            due = None

        validated.append({
            "task": task,
            "owner": owner,
            "due": due,
            "approx_timestamp": item.get("approx_timestamp") or None,
        })
    return validated
