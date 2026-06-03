/**
 * MeetingDetail — state-aware view with pipeline stepper, brief panels,
 * and transcript tab. Real fetchMeeting + WebSocket integration.
 */

import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { fetchMeeting, updateActionItemDone } from '../api';
import { useWebSocket } from '../hooks/useWebSocket';
import { adaptMeetingDetail } from '../lib/adapters';
import { PIPELINE_STAGES } from '../lib/constants';
import Icons from '../lib/icons';
import Atmosphere from './Atmosphere';
import Panel from './Panel';
import SkeletonStack from './SkeletonStack';
import StatusBadge from './StatusBadge';

const PROCESSING_BACKEND = new Set([
  'queued',
  'transcribing',
  'transcribed',
  'extracting',
  'reviewing',
]);

/* ─────────────────────────────────────────────────────────────
   Pipeline stepper (processing / queued)
   ───────────────────────────────────────────────────────────── */
function PipelineStepper({ meeting }) {
  const stages = PIPELINE_STAGES;

  const stageStatus = (i) => {
    if (meeting.failedStage != null) {
      if (i < meeting.failedStage) return 'done';
      if (i === meeting.failedStage) return 'failed';
      return 'pending';
    }
    if (i < meeting.activeStage) return 'done';
    if (i === meeting.activeStage && meeting.status === 'processing') return 'active';
    return 'pending';
  };

  return (
    <div className="pipeline">
      <div className="pipeline-track">
        {stages.map((stage, i) => {
          const st = stageStatus(i);
          return (
            <div key={stage} style={{ display: 'contents' }}>
              <div className="pipeline-step">
                <div className={`pipe-node ${st}`}>
                  {st === 'done' ? <Icons.Check size={16} /> :
                   st === 'failed' ? <Icons.X size={16} /> :
                   st === 'active' ? (
                     <span style={{
                       width: 8, height: 8, borderRadius: 99,
                       background: 'hsl(228, 30%, 8%)',
                     }} />
                   ) : (
                     <span style={{
                       width: 6, height: 6, borderRadius: 99,
                       background: 'currentColor',
                     }} />
                   )}
                </div>
                <span className={'pipe-label' + (st !== 'pending' ? ' lit' : '')}>
                  {stage}
                </span>
              </div>
              {i < stages.length - 1 ? (
                <div
                  className={
                    'pipeline-seg ' +
                    (stageStatus(i) === 'done' ? 'done' :
                     stageStatus(i) === 'active' ? 'active' : '')
                  }
                />
              ) : null}
            </div>
          );
        })}
      </div>

      {meeting.status === 'processing' ? (
        <div className="overall-progress">
          <div className="overall-track">
            <div className="overall-fill" style={{ width: `${meeting.progress}%` }} />
          </div>
          <div className="overall-foot">
            <span className="overall-pct">
              {Math.round(meeting.progress)}% · {PIPELINE_STAGES[meeting.activeStage] || ''}
            </span>
            <span className="overall-eta">{meeting.eta || ''}</span>
          </div>
        </div>
      ) : meeting.status === 'queued' ? (
        <div className="overall-progress">
          <div className="overall-track">
            <div className="overall-fill" style={{ width: '0%' }} />
          </div>
          <div className="overall-foot">
            <span className="overall-pct">Queued</span>
            <span className="overall-eta">Waiting to start</span>
          </div>
        </div>
      ) : null}
    </div>
  );
}

function PipelineComplete({ meeting }) {
  return (
    <div className="pipeline-complete">
      <div className="pc-stages">
        {PIPELINE_STAGES.map((s) => (
          <span className="pc-chip" key={s}>
            <span className="pc-tick"><Icons.Check size={10} /></span>
            {s}
          </span>
        ))}
      </div>
      {meeting.completedIn ? (
        <span className="pc-time">Completed in {meeting.completedIn}</span>
      ) : (
        <span className="pc-time">All stages complete</span>
      )}
    </div>
  );
}

/* ─────────────────────────────────────────────────────────────
   Section renderer helpers
   ───────────────────────────────────────────────────────────── */
function pendingNote(status) {
  if (status === 'failed') return <p className="panel-empty">Not extracted — the pipeline stopped before this stage.</p>;
  if (status === 'queued') return <p className="panel-empty">Waiting in queue.</p>;
  return null;
}

function SummaryPanel({ meeting }) {
  const r = meeting.results;
  return (
    <Panel icon={<Icons.Diamond size={14} />} title="Summary">
      {r && r.summary ? (
        <div className="summary-text">
          {r.summary.map((p, i) => <p key={i}>{p}</p>)}
          {r.topics ? (
            <div className="topic-tags">
              {r.topics.map((t) => <span className="topic-tag" key={t}>{t}</span>)}
            </div>
          ) : null}
        </div>
      ) : meeting.status === 'processing' ? <SkeletonStack rows={3} /> : pendingNote(meeting.status)}
    </Panel>
  );
}

