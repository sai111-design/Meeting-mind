"""LLM fallback wrapper — Groq -> Gemini -> exponential-backoff retry.

All agent LLM calls go through call_llm(), which implements:
    Attempt 1: Groq (Llama 3.3 70B) via OpenAI-compatible API
    Attempt 2: Google Gemini Flash (on Groq rate-limit or failure)
    Attempt 3+: exponential backoff and retry the chain

AgentScope model wrappers (OpenAIChatModel, GeminiChatModel) are configured
for both providers. The call_llm function drives them synchronously so the
background-task pipeline stays simple.
"""

import json
import logging
import re
import time
from typing import Any

import httpx

from backend.core.config import GOOGLE_API_KEY, GROQ_API_KEY

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Provider constants
# ---------------------------------------------------------------------------

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
GEMINI_MODEL = "gemini-2.0-flash"

REQUEST_TIMEOUT = 90.0


class _RateLimitError(Exception):
    """Raised when a provider returns HTTP 429."""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def call_llm(
    messages: list[dict[str, str]],
    temperature: float = 0.0,
    max_attempts: int = 3,
) -> str:
    """Call an LLM with Groq -> Gemini fallback and exponential-backoff retry.

    On each attempt the chain is:
      1. Groq (primary)
      2. Gemini (if Groq rate-limited or failed)
    If both fail, wait 2^attempt seconds and retry.

    Args:
        messages: OpenAI-format chat messages (role + content dicts).
        temperature: Sampling temperature (0.0 = deterministic).
        max_attempts: Total retry rounds before giving up.

    Returns:
        Raw text response from whichever provider succeeds first.

    Raises:
        RuntimeError: After all attempts are exhausted.
    """
    errors: list[str] = []

    for attempt in range(1, max_attempts + 1):
        # --- Groq (primary) ---
        try:
            text, tokens = _call_groq(messages, temperature)
            log.info(
                "LLM call via Groq succeeded (attempt %d, %d tokens)",
                attempt,
                tokens,
            )
            return text
        except _RateLimitError:
            log.warning("Groq rate-limited (attempt %d), trying Gemini", attempt)
        except Exception as exc:
            log.warning("Groq failed (attempt %d): %s", attempt, exc)
            errors.append(f"groq[{attempt}]: {exc}")

        # --- Gemini (fallback) ---
        try:
            text, tokens = _call_gemini(messages, temperature)
            log.info(
                "LLM call via Gemini succeeded (attempt %d, %d tokens)",
                attempt,
                tokens,
            )
            return text
        except Exception as exc:
            log.warning("Gemini failed (attempt %d): %s", attempt, exc)
            errors.append(f"gemini[{attempt}]: {exc}")

        # --- Exponential backoff before next attempt ---
        if attempt < max_attempts:
            wait = 2 ** attempt
            log.info("Backing off %ds before attempt %d", wait, attempt + 1)
            time.sleep(wait)

    raise RuntimeError(
        f"All LLM providers failed after {max_attempts} attempts: {errors}"
    )


def parse_json_response(text: str) -> Any:
    """Extract and parse JSON from an LLM response.

    Handles raw JSON, markdown code blocks (```json ... ```),
    and JSON embedded in surrounding prose.
    """
    cleaned = text.strip()

    # 1. Try direct parse
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # 2. Try extracting from markdown code block
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 3. Try finding embedded JSON. Try BOTH object and array bracket pairs;
    # parse whichever starts earliest in the string. This guarantees that
    # 'Result: [{"a": 1}]' returns the array (outermost) while
    # '{"topics": []}' returns the object (outermost).
    candidates: list[tuple[int, Any]] = []
    for open_char, close_char in [("[", "]"), ("{", "}")]:
        idx_start = cleaned.find(open_char)
        idx_end = cleaned.rfind(close_char)
        if idx_start != -1 and idx_end > idx_start:
            try:
                parsed = json.loads(cleaned[idx_start : idx_end + 1])
                candidates.append((idx_start, parsed))
            except json.JSONDecodeError:
                pass
    if candidates:
        candidates.sort(key=lambda c: c[0])
        return candidates[0][1]

    raise ValueError(f"Could not parse JSON from LLM response: {cleaned[:200]}")


# ---------------------------------------------------------------------------
# Provider implementations
# ---------------------------------------------------------------------------

def _call_groq(
    messages: list[dict[str, str]],
    temperature: float,
) -> tuple[str, int]:
    """Call Groq's OpenAI-compatible chat API.

    Returns:
        (response_text, total_tokens)

    Raises:
        _RateLimitError: On HTTP 429.
        ValueError: If GROQ_API_KEY is not set.
        httpx.HTTPStatusError: On other HTTP errors.
    """
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY not configured")

    with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
        resp = client.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": GROQ_MODEL,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": 4096,
            },
        )

        if resp.status_code == 429:
            raise _RateLimitError(resp.text[:200])

        resp.raise_for_status()
        body = resp.json()

        text = body["choices"][0]["message"]["content"]
        tokens = body.get("usage", {}).get("total_tokens", 0)
        return text, tokens


def _call_gemini(
    messages: list[dict[str, str]],
    temperature: float,
) -> tuple[str, int]:
    """Call Google Gemini's generateContent API.

    Returns:
        (response_text, total_tokens)

    Raises:
        ValueError: If GOOGLE_API_KEY is not set.
        httpx.HTTPStatusError: On HTTP errors.
    """
    if not GOOGLE_API_KEY:
        raise ValueError("GOOGLE_API_KEY not configured")

    contents: list[dict] = []
    system_text: str | None = None

    for msg in messages:
        if msg["role"] == "system":
            system_text = msg["content"]
        else:
            role = "user" if msg["role"] == "user" else "model"
            contents.append({"role": role, "parts": [{"text": msg["content"]}]})

    body: dict[str, Any] = {
        "contents": contents,
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": 4096,
        },
    }
    if system_text:
        body["systemInstruction"] = {"parts": [{"text": system_text}]}

    url = f"{GEMINI_BASE}/{GEMINI_MODEL}:generateContent"

    with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
        resp = client.post(
            url,
            headers={"x-goog-api-key": GOOGLE_API_KEY},
            json=body,
        )
        resp.raise_for_status()
        data = resp.json()

        text = data["candidates"][0]["content"]["parts"][0]["text"]
        tokens = data.get("usageMetadata", {}).get("totalTokenCount", 0)
        return text, tokens
