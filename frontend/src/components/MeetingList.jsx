/**
 * MeetingList — filter pills, accent-bar cards, empty state.
 */

import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Icons from '../lib/icons';
import StatusBadge from './StatusBadge';

const FILTERS = [
  { key: 'all',        label: 'All' },
  { key: 'queued',     label: 'Queued' },
  { key: 'processing', label: 'Processing' },
  { key: 'complete',   label: 'Complete' },
  { key: 'failed',     label: 'Failed' },
];

function dotStyle(key) {
  const map = {
    queued:     'var(--color-status-queued)',
    processing: 'var(--color-status-processing)',
    complete:   'var(--color-status-complete)',
    failed:     'var(--color-status-failed)',
  };
  return { background: map[key] };
}

function MeetingCard({ meeting, index, onOpen, onDelete }) {
  const handleDelete = (e) => {
    e.stopPropagation();
    if (!onDelete) return;
    const ok = window.confirm(
      `Delete "${meeting.title}"? This removes the audio file and all extracted notes.`,
    );
    if (ok) onDelete(meeting.id);
  };

  return (
    <article
      className={`meeting-card accent-${meeting.status}`}
      style={{ animationDelay: `${index * 50}ms` }}
      onClick={() => onOpen(meeting.id)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') onOpen(meeting.id);
      }}
    >
      <div className="card-body">
        <h3 className="card-title">{meeting.title}</h3>
        <div className="card-meta">
          {meeting.date}
          {meeting.time ? ` · ${meeting.time}` : ''}
          {meeting.duration ? ` · ${meeting.duration}` : ''}
        </div>
      </div>
      <StatusBadge status={meeting.status} />
      {onDelete ? (
        <button
          type="button"
          className="card-delete"
          onClick={handleDelete}
          onKeyDown={(e) => e.stopPropagation()}
          aria-label={`Delete ${meeting.title}`}
          title="Delete meeting"
        >
          <Icons.Trash size={16} />
        </button>
      ) : null}
      <span className="card-chevron">
        <Icons.ChevronRight size={18} />
      </span>
    </article>
  );
}

export default function MeetingList({ meetings = [], loading = false, onDelete }) {
  const navigate = useNavigate();
  const [filter, setFilter] = useState('all');

  const counts = useMemo(() => {
    const acc = { all: meetings.length };
    for (const m of meetings) {
      acc[m.status] = (acc[m.status] || 0) + 1;
    }
    return acc;
  }, [meetings]);

  const visible = useMemo(
    () => (filter === 'all' ? meetings : meetings.filter((m) => m.status === filter)),
    [meetings, filter],
  );

  return (
    <main className="page">
      <div className="page-head">
        <h1 className="page-title">Meetings</h1>
        <p className="page-subtitle">
          Transcribed on-device · structured by the agent pipeline.
        </p>
      </div>

      <div className="filter-bar">
        {FILTERS.map((f) => (
          <button
            key={f.key}
            type="button"
            className={'filter-pill' + (filter === f.key ? ' active' : '')}
            onClick={() => setFilter(f.key)}
          >
            {f.key !== 'all' ? (
              <span className="status-dot" style={dotStyle(f.key)} />
            ) : null}
            {f.label}
            <span className="count">{counts[f.key] || 0}</span>
          </button>
        ))}
      </div>

      {loading ? (
        <div className="card-list">
          {Array.from({ length: 3 }).map((_, i) => (
            <article
              key={i}
              className="meeting-card accent-queued"
              style={{ animationDelay: `${i * 50}ms`, cursor: 'default' }}
            >
              <div className="card-body" style={{ width: '100%' }}>
                <div className="skeleton" style={{ width: '40%', height: 16, marginBottom: 8 }} />
                <div className="skeleton" style={{ width: '25%', height: 11 }} />
              </div>
            </article>
          ))}
        </div>
      ) : visible.length > 0 ? (
        <div className="card-list">
          {visible.map((m, i) => (
            <MeetingCard
              key={m.id}
              meeting={m}
              index={i}
              onOpen={(id) => navigate(`/meetings/${id}`)}
              onDelete={onDelete}
            />
          ))}
        </div>
      ) : (
        <div className="empty-state">
          <div className="empty-icon"><Icons.Inbox size={30} /></div>
          <h2 className="empty-title">No meetings here</h2>
          <p className="empty-sub">
            Nothing matches this filter yet. Upload or record a meeting to get started.
          </p>
        </div>
      )}
    </main>
  );
}
