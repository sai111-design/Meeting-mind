/**
 * MeetingMind icon set — outlined 1.5px-stroke SVGs (Lucide-style).
 * Color inherits from parent via currentColor.
 */

function Svg({ size = 20, children, fill = 'none', ...rest }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill={fill}
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      {...rest}
    >
      {children}
    </svg>
  );
}

const Icons = {
  Logo: ({ size = 16 }) => (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="white"
      strokeWidth="2.2"
      strokeLinecap="round"
    >
      <line x1="7" y1="9" x2="7" y2="15" />
      <line x1="12" y1="5" x2="12" y2="19" />
      <line x1="17" y1="11" x2="17" y2="13" />
    </svg>
  ),
  UploadCloud: (p) => (
    <Svg {...p}>
      <path d="M12 13v8" />
      <path d="m8 17 4-4 4 4" />
      <path d="M20 16.5A4.5 4.5 0 0 0 17 8.2 6 6 0 0 0 5.2 9.6 4 4 0 0 0 5 17.5" />
    </Svg>
  ),
  Mic: (p) => (
    <Svg {...p}>
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M6 11a6 6 0 0 0 12 0" />
      <line x1="12" y1="17" x2="12" y2="21" />
    </Svg>
  ),
  Stop: (p) => (
    <Svg {...p} fill="currentColor" stroke="none">
      <rect x="7" y="7" width="10" height="10" rx="2" />
    </Svg>
  ),
  Pause: (p) => (
    <Svg {...p}>
      <line x1="9" y1="6" x2="9" y2="18" />
      <line x1="15" y1="6" x2="15" y2="18" />
    </Svg>
  ),
  ChevronRight: (p) => (
    <Svg {...p}>
      <path d="m9 6 6 6-6 6" />
    </Svg>
  ),
  ArrowLeft: (p) => (
    <Svg {...p}>
      <path d="M19 12H5" />
      <path d="m12 19-7-7 7-7" />
    </Svg>
  ),
  Check: (p) => (
    <Svg {...p} strokeWidth="2">
      <path d="M20 6 9 17l-5-5" />
    </Svg>
  ),
  X: (p) => (
    <Svg {...p} strokeWidth="2">
      <path d="M18 6 6 18" />
      <path d="m6 6 12 12" />
    </Svg>
  ),
  Question: (p) => (
    <Svg {...p}>
      <path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3" />
      <line x1="12" y1="17" x2="12.01" y2="17" />
    </Svg>
  ),
  Diamond: (p) => (
    <Svg {...p} fill="currentColor" stroke="none">
      <path d="M12 3 21 12 12 21 3 12z" />
    </Svg>
  ),
  Gavel: (p) => (
    <Svg {...p}>
      <path d="m14.5 12.5-8 8a2.12 2.12 0 1 1-3-3l8-8" />
      <path d="m16 16 6-6" />
      <path d="m8 8 6-6" />
      <path d="m9 7 8 8" />
      <path d="m21 11-8-8" />
    </Svg>
  ),
  ListChecks: (p) => (
    <Svg {...p}>
      <path d="m3 7 2 2 4-4" />
      <path d="m3 17 2 2 4-4" />
      <line x1="13" y1="6" x2="21" y2="6" />
      <line x1="13" y1="18" x2="21" y2="18" />
    </Svg>
  ),
  FileAudio: (p) => (
    <Svg {...p}>
      <path d="M14 2v5h5" />
      <path d="M19 8v12a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h7z" />
      <path d="M9 14v2" />
      <path d="M12 12v6" />
      <path d="M15 14v2" />
    </Svg>
  ),
  Inbox: (p) => (
    <Svg {...p} size={p.size || 28}>
      <path d="M22 12h-6l-2 3h-4l-2-3H2" />
      <path d="M5.5 6h13a2 2 0 0 1 1.8 1.1L22 12v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-6l3.7-4.9A2 2 0 0 1 5.5 6z" />
    </Svg>
  ),
  Alert: (p) => (
    <Svg {...p} size={p.size || 22}>
      <path d="M10.3 3.3 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.3a2 2 0 0 0-3.4 0z" />
      <line x1="12" y1="9" x2="12" y2="13" />
      <line x1="12" y1="17" x2="12.01" y2="17" />
    </Svg>
  ),
  Refresh: (p) => (
    <Svg {...p}>
      <path d="M21 12a9 9 0 1 1-2.6-6.4" />
      <path d="M21 4v5h-5" />
    </Svg>
  ),
  Transcript: (p) => (
    <Svg {...p}>
      <line x1="4" y1="7" x2="20" y2="7" />
      <line x1="4" y1="12" x2="14" y2="12" />
      <line x1="4" y1="17" x2="17" y2="17" />
    </Svg>
  ),
  Trash: (p) => (
    <Svg {...p}>
      <path d="M3 6h18" />
      <path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
      <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" />
      <line x1="10" y1="11" x2="10" y2="17" />
      <line x1="14" y1="11" x2="14" y2="17" />
    </Svg>
  ),
};

export default Icons;
