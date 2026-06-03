"""Manual test script for the extraction agent pipeline.

Usage:
    cd meetingmind
    .venv/Scripts/python -m tests.backend.manual_test_agents

Requires:
    - At least one LLM provider configured in .env (GROQ_API_KEY or GOOGLE_API_KEY)

Tests each agent independently, then runs the full pipeline.
Validates every output against its expected JSON schema.
"""

import json
import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(name)s %(levelname)s: %(message)s")

SAMPLE_TRANSCRIPT = """
[00:00] Alice: Good morning everyone. Let's start with the sprint review.
[00:15] Bob: Sure. I finished the authentication module. It's ready for code review.
[00:30] Alice: Great. Charlie, how's the database migration going?
[00:45] Charlie: I hit a snag with the foreign key constraints. I think we need to change
the migration order. I'll have it done by Thursday.
[01:00] Alice: OK, so we're deciding to reorder the migrations then?
[01:10] Charlie: Yes, I'll put the users table first, then the orders table.
[01:20] Alice: Agreed. Bob, can you review Charlie's PR once it's up?
[01:30] Bob: Sure, I'll do that by end of day Friday.
[01:45] Alice: One more thing — has anyone looked into the performance issue
on the search page? Users are complaining about slow load times.
[02:00] Bob: I haven't had time yet. Do we know which queries are slow?
[02:15] Alice: Not yet. That's something we need to investigate.
[02:30] Alice: OK, let's wrap up. Charlie finishes migrations by Thursday,
Bob reviews by Friday, and we need someone to look into the search performance.
[02:45] Alice: Thanks everyone.
"""


def test_summarizer() -> dict:
    """Test the summarizer agent."""
    print("\n=== Testing Summarizer ===")
    from backend.agents.summarizer import run_summarizer

    result = run_summarizer(SAMPLE_TRANSCRIPT)

    # Schema validation
    assert isinstance(result, dict), f"Expected dict, got {type(result)}"
    assert isinstance(result["summary"], str), "summary must be str"
    assert len(result["summary"]) > 0, "summary must be non-empty"
    assert isinstance(result["topics"], list), "topics must be list"
    assert all(isinstance(t, str) for t in result["topics"]), "topics must be list[str]"

    print(f"Summary ({len(result['summary'])} chars): {result['summary']}")
    print(f"Topics: {result['topics']}")
    print("PASSED")
    return result


def test_decisions() -> list[dict]:
    """Test the decision extractor agent."""
    print("\n=== Testing Decision Extractor ===")
    from backend.agents.decision_extractor import run_decision_extractor

    result = run_decision_extractor(SAMPLE_TRANSCRIPT)

    # Schema validation
    assert isinstance(result, list), f"Expected list, got {type(result)}"
    for item in result:
        assert isinstance(item, dict), f"Each item must be dict, got {type(item)}"
        assert "decision" in item, "Missing key: decision"
        assert "context" in item, "Missing key: context"
        assert "approx_timestamp" in item, "Missing key: approx_timestamp"
        assert isinstance(item["decision"], str), "decision must be str"

    print(f"Decisions ({len(result)}):")
    print(json.dumps(result, indent=2))
    print("PASSED")
    return result


def test_actions() -> list[dict]:
    """Test the action-item extractor agent."""
    print("\n=== Testing Action-Item Extractor ===")
    from backend.agents.action_extractor import run_action_extractor

    result = run_action_extractor(SAMPLE_TRANSCRIPT)

    # Schema validation
    assert isinstance(result, list), f"Expected list, got {type(result)}"
    for item in result:
        assert isinstance(item, dict), f"Each item must be dict, got {type(item)}"
        assert "task" in item, "Missing key: task"
        assert "owner" in item, "Missing key: owner"
        assert "due" in item, "Missing key: due"
        assert "approx_timestamp" in item, "Missing key: approx_timestamp"
        assert isinstance(item["task"], str), "task must be str"
        # owner and due must be str or None — never a non-string truthy value
        assert item["owner"] is None or isinstance(item["owner"], str), \
            f"owner must be str|None, got {type(item['owner'])}"
        assert item["due"] is None or isinstance(item["due"], str), \
            f"due must be str|None, got {type(item['due'])}"

    # Verify the unassigned search-performance task has null owner
    unassigned = [i for i in result if "search" in i["task"].lower() or "performance" in i["task"].lower()]
    if unassigned:
        assert unassigned[0]["owner"] is None, \
            f"Search-performance task should have null owner, got: {unassigned[0]['owner']}"
        print("  (verified: unassigned task has null owner)")

    print(f"Action items ({len(result)}):")
    print(json.dumps(result, indent=2))
    print("PASSED")
    return result


def test_questions() -> list[dict]:
    """Test the question spotter agent."""
    print("\n=== Testing Question Spotter ===")
    from backend.agents.question_spotter import run_question_spotter

    result = run_question_spotter(SAMPLE_TRANSCRIPT)

    # Schema validation
    assert isinstance(result, list), f"Expected list, got {type(result)}"
    for item in result:
        assert isinstance(item, dict), f"Each item must be dict, got {type(item)}"
        assert "question" in item, "Missing key: question"
        assert "raised_by" in item, "Missing key: raised_by"
        assert isinstance(item["question"], str), "question must be str"
        assert item["raised_by"] is None or isinstance(item["raised_by"], str), \
            f"raised_by must be str|None, got {type(item['raised_by'])}"

    print(f"Open questions ({len(result)}):")
    print(json.dumps(result, indent=2))
    print("PASSED")
    return result


def test_pipeline() -> dict:
    """Test the full extraction + review pipeline."""
    print("\n=== Testing Full Pipeline (with Reviewer) ===")
    from backend.agents.pipeline import run_extraction_pipeline

    results = run_extraction_pipeline(SAMPLE_TRANSCRIPT)

    assert isinstance(results["summary"], str) and results["summary"], "summary missing"
    assert isinstance(results["topics"], list), "topics missing"
    assert isinstance(results["decisions"], list), "decisions missing"
    assert isinstance(results["action_items"], list), "action_items missing"
    assert isinstance(results["questions"], list), "questions missing"
    assert results["confidence"] in ("high", "medium", "low"), f"Bad confidence: {results['confidence']}"
    assert isinstance(results["rerun_occurred"], bool), "rerun_occurred must be bool"

    print(f"Summary: {results['summary'][:120]}...")
    print(f"Topics: {results['topics']}")
    print(f"Decisions: {len(results['decisions'])}")
    print(f"Action items: {len(results['action_items'])}")
    print(f"Questions: {len(results['questions'])}")
    print(f"Confidence: {results['confidence']}")
    print(f"Rerun occurred: {results['rerun_occurred']}")
    print("PASSED")
    return results


if __name__ == "__main__":
    print("MeetingMind Agent Pipeline — Manual Test")
    print("=" * 50)

    try:
        test_summarizer()
        test_decisions()
        test_actions()
        test_questions()
        test_pipeline()
        print("\n" + "=" * 50)
        print("ALL TESTS PASSED")
    except Exception as exc:
        print(f"\nTEST FAILED: {exc}", file=sys.stderr)
        raise
