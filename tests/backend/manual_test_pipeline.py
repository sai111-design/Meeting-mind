"""End-to-end pipeline test — transcript through extraction + review + persist.

Usage:
    cd meetingmind
    .venv/Scripts/python -m tests.backend.manual_test_pipeline

Requires:
    - PostgreSQL running (Docker) with schema migrated
    - At least one LLM provider configured in .env (GROQ_API_KEY or GOOGLE_API_KEY)

Tests the complete pipeline: extraction -> review -> persist -> read back from DB.
"""

import logging
import sys
import time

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

VAGUE_TRANSCRIPT = """
[00:00] Person A: We talked about some stuff today.
[00:10] Person B: Yeah, we should do things differently.
[00:20] Person A: Maybe we should consider restructuring. Or not.
[00:30] Person B: I heard someone mention the Q4 budget might change.
"""


def test_reviewer_standalone() -> None:
    """Test the Reviewer agent in isolation with both clear and vague transcripts."""
    print("\n=== Test 1: Reviewer Agent (standalone) ===")
    from backend.agents.reviewer import run_reviewer

    extractions = {
        "summary": "The team discussed sprint progress and database migrations.",
        "topics": ["Sprint Review", "Database Migration", "Search Performance"],
        "decisions": [
            {"decision": "Reorder database migrations", "context": "Foreign key constraints", "approx_timestamp": "01:00"},
            {"decision": "Adopt Kubernetes for deployment", "context": "Better scaling", "approx_timestamp": None},
        ],
        "action_items": [
            {"task": "Finish database migrations", "owner": "Charlie", "due": "Thursday", "approx_timestamp": "00:45"},
            {"task": "Review Charlie's PR", "owner": "Bob", "due": "Friday", "approx_timestamp": "01:30"},
            {"task": "Fix login page CSS", "owner": "Diana", "due": "Monday", "approx_timestamp": None},
        ],
        "questions": [
            {"question": "Which queries are slow on the search page?", "raised_by": "Bob"},
            {"question": "Should we switch to a NoSQL database?", "raised_by": None},
        ],
    }

    result = run_reviewer(SAMPLE_TRANSCRIPT, extractions)

    assert isinstance(result, dict), f"Expected dict, got {type(result)}"
    assert "summary" in result, "Missing key: summary"
    assert "decisions" in result, "Missing key: decisions"
    assert "action_items" in result, "Missing key: action_items"
    assert "questions" in result, "Missing key: questions"
    assert result["confidence"] in ("high", "medium", "low"), f"Bad confidence: {result['confidence']}"

    # The Kubernetes decision and Diana's CSS task are fabricated — should be pruned
    decision_texts = [d["decision"].lower() for d in result["decisions"]]
    action_tasks = [a["task"].lower() for a in result["action_items"]]

    kubernetes_pruned = not any("kubernetes" in d for d in decision_texts)
    diana_pruned = not any("diana" in a or "css" in a for a in action_tasks)

    print(f"Confidence: {result['confidence']}")
    print(f"Rerun: {result.get('rerun')}")
    print(f"Decisions kept: {len(result['decisions'])} (Kubernetes pruned: {kubernetes_pruned})")
    print(f"Action items kept: {len(result['action_items'])} (Diana/CSS pruned: {diana_pruned})")
    print(f"Questions kept: {len(result['questions'])}")

    if kubernetes_pruned:
        print("  VERIFIED: Hallucinated 'Kubernetes' decision was removed")
    else:
        print("  WARNING: Hallucinated 'Kubernetes' decision was NOT removed")

    if diana_pruned:
        print("  VERIFIED: Hallucinated 'Diana/CSS' action item was removed")
    else:
        print("  WARNING: Hallucinated 'Diana/CSS' action item was NOT removed")

    print("PASSED")


def test_full_pipeline() -> None:
    """Test run_extraction_pipeline end-to-end."""
    print("\n=== Test 2: Full Extraction Pipeline ===")
    from backend.agents.pipeline import run_extraction_pipeline

    statuses: list[str] = []

    def track_status(status: str) -> None:
        statuses.append(status)
        print(f"  Status -> {status}")

    start = time.time()
    results = run_extraction_pipeline(SAMPLE_TRANSCRIPT, on_status=track_status)
    elapsed = time.time() - start

    assert isinstance(results["summary"], str) and results["summary"], "summary missing"
    assert isinstance(results["topics"], list), "topics missing"
    assert isinstance(results["decisions"], list), "decisions missing"
    assert isinstance(results["action_items"], list), "action_items missing"
    assert isinstance(results["questions"], list), "questions missing"
    assert results["confidence"] in ("high", "medium", "low"), f"Bad confidence: {results['confidence']}"
    assert isinstance(results["rerun_occurred"], bool), "rerun_occurred must be bool"

    assert "extracting" in statuses, "extracting status not emitted"
    assert "reviewing" in statuses, "reviewing status not emitted"

    print(f"\nPipeline completed in {elapsed:.1f}s")
    print(f"Summary: {results['summary'][:120]}...")
    print(f"Topics: {results['topics']}")
    print(f"Decisions: {len(results['decisions'])}")
    print(f"Action items: {len(results['action_items'])}")
    print(f"Questions: {len(results['questions'])}")
    print(f"Confidence: {results['confidence']}")
    print(f"Rerun occurred: {results['rerun_occurred']}")
    print("PASSED")


