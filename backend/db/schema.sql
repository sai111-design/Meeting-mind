-- MeetingMind database schema — 7 tables, all idempotent

CREATE TABLE IF NOT EXISTS meetings (
    id            SERIAL PRIMARY KEY,
    title         TEXT NOT NULL DEFAULT 'Untitled Meeting',
    audio_path    TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'queued',
    fail_reason   TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS transcripts (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    full_text     TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS transcript_segments (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    start_s       REAL NOT NULL,
    end_s         REAL NOT NULL,
    text          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS summaries (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    summary       TEXT NOT NULL,
    topics        JSONB NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS decisions (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    decision      TEXT NOT NULL,
    context       TEXT,
    approx_ts     TEXT
);

CREATE TABLE IF NOT EXISTS action_items (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    task          TEXT NOT NULL,
    owner         TEXT,
    due           TEXT,
    approx_ts     TEXT,
    done          BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS questions (
    id            SERIAL PRIMARY KEY,
    meeting_id    INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    question      TEXT NOT NULL,
    raised_by     TEXT
);

-- Indexes for common lookups (IF NOT EXISTS requires PostgreSQL 9.5+)
CREATE INDEX IF NOT EXISTS idx_transcripts_meeting ON transcripts(meeting_id);
CREATE INDEX IF NOT EXISTS idx_segments_meeting ON transcript_segments(meeting_id);
CREATE INDEX IF NOT EXISTS idx_summaries_meeting ON summaries(meeting_id);
CREATE INDEX IF NOT EXISTS idx_decisions_meeting ON decisions(meeting_id);
CREATE INDEX IF NOT EXISTS idx_actions_meeting ON action_items(meeting_id);
CREATE INDEX IF NOT EXISTS idx_questions_meeting ON questions(meeting_id);
CREATE INDEX IF NOT EXISTS idx_meetings_status ON meetings(status);
CREATE INDEX IF NOT EXISTS idx_meetings_created ON meetings(created_at DESC);
