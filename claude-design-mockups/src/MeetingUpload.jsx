/* ============================================================
   MeetingMind — MeetingUpload view
   Dropzone + live recorder (simulated) + upload queue
   ============================================================ */
const { useState: useStateU, useEffect: useEffectU, useRef: useRefU } = React;

const BAR_COUNT = 40;

function Waveform({ active }) {
  const [bars, setBars] = useStateU(() => Array(BAR_COUNT).fill(4));
  useEffectU(() => {
    if (!active) { setBars(Array(BAR_COUNT).fill(4)); return; }
    const id = setInterval(() => {
      setBars((prev) => prev.map(() => 4 + Math.round(Math.random() * Math.random() * 30)));
    }, 110);
    return () => clearInterval(id);
  }, [active]);
  return (
    <div className={"waveform" + (active ? "" : " idle")}>
      {bars.map((h, i) => (
        <span className="bar" key={i} style={{ height: h + "px" }}></span>
      ))}
    </div>
  );
}

function fmt(t) {
  const m = String(Math.floor(t / 60)).padStart(2, "0");
  const s = String(t % 60).padStart(2, "0");
  return m + ":" + s;
}

function Recorder({ onCapture }) {
  const [state, setState] = useStateU("idle"); // idle | recording | paused
  const [secs, setSecs] = useStateU(0);
  const timer = useRefU(null);

  useEffectU(() => {
    if (state === "recording") {
      timer.current = setInterval(() => setSecs((s) => s + 1), 1000);
    } else {
      clearInterval(timer.current);
    }
    return () => clearInterval(timer.current);
  }, [state]);

  const start = () => { if (state === "idle") { setSecs(0); setState("recording"); } };
  const togglePause = () => setState((s) => (s === "recording" ? "paused" : s === "paused" ? "recording" : s));
  const stop = () => {
    if (state !== "idle" && secs > 0) {
      onCapture({ name: "live-recording-" + fmt(secs).replace(":", "m") + "s.webm", duration: secs });
    }
    setState("idle"); setSecs(0);
  };

  const active = state === "recording";
  const label = state === "idle" ? "Start recording" : state === "recording" ? "Recording…" : "Paused";

  return (
    <div className="recorder">
      <p className="recorder-label">{label}</p>
      <button
        className={"rec-btn" + (active ? " recording" : "")}
        onClick={start}
        aria-label="Start recording"
        disabled={state !== "idle"}
      >
        {active ? <Icons.Mic size={22} /> : <Icons.Mic size={22} />}
      </button>
      <Waveform active={active} />
      <div className={"rec-timer" + (state === "idle" ? " idle" : "")}>{fmt(secs)}</div>
      <div className="rec-controls">
        <button className="rec-ctrl" onClick={togglePause} disabled={state === "idle"} aria-label="Pause">
          {state === "paused" ? <Icons.Mic size={16} /> : <Icons.Pause size={16} />}
        </button>
        <button className="rec-ctrl" onClick={stop} disabled={state === "idle"} aria-label="Stop">
          <Icons.Stop size={16} />
        </button>
      </div>
    </div>
  );
}

function Dropzone({ onFiles }) {
  const [dragover, setDragover] = useStateU(false);
  const [accepted, setAccepted] = useStateU(false);
  const inputRef = useRefU(null);

  const accept = (files) => {
    setAccepted(true);
    setTimeout(() => setAccepted(false), 300);
    const list = Array.from(files || []).map((f) => ({
      name: f.name,
      size: (f.size / (1024 * 1024)).toFixed(1) + " MB",
    }));
    if (list.length) onFiles(list);
    else onFiles([{ name: "meeting-recording.m4a", size: "—" }]); // click-to-browse demo
  };

  return (
    <div
      className={"dropzone" + (dragover ? " dragover" : "") + (accepted ? " accepted" : "")}
      onDragOver={(e) => { e.preventDefault(); setDragover(true); }}
      onDragLeave={() => setDragover(false)}
      onDrop={(e) => { e.preventDefault(); setDragover(false); accept(e.dataTransfer.files); }}
      onClick={() => inputRef.current && inputRef.current.click()}
      role="button" tabIndex={0}
    >
      <input ref={inputRef} type="file" accept="audio/*" multiple hidden
        onChange={(e) => accept(e.target.files)} />
      <span className="dropzone-icon"><Icons.UploadCloud size={28} /></span>
      <p className="dropzone-title"><b>Drop audio file</b> or click to browse</p>
      <p className="dropzone-hint">MP3 · WAV · M4A · WEBM — MAX 500MB</p>
    </div>
  );
}

function QueueRow({ row, index }) {
  const pctLabel =
    row.state === "queued" ? "Queued"
    : row.state === "done" ? "Done"
    : row.progress + "%";
  return (
    <div className="queue-row" style={{ animationDelay: index * 50 + "ms" }}>
      <span className="queue-icon"><Icons.FileAudio size={20} /></span>
      <div className="queue-info">
        <p className="queue-name">{row.name}</p>
        <div className="queue-progress-track">
          <div className="queue-progress-fill" style={{ width: row.progress + "%" }}></div>
        </div>
      </div>
      <div className="queue-right">
        <span className="queue-size">{row.size}</span>
        <span className={"queue-pct " + (row.state === "queued" ? "queued" : row.state === "done" ? "done" : "")}>{pctLabel}</span>
      </div>
    </div>
  );
}

function MeetingUpload({ onNavigate }) {
  const [queue, setQueue] = useStateU(() => UPLOAD_QUEUE_SEED.map((r) => ({ ...r })));

  // animate the in-progress uploads toward completion
  useEffectU(() => {
    const id = setInterval(() => {
      setQueue((prev) => {
        let advancedQueued = false;
        return prev.map((r) => {
          if (r.state === "uploading") {
            const next = Math.min(100, r.progress + Math.round(2 + Math.random() * 6));
            return { ...r, progress: next, state: next >= 100 ? "done" : "uploading" };
          }
          if (r.state === "queued" && !prev.some((x) => x.state === "uploading") && !advancedQueued) {
            advancedQueued = true;
            return { ...r, state: "uploading", progress: 2 };
          }
          return r;
        });
      });
    }, 700);
    return () => clearInterval(id);
  }, []);

  const addFiles = (files) => {
    setQueue((prev) => [
      ...files.map((f, i) => ({ id: "n" + Date.now() + i, name: f.name, size: f.size, progress: 2, state: "uploading" })),
      ...prev,
    ]);
  };

  const captureRecording = (rec) => {
    addFiles([{ name: rec.name, size: "live" }]);
  };

  return (
    <main className="page">
      <div className="page-head">
        <h1 className="page-title">Upload or Record</h1>
        <p className="page-subtitle">Audio is transcribed on-device. Only short text snippets ever reach the cloud model.</p>
      </div>

      <div className="upload-grid">
        <Dropzone onFiles={addFiles} />
        <Recorder onCapture={captureRecording} />
      </div>

      <h2 className="queue-section-title">Upload queue</h2>
      {queue.length > 0 ? (
        <div className="upload-queue">
          {queue.map((r, i) => <QueueRow key={r.id} row={r} index={i} />)}
        </div>
      ) : (
        <div className="empty-state">
          <div className="empty-icon"><Icons.Inbox size={30} /></div>
          <p className="empty-sub">No files queued. Drop a recording above or start a live capture.</p>
        </div>
      )}
    </main>
  );
}

window.MeetingUpload = MeetingUpload;