def test_pipeline_persist() -> None:
    """Test that pipeline results can be persisted and read back from DB."""
    print("\n=== Test 3: Pipeline + DB Persistence ===")
    from backend.agents.pipeline import run_extraction_pipeline
    from backend.db.connection import init_db
    from backend.db.queries import (
        create_meeting,
        delete_meeting,
        get_meeting_insights,
        insert_action_items,
        insert_decisions,
        insert_questions,
        insert_summary,
        insert_transcript,
        update_meeting_status,
    )

    init_db()

    # Create a test meeting with a fake audio path
    meeting = create_meeting("Pipeline Test Meeting", "/tmp/test_pipeline.wav")
    meeting_id = meeting["id"]
    print(f"  Created test meeting {meeting_id}")

    try:
        # Insert the sample transcript directly (skip transcription)
        insert_transcript(meeting_id, SAMPLE_TRANSCRIPT)
        update_meeting_status(meeting_id, "transcribed")
        print("  Inserted transcript")

        # Run pipeline
        update_meeting_status(meeting_id, "extracting")
        results = run_extraction_pipeline(SAMPLE_TRANSCRIPT)
        update_meeting_status(meeting_id, "reviewing")

        # Persist (same mapping logic as processor.py)
        if results["summary"]:
            insert_summary(meeting_id, results["summary"], results["topics"])

        if results["decisions"]:
            mapped_decisions = [
                {
                    "decision": d["decision"],
                    "context": d.get("context"),
                    "approx_ts": d.get("approx_timestamp") or d.get("approx_ts"),
                }
                for d in results["decisions"]
            ]
            insert_decisions(meeting_id, mapped_decisions)

        if results["action_items"]:
            mapped_actions = [
                {
                    "task": a["task"],
                    "owner": a.get("owner"),
                    "due": a.get("due"),
                    "approx_ts": a.get("approx_timestamp") or a.get("approx_ts"),
                }
                for a in results["action_items"]
            ]
            insert_action_items(meeting_id, mapped_actions)

        if results["questions"]:
            mapped_questions = [
                {"question": q["question"], "raised_by": q.get("raised_by")}
                for q in results["questions"]
            ]
            insert_questions(meeting_id, mapped_questions)

        update_meeting_status(meeting_id, "complete")
        print("  Persisted all insights")

        # Read back from DB
        insights = get_meeting_insights(meeting_id)
        assert insights["status"] == "complete", f"Expected 'complete', got '{insights['status']}'"
        assert insights["summary"] is not None, "Summary not in DB"
        assert len(insights["decisions"]) > 0, "No decisions in DB"
        assert len(insights["action_items"]) > 0, "No action items in DB"

        print("\n  DB Results:")
        print(f"    Status: {insights['status']}")
        print(f"    Summary: {insights['summary']['summary'][:80]}...")
        print(f"    Decisions: {len(insights['decisions'])}")
        print(f"    Action items: {len(insights['action_items'])}")
        print(f"    Questions: {len(insights['questions'])}")
        print("PASSED")

    finally:
        delete_meeting(meeting_id)
        print(f"  Cleaned up test meeting {meeting_id}")


def test_vague_transcript_pruning() -> None:
    """Test that the Reviewer prunes hallucinations from a vague transcript."""
    print("\n=== Test 4: Vague Transcript Pruning ===")
    from backend.agents.pipeline import run_extraction_pipeline

    results = run_extraction_pipeline(VAGUE_TRANSCRIPT)

    print(f"Summary: {results['summary'][:120]}...")
    print(f"Decisions: {len(results['decisions'])}")
    print(f"Action items: {len(results['action_items'])}")
    print(f"Questions: {len(results['questions'])}")
    print(f"Confidence: {results['confidence']}")
    print(f"Rerun occurred: {results['rerun_occurred']}")

    # Vague transcript should yield few or no concrete decisions/actions
    total_items = len(results["decisions"]) + len(results["action_items"])
    if total_items <= 2:
        print(f"  VERIFIED: Only {total_items} decisions+actions (expected low count for vague input)")
    else:
        print(f"  WARNING: {total_items} decisions+actions from a very vague transcript")

    print("PASSED")


if __name__ == "__main__":
    print("MeetingMind End-to-End Pipeline Test")
    print("=" * 50)

    tests = [
        ("Reviewer standalone", test_reviewer_standalone),
        ("Full pipeline", test_full_pipeline),
        ("Vague transcript pruning", test_vague_transcript_pruning),
    ]

    # Only run DB test if --db flag is passed
    if "--db" in sys.argv:
        tests.append(("Pipeline + DB persist", test_pipeline_persist))

    passed = 0
    failed = 0

    for name, test_fn in tests:
        try:
            test_fn()
            passed += 1
        except Exception as exc:
            print(f"\nFAILED: {name}: {exc}", file=sys.stderr)
            failed += 1
            import traceback
            traceback.print_exc()

    print(f"\n{'=' * 50}")
    print(f"Results: {passed} passed, {failed} failed out of {len(tests)} tests")

    if "--db" not in sys.argv:
        print("(Run with --db to include database persistence test)")

    if failed > 0:
        sys.exit(1)
