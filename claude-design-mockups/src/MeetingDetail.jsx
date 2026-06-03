/* ============================================================
   MeetingMind — MeetingDetail view
   State-aware: complete / processing / failed / queued
   ============================================================ */
const { useState: useStateD, useEffect: useEffectD } = React;

/* ---- Pipeline stepper -------------------------------------------------- */
function PipelineStepper({ meeting }) {
  const stages = PIPELINE_STAGES;
  const stageStatus = (i) => {
    if (meeting.failedStage != null) {
      if (i < meeting.failedStage) return "done";
      if (i === meeting.failedStage) return "failed";
      return "pending";
    }
    if (i < meeting.activeStage) return "done";
    if (i === meeting.activeStage && meeting.status === "processing") return "active";
    return "pending";
  };

  return (
    <div className="pipeline">
      <div className="pipeline-track">
        {stages.map((stage, i) => {
          const st = stageStatus(i);
          return (
            <React.Fragment key={stage}>
              <div className="pipeline-step">
                <div className={"pipe-node " + st}>
                  {st === "done" ? <Icons.Check size={18} />
                    : st === "failed" ? <Icons.X size={18} />
                    : st === "active" ? <span style={{ width: 8, height: 8, borderRadius: 99, background: "hsl(228,30%,8%)" }}></span>
                    : <span style={{ width: 6, height: 6, borderRadius: 99, background: "currentColor" }}></span>}
                </div>
                <span className={"pipe-label" + (st !== "pending" ? " lit" : "")}>{stage}</span>
              </div>
              {i < stages.length - 1 ? (
                <div className={"pipeline-seg " + (stageStatus(i) === "done" ? "done" : stageStatus(i) === "active" ? "active" : "")}></div>
              ) : null}
            </React.Fragment>
          );
        })}
      </div>

      {meeting.status === "processing" ? (
        <div className="overall-progress">
          <div className="overall-track">
            <div className="overall-fill" style={{ width: meeting._liveProgress + "%" }}></div>
          </div>
          <div className="overall-foot">
            <span className="overall-pct">{Math.round(meeting._liveProgress)}% · {PIPELINE_STAGES[meeting.activeStage]}</span>
            <span className="overall-eta">{meeting.eta}</span>
          </div>
        </div>
      ) : meeting.status === "queued" ? (
        <div className="overall-progress">
          <div className="overall-track"><div className="overall-fill" style={{ width: "0%" }}></div></div>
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
            <span className="pc-tick"><Icons.Check size={12} /></span>{s}
          </span>
        ))}
      </div>
      <span className="pc-time">Completed in {meeting.completedIn}</span>
    </div>
  );
}

/* ---- Section renderer (handles null = pending/failed) ------------------ */
function pendingNote(status) {
  if (status === "failed") return <p className="panel-empty">Not extracted — the pipeline stopped before this stage.</p>;
  if (status === "queued") return <p className="panel-empty">Waiting in queue.</p>;
  return null; // processing → skeleton
}

function SummaryPanel({ meeting }) {
  const r = meeting.results;
  return (
    <Panel icon={<Icons.Diamond size={16} />} title="Summary">
      {r && r.summary ? (
        <div className="summary-text">
          {r.summary.map((p, i) => <p key={i}>{p}</p>)}
          {r.topics ? (
            <div className="topic-tags">
              {r.topics.map((t) => <span className="topic-tag" key={t}>{t}</span>)}
            </div>
          ) : null}
        </div>
      ) : meeting.status === "processing" ? <SkeletonStack rows={3} /> : pendingNote(meeting.status)}
    </Panel>
  );
}

function DecisionsPanel({ meeting }) {
  const list = meeting.results && meeting.results.decisions;
  return (
    <Panel icon={<Icons.Gavel size={18} />} title="Decisions" count={list ? list.length : null}>
      {list ? (
        <div className="decision-list">
          {list.map((d, i) => (
            <div className="decision-item" key={i}>
              <p className="decision-text">{d.decision}</p>
              <div className="decision-foot">
                <p className="decision-context">{d.context}</p>
                {d.ts ? <span className="decision-ts">{d.ts}</span> : null}
              </div>
            </div>
          ))}
        </div>
      ) : meeting.status === "processing" ? <SkeletonStack rows={4} /> : pendingNote(meeting.status)}
    </Panel>
  );
}

function ActionsPanel({ meeting }) {
  const list = meeting.results && meeting.results.actions;
  return (
    <Panel icon={<Icons.ListChecks size={18} />} title="Action Items" count={list ? list.length : null}>
      {list ? (
        <div className="action-list">
          {list.map((a, i) => (
            <div className="action-item" key={i}>
              <span className="action-check"></span>
              <div className="action-main">
                <p className="action-task">{a.task}</p>
                <span className="action-ts">{a.ts}</span>
              </div>
              <div className="action-side">
                <span className={"action-owner" + (a.owner ? "" : " unassigned")}>{a.owner || "Unassigned"}</span>
                <span className="action-due">{a.due || "—"}</span>
              </div>
            </div>
          ))}
        </div>
      ) : meeting.status === "processing" ? <SkeletonStack rows={3} /> : pendingNote(meeting.status)}
    </Panel>
  );
}

