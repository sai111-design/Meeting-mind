"""Basic (no-AI) extraction — keyword heuristics used when no LLM key is set.

MeetingMind works out of the box without any API keys: transcription is
always on-device, and this module provides a transparent, rule-based
fallback for the insight extraction step. Results are intentionally
conservative and labelled "basic" so the UI can encourage upgrading to
full AI mode by adding a free Groq/Gemini key.
"""

import logging
import re
from typing import Any

log = logging.getLogger(__name__)

MAX_ITEMS_PER_CATEGORY = 6
MAX_SUMMARY_SENTENCES = 4

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")

# Sentences that very likely announce a decision.
_DECISION_PAT = re.compile(
    r"\b(we (have )?decided|we agreed|it was agreed|we're going with|"
    r"we will go with|final decision|approved|signed off|let's go ahead|"
    r"we chose|settled on)\b",
    re.IGNORECASE,
)

# Sentences that very likely assign work to someone.
_ACTION_PAT = re.compile(
    r"\b(will (send|set up|update|prepare|write|share|schedule|review|create|"
    r"follow up|fix|draft|check|book|circulate)|needs? to|has to|"
    r"action item|to-?do|take care of|by (monday|tuesday|wednesday|thursday|"
    r"friday|saturday|sunday|tomorrow|next week|end of (the )?(day|week|month)))\b",
    re.IGNORECASE,
)

_STOPWORDS = {
    "The", "This", "That", "These", "Those", "There", "Then", "They",
    "And", "But", "She", "His", "Her", "Him", "You", "Your", "Our",
    "What", "When", "Where", "Which", "While", "With", "From", "Into",
    "About", "After", "Before", "Okay", "Yeah", "Yes", "Not", "For",
    "Are", "Was", "Were", "Will", "Would", "Should", "Could", "Can",
    "Let's", "Just", "Also", "Maybe", "Right", "Sure", "Thanks",
}


def _sentences(transcript: str) -> list[str]:
    """Split a transcript into trimmed, non-empty sentences."""
    parts = _SENTENCE_SPLIT.split(transcript.replace("\n", " "))
    return [p.strip() for p in parts if p and len(p.strip()) > 2]


def _leading_name(sentence: str) -> str | None:
    """Return a leading capitalised name token, if the sentence starts with one."""
    match = re.match(r"^([A-Z][a-z]{2,})\b", sentence.strip())
    if match and match.group(1) not in _STOPWORDS:
        return match.group(1)
    return None


def basic_summary(transcript: str) -> dict[str, Any]:
    """First sentences of the meeting + naive topic tags."""
    sents = _sentences(transcript)
    summary = " ".join(sents[:MAX_SUMMARY_SENTENCES])[:900]

    # Topics: most frequent capitalised mid-sentence words (rough but honest).
    counts: dict[str, int] = {}
    for word in re.findall(r"\b[A-Z][a-z]{3,}\b", transcript):
        if word not in _STOPWORDS:
            counts[word] = counts.get(word, 0) + 1
    topics = [w for w, c in sorted(counts.items(), key=lambda x: -x[1]) if c >= 2][:4]

    return {"summary": summary, "topics": topics}


def basic_decisions(transcript: str) -> list[dict]:
    out = []
    for s in _sentences(transcript):
        if _DECISION_PAT.search(s):
            out.append({"decision": s[:300], "context": None, "approx_timestamp": None})
        if len(out) >= MAX_ITEMS_PER_CATEGORY:
            break
    return out


def basic_actions(transcript: str) -> list[dict]:
    out = []
    for s in _sentences(transcript):
        if _ACTION_PAT.search(s) and not s.endswith("?"):
            out.append({
                "task": s[:300],
                "owner": _leading_name(s),
                "due": None,
                "approx_timestamp": None,
            })
        if len(out) >= MAX_ITEMS_PER_CATEGORY:
            break
    return out


def basic_questions(transcript: str) -> list[dict]:
    out = []
    for s in _sentences(transcript):
        if s.endswith("?") and len(s) > 12:
            out.append({"question": s[:300], "raised_by": None})
        if len(out) >= MAX_ITEMS_PER_CATEGORY:
            break
    return out


def run_basic_pipeline(transcript: str) -> dict[str, Any]:
    """Full no-AI extraction pass, mirroring run_extraction_pipeline's shape."""
    log.info("Running BASIC extraction (no LLM keys configured)")
    summary_data = basic_summary(transcript)
    return {
        "summary": summary_data["summary"],
        "topics": summary_data["topics"],
        "decisions": basic_decisions(transcript),
        "action_items": basic_actions(transcript),
        "questions": basic_questions(transcript),
        "confidence": "basic",
        "rerun_occurred": False,
    }
