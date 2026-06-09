# Progress Tracker — MeetingMind

## Current Status
- **Last completed stage:** Stage 8 — Testing, Docker, Deployment, Documentation
- **Next stage:** Project Complete 🎉
- **Blockers:** None

## Project Complete — Final Snapshot (2026-06-03)

| Metric | Value |
|--------|-------|
| Backend tests (pytest) | **77 passing** (42 agent + 19 queries + 16 API) |
| Frontend tests (Vitest) | **16 passing** (5 MeetingList + 5 MeetingUpload + 6 StatusBadge) |
| Lint (ruff) | **All checks pass** on `backend/` and `tests/` |
| Frontend build (`npm run build`) | **OK** — 191.87 kB JS, 25.07 kB CSS bundles |
| Docker Compose | 3-service stack (postgres + backend + frontend nginx) |
| HF Spaces image | Single-container `Dockerfile` at repo root, SQLite fallback |
| GitHub Actions CI | `backend` + `frontend` jobs run on push and PR to main |
| Bugs found and fixed across all stages | 10 (see Bug Log) |
| Lines of agent context preserved | This file + `implementations.md` + `context.md` + `rules.md` + `design.md` |

The repo is now portfolio-ready: every layer (transcription, agents, REST, WebSocket, DB, SPA, CI, container builds) is implemented, tested, and documented to the same standard.

## Changelog

### Maintenance — Flag hunt + voice-notes refinement (2026-06-10)

- ✅ Full-codebase audit (backend, frontend, agents, DB layer, CI): ruff clean, 42 agent tests + 17 frontend tests pass, Vite build OK, end-to-end SQLite smoke test of every REST route passes
- ✅ FIXED Bug 12 — live recordings from Safari/iOS were always rejected: Safari's MediaRecorder emits `audio/mp4`, but `.mp4` was missing from `ALLOWED_EXTENSIONS` (backend) and `ACCEPTED_EXTS` + the file-input `accept` list (frontend). Added on both sides; faster-whisper decodes mp4/AAC via PyAV just like m4a. Covered by `test_mp4_recording_accepted`.
- ✅ FIXED Bug 13 — the 100 MB upload limit (`MAX_FILE_SIZE_MB`) was never enforced, and the dropzone advertised "MAX 500MB". Server now returns 413 for oversized uploads (covered by `test_oversized_upload_returns_413`); the client rejects oversized files in the queue with an "Over 100 MB limit" note; hint corrected to 100MB.
- ✅ Voice notes refinement — recordings are no longer auto-uploaded on stop. A review card now shows an inline audio player with duration + size, plus "Use recording" / "Discard" actions; starting a new take replaces an unsaved one; blob URLs are revoked on use/discard/unmount; zero-byte recordings surface a clear error instead of uploading silently. Pause/Stop buttons gained proper resume labels/tooltips.

### Stage 8 — Testing, Docker, Deployment, Documentation (2026-06-03)

