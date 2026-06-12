"""Seed a sample meeting on first launch so new users see value instantly.

Runs once at startup: if the database has no meetings at all, a fully
processed example meeting is inserted (transcript, summary, decisions,
action items, open questions). Users can explore — or delete it — like
any real meeting. Disable with SEED_DEMO=0.
"""

import logging

from backend.db.queries import (
    create_meeting,
    insert_action_items,
    insert_decisions,
    insert_questions,
    insert_segments,
    insert_summary,
    insert_transcript,
    list_meetings,
    update_meeting_status,
)

log = logging.getLogger(__name__)

DEMO_TITLE = "Sample meeting — Website launch kickoff"

_SEGMENTS = [
    (0.0, 9.5, "Priya: Alright, let's get started. Today we need to lock the launch date for the new website and split up the remaining work."),
    (9.5, 18.0, "Daniel: The design files are final as of yesterday. The only open piece on my side is the pricing page illustrations."),
    (18.0, 27.5, "Priya: Good. Engineering status — Marcus, where are we on the checkout flow?"),
    (27.5, 41.0, "Marcus: Checkout is done and tested. The contact form still fails on mobile Safari though. I need two more days to fix it properly."),
    (41.0, 52.0, "Priya: Okay. Given that, I propose we launch on the 24th instead of the 20th. Any objections?"),
    (52.0, 58.5, "Daniel: Works for me. More breathing room for the illustrations too."),
    (58.5, 66.0, "Marcus: Agreed, the 24th is safe."),
    (66.0, 78.0, "Priya: Then it's decided — we launch on the 24th. Marcus will fix the mobile Safari contact form by Thursday, and Daniel will send the final pricing illustrations by Friday."),
    (78.0, 90.5, "Daniel: One thing — do we know who is writing the launch announcement email? That was never assigned."),
    (90.5, 101.0, "Priya: Good catch, let's leave that open and ask the marketing team tomorrow. I'll set up a quick call with them."),
    (101.0, 112.0, "Marcus: Should we also decide what happens if the Safari fix slips? Do we still ship on the 24th?"),
    (112.0, 124.0, "Priya: Let's keep that as an open question for now. If it slips past Thursday we'll regroup. Okay, thanks everyone — short and productive."),
]

_SUMMARY = (
    "The team met to finalise the website launch plan. The launch date was moved "
    "from the 20th to the 24th to leave time for an outstanding mobile Safari bug "
    "in the contact form. Design is effectively complete except for the pricing "
    "page illustrations, which are due Friday. Two items were left open: who "
    "writes the launch announcement email, and what happens to the launch date "
    "if the Safari fix slips past Thursday."
)

_TOPICS = ["Launch Date", "Mobile Safari Bug", "Pricing Illustrations", "Announcement Email"]

_DECISIONS = [
    {"decision": "Launch the new website on the 24th instead of the 20th.",
     "context": "Allows time to fix the mobile Safari contact-form bug.",
     "approx_ts": "01:06"},
    {"decision": "Design files are final; only the pricing page illustrations remain.",
     "context": "Confirmed by Daniel at the start of the meeting.",
     "approx_ts": "00:09"},
]

_ACTIONS = [
    {"task": "Fix the contact form on mobile Safari", "owner": "Marcus",
     "due": "Thursday", "approx_ts": "01:06"},
    {"task": "Send the final pricing page illustrations", "owner": "Daniel",
     "due": "Friday", "approx_ts": "01:06"},
    {"task": "Set up a call with the marketing team about the announcement email",
     "owner": "Priya", "due": "Tomorrow", "approx_ts": "01:30"},
]

_QUESTIONS = [
    {"question": "Who is writing the launch announcement email?", "raised_by": "Daniel"},
    {"question": "Does the launch still happen on the 24th if the Safari fix slips past Thursday?",
     "raised_by": "Marcus"},
]


def seed_demo_meeting() -> None:
    """Insert the sample meeting if (and only if) the database is empty."""
    try:
        if list_meetings():
            return
        meeting = create_meeting(title=DEMO_TITLE, audio_path="demo://sample-meeting")
        mid = meeting["id"]
        full_text = " ".join(text for _, _, text in _SEGMENTS)
        insert_transcript(mid, full_text)
        insert_segments(mid, [
            {"start_s": s, "end_s": e, "text": t} for s, e, t in _SEGMENTS
        ])
        insert_summary(mid, _SUMMARY, _TOPICS)
        insert_decisions(mid, _DECISIONS)
        insert_action_items(mid, _ACTIONS)
        insert_questions(mid, _QUESTIONS)
        update_meeting_status(mid, "complete")
        log.info("Seeded sample meeting (id=%d) for first launch", mid)
    except Exception:
        # Seeding is best-effort — never block startup over demo content.
        log.exception("Failed to seed the sample meeting")