function DecisionsPanel({ meeting }) {
  const list = meeting.results && meeting.results.decisions;
  return (
    <Panel
      icon={<Icons.Gavel size={16} />}
      title="Decisions"
      count={list ? list.length : null}
    >
      {list ? (
        <div className="decision-list">
          {list.map((d, i) => (
            <div className="decision-item" key={d.id ?? i}>
              <p className="decision-text">{d.decision}</p>
              <div className="decision-foot">
                {d.context ? <p className="decision-context">{d.context}</p> : <span />}
                {d.ts ? <span className="decision-ts">{d.ts}</span> : null}
              </div>
            </div>
          ))}
        </div>
      ) : meeting.status === 'processing' ? <SkeletonStack rows={4} /> : pendingNote(meeting.status)}
    </Panel>
  );
}

function ActionsPanel({ meeting, onToggleAction }) {
  const list = meeting.results && meeting.results.actions;
  return (
    <Panel
      icon={<Icons.ListChecks size={16} />}
      title="Action Items"
      count={list ? list.length : null}
    >
      {list ? (
        <div className="action-list">
          {list.map((a, i) => {
            const canToggle = a.id != null && onToggleAction;
            return (
              <div
                className={'action-item' + (a.done ? ' done' : '')}
                key={a.id ?? i}
              >
                <button
                  type="button"
                  className={'action-check' + (a.done ? ' checked' : '')}
                  onClick={() => canToggle && onToggleAction(a.id, !a.done)}
                  disabled={!canToggle}
                  aria-pressed={Boolean(a.done)}
                  aria-label={a.done ? `Mark "${a.task}" as not done` : `Mark "${a.task}" as done`}
                  title={a.done ? 'Mark as not done' : 'Mark as done'}
                >
                  {a.done ? <Icons.Check size={12} /> : null}
                </button>
                <div className="action-main">
                  <p className="action-task">{a.task}</p>
                  {a.ts ? <span className="action-ts">{a.ts}</span> : null}
                </div>
                <div className="action-side">
                  <span className={'action-owner' + (a.owner ? '' : ' unassigned')}>
                    {a.owner || 'Unassigned'}
                  </span>
                  <span className="action-due">{a.due || '—'}</span>
                </div>
              </div>
            );
          })}
        </div>
      ) : meeting.status === 'processing' ? <SkeletonStack rows={3} /> : pendingNote(meeting.status)}
    </Panel>
  );
}

function QuestionsPanel({ meeting }) {
  const list = meeting.results && meeting.results.questions;
  return (
    <Panel
      icon={<Icons.Question size={16} />}
      title="Open Questions"
      count={list ? list.length : null}
      callout
    >
      {list ? (
        <div className="question-list">
          {list.map((q, i) => (
            <div className="question-item" key={q.id ?? i}>
              <span className="q-mark"><Icons.Question size={18} /></span>
              <div>
                <p className="q-text">"{q.question}"</p>
                {q.by ? <p className="q-by">— raised by {q.by}</p> : null}
              </div>
            </div>
          ))}
        </div>
      ) : meeting.status === 'processing' ? <SkeletonStack rows={2} /> : pendingNote(meeting.status)}
    </Panel>
  );
}

