"""Manual WebSocket test — verifies the WS endpoint and event streaming.

Usage:
    cd meetingmind
    .venv/Scripts/python -m tests.backend.manual_test_websocket

Requires:
    - Server running on localhost:8000
    - PostgreSQL running (Docker)
    - At least one LLM provider in .env for full pipeline test

Tests:
    1. WS connect + initial status event for existing meeting
    2. WS connect for non-existent meeting (error event)
    3. Client disconnect doesn't crash server
    4. Multiple clients subscribe to same meeting
    5. Full pipeline streaming (upload audio → receive all stage events)
"""

import asyncio
import json
import logging
import sys
import time
from pathlib import Path

import httpx
import websockets

logging.basicConfig(level=logging.INFO, format="%(name)s %(levelname)s: %(message)s")
log = logging.getLogger("ws_test")

BASE_URL = "http://127.0.0.1:8000"
WS_URL = "ws://127.0.0.1:8000"


async def test_connect_initial_status() -> None:
    """Test 1: Connect to WS for an existing meeting and get initial status."""
    print("\n=== Test 1: WS Connect + Initial Status ===")

    # Create a meeting via REST (it will start processing in background)
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{BASE_URL}/api/meetings",
            data={"title": "WS Test Meeting"},
            files={"file": ("silence.wav", _make_tiny_wav(), "audio/wav")},
        )
        assert resp.status_code == 201, f"POST failed: {resp.status_code} {resp.text}"
        meeting_id = resp.json()["id"]
        print(f"  Created meeting {meeting_id}")

    try:
        async with websockets.connect(f"{WS_URL}/ws/meetings/{meeting_id}") as ws:
            msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
            event = json.loads(msg)
            print(f"  Initial event: {event}")

            assert "stage" in event, "Missing 'stage' field"
            assert "status" in event, "Missing 'status' field"
            assert "detail" in event, "Missing 'detail' field"
            assert event["status"] in ("running", "done", "error"), f"Bad status: {event['status']}"

        print("PASSED")
    finally:
        async with httpx.AsyncClient() as client:
            await client.delete(f"{BASE_URL}/api/meetings/{meeting_id}")


async def test_nonexistent_meeting() -> None:
    """Test 2: Connect to WS for a non-existent meeting (error event)."""
    print("\n=== Test 2: Non-existent Meeting ===")

    async with websockets.connect(f"{WS_URL}/ws/meetings/99999") as ws:
        msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
        event = json.loads(msg)
        print(f"  Event: {event}")

        assert event["stage"] == "error", f"Expected error stage, got: {event['stage']}"
        assert event["status"] == "error", f"Expected error status, got: {event['status']}"
        assert "not found" in event["detail"].lower(), f"Unexpected detail: {event['detail']}"

    print("PASSED")


async def test_disconnect_graceful() -> None:
    """Test 3: Client disconnect doesn't crash server."""
    print("\n=== Test 3: Graceful Disconnect ===")

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{BASE_URL}/api/meetings",
            data={"title": "Disconnect Test"},
            files={"file": ("silence.wav", _make_tiny_wav(), "audio/wav")},
        )
        meeting_id = resp.json()["id"]

    try:
        ws = await websockets.connect(f"{WS_URL}/ws/meetings/{meeting_id}")
        await asyncio.wait_for(ws.recv(), timeout=5.0)
        await ws.close()
        print("  Disconnected cleanly")

        await asyncio.sleep(1)
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{BASE_URL}/api/health")
            assert resp.status_code == 200, "Server unhealthy after disconnect"
        print("  Server still healthy")
        print("PASSED")
    finally:
        async with httpx.AsyncClient() as client:
            await client.delete(f"{BASE_URL}/api/meetings/{meeting_id}")


async def test_multi_client() -> None:
    """Test 4: Multiple clients subscribe to the same meeting."""
    print("\n=== Test 4: Multiple Clients ===")

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{BASE_URL}/api/meetings",
            data={"title": "Multi Client Test"},
            files={"file": ("silence.wav", _make_tiny_wav(), "audio/wav")},
        )
        meeting_id = resp.json()["id"]

    try:
        ws1 = await websockets.connect(f"{WS_URL}/ws/meetings/{meeting_id}")
        ws2 = await websockets.connect(f"{WS_URL}/ws/meetings/{meeting_id}")

        msg1 = json.loads(await asyncio.wait_for(ws1.recv(), timeout=5.0))
        msg2 = json.loads(await asyncio.wait_for(ws2.recv(), timeout=5.0))

        print(f"  Client 1 initial: {msg1}")
        print(f"  Client 2 initial: {msg2}")

        assert "stage" in msg1 and "stage" in msg2
        print("  Both clients received initial events")

        await ws1.close()
        await ws2.close()
        print("PASSED")
    finally:
        async with httpx.AsyncClient() as client:
            await client.delete(f"{BASE_URL}/api/meetings/{meeting_id}")


