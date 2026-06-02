# Project Context — MeetingMind

## What Is This?
MeetingMind is a local-first, zero-cost web application that transcribes meeting audio on-device (Whisper) and runs a multi-agent AI pipeline (AgentScope) to extract decisions, action items, open questions, and a summary — served through a hand-built React frontend and a FastAPI backend with raw-SQL PostgreSQL.

## Who Is It For?
- Primary: the developer's portfolio — must read convincingly to BOTH AI/ML reviewers and software-developer reviewers
- Secondary: anyone who wants to turn meeting recordings into structured, actionable briefs privately

## The 60/40 Design Principle
This project is deliberately split 60% AI / 40% software engineering. The AI core (transcription + agents) is the intellectual centre, but it sits inside a genuine production-shaped application (React SPA, REST + WebSocket API, normalised relational schema, raw SQL, Docker). Both layers are documented and tested to the same standard.

## Tech Stack

### Backend (Python 3.11+)
| Component | Technology |
|-----------|-----------|
| Web framework | FastAPI + Uvicorn |
| Database | PostgreSQL (Docker) |
| DB driver | psycopg (raw parameterised SQL — NO ORM) |
| Background tasks | FastAPI BackgroundTasks |
| Validation | Pydantic v2 |
| Realtime | WebSocket (FastAPI native) |
| Config | python-dotenv |

### AI Core (Python)
| Component | Technology |
|-----------|-----------|
| Agent framework | AgentScope (>=1.0, Apache-2.0) |
| Transcription | faster-whisper (CTranslate2, CPU int8) |
| LLM (primary) | Groq — Llama 3.3 70B (free tier, 14K req/day) |
| LLM (fallback) | Google Gemini Flash / local Ollama |
| Agent types | ReActAgent per extraction role |
| Orchestration | Sequential pipeline / MsgHub |

### Frontend
| Component | Technology |
|-----------|-----------|
| Framework | React (plain JS) + Vite |
| Design tool | Stitch MCP via Antigravity IDE (design-time only) |
| Audio capture | MediaRecorder API (browser-native) |
| Realtime | WebSocket client (custom hook) |
| Styling | Hand-written CSS (no framework) |

### Infrastructure
| Component | Technology |
|-----------|-----------|
| Containers | Docker + Docker Compose |
| CI | GitHub Actions |
| Deployment | Hugging Face Spaces (Docker SDK) |
| Testing | pytest + React Testing Library |

## Architecture Overview
```
┌─────────────────────────────────────────────────────┐
│  BROWSER (React SPA)                                │
│  Upload/Record → POST audio → WebSocket progress    │
│  ← Results views (Summary, Decisions, Actions, Qs)  │
└─────────────────┬────────────────┬──────────────────┘
                  │ REST           │ WebSocket
┌─────────────────▼────────────────▼──────────────────┐
│  FastAPI BACKEND                                     │
│  Routes · Pydantic · BackgroundTasks · CORS          │
│  ┌──────────────────────────────────────────────┐   │
│  │  AI CORE (background task)                   │   │
│  │  faster-whisper → AgentScope pipeline:       │   │
│  │  Summarizer · Decisions · Actions · Questions │   │
│  │  → Reviewer (quality gate, 1 retry)          │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────┬───────────────────────────────────┘
                  │ psycopg (raw SQL)
┌─────────────────▼───────────────────────────────────┐
│  PostgreSQL                                          │
│  meetings · transcripts · transcript_segments        │
│  summaries · decisions · action_items · questions    │
└─────────────────────────────────────────────────────┘
```

## Data Model (7 tables)
- **meetings** — id, title, audio_path, status, created_at
- **transcripts** — id, meeting_id (FK), full_text, created_at
- **transcript_segments** — id, meeting_id (FK), start_s, end_s, text
- **summaries** — id, meeting_id (FK), summary, topics (JSON)
- **decisions** — id, meeting_id (FK), decision, context, approx_ts
- **action_items** — id, meeting_id (FK), task, owner, due, approx_ts
- **questions** — id, meeting_id (FK), question, raised_by

## Meeting Status State Machine
`queued` → `transcribing` → `transcribed` → `extracting` → `reviewing` → `complete`
Any stage can → `failed` (partial results retained)

## Key Features (Priority Order)
1. Audio upload + on-device transcription (faster-whisper, CPU)
2. Multi-agent extraction: summary, decisions, action items, open questions
3. Reviewer agent — grounding gate that prunes hallucinated items
4. Live pipeline progress via WebSocket
5. In-browser live recording via MediaRecorder API
6. Meeting history — browse and reopen past meetings
7. Full timestamped transcript view

## Agent Pipeline (5 agents, sequential)
1. **Summarizer** → { summary: str, topics: [str] }
2. **Decision Extractor** → [{ decision, context, approx_timestamp }]
3. **Action-Item Extractor** → [{ task, owner|null, due|null, approx_timestamp }]
4. **Question Spotter** → [{ question, raised_by|null }]
5. **Reviewer (gate)** → validates grounding, prunes hallucinations, max 1 re-run

## Known Constraints
- No discrete GPU — Whisper must run on CPU (base/small model only)
- $0 budget — all free tiers or local tools
- Single-user (free-tier limitation) — queue concurrent requests
- No ORM — raw SQL is a deliberate portfolio signal
- No UI wrapper — React is hand-written, Stitch used only for design mockups
- Audio and transcripts never leave the machine — only text snippets go to cloud LLM

## File Structure (Target)
```
meetingmind/
├── backend/
│   ├── api/                   # FastAPI route modules
│   │   ├── meetings.py
│   │   ├── transcripts.py
│   │   └── health.py
│   ├── agents/                # AgentScope agent definitions
│   │   ├── summarizer.py
│   │   ├── decision_extractor.py
│   │   ├── action_extractor.py
│   │   ├── question_spotter.py
│   │   ├── reviewer.py
│   │   └── pipeline.py        # Orchestration / sequential runner
│   ├── transcription/         # Whisper integration
│   │   └── whisper_engine.py
│   ├── db/                    # Database layer
│   │   ├── schema.sql
│   │   ├── migrate.py
│   │   ├── connection.py
│   │   └── queries.py         # All SQL queries as functions
│   ├── core/                  # Config, LLM fallback, shared utils
│   │   ├── config.py
│   │   └── llm.py
│   ├── workers/               # Background task logic
│   │   └── processor.py
│   ├── main.py                # FastAPI app entry point
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── hooks/             # Custom hooks (useWebSocket, etc.)
│   │   ├── api.js             # API client
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── public/
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
├── tests/
│   ├── backend/
│   │   ├── test_api.py
│   │   ├── test_queries.py
│   │   └── test_agents.py
│   └── frontend/
│       └── *.test.jsx
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
├── Agent/                     # Persistent agent context
│   ├── rules.md
│   ├── context.md
│   ├── implementations.md
│   └── progress.md
└── LICENSE
```

---
*This file is read at the start of every agent session. Do not delete.*