function TranscriptPanel({ meeting }) {
  const list = meeting.results && meeting.results.transcript;
  return (
    <Panel icon={<Icons.Transcript size={16} />} title="Transcript" className="transcript-panel">
      {list ? (
        <div>
          {list.map((seg, i) => (
            <div className="transcript-row" key={i}>
              <span className="transcript-ts">{seg.ts}</span>
              <div className="transcript-block">
                {seg.speaker ? <p className="speaker">{seg.speaker}</p> : null}
                <p className="line">{seg.line}</p>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div style={{ padding: 'var(--space-5)' }}>
          {meeting.status === 'processing' || meeting.status === 'queued' ? (
            <SkeletonStack rows={5} />
          ) : (
            <p className="panel-empty">Transcript unavailable.</p>
          )}
        </div>
      )}
    </Panel>
  );
}

/* ─────────────────────────────────────────────────────────────
   Main view
   ───────────────────────────────────────────────────────────── */
export default function MeetingDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [meeting, setMeeting] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [tab, setTab] = useState('brief');

  const loadMeeting = useCallback(async () => {
    try {
      setLoading(true);
      const data = await fetchMeeting(id);
      setMeeting(adaptMeetingDetail(data));
      setError(null);
    } catch (err) {
      setError(err.message || 'Failed to load meeting');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => { loadMeeting(); }, [loadMeeting]);

  const toggleAction = useCallback(
    async (actionId, nextDone) => {
      /* Optimistic flip — revert on failure. */
      setMeeting((prev) => {
        if (!prev || !prev.results || !prev.results.actions) return prev;
        return {
          ...prev,
          results: {
            ...prev.results,
            actions: prev.results.actions.map((a) =>
              a.id === actionId ? { ...a, done: nextDone } : a,
            ),
          },
        };
      });
      try {
        await updateActionItemDone(id, actionId, nextDone);
      } catch (err) {
        console.error('Failed to update action item:', err);
        setMeeting((prev) => {
          if (!prev || !prev.results || !prev.results.actions) return prev;
          return {
            ...prev,
            results: {
              ...prev.results,
              actions: prev.results.actions.map((a) =>
                a.id === actionId ? { ...a, done: !nextDone } : a,
              ),
            },
          };
        });
      }
    },
    [id],
  );

  const isProcessing = meeting && PROCESSING_BACKEND.has(meeting.rawStatus);

  useWebSocket(isProcessing ? Number(id) : null, { onComplete: loadMeeting });

  /* Loading skeleton */
  if (loading) {
    return (
      <main className="page">
        <div className="detail-header">
          <div className="skeleton" style={{ width: 120, height: 12, marginBottom: 16 }} />
          <div className="skeleton" style={{ width: '60%', height: 28, marginBottom: 10 }} />
          <div className="skeleton" style={{ width: '30%', height: 12 }} />
        </div>
        <div className="pipeline">
          <SkeletonStack rows={2} />
        </div>
      </main>
    );
  }

  /* Error or not found */
  if (error || !meeting) {
    return (
      <main className="page">
        <a
          className="back-link"
          onClick={() => navigate('/')}
          role="button"
          tabIndex={0}
        >
          <Icons.ArrowLeft size={14} /> Back to Meetings
        </a>
        <div className="empty-state">
          <div className="empty-icon"><Icons.Alert size={26} /></div>
          <h2 className="empty-title">Meeting unavailable</h2>
          <p className="empty-sub">{error || 'We couldn\'t find this meeting.'}</p>
        </div>
      </main>
    );
  }

  const atmosphereMode =
    meeting.status === 'failed' ? 'failed' :
    meeting.status === 'processing' ? 'breathe' : 'static';

  const tCount =
    meeting.results && meeting.results.transcript ? meeting.results.transcript.length : null;

  return (
    <>
      <Atmosphere mode={atmosphereMode} />
      <main className="page">
        <div className="detail-header">
          <a
            className="back-link"
            onClick={() => navigate('/')}
            role="button"
            tabIndex={0}
          >
            <Icons.ArrowLeft size={14} /> Back to Meetings
          </a>
          <div className="detail-titlebar">
            <div>
              <h1 className="detail-title">{meeting.title}</h1>
              <div className="detail-meta">
                {meeting.date}
                {meeting.time ? ` · ${meeting.time}` : ''}
                {meeting.duration ? ` · ${meeting.duration}` : ''}
              </div>
            </div>
            <StatusBadge status={meeting.status} />
          </div>
        </div>

        {meeting.status === 'failed' ? (
          <div className="failed-banner">
            <span className="fb-icon"><Icons.Alert size={20} /></span>
            <div className="fb-text">
              <p className="fb-title">Processing failed</p>
              <p className="fb-sub">{meeting.failReason}</p>
            </div>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={loadMeeting}
            >
              <Icons.Refresh size={14} /> Retry
            </button>
          </div>
        ) : null}

        {meeting.status === 'complete'
          ? <PipelineComplete meeting={meeting} />
          : <PipelineStepper meeting={meeting} />}

        <div className="detail-tabs">
          <button
            type="button"
            className={'detail-tab' + (tab === 'brief' ? ' active' : '')}
            onClick={() => setTab('brief')}
          >
            Brief
          </button>
          <button
            type="button"
            className={'detail-tab' + (tab === 'transcript' ? ' active' : '')}
            onClick={() => setTab('transcript')}
          >
            Transcript
            {tCount != null ? <span className="tab-count">{tCount}</span> : null}
          </button>
        </div>

        {tab === 'brief' ? (
          <div className="results-grid">
            <SummaryPanel meeting={meeting} />
            <div className="results-row">
              <DecisionsPanel meeting={meeting} />
              <ActionsPanel meeting={meeting} onToggleAction={toggleAction} />
            </div>
            <QuestionsPanel meeting={meeting} />
          </div>
        ) : (
          <TranscriptPanel meeting={meeting} />
        )}
      </main>
    </>
  );
}