- ✅ Created `tests/backend/test_queries.py` — exercises every query function with the `clean_db` fixture (TRUNCATE CASCADE before/after each test): meeting create/read/list/update/delete, cascade delete to all 6 child tables, transcript and segments insert/order, summary topics round-trip, decisions/actions/questions bulk insert, `get_meeting_insights` composite read with and without insights
- ✅ Created `tests/backend/test_api.py` — FastAPI TestClient suite: health endpoint, valid upload returns 201 + disk persistence, default-title fallback, invalid extension 400, uppercase extension accepted, unsupported format 400, list pagination, detail with empty insights, 404 for unknown id, DELETE removes row + audio file, transcript-not-ready payload
- ✅ Verified existing `tests/backend/test_agents.py` — 42 tests covering parse_json_response (raw, markdown, embedded, edge cases) + each agent's clean JSON, code-fence wrapping, malformed JSON, missing/invalid keys, empty-string normalisation, LLM exception fallback
- ✅ Created `pyproject.toml` — `[tool.pytest.ini_options]` with `pythonpath = ["."]`, `testpaths = ["tests/backend"]`, `import-mode=importlib`; `[tool.ruff]` config with select E/F/W/I/B/UP and per-file-ignores for `test_acceptance.py` (E402 by design)
- ✅ Fixed pre-existing bug in `parse_json_response`: when input was `'Result: [{"a": 1}]'` the regex matched the inner object first and returned a dict instead of the list; new logic tries both bracket pairs and picks the one starting earliest in the string. Verified all 42 agent tests pass.
- ✅ Frontend test infrastructure — added Vitest, @testing-library/react, @testing-library/jest-dom, jsdom to `frontend/package.json` devDependencies; added `npm test` and `npm test:watch` scripts; extended `frontend/vite.config.js` with `test` block (jsdom env, globals, setup file, CSS disabled)
- ✅ Created `frontend/src/test/setup.js` — registers jest-dom matchers, shims `matchMedia` and `MediaRecorder` (jsdom doesn't ship them) so component imports don't crash on load
- ✅ Created `frontend/src/components/__tests__/MeetingList.test.jsx` (5 tests) — renders titles, filter pills, click-filter narrowing, empty state, skeleton loading. Uses `within(container.querySelector('.filter-bar'))` to disambiguate filter buttons from meeting-card buttons that share status labels.
- ✅ Created `frontend/src/components/__tests__/MeetingUpload.test.jsx` (5 tests) — dropzone instructions, live record button, page title/subtitle, empty-queue message, supported-format hint. Mocks `../../api.uploadMeeting` so renders never trigger a real fetch.
- ✅ Created `frontend/src/components/__tests__/StatusBadge.test.jsx` (6 tests) — every status variant (queued/processing/complete/failed/unknown) + presence of the status-dot marker. Note: Stage 7's UI revision inlined the original "PipelineProgress" component into MeetingDetail; StatusBadge is now the canonical standalone status indicator.
- ✅ Verified: 16/16 frontend tests pass (`npm test` from `frontend/`)
- ✅ Production backend Dockerfile rewritten — multi-stage build: `builder` stage installs wheels into `/install` and pre-warms the Whisper `base` model into `/root/.cache/huggingface`; `runtime` stage only copies `/install`, the warmed cache, and source code into a slim Python 3.11 image. Uses `--only-binary=:all:` to avoid CPython 3.13 compile fallbacks. Installs libpq5 at runtime for psycopg's binary wheels.
- ✅ Created `frontend/Dockerfile` — multi-stage: `node:20-alpine` builds the Vite bundle, `nginx:alpine` serves the static assets; nginx config (`frontend/nginx.conf`) proxies `/api/` and `/ws/` to the backend service, sets WebSocket upgrade headers, and falls back to `/index.html` for SPA history routing
- ✅ Updated `docker-compose.yml` — added Postgres healthcheck (`pg_isready`), `depends_on: condition: service_healthy` on the backend, explicit env passthrough for `GROQ_API_KEY`/`GOOGLE_API_KEY`, frontend mapped to `5173:80` (nginx serves on 80). Removed obsolete `version: "3.9"` per Compose v2 schema.
- ✅ Created `docker-compose.prod.yml` — production override with `restart: unless-stopped` on every service, single-worker Uvicorn with `--proxy-headers --forwarded-allow-ips=*`
- ✅ Created `.dockerignore` — keeps `.venv`, `__pycache__`, `node_modules`, `dist/`, `.env`, `uploads/`, `data/`, tests, Agent docs, and design mockups out of every image build
- ✅ Added SQLite fallback in `backend/db/connection.py`:
  - `_is_sqlite_backend()` detects empty/`sqlite://` `DATABASE_URL` and selects SQLite automatically
  - `_translate_sql()` rewrites `%s → ?`, `SERIAL → INTEGER`, `TIMESTAMPTZ → TEXT`, `NOW() → CURRENT_TIMESTAMP`, `JSONB → TEXT` so the same query strings work in both backends
  - `_SqliteConnectionAdapter` exposes `.execute/.commit/.cursor/.executescript` with a row-dict cursor matching psycopg's surface; `_SqliteBatchCursor` provides `executemany` for bulk inserts
  - `json_param()` and `json_load()` helpers serialise/deserialise JSON columns appropriately for the active backend
  - `is_sqlite()` exposes the selected backend for callers that need to branch
- ✅ Updated `backend/db/queries.py` — `insert_summary` uses `json_param(topics)` and `get_meeting_insights` deserialises `summary["topics"]` via `json_load` so JSONB (Postgres) and TEXT (SQLite) both return native Python lists. SQL strings are unchanged — the translation layer keeps them backend-agnostic.
- ✅ Verified SQLite fallback end-to-end via smoke test: schema applies idempotently; create→update→insert across all 7 tables→read back→cascade delete all work; topics round-trip correctly as `['t1','t2']`
- ✅ HF Spaces deployment files:
  - YAML frontmatter (`title`, `emoji`, `sdk: docker`, `app_port: 8000`, license) at top of `README.md`
  - Root `Dockerfile` — three stages: `frontend` builds the Vite SPA, `backend-build` installs Python deps and pre-warms Whisper, `runtime` ships both behind one port; writable `/data` directory holds the SQLite DB and uploaded audio
  - `backend/hf_main.py` — extends `backend.main:app` with a static-file mount at `/` and a catch-all SPA fallback so `index.html` is served for unknown paths; uses `include_in_schema=False` to keep the catch-all out of OpenAPI
- ✅ Created `.github/workflows/ci.yml` — two parallel jobs:
  - `backend`: Python 3.11, services.postgres on host port 15432, ruff lint + pytest (excluding `manual_test_*.py`), env vars for `TEST_DATABASE_URL`/`DATABASE_URL`/dummy API keys
  - `frontend`: Node 20, `npm ci`, `npm test`, `npm run build` to catch SPA regressions
- ✅ Verified: `ruff check backend tests` passes cleanly (32 lint issues auto-fixed: unused imports, import sort order)
- ✅ Rewrote `README.md` — portfolio-grade with the 60/40 story, ASCII architecture diagram, agent-pipeline table, quick-start (Docker + bare-metal), API key sourcing, tech-stack table, project structure, HF Spaces deployment steps, build-process transparency, screenshots placeholder, license, author
- ✅ Updated `Agent/progress.md` and `Agent/implementations.md` with Stage 8 details and final architecture state

### Stage 7 — Frontend Implementation (2026-06-02)

- ✅ REVISED: Injected high-fidelity UI generated via Stitch MCP into `MeetingUpload`, `MeetingList`, and `MeetingDetail` components for fast frontend styling.
- ✅ Created `frontend/src/index.css` — complete design system foundation with all CSS custom properties from `Agent/design.md`
- ✅ All color tokens: void/surface/primary/secondary/text/status (queued, processing, complete, failed) with bg/border/glow variants
- ✅ All gradient tokens: aurora, void, failed-bloom, card-sheen
- ✅ All typography tokens: display, h1, h2, h3, body, body-medium, small, xs, mono with font-family Inter + JetBrains Mono
- ✅ All spacing tokens: 8px base unit (space-1 through space-10)
- ✅ All border-radius tokens: xs (4px) through full (9999px)
- ✅ All shadow tokens: none, sm, md, lg, glow-primary, glow-failed
- ✅ All transition presets: fast (180ms ease-out), medium (220ms ease-in-out), spring (280ms cubic-bezier)
- ✅ 8 keyframe animations: pulse-ring, glow-breathe, slide-up-reveal, progress-fill, warm-bloom, skeleton-shimmer, recording-pulse, accent-pulse, accept-flash, spin
- ✅ Global reset, base typography, focus/accessibility styles, scrollbar theming
- ✅ Utility classes: text-display through text-mono, skeleton, status-badge (all status variants), card structure, count-badge
- ✅ Created `frontend/src/api.js` — fetch-based REST client with `uploadMeeting()`, `fetchMeetings()`, `fetchMeeting()`, `deleteMeeting()`, `fetchTranscript()`
- ✅ Generic `request()` helper: base URL `/api`, error parsing with detail extraction, 204 No Content handling
- ✅ Created `frontend/src/hooks/useWebSocket.js` — custom hook for pipeline progress WebSocket
- ✅ Connects to `/ws/meetings/{meetingId}`, auto-reconnects with exponential backoff (max 5 attempts)
- ✅ Returns `{ events, currentStage, currentStatus, lastDetail, isConnected }`
- ✅ `onComplete` callback fires when `stage=complete, status=done` — triggers data re-fetch in MeetingDetail
- ✅ Cleans up WebSocket + reconnect timers on unmount — no memory leaks
- ✅ Created `frontend/src/components/MeetingUpload.jsx` + `MeetingUpload.css`
- ✅ Drag-and-drop dropzone with `onDragEnter/Over/Leave/Drop`, hidden file input, accepts .wav/.mp3/.m4a/.webm/.ogg/.flac
- ✅ Drag-over state: solid primary border, ghost tint, icon scale 1.08, glow shadow
- ✅ File accepted state: 300ms green border flash via CSS animation
- ✅ MediaRecorder API: `getUserMedia({audio:true})`, records `audio/webm;codecs=opus`
- ✅ Live waveform visualizer using Web Audio API AnalyserNode + canvas drawing
- ✅ Circular record button (56px): surface-2 → red with pulse ring animation when recording
- ✅ Upload queue: filename, file size, per-item status (uploading/done/error), progress bar, slide-up-reveal animation
- ✅ Title input field for meeting naming
- ✅ Aurora gradient glow positioned behind entire upload section via `::before` pseudo-element
- ✅ Created `frontend/src/components/PipelineProgress.jsx` + `PipelineProgress.css`
- ✅ 3-stage horizontal stepper: Transcribing (AudioLines) → Extracting (Brain) → Reviewing (ShieldCheck)
- ✅ `getStageState()` derives visual state (pending/active/complete/failed) per node from pipeline stage
- ✅ Step nodes: 36px circles with state-dependent styling — pulse-ring on active, Check icon on complete, X on failed
- ✅ Step track: 2px connecting line fills with primary color as stages complete
- ✅ Overall progress bar: 4px with luminous leading edge glow
- ✅ Detail text display below stepper
- ✅ ARIA: `role="group"`, `role="progressbar"` with aria-valuenow/min/max
- ✅ Responsive: vertical layout below 640px
- ✅ Created `frontend/src/components/MeetingList.jsx` + `MeetingList.css`
- ✅ Filter bar: 4 pill buttons (All, Processing, Complete, Failed) with status-coloured dots
- ✅ Processing filter matches: queued, transcribing, transcribed, extracting, reviewing
- ✅ Meeting cards: 3px left accent bar (status-coloured), title, formatted date (Intl.DateTimeFormat), status badge pill, ChevronRight
- ✅ Hover: translateY(-1px), shadow elevation, chevron slides right
- ✅ Click navigation to `/meetings/${id}` via react-router-dom
- ✅ Keyboard accessible: role="button", tabIndex, Enter/Space handlers
- ✅ Slide-up-reveal animation staggered 50ms per card
- ✅ Skeleton loading state: 4 shimmer cards
- ✅ Empty state: "No meetings yet" + subtitle
- ✅ Created `frontend/src/components/MeetingDetail.jsx` + `MeetingDetail.css`
- ✅ Header bar: back link (ArrowLeft), title (text-display), status badge, formatted date, border-bottom separator
- ✅ PipelineProgress integration: shown when meeting is processing, driven by WebSocket events
- ✅ WebSocket `onComplete` callback triggers `fetchMeeting()` re-fetch for final results
- ✅ SummaryPanel: Sparkles icon, summary text with paragraph splitting, topic tag pills (xs uppercase, primary-ghost bg)
- ✅ DecisionsPanel: Scale icon, count badge, decision items with 2px primary-muted left accent, context (opacity 0.7), timestamp (mono)
- ✅ ActionItemsPanel: ListChecks icon, count badge, circle checkbox (display-only), task/owner/due layout, "Unassigned" ghost italic fallback
- ✅ QuestionsPanel: HelpCircle icon, count badge, question text (italic), raised_by attribution, 3px left border callout style
- ✅ Atmospheric backgrounds: aurora (complete), failed-bloom (failed), glow-breathe (processing)
- ✅ 2-column grid (50/50) for Decisions + Action Items on desktop (>1024px), single column on mobile
- ✅ All panels: skeleton loading, empty states, slide-up-reveal entrance animations
- ✅ Updated `frontend/src/main.jsx` — BrowserRouter wrapper, index.css import
- ✅ Updated `frontend/src/App.jsx` + created `App.css` — routes (`/` dashboard, `/meetings/:id` detail), layout shell, aurora background
- ✅ Dashboard page: MeetingUpload + MeetingList composed together
- ✅ Top-level meeting list state: auto-fetches on mount + route change, optimistic prepend on upload
- ✅ App header: ◆ brand icon, "MeetingMind" logo, tagline
- ✅ Installed npm dependencies: 67 packages (react, react-dom, react-router-dom, lucide-react, vite, @vitejs/plugin-react)
- ✅ Verified: `vite build` succeeds with 0 errors in 2.06s
- ✅ Build output: index.html (0.69 KB), CSS bundle (34.34 KB), JS bundle (192.50 KB)

### Stage 6 — WebSocket Streaming (2026-06-02)


- ✅ Created `backend/core/event_bus.py` — in-memory pub/sub with `register()`, `unregister()`, `broadcast()`, `subscriber_count()`
- ✅ Event bus uses `threading.Lock` for thread-safe subscriber management
- ✅ `broadcast()` bridges sync→async via `asyncio.run_coroutine_threadsafe()` — safe to call from background task threads
- ✅ `_broadcast_async()` sends to all connected clients, catches per-connection errors, removes dead connections
- ✅ `_log_broadcast_errors()` callback on the Future to catch/log broadcast failures
- ✅ Created `backend/api/websocket.py` — `WS /ws/meetings/{meeting_id}` endpoint
- ✅ On connect: accepts, registers, sends initial status event based on current meeting status from DB
- ✅ `STATUS_TO_EVENT` dict maps all 7 meeting statuses to appropriate initial events
- ✅ Non-existent meeting returns `{"stage": "error", "status": "error", "detail": "Meeting not found"}`
- ✅ Graceful disconnect handling via `WebSocketDisconnect` exception + `finally: unregister()`
- ✅ Updated `backend/agents/pipeline.py` — added `on_event` callback parameter for per-agent progress
- ✅ `_run_all_extractors()` emits events: "Running Summarizer agent...", "Running Decision Extractor agent...", etc.
- ✅ `_run_review_with_rerun()` emits "Validating extractions..." and re-run events
- ✅ Updated `backend/workers/processor.py` — broadcasts events at every stage transition
- ✅ `_run_transcription()` broadcasts running/done events for transcription phase
- ✅ `_run_extraction_and_persist()` passes `on_event=lambda e: broadcast(meeting_id, e)` to pipeline
- ✅ `_build_completion_detail()` creates human-readable summary (e.g. "1 decision, 2 action items, 1 open question extracted")
- ✅ Error events broadcast on transcription/extraction failure with error detail
- ✅ Updated `backend/main.py` — includes WS router, `on_startup()` now async + binds event loop via `set_loop()`
- ✅ Created `tests/backend/manual_test_websocket.py` — 5-test suite using `websockets` + `httpx`
- ✅ Installed `websockets==16.0` for test client
- ✅ Verified: WS connect + initial status event for existing meeting
- ✅ Verified: Non-existent meeting returns error event
- ✅ Verified: Client disconnect doesn't crash server
- ✅ Verified: Multiple clients subscribe to same meeting (both receive initial events)
- ✅ Verified: Full pipeline streaming — 9 events received in order:
  - `transcribing/running` → `transcribing/running` (initial) → `transcribing/done`
  - `extracting/running` (Summarizer) → (Decision) → (Action-Item) → (Question Spotter)
  - `reviewing/running` (Validating)
  - `complete/done` with detail "1 decision, 2 action items, 1 open question extracted"
- ✅ Verified: Server logs show clean register/unregister/broadcast lifecycle
- ✅ Verified: Event bus bound to event loop on startup, all broadcasts bridge sync→async correctly

### Stage 5 — Reviewer Agent + Pipeline Orchestration (2026-06-02)

- ✅ Created `backend/agents/reviewer.py` — `run_reviewer()`: quality-gate agent that verifies grounding of all extraction outputs
- ✅ Reviewer SYSTEM_PROMPT includes explicit grounding instructions: check each item against the transcript, remove unsupported ones
- ✅ Reviewer output schema: `{summary, decisions, action_items, questions, confidence, rerun}`
- ✅ Reviewer `_validate()` normalises output, falls back to passthrough on invalid structure
- ✅ Reviewer `_passthrough()` returns extractions unchanged when the Reviewer itself fails (graceful degradation)
- ✅ Valid rerun categories: `decisions`, `actions`, `questions` (not summary — less structured)
- ✅ Updated `backend/agents/pipeline.py` — `run_extraction_pipeline()` replaces `run_extraction()`
- ✅ Pipeline runs 4 extractors sequentially → Reviewer → optional 1 re-run → second review
- ✅ `MAX_REVIEW_LOOPS = 1` — bounded re-run mechanism via `RERUN_DISPATCH` and `RERUN_KEY_MAP`
- ✅ Pipeline accepts `on_status` callback for real-time status updates ("extracting", "reviewing")
- ✅ Pipeline logs per-agent timing and total execution time
- ✅ Updated `backend/workers/processor.py` — replaced `_run_extraction_stub()` with `_run_extraction_and_persist()`
- ✅ Processor fetches transcript from DB, calls `run_extraction_pipeline()`, persists all results
- ✅ `_persist_results()` maps `approx_timestamp` → `approx_ts` for DB column compatibility
- ✅ Processor persists each insight category independently — partial failure preserves other results
- ✅ Status updates: transcribing → transcribed → extracting → reviewing → complete (or failed at any point)
- ✅ Created `tests/backend/manual_test_pipeline.py` — 4-test suite: reviewer standalone, full pipeline, vague transcript, DB persistence
- ✅ Updated `tests/backend/manual_test_agents.py` — pipeline test uses `run_extraction_pipeline()` instead of `run_extraction()`
- ✅ Verified: Reviewer correctly prunes hallucinated items (Kubernetes decision, Diana/CSS action, NoSQL question all removed)
- ✅ Verified: Full pipeline completes in ~4.8s (4 extractors ~3.4s + Reviewer ~1.4s)
- ✅ Verified: Groq 429 → Gemini 429 → backoff → Groq retry works (resilience confirmed)
- ✅ Verified: Pipeline results persist to PostgreSQL and read back correctly via `get_meeting_insights()`
- ✅ Verified: Status callback fires "extracting" and "reviewing" in correct order
- ✅ Verified: All module imports pass cleanly
- ✅ Verified: 8 structural acceptance checks pass (grounding prompt, rerun categories, bounded loop, timing, status callback, field mapping)

### Stage 4 — Extraction Agents (2026-06-02)

- ✅ Created `backend/core/llm.py` — `call_llm()` with Groq → Gemini → exponential-backoff retry
- ✅ `call_llm` uses httpx for direct API calls; logs provider, token count per call
- ✅ Groq 429 detected specifically to trigger Gemini failover; backoff 2^attempt seconds
- ✅ Created `parse_json_response()` — handles raw JSON, markdown code blocks, and embedded JSON
- ✅ Created `backend/agents/summarizer.py` — `run_summarizer()`: summary + topic tags
- ✅ Created `backend/agents/decision_extractor.py` — `run_decision_extractor()`: decisions w/ context
- ✅ Created `backend/agents/action_extractor.py` — `run_action_extractor()`: tasks w/ owner, due, timestamp
- ✅ Created `backend/agents/question_spotter.py` — `run_question_spotter()`: unresolved questions
- ✅ Created `backend/agents/pipeline.py` — `run_extraction()`: sequential orchestrator, all 4 agents
- ✅ `processor.py` left as stub — agents not wired into processing yet (Stage 5)
- ✅ Added `httpx>=0.27.0` to `backend/requirements.txt`
- ✅ Installed AgentScope 2.0.0 (with pre-built wheels for Windows)
- ✅ LLM prompts stored as module-level `SYSTEM_PROMPT` constants with 1-2 JSON examples each
- ✅ Each agent validates output against expected schema via `_validate()` function
- ✅ Each agent logs execution time in seconds
- ✅ Graceful failure: summarizer returns first 500 chars fallback; others return `[]`
- ✅ Action-item prompt enforces CRITICAL null rules for owner/due when not stated
- ✅ Agents output `approx_timestamp` (readable); Stage 5 will map to DB column `approx_ts`
- ✅ Pipeline catches per-agent failures — partial results preserved, never crashes full run
- ✅ Transcript truncation safety at 100K chars
- ✅ Verified: all module imports pass (llm, agents, pipeline, processor)
- ✅ Verified: JSON parser handles raw, markdown-wrapped, embedded, and edge-case formats (6 tests)
- ✅ Verified: `run_summarizer` returns 493-char summary, 4 topics on sample transcript
- ✅ Verified: `run_decision_extractor` returns 3 decisions (migration reorder, table order, PR review)
- ✅ Verified: `run_action_extractor` returns 3 items — unassigned task correctly has null owner/due
- ✅ Verified: `run_question_spotter` returns 2 open questions with correct raised_by
- ✅ Verified: Groq 429 triggers Gemini failover; exponential backoff retries succeed
- ✅ Verified: token counts logged (575-702 tokens per call)
- ✅ Verified: execution times logged (0.5s–3.8s per agent, 3.8s includes 2s backoff)
- ✅ Verified: full pipeline produces valid combined results
- ✅ Created `tests/backend/test_json_parse.py` — 6 test cases for JSON parser
- ✅ Created `tests/backend/manual_test_agents.py` — schema-validating end-to-end test

### Stage 3 — Whisper Transcription (2026-06-02)

- ✅ Created `backend/transcription/whisper_engine.py` — lazy singleton model loader, `transcribe_audio()` with VAD filter, timing logs
- ✅ Created `TranscriptionError` exception class for clear error reporting
- ✅ Updated `backend/workers/processor.py` — real transcription replaces stub; extraction stages remain stubbed
- ✅ Created `tests/backend/manual_test_transcription.py` — CLI test script with usage instructions
- ✅ Installed `faster-whisper==1.2.1` (CTranslate2 4.7.2, PyAV 17.0.1)
- ✅ Verified: model loads as singleton (base model, CPU, int8 quantisation)
- ✅ Verified: transcribe_audio() returns correct full_text and segments with start_s/end_s/text
- ✅ Verified: 26s speech clip produces 6 segments with accurate timestamps and perfect text
- ✅ Verified: POST /api/meetings triggers real transcription; transcript + segments stored in DB
- ✅ Verified: status moves queued → transcribing → transcribed → extracting → reviewing → complete
- ✅ Verified: corrupt audio file sets status to "failed" without crashing the server
- ✅ Verified: PyAV includes opus/vorbis/libopus/libvorbis codecs — webm from MediaRecorder works without ffmpeg conversion
- ✅ Verified: GET /api/meetings/{id}/transcript returns full transcript with segments after processing

### Stage 2 — Core Backend API (2026-06-02)

- ✅ Created `backend/core/config.py` — loads all env vars, exposes ALLOWED_EXTENSIONS, creates UPLOAD_DIR on import
- ✅ Rewrote `backend/main.py` — FastAPI app with CORS, 3 route modules, startup init_db(), global exception handler (no traceback leaks)
- ✅ Created `backend/api/health.py` — GET /api/health with real DB connection test
- ✅ Created `backend/api/meetings.py` — POST (multipart upload), GET list, GET detail, DELETE with audio file cleanup; 12 Pydantic models
- ✅ Created `backend/api/transcripts.py` — GET /api/meetings/{id}/transcript with segments
- ✅ Created `backend/workers/processor.py` — stub walks full state machine (queued→transcribing→transcribed→extracting→reviewing→complete)
- ✅ Added `python-multipart>=0.0.9` to `backend/requirements.txt`
- ✅ Verified: uvicorn starts without errors, all 6 routes register
- ✅ Verified: POST /api/meetings returns 201, saves file with UUID prefix, enqueues background task
- ✅ Verified: GET /api/meetings returns ordered list with count
- ✅ Verified: GET /api/meetings/{id} returns 404 for non-existent meetings
- ✅ Verified: DELETE /api/meetings/{id} removes meeting + audio file, returns 204
- ✅ Verified: GET /api/health returns {"status": "ok", "database": "connected"}
- ✅ Verified: CORS preflight returns Access-Control-Allow-Origin for configured frontend origin
- ✅ Verified: Uploading .txt file returns 400 with descriptive error message
- ✅ Verified: Background stub runs without blocking POST response, meeting reaches "complete" status

### Stage 1 — Database Foundation (2026-06-02)

- ✅ Created `backend/db/schema.sql` — all 7 tables with IF NOT EXISTS, foreign keys, ON DELETE CASCADE, and 8 indexes
- ✅ Created `backend/db/connection.py` — psycopg v3 ConnectionPool singleton, `get_conn()` context manager, `init_db()`, `check_connection()`, `close_pool()`
- ✅ Created `backend/db/queries.py` — 14 named functions, all parameterised with %s, dict_row results, bulk inserts via executemany
- ✅ Created `backend/db/migrate.py` — standalone script, clean pool shutdown
- ✅ Added `psycopg-pool>=3.1.0` to `backend/requirements.txt`
- ✅ Remapped Docker Postgres port to 15432 (local Postgres occupies 5432 and 5433)
- ✅ Updated `.env` and `.env.example` with port 15432
- ✅ Verified: migration runs idempotently (ran twice, no errors)
- ✅ Verified: all 7 tables exist with correct columns
- ✅ Verified: all 14 query functions pass integration test (create, read, list, update, delete+cascade, bulk inserts, joins)

### Stage 0 — Agent Scaffolding (2026-06-02)

- ✅ Created `backend/` directory with sub-packages: `api/`, `agents/`, `transcription/`, `db/`, `core/`, `workers/`
- ✅ All `__init__.py` files have module-level docstrings explaining their purpose
- ✅ Created `backend/main.py` placeholder with docstring
- ✅ Created `backend/requirements.txt` with pinned minimum versions
- ✅ Created `backend/Dockerfile` for containerised backend
- ✅ Created `frontend/` directory with `src/components/`, `src/hooks/`, `public/`
- ✅ Created `frontend/src/api.js`, `App.jsx`, `main.jsx` placeholders
- ✅ Created `frontend/index.html`, `vite.config.js`, `package.json`
- ✅ Created `tests/backend/` and `tests/frontend/` directories
- ✅ Created `docker-compose.yml` with postgres, backend, and frontend services
- ✅ Created `.env.example` with all required environment variables
- ✅ Created `.gitignore` (includes `.env`, `__pycache__/`, `node_modules/`, `uploads/`, `.qdrant_storage/`, `*.pyc`, `dist/`, `.venv/`)
- ✅ Created `README.md` with quick-start instructions
- ✅ Created `LICENSE` (MIT)
- ✅ `Agent/` folder contains all 4 seed files: `rules.md`, `context.md`, `implementations.md`, `progress.md`
- ✅ Created Python virtual environment at `.venv/` (dependencies not installed yet)
- ✅ Git repository initialized with first commit

---

## Bug Log

| ID | Description | Found In | Status | Resolved In |
|----|-------------|----------|--------|-------------|
| 1 | Local Postgres on PID 6376 occupies ports 5432 AND 5433, blocking Docker port mapping | Stage 1 | Resolved | Stage 1 — remapped to port 15432 |
| 2 | psycopg_pool not included in psycopg[binary] — separate package | Stage 1 | Resolved | Stage 1 — added psycopg-pool to requirements.txt |
| 3 | migrate.py pool threads hang on exit without explicit close_pool() | Stage 1 | Resolved | Stage 1 — added close_pool() call |
| 4 | Groq free-tier 429 rate limits hit during rapid sequential agent calls | Stage 4 | Resolved | Stage 4 — `call_llm` detects 429, falls to Gemini, retries with 2^n backoff |
| 5 | Gemini also 429'd during Groq-triggered failover (both providers rate-limited simultaneously) | Stage 4 | Resolved | Stage 4 — exponential backoff waits, Groq succeeds on retry |
| 6 | AgentScope 1.x `pip install` fails on Windows — Rust build dependency (puccinialin/maturin) | Stage 4 | Resolved | Stage 4 — `--only-binary :all:` installs AgentScope 2.0.0 from pre-built wheels |
| 7 | Both Groq and Gemini 429 during Reviewer call (5 LLM calls in rapid succession) | Stage 5 | Resolved | Stage 5 — existing backoff mechanism handles it; Groq succeeds on attempt 2 after 2s wait |
| 8 | `on_startup` changed from sync to async to access `asyncio.get_running_loop()` for event bus binding | Stage 6 | Resolved | Stage 6 — FastAPI supports both sync and async event handlers; no regressions |
| 9 | `parse_json_response` returned the inner object instead of the outer array when input was `'Result: [{"a": 1}]'` because the `{`-pair was tried before the `[`-pair | Stage 4 (latent) | Resolved | Stage 8 — refactored to try BOTH bracket pairs, pick the candidate that starts earliest in the string; covered by `test_embedded_array_with_surrounding_prose` and `test_embedded_object_with_surrounding_prose` |
| 10 | pytest could not import `backend.*` from tests because `tests/backend/__init__.py` made it a package without a project-level config setting `pythonpath` | Stage 8 | Resolved | Stage 8 — created `pyproject.toml` with `[tool.pytest.ini_options]` `pythonpath = ["."]` and `import-mode=importlib`; also hardened root `conftest.py` to eagerly import `backend.db.connection` so the failure is loud and early |
| 12 | Live recordings from Safari/iOS rejected — MediaRecorder emits audio/mp4 but .mp4 was not an allowed extension (backend + frontend) | Maintenance (2026-06-10) | Resolved | Added .mp4 to ALLOWED_EXTENSIONS / ACCEPTED_EXTS / input accept; regression test added |
| 13 | MAX_FILE_SIZE_MB existed in config but was never enforced; dropzone claimed 500MB | Maintenance (2026-06-10) | Resolved | Server returns 413 over 100 MB; client-side queue guard + corrected hint |
| 11 | HF Spaces Docker build failed with `Cannot find module @rollup/rollup-linux-x64-musl` — npm bug #4828: `package-lock.json` generated on Windows pins `@rollup/rollup-win32-x64-msvc`, the Alpine container needs the linux-musl binary, and `npm ci` won't fetch optional deps that aren't already in the lockfile | Stage 8 (post-deploy) | Resolved | Stage 8 — switched both `frontend/Dockerfile` and the root `Dockerfile` from `node:20-alpine` to `node:20-slim` (Debian/glibc) and replaced `npm ci` with `rm -f package-lock.json && npm install --include=optional`. CI workflow updated for the same workaround. Verified locally: `npm run build` succeeds in 1.62s and all 16 frontend tests still pass after lockfile regeneration. |

## Assumptions Made

| Assumption | Stage | Risk Level |
|------------|-------|------------|
| Whisper base model is fast enough for demo-length audio (~5 min) on i5 CPU | 0 | Medium |
| AgentScope's ReActAgent supports custom structured-output JSON schemas | 0 | Medium |
| psycopg v3 ConnectionPool is sufficient for single-user concurrency | 0 | Low |
| MediaRecorder API output (webm/opus) is directly compatible with faster-whisper | 0 | Medium |
| Groq free tier will not hit 14,400 req/day limit during development | 0 | Low |
| HF Spaces Docker can run PostgreSQL within the 16 GB memory limit | 0 | Medium |
| Frontend Dockerfile will be added in a later stage (currently only vite dev server) | 0 | Low |
| Connection pool size min=2, max=10 is suitable for single-user dev workload | 1 | Low |
| Docker Postgres mapped to host port 15432 to avoid conflict with local Postgres | 1 | Low |
| pool.connection() timeout left at psycopg default (30s) — sufficient for dev | 1 | Low |
| Accepted audio formats: .wav, .mp3, .m4a, .webm, .ogg, .flac — covers browser MediaRecorder output and common formats | 2 | Low |
| Max upload file size set to 100 MB (config constant, not yet enforced at upload time) | 2 | Low |
| File upload uses uuid4 prefix for collision avoidance — original filename preserved after prefix | 2 | Low |
| Background processor stub uses time.sleep() (blocking) — acceptable since BackgroundTasks runs in a thread pool | 2 | Low |
| create_meeting() returns status "queued" (default from DB), then route explicitly sets "queued" again — harmless idempotent call | 2 | Low |
| faster-whisper base model (~140MB) downloads from HF Hub on first use; no HF_TOKEN set (unauthenticated, rate-limited) | 3 | Low |
| PyAV 17.0.1 bundles ffmpeg with opus/vorbis support — no system ffmpeg needed for webm | 3 | Low |
| VAD filter enabled in transcription to skip silence — may aggressively trim short pauses | 3 | Low |
| beam_size=5 used for transcription quality — slightly slower but more accurate on CPU | 3 | Low |
| HF Hub symlink warning on Windows (no developer mode) — caching still works, just uses more disk | 3 | Low |
| AgentScope 2.0 installed; `call_llm()` uses httpx for sync calls instead of async Agent class — avoids event-loop complexity in background tasks | 4 | Low |
| Groq free tier 14,400 req/day; 4 agents per meeting = 3,600 meetings/day capacity | 4 | Low |
| Transcript truncation at 100K chars (~25K tokens) leaves headroom for Groq's 128K context window | 4 | Low |
| Agents output `approx_timestamp` (readable name); Stage 5 must map to DB column `approx_ts` when wiring processor | 4 | Low |
| temperature=0.0 for deterministic extraction; may need tuning if outputs are too rigid on varied transcripts | 4 | Low |
| Gemini API key passed via `x-goog-api-key` header (not query param) for security | 4 | Low |
| Reviewer does not re-run the Summarizer — only decisions, actions, questions are eligible for re-run | 5 | Low |
| Reviewer confidence threshold is LLM-judged (no numeric threshold) — the prompt describes high/medium/low qualitatively | 5 | Low |
| approx_timestamp → approx_ts mapping done in processor's `_persist_results()`, not in the agents themselves | 5 | Low |
| Pipeline uses 5 sequential LLM calls per meeting (4 extractors + 1 reviewer), or 7 if a re-run occurs | 5 | Low |
| Reviewer receives full transcript + all extractions in one prompt — may hit context limits on very long transcripts with many items | 5 | Medium |
| Event bus uses in-memory dict — no persistence; events are lost if no client is connected at the time of broadcast | 6 | Low |
| `threading.Lock` briefly blocks the async event loop during register/unregister — microsecond-scale dict ops, acceptable for single-user | 6 | Low |
| `run_coroutine_threadsafe` returns a Future whose errors are only logged, not awaited — broadcast is fire-and-forget | 6 | Low |
| WebSocket test client uses `websockets` library (dev dependency) — not needed in production | 6 | Low |
| Late-joining clients get current DB status as initial event, but miss historical events — no event replay buffer | 6 | Low |
| SQLite fallback runs RETURNING clauses (SQLite ≥3.35); production Python ships with 3.49+, so this is safe everywhere we deploy | 8 | Low |
| Whisper model is pre-warmed into the Docker image at build time — adds ~140 MB to the image but eliminates first-request stall and HF Hub dependency at runtime | 8 | Low |
| HF Spaces single-container image uses SQLite at `/data/meetingmind.db` for the demo deploy; multi-user production would need an external Postgres | 8 | Medium |
| Frontend builds (Docker + CI) regenerate the lockfile and run `npm install --include=optional` instead of `npm ci` — avoids npm bug #4828 where lockfile-pinned Rollup native binaries are wrong for the build platform. Trade-off: build deps are not byte-for-byte deterministic, but the `package.json` version pins bound the variance to patch versions | 8 | Low |
| Whisper model download is the slowest step of the Docker build (~2 min on first build); subsequent builds reuse the cached layer | 8 | Low |
| `tests/backend/test_acceptance.py` has interleaved `import` statements between assertions; ruff E402 is intentionally ignored for that file only | 8 | Low |

## Stretch goals / remaining TODOs

| Item | Why deferred |
|------|--------------|
| Real event replay buffer for WebSocket — currently late joiners only see current status, not historical events | Out of scope for single-user demo; would need persistent event store |
| Multi-user auth (session cookies + per-user uploads) | Single-user constraint of free-tier infrastructure |
| Streaming transcription (partial transcripts during recording) | faster-whisper would need integration with `iter_text` / streaming mode |
| Local Ollama as a third LLM fallback | Listed in tech stack but not implemented; users can run Ollama and the existing `_call_*` wrapper pattern extends naturally |
| Screenshots / demo GIF in README | Will land after first HF Spaces deploy is live |
| End-to-end Cypress/Playwright tests for the full upload→complete flow | Covered indirectly by the manual_test_* scripts; not added to CI to keep the pipeline fast |

---
*Updated automatically at the end of every agent session.*
