"""Tests for the FastAPI route layer using TestClient.

`client` fixture (conftest.py) provides:
- a clean database before each test
- process_meeting() patched out so no background work runs
- UPLOAD_DIR pointed at a per-test tmp directory
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------

class TestHealth:
    def test_health_returns_ok_when_db_connected(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["database"] == "connected"


# ---------------------------------------------------------------------------
# POST /api/meetings — upload audio
# ---------------------------------------------------------------------------

class TestCreateMeeting:
    def test_valid_wav_upload_returns_201(self, client, sample_wav):
        response = client.post(
            "/api/meetings",
            files={"file": ("hello.wav", sample_wav, "audio/wav")},
            data={"title": "Test Meeting"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["id"] > 0
        assert body["title"] == "Test Meeting"
        assert body["status"] in {"queued", "transcribing"}
        assert body["audio_path"].endswith("_hello.wav")

    def test_upload_persists_audio_file_to_disk(self, client, sample_wav, tmp_path):
        response = client.post(
            "/api/meetings",
            files={"file": ("clip.wav", sample_wav, "audio/wav")},
        )
        assert response.status_code == 201
        saved_path = Path(response.json()["audio_path"])
        assert saved_path.exists()
        assert saved_path.read_bytes() == sample_wav

    def test_upload_with_default_title(self, client, sample_wav):
        response = client.post(
            "/api/meetings",
            files={"file": ("anon.wav", sample_wav, "audio/wav")},
        )
        assert response.json()["title"] == "Untitled Meeting"

    def test_invalid_extension_returns_400(self, client):
        response = client.post(
            "/api/meetings",
            files={"file": ("notes.txt", b"plain text", "text/plain")},
        )
        assert response.status_code == 400
        assert "Invalid file type" in response.json()["detail"]

    def test_uppercase_extension_accepted(self, client, sample_wav):
        response = client.post(
            "/api/meetings",
            files={"file": ("RECORDING.WAV", sample_wav, "audio/wav")},
        )
        assert response.status_code == 201

    def test_unsupported_format_returns_400(self, client):
        response = client.post(
            "/api/meetings",
            files={"file": ("video.mov", b"\x00\x00\x00\x20ftyp", "video/quicktime")},
        )
        assert response.status_code == 400

    def test_mp4_recording_accepted(self, client, sample_wav):
        """Safari's MediaRecorder emits audio/mp4 — live recordings must upload."""
        response = client.post(
            "/api/meetings",
            files={"file": ("live-recording-1.mp4", sample_wav, "audio/mp4")},
        )
        assert response.status_code == 201

    def test_oversized_upload_returns_413(self, client, sample_wav, monkeypatch):
        monkeypatch.setattr("backend.api.meetings.MAX_FILE_SIZE_MB", 0.000001)
        response = client.post(
            "/api/meetings",
            files={"file": ("big.wav", sample_wav, "audio/wav")},
        )
        assert response.status_code == 413
        assert "too large" in response.json()["detail"]


# ---------------------------------------------------------------------------
# GET /api/meetings — list
# ---------------------------------------------------------------------------

class TestListMeetings:
    def test_empty_list_when_no_meetings(self, client):
        response = client.get("/api/meetings")
        assert response.status_code == 200
        body = response.json()
        assert body["meetings"] == []
        assert body["count"] == 0

    def test_returns_uploaded_meeting(self, client, sample_wav):
        client.post(
            "/api/meetings",
            files={"file": ("a.wav", sample_wav, "audio/wav")},
            data={"title": "First"},
        )
        response = client.get("/api/meetings")
        body = response.json()
        assert body["count"] == 1
        assert body["meetings"][0]["title"] == "First"

    def test_returns_meetings_in_recent_first_order(self, client, sample_wav):
        for title in ("First", "Second", "Third"):
            client.post(
                "/api/meetings",
                files={"file": (f"{title}.wav", sample_wav, "audio/wav")},
                data={"title": title},
            )
        body = client.get("/api/meetings").json()
        titles = [m["title"] for m in body["meetings"]]
        assert titles == ["Third", "Second", "First"]


# ---------------------------------------------------------------------------
# GET /api/meetings/{id} — detail
# ---------------------------------------------------------------------------

class TestGetMeetingDetail:
    def test_returns_meeting_with_empty_insights(self, client, sample_wav):
        created = client.post(
            "/api/meetings",
            files={"file": ("d.wav", sample_wav, "audio/wav")},
            data={"title": "Detail"},
        ).json()

        response = client.get(f"/api/meetings/{created['id']}")
        assert response.status_code == 200
        body = response.json()
        assert body["id"] == created["id"]
        assert body["transcript"] is None
        assert body["segments"] == []
        assert body["summary"] is None
        assert body["decisions"] == []
        assert body["action_items"] == []
        assert body["questions"] == []

    def test_unknown_meeting_returns_404(self, client):
        response = client.get("/api/meetings/999999")
        assert response.status_code == 404
        assert response.json()["detail"] == "Meeting not found"


# ---------------------------------------------------------------------------
# DELETE /api/meetings/{id}
# ---------------------------------------------------------------------------

class TestDeleteMeeting:
    def test_delete_returns_204_and_removes_audio(self, client, sample_wav):
        created = client.post(
            "/api/meetings",
            files={"file": ("kill.wav", sample_wav, "audio/wav")},
        ).json()
        audio_path = Path(created["audio_path"])
        assert audio_path.exists()

        response = client.delete(f"/api/meetings/{created['id']}")
        assert response.status_code == 204
        assert not audio_path.exists()

        # Verify the row is gone too.
        assert client.get(f"/api/meetings/{created['id']}").status_code == 404

    def test_delete_unknown_meeting_returns_404(self, client):
        response = client.delete("/api/meetings/999999")
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# GET /api/meetings/{id}/transcript
# ---------------------------------------------------------------------------

class TestGetTranscript:
    def test_unknown_meeting_returns_404(self, client):
        assert client.get("/api/meetings/999999/transcript").status_code == 404

    def test_transcript_not_ready_returns_pending_payload(self, client, sample_wav):
        created = client.post(
            "/api/meetings",
            files={"file": ("nt.wav", sample_wav, "audio/wav")},
        ).json()
        response = client.get(f"/api/meetings/{created['id']}/transcript")
        assert response.status_code == 200
        body = response.json()
        assert body["meeting_id"] == created["id"]
        assert "not yet available" in body["message"].lower()
