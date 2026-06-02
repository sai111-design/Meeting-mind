# Project Rules — MeetingMind

## Code Conventions

### Python (Backend + AI Core)
- Python 3.11+; follow PEP 8 strictly
- Type hints on all function signatures (params + return)
- Use `logging` module everywhere — never `print()` in production code
- Docstrings on every public function and class (Google style)
- f-strings for formatting; never `%` or `.format()`

### JavaScript (Frontend)
- Plain JavaScript — NO TypeScript (explicit project decision for build speed)
- React functional components with hooks only — no class components
- File naming: `PascalCase.jsx` for components, `camelCase.js` for utilities
- CSS: hand-written per-component CSS files — no CSS-in-JS, no Tailwind, no component library
- Named exports preferred; default export only for page-level components

### General
- Meaningful variable/function names — no single-letter vars except loop indices
- Comment "why", not "what" — code should be self-documenting for "what"

## Architecture Rules

### Backend (FastAPI)
- All API routes in `api/` directory, grouped by resource (meetings, transcripts, etc.)
- Pydantic models for ALL request/response schemas — no raw dicts crossing API boundaries
- Background tasks via FastAPI's `BackgroundTasks` — no Celery, no external queue
- All database access through a dedicated `db/` module — never raw SQL in route handlers
- CORS configured explicitly for the frontend origin

### Database (PostgreSQL + Raw SQL)
- **ALL SQL is hand-written, parameterised via psycopg** — NO ORM (no SQLAlchemy, no Tortoise, no Prisma)
- Every query uses `%s` parameterised placeholders — NEVER string interpolation/f-strings in SQL
- Connection pooling via psycopg's `ConnectionPool`
- Schema defined in `db/schema.sql`; a Python migration runner applies it idempotently

### Frontend (React + Vite)
- **No UI wrapper libraries** — no Streamlit, no Gradio, no Retool, no Refine
- Stitch MCP (Antigravity IDE) used for visual design scaffolding ONLY — all shipped React code is hand-written
- State management: React hooks only (useState, useEffect, useReducer, useContext) — no Redux, no Zustand
- API calls through a centralised `api.js` client module
- WebSocket through a custom `useWebSocket` hook

### AI Core (AgentScope + Whisper)
- AgentScope agents isolated in `agents/` directory — one file per agent
- Each agent returns structured JSON matching a documented schema
- Whisper runs in a dedicated `transcription/` module — never called from route handlers
- LLM prompts stored as module-level constants, not inline strings
- All LLM calls go through a fallback wrapper (Groq → Gemini → local Ollama)

## Do NOT
- Do NOT install any ORM — raw SQL is a deliberate, non-negotiable project requirement
- Do NOT add Streamlit, Gradio, or any UI wrapper — the React frontend IS the interface
- Do NOT send full audio or full transcripts to cloud LLMs — only extracted text snippets
- Do NOT use `os.system()` or `subprocess` for anything the Python stdlib can do
- Do NOT commit `.env` files, API keys, or audio files to version control
- Do NOT add features not specified in the PRD without logging them as scope decisions
- Do NOT use `localStorage` or `sessionStorage` for anything other than UI preferences
- Do NOT hard-code file paths — use config / environment variables

## Dependencies Policy
- Backend: only packages listed in the PRD's dependency manifest — ask before adding anything new
- Frontend: React + Vite + react-dom only — no additional UI libraries unless explicitly approved
- Dev: pytest, React Testing Library, and ESLint are pre-approved

## Testing Rules
- Backend: pytest with fixtures; test API routes, DB queries, and agent output parsing
- Frontend: React Testing Library for component tests; manual testing for WebSocket flows
- Every stage must not break tests from prior stages — run full suite before marking done
- Agent outputs tested with fixture transcripts (no live LLM calls in CI)

## Environment Variables (Required)
| Variable | Purpose |
|----------|---------|
| `GROQ_API_KEY` | Primary LLM provider |
| `GOOGLE_API_KEY` | Gemini fallback LLM |
| `DATABASE_URL` | PostgreSQL connection string |
| `WHISPER_MODEL` | Whisper model size (default: `base`) |
| `CORS_ORIGIN` | Frontend URL for CORS |

---
*This file is read at the start of every agent session. Do not delete.*
