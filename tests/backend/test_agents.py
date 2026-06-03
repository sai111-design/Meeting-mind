"""Tests for agent output parsing — all LLM calls are mocked; no DB or network required."""

import json
from unittest.mock import patch

import pytest

from backend.agents.action_extractor import run_action_extractor
from backend.agents.decision_extractor import run_decision_extractor
from backend.agents.question_spotter import run_question_spotter
from backend.agents.summarizer import run_summarizer
from backend.core.llm import parse_json_response

TRANSCRIPT = (
    "Alice: We decided to migrate to PostgreSQL — it handles our query patterns better. "
    "Bob: Action item for Alice to set up the database by Friday. "
    "Carol: What's the timeline for the full migration? That was left open."
)

# ---------------------------------------------------------------------------
# parse_json_response
# ---------------------------------------------------------------------------

class TestParseJsonResponse:
    def test_raw_json_object(self):
        result = parse_json_response('{"summary": "ok", "topics": ["A"]}')
        assert result == {"summary": "ok", "topics": ["A"]}

    def test_raw_json_array(self):
        result = parse_json_response('[{"question": "Why?", "raised_by": null}]')
        assert result[0]["question"] == "Why?"
        assert result[0]["raised_by"] is None

    def test_json_in_markdown_json_fence(self):
        raw = '```json\n{"summary": "hello", "topics": []}\n```'
        assert parse_json_response(raw)["summary"] == "hello"

    def test_json_in_plain_code_fence(self):
        raw = '```\n{"summary": "hello", "topics": []}\n```'
        assert parse_json_response(raw)["summary"] == "hello"

    def test_embedded_object_with_surrounding_prose(self):
        raw = 'Here is the output:\n{"summary": "found", "topics": []}.\nDone.'
        assert parse_json_response(raw)["summary"] == "found"

    def test_embedded_array_with_surrounding_prose(self):
        raw = 'Result: [{"decision": "Ship it", "context": null, "approx_timestamp": null}]'
        result = parse_json_response(raw)
        assert len(result) == 1
        assert result[0]["decision"] == "Ship it"

    def test_empty_array(self):
        assert parse_json_response("[]") == []

    def test_whitespace_trimmed_before_parsing(self):
        assert parse_json_response("  \n  []  \n") == []

    def test_raises_on_plain_text(self):
        with pytest.raises(ValueError):
            parse_json_response("This is just a sentence.")

    def test_raises_on_malformed_braces(self):
        with pytest.raises(ValueError):
            parse_json_response("{key: value}")  # unquoted keys are invalid JSON


# ---------------------------------------------------------------------------
# Summarizer
# ---------------------------------------------------------------------------

_VALID_SUMMARY = json.dumps({
    "summary": "The team agreed to migrate to PostgreSQL and set a Friday deadline.",
    "topics": ["Migration", "Deadlines", "PostgreSQL"],
})


class TestSummarizer:
    def _run(self, llm_response: str) -> dict:
        with patch("backend.agents.summarizer.call_llm", return_value=llm_response):
            return run_summarizer(TRANSCRIPT)

    def test_clean_json_returns_summary_and_topics(self):
        result = self._run(_VALID_SUMMARY)
        assert result["summary"] == "The team agreed to migrate to PostgreSQL and set a Friday deadline."
        assert result["topics"] == ["Migration", "Deadlines", "PostgreSQL"]

    def test_json_in_code_fence_is_parsed(self):
        result = self._run(f"```json\n{_VALID_SUMMARY}\n```")
        assert result["topics"] == ["Migration", "Deadlines", "PostgreSQL"]

    def test_malformed_json_falls_back_to_transcript_prefix(self):
        result = self._run("{broken json >>>")
        assert TRANSCRIPT[:100] in result["summary"]
        assert result["topics"] == []

    def test_missing_summary_key_falls_back(self):
        result = self._run('{"topics": ["X"]}')
        assert TRANSCRIPT[:100] in result["summary"]

    def test_null_topics_normalised_to_empty_list(self):
        result = self._run('{"summary": "Good meeting.", "topics": null}')
        assert result["summary"] == "Good meeting."
        assert result["topics"] == []

    def test_non_string_topics_entries_dropped(self):
        raw = json.dumps({"summary": "Ok.", "topics": ["valid", 42, None, "also valid"]})
        result = self._run(raw)
        assert result["topics"] == ["valid", "also valid"]

    def test_llm_exception_falls_back(self):
        with patch("backend.agents.summarizer.call_llm", side_effect=RuntimeError("API down")):
            result = run_summarizer(TRANSCRIPT)
        assert TRANSCRIPT[:100] in result["summary"]
        assert result["topics"] == []

    def test_non_dict_response_falls_back(self):
        result = self._run("[1, 2, 3]")  # array, not object
        assert TRANSCRIPT[:100] in result["summary"]


# ---------------------------------------------------------------------------
# Decision Extractor
# ---------------------------------------------------------------------------

_VALID_DECISIONS = json.dumps([
    {"decision": "Migrate to PostgreSQL", "context": "Better query patterns", "approx_timestamp": "00:05"},
    {"decision": "Deploy every Friday", "context": None, "approx_timestamp": None},
])


