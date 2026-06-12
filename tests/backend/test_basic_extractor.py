"""Tests for the no-AI (rule-based) extraction fallback.

These exercise pure functions only — no database, no LLM, no API keys — so
they run everywhere. They also lock in the contract that lets the pipeline
swap in the basic extractor when no LLM key is configured: the returned dict
must have the same shape the processor persists.
"""

from backend.agents import basic_extractor
from backend.agents.basic_extractor import run_basic_pipeline
from backend.core.config import cors_allow_credentials, has_llm_keys

# A small but realistic transcript with one clear decision, one assigned
# action, and one open question.
_TRANSCRIPT = (
    "Priya: Welcome everyone. We need to lock the launch date today. "
    "Marcus: Checkout is done, but the contact form still fails on mobile Safari. "
    "Priya: We decided to launch on the 24th instead of the 20th. "
    "Marcus will fix the Safari bug by Thursday. "
    "Daniel: Who is writing the launch announcement email? "
    "Priya: Good question, let's leave that open for now."
)


class TestBasicPipelineShape:
    def test_returns_processor_compatible_keys(self):
        result = run_basic_pipeline(_TRANSCRIPT)
        assert set(result) >= {
            "summary", "topics", "decisions", "action_items",
            "questions", "confidence", "rerun_occurred",
        }
        assert result["confidence"] == "basic"
        assert result["rerun_occurred"] is False
        assert isinstance(result["summary"], str) and result["summary"]
        assert isinstance(result["topics"], list)

    def test_detects_decision(self):
        decisions = run_basic_pipeline(_TRANSCRIPT)["decisions"]
        assert decisions, "expected at least one decision"
        assert all("decision" in d for d in decisions)
        assert any("24th" in d["decision"] for d in decisions)

    def test_detects_action_with_owner(self):
        actions = run_basic_pipeline(_TRANSCRIPT)["action_items"]
        assert actions, "expected at least one action item"
        assert all({"task", "owner", "due", "approx_timestamp"} <= set(a) for a in actions)
        assert any(a["owner"] == "Marcus" for a in actions)

    def test_detects_question(self):
        questions = run_basic_pipeline(_TRANSCRIPT)["questions"]
        assert questions, "expected at least one open question"
        assert all(q["question"].endswith("?") for q in questions)

    def test_empty_transcript_is_safe(self):
        result = run_basic_pipeline("")
        assert result["decisions"] == []
        assert result["action_items"] == []
        assert result["questions"] == []

    def test_respects_item_cap(self):
        # Many decision-like sentences must not blow past the per-category cap.
        flood = " ".join([f"We decided to ship feature {i}." for i in range(50)])
        decisions = run_basic_pipeline(flood)["decisions"]
        assert len(decisions) <= basic_extractor.MAX_ITEMS_PER_CATEGORY


class TestConfigHelpers:
    def test_has_llm_keys_false_when_unset(self, monkeypatch):
        monkeypatch.setattr("backend.core.config.GROQ_API_KEY", "")
        monkeypatch.setattr("backend.core.config.GOOGLE_API_KEY", "")
        assert has_llm_keys() is False

    def test_has_llm_keys_true_with_either_key(self, monkeypatch):
        monkeypatch.setattr("backend.core.config.GROQ_API_KEY", "gsk_x")
        monkeypatch.setattr("backend.core.config.GOOGLE_API_KEY", "")
        assert has_llm_keys() is True

    def test_cors_credentials_disabled_for_wildcard(self):
        # The security fix: wildcard origin must never allow credentials.
        assert cors_allow_credentials("*") is False

    def test_cors_credentials_enabled_for_concrete_origin(self):
        assert cors_allow_credentials("http://localhost:5173") is True
