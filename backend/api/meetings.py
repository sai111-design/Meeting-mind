"""Meeting CRUD endpoints — upload, list, detail, and delete."""

import logging
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Form, HTTPException, UploadFile
from pydantic import BaseModel

from backend.core.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB, UPLOAD_DIR
from backend.db.queries import (
    create_meeting,
    delete_meeting,
    get_meeting,
    get_meeting_insights,
    list_meetings,
    set_action_item_done,
    update_meeting_status,
)
from backend.workers.processor import process_meeting

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["meetings"])


# ---------------------------------------------------------------------------
# Pydantic response models
# ---------------------------------------------------------------------------

class MeetingResponse(BaseModel):
    id: int
    title: str
    audio_path: str
    status: str
    fail_reason: str | None = None
    created_at: datetime


class MeetingListResponse(BaseModel):
    meetings: list[MeetingResponse]
    count: int


class SummaryResponse(BaseModel):
    id: int
    summary: str
    topics: list[str]


class DecisionResponse(BaseModel):
    id: int
    decision: str
    context: str | None
    approx_ts: str | None


class ActionItemResponse(BaseModel):
    id: int
    task: str
    owner: str | None
    due: str | None
    approx_ts: str | None
    done: bool = False


class ActionItemDoneUpdate(BaseModel):
    done: bool


class QuestionResponse(BaseModel):
    id: int
    question: str
    raised_by: str | None


class TranscriptBrief(BaseModel):
    id: int
    full_text: str
    created_at: datetime


class SegmentBrief(BaseModel):
    id: int
    start_s: float
    end_s: float
    text: str


class MeetingDetailResponse(BaseModel):
    id: int
    title: str
    audio_path: str
    status: str
    fail_reason: str | None = None
    created_at: datetime
    transcript: TranscriptBrief | None
    segments: list[SegmentBrief]
    summary: SummaryResponse | None
    decisions: list[DecisionResponse]
    action_items: list[ActionItemResponse]
    questions: list[QuestionResponse]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post("/meetings", status_code=201, response_model=MeetingResponse)
async def upload_meeting(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    title: str = Form(default="Untitled Meeting"),
) -> MeetingResponse:
    """Upload an audio file, create a meeting record, and enqueue processing."""
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{suffix}'. Accepted: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"File is too large ({len(content) / 1024 / 1024:.1f} MB). "
                   f"Maximum allowed size is {MAX_FILE_SIZE_MB} MB.",
        )

    unique_name = f"{uuid.uuid4()}_{file.filename}"
    save_path = Path(UPLOAD_DIR) / unique_name
    save_path.write_bytes(content)
    log.info("Saved upload to %s (%d bytes)", save_path, len(content))

    meeting = create_meeting(title=title, audio_path=str(save_path))
    update_meeting_status(meeting["id"], "queued")

    background_tasks.add_task(process_meeting, meeting["id"])
    log.info("Enqueued processing for meeting %d", meeting["id"])

    return MeetingResponse(**meeting)


@router.get("/meetings", response_model=MeetingListResponse)
def get_meetings() -> MeetingListResponse:
    """Return all meetings ordered by most recent first."""
    rows = list_meetings()
    return MeetingListResponse(meetings=rows, count=len(rows))


@router.get("/meetings/{meeting_id}", response_model=MeetingDetailResponse)
def get_meeting_detail(meeting_id: int) -> MeetingDetailResponse:
    """Return a meeting with all insights (transcript, summary, decisions, actions, questions)."""
    data = get_meeting_insights(meeting_id)
    if not data:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return MeetingDetailResponse(**data)


@router.patch(
    "/meetings/{meeting_id}/action-items/{action_id}",
    response_model=ActionItemDoneUpdate,
)
def update_action_item(
    meeting_id: int,
    action_id: int,
    payload: ActionItemDoneUpdate,
) -> ActionItemDoneUpdate:
    """Toggle the completion flag on an action item."""
    if not set_action_item_done(meeting_id, action_id, payload.done):
        raise HTTPException(status_code=404, detail="Action item not found")
    return payload


@router.delete("/meetings/{meeting_id}", status_code=204)
def remove_meeting(meeting_id: int) -> None:
    """Delete a meeting and its audio file from disk."""
    meeting = get_meeting(meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found")

    audio = Path(meeting["audio_path"])
    if audio.exists():
        audio.unlink()
        log.info("Deleted audio file %s", audio)

    delete_meeting(meeting_id)
    log.info("Deleted meeting %d", meeting_id)