function QuestionsPanel({ meeting }) {
  const list = meeting.results && meeting.results.questions;
  return (
    <Panel icon={<Icons.Question size={18} />} title="Open Questions" count={list ? list.length : null} callout>
      {list ? (
        <div className="question-list">
          {list.map((q, i) => (
            <div className="question-item" key={i}>
              <span className="q-mark"><Icons.Question size={18} /></span>
              <div>
                <p className="q-text">{q.question}</p>
                {q.by ? <p className="q-by">— raised by {q.by}</p> : null}
              </div>
            </div>
          ))}
        </div>
      ) : meeting.status === "processing" ? <SkeletonStack rows={2} /> : pendingNote(meeting.status)}
    </Panel>
  );
}

function TranscriptPanel({ meeting }) {
  const list = meeting.results && meeting.results.transcript;
  return (
    <Panel icon={<Icons.Transcript size={18} />} title="Transcript" className="transcript-panel">
      {list ? (
        <div>
          {list.map((seg, i) => (
            <div className="transcript-row" key={i}>
              <span className="transcript-ts">{seg.ts}</span>
              <div className="transcript-block">
                <p className="speaker">{seg.speaker}</p>
                <p className="line">{seg.line}</p>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div style={{ padding: "var(--space-5)" }}>
          {meeting.status === "processing" || meeting.status === "queued"
            ? <SkeletonStack rows={5} />
            : <p className="panel-empty">Transcript unavailable.</p>}
        </div>
      )}
    </Panel>
  );
}

/* ---- Main view --------------------------------------------------------- */
function MeetingDetail({ meetingId, onNavigate }) {
  const base = MEETINGS.find((m) => m.id === meetingId) || MEETINGS[0];
  const [tab, setTab] = useStateD("brief");
  const [liveProgress, setLiveProgress] = useStateD(base.progress);

  // gently advance the processing bar to feel live (caps below the next stage)
  useEffectD(() => {
    setLiveProgress(base.progress);
    if (base.status !== "processing") return;
    const id = setInterval(() => {
      setLiveProgress((p) => (p >= 86 ? 70 : p + 0.4));
    }, 120);
    return () => clearInterval(id);
  }, [meetingId]);

  const meeting = { ...base, _liveProgress: liveProgress };
  const atmosphere = meeting.status === "failed" ? "failed" : meeting.status === "processing" ? "breathe" : "static";
  const qCount = meeting.results && meeting.results.questions ? meeting.results.questions.length : null;
  const tCount = meeting.results && meeting.results.transcript ? meeting.results.transcript.length : null;

  return (
    <React.Fragment>
      <Atmosphere mode={atmosphere} />
      <main className="page">
        <div className="detail-header">
          <a className="back-link" onClick={() => onNavigate("list")} role="button" tabIndex={0}>
            <Icons.ArrowLeft size={16} /> Back to Meetings
          </a>
          <div className="detail-titlebar">
            <div>
              <h1 className="detail-title">{meeting.title}</h1>
              <div className="detail-meta">{meeting.date} · {meeting.time} · {meeting.duration}</div>
            </div>
            <StatusBadge status={meeting.status} />
          </div>
        </div>

        {meeting.status === "failed" ? (
          <div className="failed-banner">
            <span className="fb-icon"><Icons.Alert size={22} /></span>
            <div className="fb-text">
              <p className="fb-title">Processing failed at the Decisions stage</p>
              <p className="fb-sub">{meeting.failReason}</p>
            </div>
            <button className="btn btn-ghost"><Icons.Refresh size={16} /> Retry</button>
          </div>
        ) : null}

        {meeting.status === "complete"
          ? <PipelineComplete meeting={meeting} />
          : <PipelineStepper meeting={meeting} />}

        <div className="detail-tabs">
          <button className={"detail-tab" + (tab === "brief" ? " active" : "")} onClick={() => setTab("brief")}>
            Brief
          </button>
          <button className={"detail-tab" + (tab === "transcript" ? " active" : "")} onClick={() => setTab("transcript")}>
            Transcript{tCount != null ? <span className="tab-count">{tCount}</span> : null}
          </button>
        </div>

        {tab === "brief" ? (
          <div className="results-grid">
            <SummaryPanel meeting={meeting} />
            <div className="results-row">
              <DecisionsPanel meeting={meeting} />
              <ActionsPanel meeting={meeting} />
            </div>
            <QuestionsPanel meeting={meeting} />
          </div>
        ) : (
          <TranscriptPanel meeting={meeting} />
        )}
      </main>
    </React.Fragment>
  );
}

window.MeetingDetail = MeetingDetail;