class TestDecisionExtractor:
    def _run(self, llm_response: str) -> list:
        with patch("backend.agents.decision_extractor.call_llm", return_value=llm_response):
            return run_decision_extractor(TRANSCRIPT)

    def test_clean_json_returns_decisions(self):
        result = self._run(_VALID_DECISIONS)
        assert len(result) == 2
        assert result[0]["decision"] == "Migrate to PostgreSQL"
        assert result[0]["context"] == "Better query patterns"
        assert result[0]["approx_timestamp"] == "00:05"
        assert result[1]["context"] is None
        assert result[1]["approx_timestamp"] is None

    def test_json_in_code_fence(self):
        assert len(self._run(f"```json\n{_VALID_DECISIONS}\n```")) == 2

    def test_malformed_json_returns_empty_list(self):
        assert self._run("{bad}") == []

    def test_non_list_response_returns_empty(self):
        # object instead of array
        assert self._run('{"decision": "something"}') == []

    def test_items_without_decision_key_are_dropped(self):
        raw = '[{"context": "orphaned context", "approx_timestamp": null}]'
        assert self._run(raw) == []

    def test_empty_array_returns_empty_list(self):
        assert self._run("[]") == []

    def test_empty_decision_string_is_dropped(self):
        raw = '[{"decision": "  ", "context": null, "approx_timestamp": null}]'
        assert self._run(raw) == []

    def test_llm_exception_returns_empty_list(self):
        with patch("backend.agents.decision_extractor.call_llm", side_effect=RuntimeError("fail")):
            assert run_decision_extractor(TRANSCRIPT) == []


# ---------------------------------------------------------------------------
# Action Extractor
# ---------------------------------------------------------------------------

_VALID_ACTIONS = json.dumps([
    {"task": "Set up database", "owner": "Alice", "due": "Friday", "approx_timestamp": "00:10"},
    {"task": "Review proposal", "owner": None, "due": None, "approx_timestamp": None},
])


class TestActionExtractor:
    def _run(self, llm_response: str) -> list:
        with patch("backend.agents.action_extractor.call_llm", return_value=llm_response):
            return run_action_extractor(TRANSCRIPT)

    def test_clean_json_returns_action_items(self):
        result = self._run(_VALID_ACTIONS)
        assert len(result) == 2
        assert result[0]["task"] == "Set up database"
        assert result[0]["owner"] == "Alice"
        assert result[0]["due"] == "Friday"
        assert result[1]["owner"] is None
        assert result[1]["due"] is None

    def test_json_in_code_fence(self):
        assert len(self._run(f"```json\n{_VALID_ACTIONS}\n```")) == 2

    def test_malformed_json_returns_empty_list(self):
        assert self._run("not json at all") == []

    def test_empty_string_owner_normalised_to_none(self):
        raw = '[{"task": "Do it", "owner": "", "due": "", "approx_timestamp": null}]'
        result = self._run(raw)
        assert result[0]["owner"] is None
        assert result[0]["due"] is None

    def test_non_list_response_returns_empty(self):
        assert self._run('{"task": "singleton object"}') == []

    def test_items_without_task_key_are_dropped(self):
        raw = '[{"owner": "Bob", "due": null, "approx_timestamp": null}]'
        assert self._run(raw) == []

    def test_empty_task_string_is_dropped(self):
        raw = '[{"task": "", "owner": null, "due": null, "approx_timestamp": null}]'
        assert self._run(raw) == []

    def test_llm_exception_returns_empty_list(self):
        with patch("backend.agents.action_extractor.call_llm", side_effect=RuntimeError("fail")):
            assert run_action_extractor(TRANSCRIPT) == []


# ---------------------------------------------------------------------------
# Question Spotter
# ---------------------------------------------------------------------------

_VALID_QUESTIONS = json.dumps([
    {"question": "What is the migration timeline?", "raised_by": "Carol"},
    {"question": "Do we need more budget?", "raised_by": None},
])


class TestQuestionSpotter:
    def _run(self, llm_response: str) -> list:
        with patch("backend.agents.question_spotter.call_llm", return_value=llm_response):
            return run_question_spotter(TRANSCRIPT)

    def test_clean_json_returns_questions(self):
        result = self._run(_VALID_QUESTIONS)
        assert len(result) == 2
        assert result[0]["question"] == "What is the migration timeline?"
        assert result[0]["raised_by"] == "Carol"
        assert result[1]["raised_by"] is None

    def test_json_in_code_fence(self):
        assert len(self._run(f"```json\n{_VALID_QUESTIONS}\n```")) == 2

    def test_malformed_json_returns_empty_list(self):
        assert self._run("gibberish") == []

    def test_non_list_response_returns_empty(self):
        assert self._run('{"question": "lone object"}') == []

    def test_items_without_question_key_are_dropped(self):
        raw = '[{"raised_by": "Alice"}]'
        assert self._run(raw) == []

    def test_empty_string_raised_by_normalised_to_none(self):
        raw = '[{"question": "Any issues?", "raised_by": ""}]'
        result = self._run(raw)
        assert result[0]["raised_by"] is None

    def test_empty_array_returns_empty_list(self):
        assert self._run("[]") == []

    def test_llm_exception_returns_empty_list(self):
        with patch("backend.agents.question_spotter.call_llm", side_effect=RuntimeError("fail")):
            assert run_question_spotter(TRANSCRIPT) == []
