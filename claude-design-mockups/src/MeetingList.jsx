/* ============================================================
   MeetingMind — MeetingList view
   ============================================================ */
const { useState: useStateL } = React;

const FILTERS = [
  { key: "all", label: "All" },
  { key: "queued", label: "Queued" },
  { key: "processing", label: "Processing" },
  { key: "complete", label: "Complete" },
  { key: "failed", label: "Failed" },
];

function MeetingCard({ meeting, index, onOpen }) {
  return (
    <article
      className={"meeting-card accent-" + meeting.status}
      style={{ animationDelay: index * 50 + "ms" }}
      onClick={() => onOpen(meeting.id)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => { if (e.key === "Enter") onOpen(meeting.id); }}
    >
      <div className="card-body">
        <h3 className="card-title">{meeting.title}</h3>
        <div className="card-meta">{meeting.date} · {meeting.time} · {meeting.duration}</div>
      </div>
      <StatusBadge status={meeting.status} />
      <span className="card-chevron"><Icons.ChevronRight size={18} /></span>
    </article>
  );
}

function MeetingList({ onOpen }) {
  const [filter, setFilter] = useStateL("all");

  const counts = MEETINGS.reduce((acc, m) => {
    acc.all = (acc.all || 0) + 1;
    acc[m.status] = (acc[m.status] || 0) + 1;
    return acc;
  }, {});

  const visible = filter === "all" ? MEETINGS : MEETINGS.filter((m) => m.status === filter);

  return (
    <main className="page">
      <div className="page-head">
        <h1 className="page-title">Meetings</h1>
        <p className="page-subtitle">Transcribed on-device · structured by the agent pipeline.</p>
      </div>

      <div className="filter-bar">
        {FILTERS.map((f) => (
          <button
            key={f.key}
            className={"filter-pill" + (filter === f.key ? " active" : "")}
            onClick={() => setFilter(f.key)}
          >
            {f.key !== "all" ? <span className={"status-dot"} style={dotStyle(f.key)}></span> : null}
            {f.label}
            <span className="count">{counts[f.key] || 0}</span>
          </button>
        ))}
      </div>

      {visible.length > 0 ? (
        <div className="card-list">
          {visible.map((m, i) => (
            <MeetingCard key={m.id} meeting={m} index={i} onOpen={onOpen} />
          ))}
        </div>
      ) : (
        <div className="empty-state">
          <div className="empty-icon"><Icons.Inbox size={30} /></div>
          <h2 className="empty-title">No meetings here</h2>
          <p className="empty-sub">Nothing matches this filter yet. Upload or record a meeting to get started.</p>
        </div>
      )}
    </main>
  );
}

function dotStyle(key) {
  const map = {
    queued: "var(--color-status-queued)",
    processing: "var(--color-status-processing)",
    complete: "var(--color-status-complete)",
    failed: "var(--color-status-failed)",
  };
  return { background: map[key] };
}

window.MeetingList = MeetingList;
