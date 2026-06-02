# Implementation Details — MeetingMind

## Decisions Log

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Agent framework | AgentScope (not LangGraph) | Second agentic paradigm for portfolio; MsgHub message routing contrasts with MARA's graph-of-nodes |
| Frontend framework | React + plain JS + Vite | Fastest to build; plain JS avoids TypeScript setup overhead; Vite for fast HMR |
| UI design tool | Stitch MCP (Antigravity IDE) | Design scaffolding only — all shipped React code is hand-written |
| Backend framework | FastAPI + Uvicorn | Async Python web framework; native WebSocket; Pydantic integration |
| Database | PostgreSQL (Docker) | Production-grade relational DB; demonstrates SQL skill |
| DB access | psycopg v3 (raw parameterised SQL) | No ORM — deliberate choice to make SQL visible in the codebase |
| Transcription | faster-whisper (CTranslate2, CPU int8) | Runs on CPU; ~140 MB for base model; stays on-device |
| LLM primary | Groq — Llama 3.3 70B | Free tier; 14,400 req/day; fastest inference |
| LLM fallback | Google Gemini Flash → local Ollama | Resilience chain; Ollama as fully-local privacy option |
| Background processing | FastAPI BackgroundTasks | Simple; no external broker needed; sufficient for single-user |
| Realtime streaming | FastAPI WebSocket | Native support; no Socket.IO dependency |
| Styling | Hand-written CSS | No framework; demonstrates CSS ability |
| Containerisation | Docker Compose | Multi-service (backend + postgres + frontend) |
| Deployment | Hugging Face Spaces (Docker SDK) | Free tier; 2 vCPU, 16 GB RAM |

## API Endpoints (Planned)

| Method | Route | Purpose | Status |
|--------|-------|---------|--------|
| POST | /api/meetings | Upload audio; create meeting; enqueue processing | Planned |
| GET | /api/meetings | List meetings with status and metadata | Planned |
| GET | /api/meetings/{id} | Fetch meeting + transcript + all insights | Planned |
| DELETE | /api/meetings/{id} | Remove meeting and dependent rows | Planned |
| GET | /api/meetings/{id}/transcript | Fetch timestamped transcript only | Planned |
| WS | /ws/meetings/{id} | Stream pipeline stage updates | Planned |
| GET | /api/health | Liveness/readiness probe | Planned |

## Database Query Functions (Implemented — Stage 1)

| Function | File | Status |
|----------|------|--------|
| `create_meeting(title, audio_path)` | `db/queries.py` | Implemented |
| `get_meeting(meeting_id)` | `db/queries.py` | Implemented |
| `list_meetings()` | `db/queries.py` | Implemented |
| `update_meeting_status(meeting_id, status)` | `db/queries.py` | Implemented |
| `delete_meeting(meeting_id)` | `db/queries.py` | Implemented |
| `insert_transcript(meeting_id, full_text)` | `db/queries.py` | Implemented |
| `insert_segments(meeting_id, segments)` | `db/queries.py` | Implemented |
| `get_transcript(meeting_id)` | `db/queries.py` | Implemented |
| `get_segments(meeting_id)` | `db/queries.py` | Implemented |
| `insert_summary(meeting_id, summary, topics)` | `db/queries.py` | Implemented |
| `insert_decisions(meeting_id, decisions)` | `db/queries.py` | Implemented |
| `insert_action_items(meeting_id, items)` | `db/queries.py` | Implemented |
| `insert_questions(meeting_id, questions)` | `db/queries.py` | Implemented |
| `get_meeting_insights(meeting_id)` | `db/queries.py` | Implemented |

## Connection Management (Implemented — Stage 1)

| Function | File | Purpose |
|----------|------|---------|
| `get_conn()` | `db/connection.py` | Context-manager yielding a pooled connection with dict_row |
| `init_db()` | `db/connection.py` | Reads and executes schema.sql (idempotent) |
| `check_connection()` | `db/connection.py` | Returns True/False for DB health check |
| `close_pool()` | `db/connection.py` | Shuts down the connection pool |

## Database Schema (Planned)

