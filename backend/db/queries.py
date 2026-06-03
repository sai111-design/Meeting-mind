"""All SQL operations as named functions — parameterised with %s, never string interpolation.

The backend.db.connection layer rewrites %s → ? automatically when the
SQLite fallback is active, so the SQL strings below stay identical for both
backends. JSON-shaped values (e.g. topics) go through json_param/json_load
helpers so they work the same way in JSONB (Postgres) and TEXT (SQLite).
"""

import logging

from backend.db.connection import get_conn, json_load, json_param

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Meetings
# ---------------------------------------------------------------------------

def create_meeting(title: str, audio_path: str) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO meetings (title, audio_path)
            VALUES (%s, %s)
            RETURNING id, title, audio_path, status, created_at
            """,
            (title, audio_path),
        ).fetchone()
        conn.commit()
        return row


def get_meeting(meeting_id: int) -> dict | None:
    with get_conn() as conn:
        return conn.execute(
            "SELECT id, title, audio_path, status, fail_reason, created_at FROM meetings WHERE id = %s",
            (meeting_id,),
        ).fetchone()


def list_meetings() -> list[dict]:
    with get_conn() as conn:
        return conn.execute(
            "SELECT id, title, audio_path, status, fail_reason, created_at FROM meetings ORDER BY created_at DESC"
        ).fetchall()


def update_meeting_status(meeting_id: int, status: str) -> None:
    """Update a meeting's status. Clears any previous fail_reason on non-failed
    transitions so a retry doesn't leave a stale error message behind."""
    with get_conn() as conn:
        if status == "failed":
            conn.execute(
                "UPDATE meetings SET status = %s WHERE id = %s",
                (status, meeting_id),
            )
        else:
            conn.execute(
                "UPDATE meetings SET status = %s, fail_reason = NULL WHERE id = %s",
                (status, meeting_id),
            )
        conn.commit()


def mark_meeting_failed(meeting_id: int, reason: str) -> None:
    """Set a meeting to 'failed' and record the exception text."""
    # Keep the reason small — single-line message is plenty for the UI banner.
    trimmed = (reason or "").strip().splitlines()[0] if reason else ""
    if len(trimmed) > 500:
        trimmed = trimmed[:497] + "..."
    with get_conn() as conn:
        conn.execute(
            "UPDATE meetings SET status = 'failed', fail_reason = %s WHERE id = %s",
            (trimmed or None, meeting_id),
        )
        conn.commit()


def delete_meeting(meeting_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM meetings WHERE id = %s", (meeting_id,))
        conn.commit()


# ---------------------------------------------------------------------------
# Transcripts
# ---------------------------------------------------------------------------

def insert_transcript(meeting_id: int, full_text: str) -> int:
    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO transcripts (meeting_id, full_text)
            VALUES (%s, %s)
            RETURNING id
            """,
            (meeting_id, full_text),
        ).fetchone()
        conn.commit()
        return row["id"]


def insert_segments(meeting_id: int, segments: list[dict]) -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO transcript_segments (meeting_id, start_s, end_s, text)
                VALUES (%s, %s, %s, %s)
                """,
                [
                    (meeting_id, s["start_s"], s["end_s"], s["text"])
                    for s in segments
                ],
            )
        conn.commit()


def get_transcript(meeting_id: int) -> dict | None:
    with get_conn() as conn:
        return conn.execute(
            "SELECT id, meeting_id, full_text, created_at FROM transcripts WHERE meeting_id = %s",
            (meeting_id,),
        ).fetchone()


def get_segments(meeting_id: int) -> list[dict]:
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT id, meeting_id, start_s, end_s, text
            FROM transcript_segments
            WHERE meeting_id = %s
            ORDER BY start_s
            """,
            (meeting_id,),
        ).fetchall()


# ---------------------------------------------------------------------------
# Insights — summaries, decisions, action items, questions
# ---------------------------------------------------------------------------

def insert_summary(meeting_id: int, summary: str, topics: list[str]) -> int:
    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO summaries (meeting_id, summary, topics)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (meeting_id, summary, json_param(topics)),
        ).fetchone()
        conn.commit()
        return row["id"]


def insert_decisions(meeting_id: int, decisions: list[dict]) -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO decisions (meeting_id, decision, context, approx_ts)
                VALUES (%s, %s, %s, %s)
                """,
                [
                    (meeting_id, d["decision"], d.get("context"), d.get("approx_ts"))
                    for d in decisions
                ],
            )
        conn.commit()


def insert_action_items(meeting_id: int, items: list[dict]) -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO action_items (meeting_id, task, owner, due, approx_ts)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (meeting_id, i["task"], i.get("owner"), i.get("due"), i.get("approx_ts"))
                    for i in items
                ],
            )
        conn.commit()


def set_action_item_done(meeting_id: int, action_id: int, done: bool) -> bool:
    """Update the `done` flag on an action item scoped to its meeting.

    Returns True if a row was updated, False if the action item doesn't exist
    or belongs to a different meeting.
    """
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE action_items SET done = %s WHERE id = %s AND meeting_id = %s",
            (done, action_id, meeting_id),
        )
        conn.commit()
        return cur.rowcount > 0


def insert_questions(meeting_id: int, questions: list[dict]) -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO questions (meeting_id, question, raised_by)
                VALUES (%s, %s, %s)
                """,
                [
                    (meeting_id, q["question"], q.get("raised_by"))
                    for q in questions
                ],
            )
        conn.commit()


def get_meeting_insights(meeting_id: int) -> dict:
    """Fetch a meeting with all related insights joined into a single dict."""
    meeting = get_meeting(meeting_id)
    if meeting is None:
        return {}

    transcript = get_transcript(meeting_id)
    segments = get_segments(meeting_id)

    with get_conn() as conn:
        summary = conn.execute(
            "SELECT id, summary, topics FROM summaries WHERE meeting_id = %s",
            (meeting_id,),
        ).fetchone()
        if summary is not None:
            summary = {**summary, "topics": json_load(summary["topics"])}

        decision_rows = conn.execute(
            "SELECT id, decision, context, approx_ts FROM decisions WHERE meeting_id = %s",
            (meeting_id,),
        ).fetchall()

        action_rows = conn.execute(
            "SELECT id, task, owner, due, approx_ts, done FROM action_items WHERE meeting_id = %s",
            (meeting_id,),
        ).fetchall()
        for row in action_rows:
            # SQLite stores BOOLEAN as INTEGER 0/1; normalise to Python bool.
            row["done"] = bool(row["done"])

        question_rows = conn.execute(
            "SELECT id, question, raised_by FROM questions WHERE meeting_id = %s",
            (meeting_id,),
        ).fetchall()

    return {
        **meeting,
        "transcript": transcript,
        "segments": segments,
        "summary": summary,
        "decisions": decision_rows,
        "action_items": action_rows,
        "questions": question_rows,
    }
