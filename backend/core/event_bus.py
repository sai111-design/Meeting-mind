"""In-memory event bus for WebSocket broadcasting.

Bridges sync background threads (processor) to async WebSocket connections.
Uses asyncio.run_coroutine_threadsafe to schedule sends on the event loop.
"""

import asyncio
import logging
import threading
from typing import Any

from fastapi import WebSocket

log = logging.getLogger(__name__)

_subscribers: dict[int, list[WebSocket]] = {}
_lock = threading.Lock()
_loop: asyncio.AbstractEventLoop | None = None


def set_loop(loop: asyncio.AbstractEventLoop) -> None:
    """Store a reference to the running event loop. Called once at startup."""
    global _loop
    _loop = loop
    log.info("Event bus bound to event loop")


def register(meeting_id: int, websocket: WebSocket) -> None:
    """Add a WebSocket connection to a meeting's listener list."""
    with _lock:
        if meeting_id not in _subscribers:
            _subscribers[meeting_id] = []
        _subscribers[meeting_id].append(websocket)
    log.info("WS registered for meeting %d (%d listeners)", meeting_id, len(_subscribers[meeting_id]))


def unregister(meeting_id: int, websocket: WebSocket) -> None:
    """Remove a WebSocket connection from a meeting's listener list."""
    with _lock:
        subs = _subscribers.get(meeting_id)
        if subs is None:
            return
        try:
            subs.remove(websocket)
        except ValueError:
            pass
        if not subs:
            del _subscribers[meeting_id]
    log.info("WS unregistered for meeting %d", meeting_id)


def broadcast(meeting_id: int, event: dict[str, Any]) -> None:
    """Broadcast an event to all WebSocket clients subscribed to a meeting.

    Safe to call from any thread. Schedules the actual sends on the async
    event loop via run_coroutine_threadsafe.
    """
    if _loop is None:
        log.debug("Event bus has no loop — skipping broadcast for meeting %d", meeting_id)
        return

    with _lock:
        subs = _subscribers.get(meeting_id)
        if not subs:
            return
        targets = list(subs)

    future = asyncio.run_coroutine_threadsafe(_broadcast_async(meeting_id, targets, event), _loop)
    future.add_done_callback(_log_broadcast_errors)


def subscriber_count(meeting_id: int) -> int:
    """Return the number of active subscribers for a meeting."""
    with _lock:
        return len(_subscribers.get(meeting_id, []))


async def _broadcast_async(
    meeting_id: int,
    targets: list[WebSocket],
    event: dict[str, Any],
) -> None:
    """Send an event to a list of WebSocket connections, removing dead ones."""
    dead: list[WebSocket] = []
    for ws in targets:
        try:
            await ws.send_json(event)
        except Exception:
            dead.append(ws)

    if dead:
        with _lock:
            subs = _subscribers.get(meeting_id)
            if subs:
                for ws in dead:
                    try:
                        subs.remove(ws)
                    except ValueError:
                        pass
                if not subs:
                    del _subscribers[meeting_id]
        log.info("Removed %d dead WS connections for meeting %d", len(dead), meeting_id)


def _log_broadcast_errors(future: asyncio.futures.Future) -> None:
    """Log any exception from the broadcast coroutine."""
    try:
        future.result()
    except Exception:
        log.exception("Error during WS broadcast")
