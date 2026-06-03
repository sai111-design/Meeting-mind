/**
 * Adapters that translate backend API shapes into the structures the
 * mockup-derived UI components expect (uiStatus, activeStage, results, etc.).
 */

import {
  PROCESSING_BACKEND_STATUSES,
  STAGE_INDEX_BY_STATUS,
  PROGRESS_BY_STATUS,
} from './constants';

export function toUiStatus(backendStatus) {
  if (backendStatus === 'complete') return 'complete';
  if (backendStatus === 'failed') return 'failed';
  if (backendStatus === 'queued') return 'queued';
  if (PROCESSING_BACKEND_STATUSES.has(backendStatus)) return 'processing';
  return 'queued';
}

function formatTimestamp(seconds) {
  if (seconds == null || Number.isNaN(seconds)) return null;
  const total = Math.floor(seconds);
  const m = String(Math.floor(total / 60)).padStart(2, '0');
  const s = String(total % 60).padStart(2, '0');
  return `${m}:${s}`;
}

function formatDateTime(iso) {
  if (!iso) return { date: '—', time: '' };
  const d = new Date(iso);
  return {
    date: new Intl.DateTimeFormat('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    }).format(d),
    time: new Intl.DateTimeFormat('en-US', {
      hour: 'numeric',
      minute: '2-digit',
    }).format(d),
  };
}

function durationFromSegments(segments) {
  if (!segments || segments.length === 0) return null;
  const last = segments[segments.length - 1];
  const total = Math.round(last.end_s ?? 0);
  if (total <= 0) return null;
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  return mins > 0 ? `${mins}m ${String(secs).padStart(2, '0')}s` : `${secs}s`;
}

function splitSummary(text) {
  if (!text) return null;
  return text
    .split(/\n\n+|\n/)
    .map((p) => p.trim())
    .filter(Boolean);
}

/**
 * Map a meeting list item (lightweight) into the UI card shape.
 */
export function adaptMeetingSummary(api) {
  const uiStatus = toUiStatus(api.status);
  const { date, time } = formatDateTime(api.created_at);
  return {
    id: api.id,
    title: api.title,
    rawStatus: api.status,
    status: uiStatus,
    date,
    time,
    duration: null,
    activeStage: STAGE_INDEX_BY_STATUS[api.status] ?? 0,
    progress: PROGRESS_BY_STATUS[api.status] ?? 0,
    failedStage: api.status === 'failed' ? (STAGE_INDEX_BY_STATUS[api.status] ?? 0) : null,
  };
}

/**
 * Map a full meeting detail payload into the UI shape the MeetingDetail
 * component expects (results.summary[], decisions[], actions[], etc.).
 */
export function adaptMeetingDetail(api) {
  const uiStatus = toUiStatus(api.status);
  const { date, time } = formatDateTime(api.created_at);

  const transcript = (api.segments || []).map((seg) => ({
    ts: formatTimestamp(seg.start_s) || '00:00',
    speaker: seg.speaker || '',
    line: seg.text,
  }));

  const decisions = (api.decisions || []).map((d) => ({
    id: d.id,
    decision: d.decision,
    context: d.context,
    ts: d.approx_ts || null,
  }));

  const actions = (api.action_items || []).map((a) => ({
    id: a.id,
    task: a.task,
    owner: a.owner,
    due: a.due,
    ts: a.approx_ts || null,
    done: Boolean(a.done),
  }));

  const questions = (api.questions || []).map((q) => ({
    id: q.id,
    question: q.question,
    by: q.raised_by,
  }));

  const summaryParagraphs = api.summary ? splitSummary(api.summary.summary) : null;
  const topics = api.summary && api.summary.topics ? api.summary.topics : null;

  const hasResults =
    summaryParagraphs ||
    decisions.length > 0 ||
    actions.length > 0 ||
    questions.length > 0 ||
    transcript.length > 0;

  const results = hasResults
    ? {
        summary: summaryParagraphs,
        topics: topics && topics.length ? topics : null,
        decisions: decisions.length ? decisions : null,
        actions: actions.length ? actions : null,
        questions: questions.length ? questions : null,
        transcript: transcript.length ? transcript : null,
      }
    : null;

  return {
    id: api.id,
    title: api.title,
    rawStatus: api.status,
    status: uiStatus,
    date,
    time,
    duration: durationFromSegments(api.segments),
    activeStage: STAGE_INDEX_BY_STATUS[api.status] ?? 0,
    progress: PROGRESS_BY_STATUS[api.status] ?? 0,
    failedStage: api.status === 'failed' ? (STAGE_INDEX_BY_STATUS[api.status] ?? 0) : null,
    failReason:
      api.status === 'failed'
        ? (api.fail_reason
            || 'The pipeline stopped before completing all stages. Partial results below were retained.')
        : null,
    eta: uiStatus === 'processing' ? 'Working…' : null,
    completedIn: uiStatus === 'complete' ? null : null,
    results,
  };
}
