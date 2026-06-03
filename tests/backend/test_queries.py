"""Tests for backend/db/queries.py — exercises every query function against a real test database.

All tests rely on the `clean_db` fixture (defined in conftest.py) which truncates
the `meetings` table (CASCADE) before and after each test for full isolation.
"""

from datetime import datetime

from backend.db.queries import (
    create_meeting,
    delete_meeting,
    get_meeting,
    get_meeting_insights,
    get_segments,
    get_transcript,
    insert_action_items,
    insert_decisions,
    insert_questions,
    insert_segments,
    insert_summary,
    insert_transcript,
    list_meetings,
    update_meeting_status,
)

# ---------------------------------------------------------------------------
# Meetings: create, read, list, update, delete
# ---------------------------------------------------------------------------

class TestMeetingQueries:
    def test_create_meeting_returns_full_row(self, clean_db):
        meeting = create_meeting("Sprint Review", "/uploads/audio.wav")
        assert meeting["id"] > 0
        assert meeting["title"] == "Sprint Review"
        assert meeting["audio_path"] == "/uploads/audio.wav"
        assert meeting["status"] == "queued"
        assert isinstance(meeting["created_at"], datetime)

    def test_get_meeting_returns_row(self, clean_db):
        created = create_meeting("Standup", "/uploads/a.wav")
        fetched = get_meeting(created["id"])
        assert fetched is not None
        assert fetched["id"] == created["id"]
        assert fetched["title"] == "Standup"

    def test_get_meeting_returns_none_when_missing(self, clean_db):
        assert get_meeting(999_999) is None

    def test_list_meetings_returns_most_recent_first(self, clean_db):
        first = create_meeting("First", "/uploads/1.wav")
        second = create_meeting("Second", "/uploads/2.wav")
        third = create_meeting("Third", "/uploads/3.wav")

        rows = list_meetings()
        assert [r["id"] for r in rows] == [third["id"], second["id"], first["id"]]

    def test_list_meetings_empty(self, clean_db):
        assert list_meetings() == []

    def test_update_meeting_status_persists(self, clean_db):
        meeting = create_meeting("Demo", "/uploads/d.wav")
        update_meeting_status(meeting["id"], "transcribing")

        refreshed = get_meeting(meeting["id"])
        assert refreshed["status"] == "transcribing"

    def test_delete_meeting_removes_row(self, clean_db):
        meeting = create_meeting("Throwaway", "/uploads/t.wav")
        delete_meeting(meeting["id"])
        assert get_meeting(meeting["id"]) is None

    def test_delete_meeting_cascades_to_dependent_rows(self, clean_db):
        meeting = create_meeting("Cascade Test", "/uploads/c.wav")
        meeting_id = meeting["id"]

        # Populate every child table.
        insert_transcript(meeting_id, "the transcript")
        insert_segments(meeting_id, [{"start_s": 0.0, "end_s": 1.0, "text": "hello"}])
        insert_summary(meeting_id, "summary text", ["topic"])
        insert_decisions(meeting_id, [{"decision": "ship it", "context": None, "approx_ts": None}])
        insert_action_items(meeting_id, [{"task": "do it", "owner": None, "due": None, "approx_ts": None}])
        insert_questions(meeting_id, [{"question": "why?", "raised_by": None}])

        delete_meeting(meeting_id)

        # Every child row must be gone.
        assert get_transcript(meeting_id) is None
        assert get_segments(meeting_id) == []
        insights = get_meeting_insights(meeting_id)
        assert insights == {}  # Meeting itself was deleted, so insights returns empty.


# ---------------------------------------------------------------------------
# Transcripts and segments
# ---------------------------------------------------------------------------

class TestTranscriptQueries:
    def test_insert_and_get_transcript(self, clean_db):
        meeting = create_meeting("Talk", "/uploads/talk.wav")
        transcript_id = insert_transcript(meeting["id"], "full transcript text")
        assert transcript_id > 0

        row = get_transcript(meeting["id"])
        assert row is not None
        assert row["full_text"] == "full transcript text"
        assert row["meeting_id"] == meeting["id"]

    def test_get_transcript_missing_returns_none(self, clean_db):
        meeting = create_meeting("No transcript yet", "/uploads/x.wav")
        assert get_transcript(meeting["id"]) is None

    def test_insert_segments_bulk_and_retrieve_ordered(self, clean_db):
        meeting = create_meeting("Segmented", "/uploads/s.wav")
        # Insert out of order to verify ORDER BY start_s.
        insert_segments(meeting["id"], [
            {"start_s": 5.0, "end_s": 8.0, "text": "third"},
            {"start_s": 0.0, "end_s": 2.0, "text": "first"},
            {"start_s": 2.5, "end_s": 4.5, "text": "second"},
        ])

        rows = get_segments(meeting["id"])
        assert [r["text"] for r in rows] == ["first", "second", "third"]
        assert rows[0]["start_s"] == 0.0
        assert rows[2]["end_s"] == 8.0

    def test_insert_segments_empty_list_no_op(self, clean_db):
        meeting = create_meeting("Empty segs", "/uploads/e.wav")
        insert_segments(meeting["id"], [])
        assert get_segments(meeting["id"]) == []


