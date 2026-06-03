"""Transcript retrieval endpoint."""

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.db.queries import get_meeting, get_segments, get_transcript

router = APIRouter(prefix="/api", tags=["transcripts"])


class SegmentResponse(BaseModel):
    id: int
    meeting_id: int
    start_s: float
    end_s: float
    text: str


class TranscriptResponse(BaseModel):
    id: int
    meeting_id: int
    full_text: str
    created_at: datetime
    segments: list[SegmentResponse]


class TranscriptNotReadyResponse(BaseModel):
    meeting_id: int
    status: str
    message: str


@router.get("/meetings/{meeting_id}/transcript")
def get_meeting_transcript(meeting_id: int) -> TranscriptResponse | TranscriptNotReadyResponse:
    """Return the transcript and timestamped segments for a meeting."""
    meeting = get_meeting(meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found")

    transcript = get_transcript(meeting_id)
    if transcript is None:
        return TranscriptNotReadyResponse(
            meeting_id=meeting_id,
            status=meeting["status"],
            message="Transcript not yet available",
        )

    segments = get_segments(meeting_id)
    return TranscriptResponse(
        **transcript,
        segments=segments,
    )
