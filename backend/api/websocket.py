"""WebSocket endpoint for live pipeline progress streaming."""

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.core.event_bus import register, unregister
from backend.db.queries import get_meeting

log = logging.getLogger(__name__)

router = APIRouter()

STATUS_TO_EVENT: dict[str, dict] = {
    "queued": {"stage": "queued", "status": "running", "detail": "Waiting to process..."},
    "transcribing": {"stage": "transcribing", "status": "running", "detail": "Processing audio..."},
    "transcribed": {"stage": "transcribing", "status": "done", "detail": None},
    "extracting": {"stage": "extracting", "status": "running", "detail": "Running extraction agents..."},
    "reviewing": {"stage": "reviewing", "status": "running", "detail": "Validating extractions..."},
    "complete": {"stage": "complete", "status": "done", "detail": None},
    "failed": {"stage": "failed", "status": "error", "detail": "Processing failed"},
}


@router.websocket("/ws/meetings/{meeting_id}")
async def meeting_progress(websocket: WebSocket, meeting_id: int) -> None:
    """Stream pipeline progress events for a meeting.

    On connect, sends the current status as the first event so late-joining
    clients are caught up. Then waits for client messages (keepalive) or
    disconnect.
    """
    await websocket.accept()
    register(meeting_id, websocket)
    log.info("WS client connected for meeting %d", meeting_id)

    try:
        meeting = get_meeting(meeting_id)
        if meeting is None:
            await websocket.send_json({"stage": "error", "status": "error", "detail": "Meeting not found"})
            return

        initial_event = STATUS_TO_EVENT.get(
            meeting["status"],
            {"stage": meeting["status"], "status": "running", "detail": None},
        )
        await websocket.send_json(initial_event)

        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        log.info("WS client disconnected for meeting %d", meeting_id)
    except Exception:
        log.exception("WS error for meeting %d", meeting_id)
    finally:
        unregister(meeting_id, websocket)
