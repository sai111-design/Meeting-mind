---
title: MeetingMind
emoji: 🎙️
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 8000
pinned: false
license: mit
---

# 🎙️ MeetingMind — Multi-Modal Meeting Intelligence

**Local-first meeting analysis. On-device transcription, a multi-agent pipeline that extracts decisions, action items, and open questions — wrapped in a hand-built React + FastAPI stack.**

![Python](https://img.shields.io/badge/python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)
![HF Spaces](https://img.shields.io/badge/🤗-Spaces-yellow)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Why this exists — the 60 / 40 story

MeetingMind is built deliberately around **60% AI engineering / 40% production software engineering**. Each half exists because portfolio reviewers split along that line too: the AI/ML reviewers want to see real model and agent work, while the software reviewers want to see a real application around it.

- **The AI 60%.** Audio comes in raw, gets transcribed *on-device* by Whisper (faster-whisper, CTranslate2 int8 on CPU), then flows through a **five-agent AgentScope pipeline** — Summarizer, Decision Extractor, Action-Item Extractor, Question Spotter, and a **Reviewer agent** that re-grounds every extracted item against the transcript and prunes hallucinations.
- **The software 40%.** That pipeline sits inside a properly-built application: FastAPI + WebSocket backend, raw-SQL PostgreSQL (no ORM — deliberately), a hand-written React SPA (no UI wrapper, no Streamlit), Docker Compose for local, Hugging Face Spaces for hosted, GitHub Actions for CI, and pytest + Vitest for tests.

Both halves are documented and tested to the same standard.

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  BROWSER (React + Vite SPA)                          │
│   Upload / Live record → POST /api/meetings          │
│   ← WebSocket /ws/meetings/{id} → live progress      │
│   ← Results: Summary · Decisions · Actions · Qs      │
└─────────────────┬────────────────┬──────────────────┘
                  │ REST           │ WebSocket
┌─────────────────▼────────────────▼──────────────────┐
│  FastAPI BACKEND                                     │
│  Routes · Pydantic v2 · BackgroundTasks · CORS       │
│  ┌──────────────────────────────────────────────┐   │
│  │  AI CORE (runs in background task)            │   │
│  │  faster-whisper → AgentScope pipeline:        │   │
│  │  Summarizer → Decisions → Actions → Questions │   │
│  │  → Reviewer (grounding gate, ≤1 re-run)       │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────┬───────────────────────────────────┘
                  │ psycopg v3 (raw parameterised SQL)
┌─────────────────▼───────────────────────────────────┐
│  PostgreSQL (or SQLite fallback for HF Spaces)       │
│  meetings · transcripts · transcript_segments        │
│  summaries · decisions · action_items · questions    │
└─────────────────────────────────────────────────────┘
```

### Status state machine

`queued → transcribing → transcribed → extracting → reviewing → complete`

Any stage may transition to `failed`; partial results are retained in the DB.

---

## How it works — the 5-agent pipeline

Each agent is an `AgentScope ReActAgent`-style call backed by Groq (Llama 3.3 70B) with automatic fallback to Gemini Flash. Prompts are pinned as module-level constants with worked examples; outputs are validated against a documented JSON schema before persistence.

| # | Agent | Output schema | Failure mode |
|---|-------|---------------|--------------|
| 1 | **Summarizer** | `{summary, topics[]}` | Fallback: first 500 chars of transcript |
| 2 | **Decision Extractor** | `[{decision, context, approx_timestamp}]` | Returns `[]` |
| 3 | **Action-Item Extractor** | `[{task, owner?, due?, approx_timestamp}]` | Returns `[]` |
| 4 | **Question Spotter** | `[{question, raised_by?}]` | Returns `[]` |
| 5 | **Reviewer (grounding gate)** | Normalised result + `confidence` + optional `rerun` target | Passthrough |

The Reviewer is the part that earns the "multi-agent" label. It receives the transcript plus every extraction, then prunes any item it cannot ground in a specific transcript passage. If more than half of one category was removed it returns `rerun: "decisions" | "actions" | "questions"`, the pipeline re-runs that single extractor once, and the Reviewer validates the new pass.

Live progress for every stage above is streamed to the browser via WebSocket so the UI shows what the pipeline is actually doing in real time.

---

## Quick start (local, with Docker Compose)

```bash
# 1. Configure API keys
cp .env.example .env
# edit .env and set GROQ_API_KEY and GOOGLE_API_KEY

# 2. Start backend + database + frontend
docker compose up --build

# 3. Open the app
open http://localhost:5173
```

That's all three services (Postgres, FastAPI backend, nginx-served React build) wired up. The first build pre-downloads the Whisper `base` model into the backend image so subsequent runs start instantly.

### Running locally without Docker

```bash
# Backend
python -m venv .venv && source .venv/bin/activate    # (or .venv\Scripts\activate on Windows)
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload

# Frontend
cd frontend && npm install && npm run dev
```

You can omit `DATABASE_URL` entirely — the connection layer falls back to SQLite at `./data/meetingmind.db`, which is the same path the Hugging Face Spaces deploy uses.

---

## API keys

| Variable | Where to get it | Free tier? |
|----------|-----------------|------------|
| `GROQ_API_KEY` | [console.groq.com](https://console.groq.com) | Yes — 14,400 req/day |
| `GOOGLE_API_KEY` | [aistudio.google.com](https://aistudio.google.com/apikey) | Yes — Gemini Flash |

Only short text snippets ever leave the machine — never the audio file, never the full transcript.

---

## Tech stack

| Layer | Technology | Why |
|-------|------------|-----|
| Web framework | FastAPI + Uvicorn | Async, native WebSocket, first-class Pydantic |
| Validation | Pydantic v2 | All API boundaries validated |
| Database | PostgreSQL 16 (SQLite fallback) | Production-grade; SQLite path for HF Spaces |
| DB driver | psycopg v3 + `psycopg-pool` | Raw parameterised SQL — no ORM, deliberately |
| Background tasks | FastAPI `BackgroundTasks` | No external broker; sufficient for single-user free tier |
| Realtime | FastAPI WebSocket + in-memory event bus | Sync→async bridge via `run_coroutine_threadsafe` |
| Transcription | `faster-whisper` (CTranslate2, CPU int8) | On-device; ~140 MB base model |
| Agents | AgentScope 2.0 | ReAct-style sequential pipeline + Reviewer gate |
| LLM (primary) | Groq — Llama 3.3 70B | Fast, free tier |
| LLM (fallback) | Google Gemini 2.0 Flash | Automatic failover on 429 |
| Frontend | React 18 + Vite (plain JS) | No TypeScript, no UI wrapper — hand-written |
| Routing | react-router-dom v6 | |
| Styling | Hand-written CSS + design tokens | No Tailwind, no Material UI |
| Containers | Docker + Docker Compose | |
| Deployment | Hugging Face Spaces (Docker SDK) | Free tier, 2 vCPU / 16 GB |
| CI | GitHub Actions | Lint + tests on push/PR |
| Backend tests | pytest + httpx TestClient | Mocked LLM calls; real Postgres in CI |
| Frontend tests | Vitest + React Testing Library | jsdom environment |
| Linter | ruff | Backend Python only |

---

## Project structure

```
meetingmind/
├── backend/
│   ├── api/                 # FastAPI routers (meetings, transcripts, health, websocket)
│   ├── agents/              # 5 agents + pipeline orchestration
│   ├── transcription/       # faster-whisper engine (lazy singleton)
│   ├── core/                # Config, LLM fallback wrapper, event bus
│   ├── db/                  # schema.sql, connection (PG + SQLite), queries (raw SQL)
│   ├── workers/             # Background processor
│   ├── main.py              # FastAPI entrypoint
│   ├── hf_main.py           # HF Spaces entrypoint (mounts SPA at /)
│   ├── Dockerfile           # Multi-stage with Whisper model pre-warmed
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # Hand-written React components + per-file CSS
│   │   ├── hooks/           # useWebSocket
│   │   ├── lib/             # icons, constants, adapters
│   │   ├── api.js           # REST client
│   │   ├── App.jsx, main.jsx
│   │   └── test/setup.js
│   ├── Dockerfile, nginx.conf
│   └── package.json
├── tests/
│   ├── backend/             # pytest: test_queries, test_api, test_agents, test_json_parse
│   └── frontend/            # (reserved — Vitest tests live in frontend/src/**/__tests__)
├── Agent/                   # Persistent agent context (rules, design, progress, ...)
├── .github/workflows/ci.yml # Lint + tests on push/PR
├── docker-compose.yml       # Local dev stack
├── docker-compose.prod.yml  # Production overrides
├── Dockerfile               # HF Spaces single-container image
├── pyproject.toml           # pytest + ruff config
└── LICENSE                  # MIT
```

---

## Tests

```bash
# Backend (needs Postgres running on port 15432; otherwise DB-dependent tests skip cleanly)
pytest tests/backend -v

# Frontend
cd frontend && npm test
```

GitHub Actions runs both suites plus `ruff check` on every push and pull request to `main`. The CI workflow provisions a Postgres service container so the DB tests run for real.

---

## Deployment — Hugging Face Spaces

This repo doubles as a Spaces config:

1. Create a new Space with the **Docker** SDK.
2. Push this repo.
3. In **Settings → Repository secrets**, set:
   - `GROQ_API_KEY`
   - `GOOGLE_API_KEY`
4. Spaces builds the root `Dockerfile`, which compiles the frontend, installs the backend, pre-warms the Whisper model, and runs both behind a single port.

The YAML header at the top of this README is the Spaces config (`sdk: docker`, `app_port: 8000`). The HF entrypoint (`backend/hf_main.py`) mounts the built SPA at `/`, serves the REST API at `/api`, and uses the SQLite fallback at `/data/meetingmind.db` so no separate database container is required.

---

## Build process transparency

Things I want to be straightforward about:

- **Coding assistant.** Most of this repo was driven via Claude Code inside Antigravity IDE, with stage-wise prompt playbooks in `Agent/` (a `prd-to-agent-prompts`-style workflow). Each stage was tested and reviewed before moving on; the agent doesn't write code that isn't tested.
- **Design.** Visual mockups were generated with the Stitch MCP plugin (Figma-side) and then hand-translated into React + CSS. No mockup ships as a runtime artifact; the React layer is fully hand-written and uses no UI wrapper.
- **Agents framework.** AgentScope is used the way the framework was meant to be used — as ReAct-style sequential agents — rather than as a high-level chain. The Reviewer-with-bounded-rerun mechanism is mine.
- **What's *not* AI-generated.** The SQL schema, the connection pool / SQLite-fallback layer, the prompt designs, the pipeline orchestration, and the WebSocket event bus are deliberate engineering choices, not generations.

---

## 🤖 How This Was Built — AI-Assisted Development Workflow

MeetingMind was built end-to-end using a structured AI-assisted development workflow across three tools:

### The Toolchain

| Tool | Role |
|------|------|
| **Claude Chat** | PRD writing, architecture design, playbook generation |
| **Stitch MCP** | Wireframe and UI design extraction from natural language prompts |
| **Claude Design** | Converted Stitch wireframes into high-fidelity component designs |
| **Claude Code (Cowork)** | Executed all 9 stages of implementation from the playbook prompts |

### The Workflow

1. **PRD → Playbook:** The project started as a Product Requirements Document written in Claude Chat. Claude then converted the PRD into a stage-by-stage Agent Prompt Playbook (`Agent_Prompt_Playbook_MeetingMind.md`) — 9 copy-paste-ready prompts for the coding agent.

2. **Design Pipeline:** UI wireframes were generated using **Stitch MCP**, which produced structural wireframe specs from natural language descriptions of each view (MeetingList, MeetingUpload, MeetingDetail). These wireframes were then passed to **Claude Design** to generate high-fidelity component designs. The resulting designs were injected into Claude Code during Stage 7 (Frontend Implementation) to produce the final UI.

3. **Stage-by-Stage Execution:** Each stage prompt was fed to Claude Code (running in Cowork mode). The agent read its own context files (`Agent/rules.md`, `context.md`, `implementations.md`, `progress.md`) at the start of every session and updated `progress.md` at the end, creating a self-documenting build history.

4. **Fix Strategy:** When multi-file errors accumulated across stages, a "fix-all" mega-prompt strategy was used — one comprehensive prompt describing all known errors was sent to the agent rather than resolving issues one at a time. This preserved context and reduced round-trips.

---

## 📊 Build Stats — Context & Tokens

This project was built across **8 implementation stages** over multiple Claude Code sessions. Below is a transparent record of the AI compute consumed to build this project from scratch.

| Stage | Description | Approx. Context Used |
|-------|-------------|----------------------|
| PRD + Playbook | Architecture, PRD writing, playbook generation | ~40K tokens |
| Stage 0–2 | Skeleton, DB schema, FastAPI backend | ~60K tokens |
| Stage 3 | faster-whisper transcription engine | ~35K tokens |
| Stage 4–5 | AgentScope 5-agent pipeline + reviewer | ~80K tokens |
| Stage 6 | WebSocket streaming + event bus | ~30K tokens |
| Stage 7 | React frontend + Stitch/Design injection | ~90K tokens |
| Stage 8 | Tests (93), Docker, HF Spaces, CI, README | ~75K tokens |
| Bug fixes & iterations | Fix-all prompts, multi-file error resolution | ~50K tokens |
| **Total** | | **~460K tokens** |

> **Why this matters:** Context window is the scarcest resource in AI-assisted development. Each stage prompt was designed to be self-contained so the agent never needed to re-read the full codebase — it read only its 4 `Agent/` context files (~8K tokens total) at the start of each session. This kept per-session context lean and reduced hallucination risk from stale information.

Key context engineering decisions:
- `Agent/progress.md` acted as the agent's working memory — updated at the end of every stage
- `Agent/implementations.md` stored all technical decisions so the agent never had to re-derive them
- Stitch MCP wireframes were injected as structured specs (not images) to stay within token limits
- The fix-all strategy batched errors into single prompts instead of multi-turn debugging sessions

---

## 📸 Screenshots

The current iteration of the UI ships an aurora-glow dashboard with a live waveform recorder, an animated 5-stage pipeline stepper, and per-category result panels (decisions, action items, questions, transcript).

### Meetings dashboard
*Filter-pill status counts, accent-bar cards with the inline delete affordance, and the completed `live-recording-…` row that came out of an end-to-end run.*

![Meetings list](screenshots/meetings-list.png)

### Meeting detail — completed brief
*5-stage pipeline stepper (all checks green), summary paragraph with topic chips, and the decisions / action-items / open-questions panels.*

![Meeting detail](screenshots/meeting-detail.png)

### Upload & live recording
*Drag-and-drop dropzone alongside a MediaRecorder-driven live capture — circular record button, idle waveform, and the upload queue beneath.*

![Upload and record](screenshots/upload-record.png)

### Empty state
*"No meetings here" placeholder on a freshly-deployed Space — filter pills still render with zero counts.*

![Empty dashboard](screenshots/empty-dashboard.png)

---

## License

MIT — see [LICENSE](LICENSE).

## Author

Built by [@sai_srinivas](https://github.com/) as a portfolio piece. Issues, PRs, and feedback welcome.
