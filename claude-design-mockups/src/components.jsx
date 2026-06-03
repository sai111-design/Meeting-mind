/* ============================================================
   MeetingMind — shared components
   ============================================================ */
const { useState, useEffect, useRef } = React;

const STATUS_LABEL = {
  queued: "Queued",
  processing: "Processing",
  complete: "Complete",
  failed: "Failed",
};

function StatusBadge({ status }) {
  return (
    <span className={"status-badge status-" + status}>
      <span className="status-dot"></span>
      {STATUS_LABEL[status]}
    </span>
  );
}

function Atmosphere({ mode }) {
  // mode: "static" | "breathe" | "failed"
  const cls = "atmosphere" + (mode === "breathe" ? " breathe" : mode === "failed" ? " failed" : "");
  return <div className={cls} aria-hidden="true"></div>;
}

function AppHeader({ view, onNavigate }) {
  return (
    <header className="app-header">
      <div className="brand" onClick={() => onNavigate("list")} role="button" tabIndex={0}>
        <span className="brand-mark"><Icons.Logo size={16} /></span>
        <span className="brand-name"><b>Meeting</b><span>Mind</span></span>
      </div>
      <nav className="header-nav">
        <a
          className={"header-link hide-sm" + (view === "list" ? " active" : "")}
          onClick={() => onNavigate("list")}
          role="button" tabIndex={0}
        >Meetings</a>
        <button className="btn btn-primary" onClick={() => onNavigate("upload")}>
          <Icons.UploadCloud size={16} />
          Upload / Record
        </button>
      </nav>
    </header>
  );
}

/* Card structure §5.4 — header + body */
function Panel({ icon, title, count, callout, children, className }) {
  return (
    <section className={"panel" + (callout ? " callout" : "") + (className ? " " + className : "")}>
      <div className="panel-header">
        {icon ? <span className="panel-icon">{icon}</span> : null}
        <h2 className="panel-title">{title}</h2>
        {count != null ? <span className="panel-count">{count}</span> : null}
      </div>
      <div className="panel-body">{children}</div>
    </section>
  );
}

function SkeletonStack({ rows = 3 }) {
  const widths = ["100%", "100%", "60%", "85%", "70%"];
  return (
    <div className="skeleton-stack">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="skeleton row" style={{ width: widths[i % widths.length] }}></div>
      ))}
    </div>
  );
}

Object.assign(window, { StatusBadge, Atmosphere, AppHeader, Panel, SkeletonStack, STATUS_LABEL });