async def test_full_pipeline_streaming() -> None:
    """Test 5: Upload audio and receive all pipeline stage events via WS."""
    print("\n=== Test 5: Full Pipeline Event Streaming ===")

    sample_audio = _find_sample_audio()
    if sample_audio is None:
        print("  SKIPPED — no sample audio file found in uploads/")
        print("  (Place a .wav/.mp3 file in uploads/ to run this test)")
        return

    async with httpx.AsyncClient(timeout=120.0) as client:
        with open(sample_audio, "rb") as f:
            resp = await client.post(
                f"{BASE_URL}/api/meetings",
                data={"title": "Pipeline Stream Test"},
                files={"file": (sample_audio.name, f, "audio/wav")},
            )
        assert resp.status_code == 201
        meeting_id = resp.json()["id"]
        print(f"  Created meeting {meeting_id} from {sample_audio.name}")

    events: list[dict] = []
    try:
        async with websockets.connect(f"{WS_URL}/ws/meetings/{meeting_id}") as ws:
            # Collect events until "complete" or "error" or timeout
            deadline = time.time() + 120  # 2 min max
            while time.time() < deadline:
                try:
                    msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
                    event = json.loads(msg)
                    events.append(event)
                    print(f"  Event: {event}")

                    if event.get("stage") in ("complete", "failed"):
                        break
                except TimeoutError:
                    # No event for 5s — check if meeting is already done
                    async with httpx.AsyncClient() as client:
                        resp = await client.get(f"{BASE_URL}/api/meetings/{meeting_id}")
                        if resp.json().get("status") in ("complete", "failed"):
                            break

        stages_seen = {e["stage"] for e in events}
        print(f"\n  Stages seen: {stages_seen}")
        print(f"  Total events: {len(events)}")

        # Validate event schema on all
        for event in events:
            assert "stage" in event, f"Missing 'stage': {event}"
            assert "status" in event, f"Missing 'status': {event}"
            assert "detail" in event, f"Missing 'detail': {event}"

        print("PASSED")
    finally:
        async with httpx.AsyncClient() as client:
            await client.delete(f"{BASE_URL}/api/meetings/{meeting_id}")


def _make_tiny_wav() -> bytes:
    """Create a minimal valid WAV file (44-byte header + 0 samples)."""
    import struct
    data_size = 0
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,
        b"WAVE",
        b"fmt ",
        16,       # chunk size
        1,        # PCM
        1,        # mono
        16000,    # sample rate
        32000,    # byte rate
        2,        # block align
        16,       # bits per sample
        b"data",
        data_size,
    )
    return header


def _find_sample_audio() -> Path | None:
    """Look for a sample audio file in uploads/ directory."""
    uploads = Path("uploads")
    if not uploads.exists():
        return None
    for ext in ("*.wav", "*.mp3", "*.m4a", "*.webm", "*.ogg", "*.flac"):
        files = list(uploads.glob(ext))
        if files:
            return files[0]
    return None


async def main() -> None:
    print("MeetingMind WebSocket Tests")
    print("=" * 50)

    tests = [
        ("Connect + initial status", test_connect_initial_status),
        ("Non-existent meeting", test_nonexistent_meeting),
        ("Graceful disconnect", test_disconnect_graceful),
        ("Multiple clients", test_multi_client),
    ]

    if "--full" in sys.argv:
        tests.append(("Full pipeline streaming", test_full_pipeline_streaming))

    passed = 0
    failed = 0

    for name, test_fn in tests:
        try:
            await test_fn()
            passed += 1
        except Exception as exc:
            print(f"\nFAILED: {name}: {exc}")
            failed += 1
            import traceback
            traceback.print_exc()

    print(f"\n{'=' * 50}")
    print(f"Results: {passed} passed, {failed} failed out of {len(tests)} tests")
    if "--full" not in sys.argv:
        print("(Run with --full to include full pipeline streaming test)")
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