# ---------------------------------------------------------------------------
# Insights — summary, decisions, action items, questions
# ---------------------------------------------------------------------------

class TestInsightQueries:
    def test_insert_summary_with_topics(self, clean_db):
        meeting = create_meeting("With summary", "/uploads/x.wav")
        summary_id = insert_summary(meeting["id"], "executive summary", ["alpha", "beta"])
        assert summary_id > 0

        insights = get_meeting_insights(meeting["id"])
        assert insights["summary"]["summary"] == "executive summary"
        assert insights["summary"]["topics"] == ["alpha", "beta"]

    def test_insert_decisions_bulk(self, clean_db):
        meeting = create_meeting("Decisions", "/uploads/d.wav")
        insert_decisions(meeting["id"], [
            {"decision": "Migrate to PG", "context": "Better queries", "approx_ts": "00:05"},
            {"decision": "Deploy Friday", "context": None, "approx_ts": None},
        ])

        insights = get_meeting_insights(meeting["id"])
        decisions = insights["decisions"]
        assert len(decisions) == 2
        decisions_by_text = {d["decision"]: d for d in decisions}
        assert decisions_by_text["Migrate to PG"]["context"] == "Better queries"
        assert decisions_by_text["Deploy Friday"]["approx_ts"] is None

    def test_insert_action_items_with_optional_fields(self, clean_db):
        meeting = create_meeting("Actions", "/uploads/a.wav")
        insert_action_items(meeting["id"], [
            {"task": "Write doc", "owner": "Alice", "due": "Friday", "approx_ts": "00:10"},
            {"task": "Review PR", "owner": None, "due": None, "approx_ts": None},
        ])

        insights = get_meeting_insights(meeting["id"])
        actions = insights["action_items"]
        assert len(actions) == 2
        unassigned = next(a for a in actions if a["task"] == "Review PR")
        assert unassigned["owner"] is None
        assert unassigned["due"] is None

    def test_insert_questions(self, clean_db):
        meeting = create_meeting("Questions", "/uploads/q.wav")
        insert_questions(meeting["id"], [
            {"question": "What is the budget?", "raised_by": "Bob"},
            {"question": "When do we ship?", "raised_by": None},
        ])

        insights = get_meeting_insights(meeting["id"])
        questions = insights["questions"]
        assert len(questions) == 2
        anonymous = next(q for q in questions if q["question"] == "When do we ship?")
        assert anonymous["raised_by"] is None


# ---------------------------------------------------------------------------
# get_meeting_insights — composite read
# ---------------------------------------------------------------------------

class TestGetMeetingInsights:
    def test_returns_empty_dict_for_unknown_meeting(self, clean_db):
        assert get_meeting_insights(999_999) == {}

    def test_returns_meeting_with_empty_collections_when_no_insights(self, clean_db):
        meeting = create_meeting("Bare", "/uploads/b.wav")
        insights = get_meeting_insights(meeting["id"])
        assert insights["id"] == meeting["id"]
        assert insights["title"] == "Bare"
        assert insights["transcript"] is None
        assert insights["segments"] == []
        assert insights["summary"] is None
        assert insights["decisions"] == []
        assert insights["action_items"] == []
        assert insights["questions"] == []

    def test_returns_meeting_with_all_insights_joined(self, clean_db):
        meeting = create_meeting("Full", "/uploads/f.wav")
        mid = meeting["id"]

        insert_transcript(mid, "the full transcript text")
        insert_segments(mid, [{"start_s": 0.0, "end_s": 3.0, "text": "hi"}])
        insert_summary(mid, "executive summary", ["topic1"])
        insert_decisions(mid, [{"decision": "ship", "context": "ready", "approx_ts": "00:00"}])
        insert_action_items(mid, [{"task": "deploy", "owner": "Eve", "due": "today", "approx_ts": "00:01"}])
        insert_questions(mid, [{"question": "ready?", "raised_by": "Eve"}])

        insights = get_meeting_insights(mid)
        assert insights["transcript"]["full_text"] == "the full transcript text"
        assert len(insights["segments"]) == 1
        assert insights["summary"]["topics"] == ["topic1"]
        assert insights["decisions"][0]["decision"] == "ship"
        assert insights["action_items"][0]["owner"] == "Eve"
        assert insights["questions"][0]["raised_by"] == "Eve"
