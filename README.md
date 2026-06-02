---
title: Meeting Mind
emoji: 📉
colorFrom: indigo
colorTo: gray
sdk: docker
pinned: false
license: mit
---

# MeetingMind

Local-first meeting intelligence — transcribes audio on-device with Whisper and extracts decisions, action items, open questions, and summaries via a multi-agent AI pipeline (AgentScope), served through a React + FastAPI full-stack application.

## Quick Start

1. Copy `.env.example` to `.env` and fill in your API keys.
2. Start services: `docker compose up`
3. Open `http://localhost:5173` in your browser.

## Tech Stack

- **Backend:** FastAPI, psycopg (raw SQL), PostgreSQL
- **AI Core:** faster-whisper (CPU), AgentScope, Groq / Gemini
- **Frontend:** React (plain JS), Vite
- **Infrastructure:** Docker Compose

## License

MIT
