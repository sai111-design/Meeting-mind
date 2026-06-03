/**
 * Atmospheric background layer — aurora glow or warm-bloom failure tint.
 * mode: "static" | "breathe" | "failed"
 */

export default function Atmosphere({ mode = 'static' }) {
  const cls =
    'atmosphere' +
    (mode === 'breathe' ? ' breathe' : mode === 'failed' ? ' failed' : '');
  return <div className={cls} aria-hidden="true" />;
}