```sql
-- meetings: one row per uploaded/recorded meeting
CREATE TABLE meetings (
    id            SERIAL PRIMARY KEY,
    title         TEXT NOT NULL DEFAULT 'Untitled Meeting',
    audio_path    TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'queued',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- transcripts: full text output from Whisper
CREATE TABLE transcripts (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    full_text     TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- transcript_segments: timestamped chunks for the collapsible view
CREATE TABLE transcript_segments (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    start_s       REAL NOT NULL,
    end_s         REAL NOT NULL,
    text          TEXT NOT NULL
);

-- summaries: executive summary + topic tags
CREATE TABLE summaries (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    summary       TEXT NOT NULL,
    topics        JSONB NOT NULL DEFAULT '[]'
);

-- decisions: extracted decisions with context
CREATE TABLE decisions (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    decision      TEXT NOT NULL,
    context       TEXT,
    approx_ts     TEXT
);

-- action_items: tasks with optional owner and due date
CREATE TABLE action_items (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    task          TEXT NOT NULL,
    owner         TEXT,
    due           TEXT,
    approx_ts     TEXT
);

-- questions: open questions left unresolved
CREATE TABLE questions (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    question      TEXT NOT NULL,
    raised_by     TEXT
);

-- Indexes for common lookups
CREATE INDEX idx_transcripts_meeting ON transcripts(meeting_id);
CREATE INDEX idx_segments_meeting ON transcript_segments(meeting_id);
CREATE INDEX idx_summaries_meeting ON summaries(meeting_id);
CREATE INDEX idx_decisions_meeting ON decisions(meeting_id);
CREATE INDEX idx_actions_meeting ON action_items(meeting_id);
CREATE INDEX idx_questions_meeting ON questions(meeting_id);
CREATE INDEX idx_meetings_status ON meetings(status);
CREATE INDEX idx_meetings_created ON meetings(created_at DESC);
```

## Agent Structured Output Schemas (Planned)

### Summarizer
```json
{ "summary": "string", "topics": ["string"] }
```

### Decision Extractor
```json
[{ "decision": "string", "context": "string", "approx_timestamp": "string" }]
```

### Action-Item Extractor
```json
[{ "task": "string", "owner": "string|null", "due": "string|null", "approx_timestamp": "string" }]
```

### Question Spotter
```json
[{ "question": "string", "raised_by": "string|null" }]
```

### Reviewer
```json
{
  "summary": { ... },
  "decisions": [ ... ],
  "action_items": [ ... ],
  "questions": [ ... ],
  "confidence": "high|medium|low",
  "reran": false
}
```

## Component Map (Planned)

| Component | File | Responsibility |
|-----------|------|---------------|
| App | App.jsx | Root layout, routing between views |
| MeetingUpload | MeetingUpload.jsx | File upload + live recording controls |
| AudioRecorder | AudioRecorder.jsx | MediaRecorder API wrapper, waveform indicator |
| PipelineProgress | PipelineProgress.jsx | WebSocket-driven stepper showing current stage |
| MeetingList | MeetingList.jsx | List of past meetings with status badges |
| MeetingDetail | MeetingDetail.jsx | Full results view for a single meeting |
| SummaryPanel | SummaryPanel.jsx | Executive summary + topic tags |
| DecisionsList | DecisionsList.jsx | Extracted decisions with context |
| ActionItemsTable | ActionItemsTable.jsx | Owner / task / due table |
| QuestionsList | QuestionsList.jsx | Open questions list |
| TranscriptView | TranscriptView.jsx | Collapsible timestamped transcript |
| useWebSocket | hooks/useWebSocket.js | Custom hook for WS connection + event parsing |
| api | api.js | Centralised fetch wrapper for all REST calls |

## Environment Variables

| Variable | Purpose | Source |
|----------|---------|--------|
| GROQ_API_KEY | Primary LLM API key | Groq console |
| GOOGLE_API_KEY | Gemini fallback LLM | Google AI Studio |
| DATABASE_URL | PostgreSQL connection | Docker Compose / local |
| WHISPER_MODEL | Whisper model size (base/small) | Config |
| CORS_ORIGIN | Frontend URL for CORS | Config |
| UPLOAD_DIR | Directory for stored audio files | Config |

---
*This file is updated by the agent at the end of every stage.*
