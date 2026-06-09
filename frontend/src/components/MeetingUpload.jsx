/**
 * MeetingUpload — dropzone + live recorder + upload queue.
 * Wires the mockup UI to the real /api/meetings upload endpoint and
 * MediaRecorder-based microphone capture.
 */

import { useCallback, useEffect, useRef, useState } from 'react';
import { uploadMeeting } from '../api';
import Icons from '../lib/icons';

const ACCEPTED_EXTS = new Set(['wav', 'mp3', 'm4a', 'mp4', 'webm', 'ogg', 'flac']);
const MAX_FILE_SIZE_MB = 100;
const BAR_COUNT = 40;

function formatBytes(bytes) {
  if (!Number.isFinite(bytes)) return '—';
  if (bytes >= 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}

function formatSeconds(t) {
  const m = String(Math.floor(t / 60)).padStart(2, '0');
  const s = String(t % 60).padStart(2, '0');
  return `${m}:${s}`;
}

/* ─────────────────────────────────────────────────────────────
   Waveform — idle bars or live FFT-driven bars.
   ───────────────────────────────────────────────────────────── */
function Waveform({ active, bars }) {
  const display = active && bars && bars.length > 0
    ? bars
    : new Array(BAR_COUNT).fill(4);
  return (
    <div className={'waveform' + (active ? '' : ' idle')}>
      {display.map((h, i) => (
        <span className="bar" key={i} style={{ height: `${h}px` }} />
      ))}
    </div>
  );
}

/* ─────────────────────────────────────────────────────────────
   Recorder — wraps MediaRecorder + AudioContext analyser.
   ───────────────────────────────────────────────────────────── */

/* Pick the first MIME type the browser's MediaRecorder actually supports.
   Chrome/Firefox prefer webm/opus; Safari only supports mp4/aac. */
const RECORDER_MIME_CANDIDATES = [
  { mime: 'audio/webm;codecs=opus', ext: 'webm' },
  { mime: 'audio/webm',             ext: 'webm' },
  { mime: 'audio/mp4',              ext: 'mp4'  },
  { mime: 'audio/ogg;codecs=opus',  ext: 'ogg'  },
];

function pickRecorderFormat() {
  if (typeof MediaRecorder === 'undefined') return null;
  for (const candidate of RECORDER_MIME_CANDIDATES) {
    try {
      if (MediaRecorder.isTypeSupported(candidate.mime)) return candidate;
    } catch {
      /* isTypeSupported can throw on some older browsers */
    }
  }
  return null;
}

function explainRecorderError(err) {
  /* Translate the various DOMException names into a single human message. */
  const name = err && err.name;
  if (name === 'NotAllowedError' || name === 'SecurityError') {
    return 'Microphone permission was blocked. Allow access in the browser address bar or site settings, then try again.';
  }
  if (name === 'NotFoundError' || name === 'OverconstrainedError') {
    return 'No microphone was found on this device.';
  }
  if (name === 'NotReadableError') {
    return 'Another app is using the microphone — close it and try again.';
  }
  if (name === 'NotSupportedError') {
    return 'This browser does not support audio recording. Try Chrome, Firefox, or Safari.';
  }
  return err && err.message ? err.message : 'Could not start recording.';
}

function Recorder({ onCapture }) {
  const [state, setState] = useState('idle'); // idle | recording | paused
  const [secs, setSecs] = useState(0);
  const [bars, setBars] = useState([]);
  const [errorMsg, setErrorMsg] = useState(null);
  const [showOpenInTab, setShowOpenInTab] = useState(false);
  /* Captured-but-not-uploaded recording: { file, url, secs } */
  const [preview, setPreview] = useState(null);

  const mediaRecorderRef = useRef(null);
  const secsRef = useRef(0); // mirror of `secs` readable inside onstop closure
  const recordedChunksRef = useRef([]);
  const streamRef = useRef(null);
  const audioCtxRef = useRef(null);
  const analyserRef = useRef(null);
  const animFrameRef = useRef(null);
  const timerRef = useRef(null);

  const stopTimer = useCallback(() => {
    clearInterval(timerRef.current);
    timerRef.current = null;
  }, []);

  const stopVisualizer = useCallback(() => {
    cancelAnimationFrame(animFrameRef.current);
    animFrameRef.current = null;
  }, []);

  const drawWaveform = useCallback(() => {
    if (!analyserRef.current) return;
    const data = new Uint8Array(analyserRef.current.frequencyBinCount);
    analyserRef.current.getByteFrequencyData(data);
    const next = Array.from({ length: BAR_COUNT }, (_, i) => {
      const v = data[Math.floor((i * data.length) / BAR_COUNT)] / 255;
      return Math.max(3, v * 32 + 2);
    });
    setBars(next);
    animFrameRef.current = requestAnimationFrame(drawWaveform);
  }, []);

  const cleanup = useCallback(() => {
    stopTimer();
    stopVisualizer();
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
    analyserRef.current = null;
    mediaRecorderRef.current = null;
    recordedChunksRef.current = [];
    setBars([]);
  }, [stopTimer, stopVisualizer]);

  const discardPreview = useCallback(() => {
    setPreview((prev) => {
      if (prev) URL.revokeObjectURL(prev.url);
      return null;
    });
    setSecs(0);
    secsRef.current = 0;
  }, []);

  const usePreview = useCallback(() => {
    setPreview((prev) => {
      if (prev) {
        onCapture(prev.file);
        URL.revokeObjectURL(prev.url);
      }
      return null;
    });
    setSecs(0);
    secsRef.current = 0;
  }, [onCapture]);

  const start = useCallback(async () => {
    if (state !== 'idle') return;
    setErrorMsg(null);
    setShowOpenInTab(false);
    discardPreview(); // re-recording replaces an unsaved take

    /* Pre-flight checks that often fail silently otherwise. */
    if (!navigator?.mediaDevices?.getUserMedia) {
      setErrorMsg(
        window.isSecureContext
          ? 'This browser does not expose getUserMedia. Try Chrome, Firefox, or Safari.'
          : 'Recording requires HTTPS. Open the app over https:// or on localhost.',
      );
      return;
    }
    const format = pickRecorderFormat();
    if (!format) {
      setErrorMsg('This browser does not support audio recording. Try Chrome, Firefox, or Safari.');
      return;
    }

    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      console.error('getUserMedia failed:', err);
      let msg = explainRecorderError(err);
      /* When embedded inside huggingface.co's iframe, the parent must allow
         "microphone" in the iframe's allow attribute — and the HF embed
         doesn't set that. Show an explicit "Open in new tab" button. */
      let inIframe = false;
      try { inIframe = window.self !== window.top; } catch { inIframe = true; }
      if (inIframe && err && (err.name === 'NotAllowedError' || err.name === 'SecurityError')) {
        msg = 'This page is embedded in an iframe that blocks microphone access. Open the app in its own tab to record.';
        setShowOpenInTab(true);
      }
      setErrorMsg(msg);
      return;
    }
    streamRef.current = stream;

    try {
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      audioCtxRef.current = audioCtx;
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 128;
      audioCtx.createMediaStreamSource(stream).connect(analyser);
      analyserRef.current = analyser;

      recordedChunksRef.current = [];
      const mr = new MediaRecorder(stream, { mimeType: format.mime });
      mr.ondataavailable = (e) => {
        if (e.data.size > 0) recordedChunksRef.current.push(e.data);
      };
      mr.onstop = () => {
        const blob = new Blob(recordedChunksRef.current, { type: format.mime });
        cleanup();
        if (blob.size === 0) {
          setErrorMsg('Nothing was recorded — check your microphone and try again.');
          return;
        }
        const fileName = `live-recording-${Date.now()}.${format.ext}`;
        const file = new File([blob], fileName, { type: format.mime });
        /* Don't upload straight away — let the user listen first. */
        setPreview({
          file,
          url: URL.createObjectURL(blob),
          secs: secsRef.current,
        });
      };
      mr.onerror = (e) => {
        console.error('MediaRecorder error:', e.error || e);
        setErrorMsg(explainRecorderError(e.error || e));
        cleanup();
        setState('idle');
      };
      mr.start(100);
      mediaRecorderRef.current = mr;
      setState('recording');
      setSecs(0);
      secsRef.current = 0;
      timerRef.current = setInterval(() => {
        setSecs((s) => {
          secsRef.current = s + 1;
          return s + 1;
        });
      }, 1000);
      drawWaveform();
    } catch (err) {
      console.error('Failed to start MediaRecorder:', err);
      setErrorMsg(explainRecorderError(err));
      cleanup();
      setState('idle');
    }
  }, [state, cleanup, drawWaveform, discardPreview]);

  const togglePause = useCallback(() => {
    const mr = mediaRecorderRef.current;
    if (!mr) return;
    if (state === 'recording') {
      mr.pause();
      stopTimer();
      stopVisualizer();
      setState('paused');
    } else if (state === 'paused') {
      mr.resume();
      timerRef.current = setInterval(() => {
        setSecs((s) => {
          secsRef.current = s + 1;
          return s + 1;
        });
      }, 1000);
      drawWaveform();
      setState('recording');
    }
  }, [state, drawWaveform, stopTimer, stopVisualizer]);

  const stop = useCallback(() => {
    if (state === 'idle') return;
    stopTimer();
    stopVisualizer();
    try {
      mediaRecorderRef.current?.stop();
    } catch {
      /* already stopped */
    }
    setState('idle');
  }, [state, stopTimer, stopVisualizer]);

  useEffect(() => () => {
    cleanup();
    /* Free the preview blob URL if the user navigates away mid-review. */
    setPreview((prev) => {
      if (prev) URL.revokeObjectURL(prev.url);
      return null;
    });
  }, [cleanup]);

  const active = state === 'recording';
  const label =
    preview ? 'Review recording' :
    state === 'idle' ? 'Start recording' :
    state === 'recording' ? 'Recording…' : 'Paused';

  return (
    <div className="recorder">
      <p className="recorder-label">{label}</p>
      {preview ? (
        <div className="rec-preview">
          <audio
            className="rec-preview-audio"
            src={preview.url}
            controls
            preload="metadata"
          />
          <p className="rec-preview-meta">
            {formatSeconds(preview.secs)} · {formatBytes(preview.file.size)}
          </p>
          <div className="rec-preview-actions">
            <button
              type="button"
              className="rec-preview-btn primary"
              onClick={usePreview}
            >
              <Icons.UploadCloud size={14} /> Use recording
            </button>
            <button
              type="button"
              className="rec-preview-btn"
              onClick={discardPreview}
            >
              <Icons.Trash size={14} /> Discard
            </button>
          </div>
          <p className="rec-preview-hint">Recording again replaces this take.</p>
        </div>
      ) : null}
      <button
        type="button"
        className={'rec-btn' + (active ? ' recording' : '') + (preview ? ' compact' : '')}
        onClick={start}
        disabled={state !== 'idle'}
        aria-label="Start recording"
      >
        <Icons.Mic size={22} />
      </button>
      {!preview ? <Waveform active={active} bars={bars} /> : null}
      {!preview ? (
        <div className={'rec-timer' + (state === 'idle' ? ' idle' : '')}>
          {formatSeconds(secs)}
        </div>
      ) : null}
      <div className="rec-controls">
        <button
          type="button"
          className="rec-ctrl"
          onClick={togglePause}
          disabled={state === 'idle'}
          aria-label={state === 'paused' ? 'Resume' : 'Pause'}
          title={state === 'paused' ? 'Resume' : 'Pause'}
        >
          {state === 'paused' ? <Icons.Mic size={16} /> : <Icons.Pause size={16} />}
        </button>
        <button
          type="button"
          className="rec-ctrl"
          onClick={stop}
          disabled={state === 'idle'}
          aria-label="Stop"
          title="Stop"
        >
          <Icons.Stop size={16} />
        </button>
      </div>
      {errorMsg ? (
        <div className="rec-error" role="alert">
          <p className="rec-error-text">
            <Icons.Alert size={14} /> {errorMsg}
          </p>
          {showOpenInTab ? (
            <button
              type="button"
              className="rec-error-btn"
              onClick={() => {
                /* window.location.href inside an iframe is the iframe URL
                   (the *.hf.space subdomain), so opening it in a new tab
                   gives the user the un-embedded version. */
                window.open(window.location.href, '_blank', 'noopener,noreferrer');
              }}
            >
              Open in new tab
            </button>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

/* ─────────────────────────────────────────────────────────────
   Dropzone — drag-and-drop or click to browse.
   ───────────────────────────────────────────────────────────── */
function Dropzone({ onFiles }) {
  const [dragover, setDragover] = useState(false);
  const [accepted, setAccepted] = useState(false);
  const inputRef = useRef(null);

  const handle = useCallback((files) => {
    const valid = Array.from(files || []).filter((f) =>
      ACCEPTED_EXTS.has((f.name.split('.').pop() || '').toLowerCase()),
    );
    if (!valid.length) return;
    setAccepted(true);
    setTimeout(() => setAccepted(false), 320);
    onFiles(valid);
  }, [onFiles]);

  return (
    <div
      className={
        'dropzone' +
        (dragover ? ' dragover' : '') +
        (accepted ? ' accepted' : '')
      }
      role="button"
      tabIndex={0}
      onDragOver={(e) => { e.preventDefault(); setDragover(true); }}
      onDragLeave={() => setDragover(false)}
      onDrop={(e) => { e.preventDefault(); setDragover(false); handle(e.dataTransfer.files); }}
      onClick={() => inputRef.current && inputRef.current.click()}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') inputRef.current?.click();
      }}
    >
      <input
        ref={inputRef}
        type="file"
        accept="audio/*,.wav,.mp3,.m4a,.mp4,.webm,.ogg,.flac"
        multiple
        hidden
        onChange={(e) => {
          handle(e.target.files);
          e.target.value = '';
        }}
      />
      <span className="dropzone-icon"><Icons.UploadCloud size={28} /></span>
      <p className="dropzone-title"><b>Drop audio file</b> or click to browse</p>
      <p className="dropzone-hint">MP3 · WAV · M4A · MP4 · WEBM — MAX 100MB</p>
    </div>
  );
}

/* ─────────────────────────────────────────────────────────────
   Queue row.
   ───────────────────────────────────────────────────────────── */
function QueueRow({ row, index }) {
  const pctLabel =
    row.state === 'queued' ? 'Queued' :
    row.state === 'done' ? 'Done' :
    row.state === 'error' ? (row.note || 'Error') :
    `${row.progress}%`;
  return (
    <div className="queue-row" style={{ animationDelay: `${index * 50}ms` }}>
      <span className="queue-icon"><Icons.FileAudio size={20} /></span>
      <div className="queue-info">
        <p className="queue-name">{row.name}</p>
        <div className="queue-progress-track">
          <div
            className="queue-progress-fill"
            style={{ width: `${row.progress}%` }}
          />
        </div>
      </div>
      <div className="queue-right">
        <span className="queue-size">{row.size}</span>
        <span className={`queue-pct ${row.state}`}>{pctLabel}</span>
      </div>
    </div>
  );
}

/* ─────────────────────────────────────────────────────────────
   MeetingUpload main view.
   ───────────────────────────────────────────────────────────── */
export default function MeetingUpload({ onUploadComplete }) {
  const [queue, setQueue] = useState([]);

  const updateRow = useCallback((id, patch) => {
    setQueue((prev) => prev.map((r) => (r.id === id ? { ...r, ...patch } : r)));
  }, []);

  const runUpload = useCallback(async (file, id) => {
    /* Simulate visible progress while the request is in flight. */
    const progressTimer = setInterval(() => {
      setQueue((prev) =>
        prev.map((r) =>
          r.id === id && r.state === 'uploading' && r.progress < 92
            ? { ...r, progress: r.progress + 6 }
            : r,
        ),
      );
    }, 220);

    try {
      const meeting = await uploadMeeting(file, file.name.replace(/\.[^.]+$/, ''));
      clearInterval(progressTimer);
      updateRow(id, { state: 'done', progress: 100 });
      onUploadComplete?.(meeting);
    } catch (err) {
      clearInterval(progressTimer);
      console.error('Upload failed:', err);
      updateRow(id, { state: 'error', progress: 100 });
    }
  }, [onUploadComplete, updateRow]);

  const enqueue = useCallback((files) => {
    const rows = files.map((file) => {
      const tooBig = file.size > MAX_FILE_SIZE_MB * 1024 * 1024;
      return {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        name: file.name,
        size: formatBytes(file.size),
        progress: tooBig ? 100 : 6,
        state: tooBig ? 'error' : 'uploading',
        note: tooBig ? `Over ${MAX_FILE_SIZE_MB} MB limit` : null,
      };
    });
    setQueue((prev) => [...rows, ...prev]);
    rows.forEach((row, i) => {
      if (row.state === 'uploading') runUpload(files[i], row.id);
    });
  }, [runUpload]);

  const handleDroppedFiles = useCallback((files) => {
    enqueue(files);
  }, [enqueue]);

  const handleRecordingCapture = useCallback((file) => {
    enqueue([file]);
  }, [enqueue]);

  return (
    <main className="page">
      <div className="page-head">
        <h1 className="page-title">Upload or Record</h1>
        <p className="page-subtitle">
          Audio is transcribed on-device. Only short text snippets ever reach the cloud model.
        </p>
      </div>

      <div className="upload-grid">
        <Dropzone onFiles={handleDroppedFiles} />
        <Recorder onCapture={handleRecordingCapture} />
      </div>

      <h2 className="queue-section-title">Upload queue</h2>
      {queue.length > 0 ? (
        <div className="upload-queue">
          {queue.map((r, i) => <QueueRow key={r.id} row={r} index={i} />)}
        </div>
      ) : (
        <div className="empty-state">
          <div className="empty-icon"><Icons.Inbox size={30} /></div>
          <p className="empty-sub">
            No files queued. Drop a recording above or start a live capture.
          </p>
        </div>
      )}
    </main>
  );
}
