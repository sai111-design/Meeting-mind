# MeetingMind — Structural Wireframes

> Low-fidelity wireframe layouts generated via Stitch MCP.  
> **Purpose**: Define component placement, user flow, grid structure, and responsive behavior.  
> **Scope**: Colors and complex styling are intentionally omitted — structure only.

---

## Stitch Project Reference

- **Project**: MeetingMind (`projects/16977418701199341433`)
- **Screen IDs**:
  - MeetingList: `fd4ca4affa5a4ab4b6b5f9823080777c`
  - MeetingUpload: `52fe2d79007e4bb192a1453c49c52aca`
  - MeetingDetail: `003655a5ce3844d9beb372f48649715b`

---

## 1. MeetingList Wireframe

### Structural Layout (Desktop — >1024px)

```
┌──────────────────────────────────────────────────────────────────────┐
│  HEADER BAR                                                          │
│  ┌─ Logo ──┐                                    ┌─ CTA Button ────┐ │
│  │MeetingMind│  ← app name, top-left             │ Upload / Record │ │
│  └──────────┘                                    └─────────────────┘ │
│                                                                      │
│  Meetings                    ← page title, 32px Inter 700            │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│  FILTER BAR                                                          │
│  [● All] [● Queued] [● Processing] [● Complete] [● Failed]          │
│   ↑ pill toggles with 6px status dots, uppercase --text-xs           │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│  MEETING CARDS (vertical list)                                       │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  ┃ Q3 Planning Review                              [COMPLETE] [>] │ │
│  ┃ Jun 2, 2026 · 2:30 PM · 47 min                                │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│  ↑ 3px left accent bar │ title (17px) │ mono date │ status pill │ > │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  ┃ Design Sprint Kickoff                         [PROCESSING] [>] │ │
│  ┃ Jun 1, 2026 · 10:00 AM · 62 min                               │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  ┃ Client Onboarding Call                          [COMPLETE] [>] │ │
│  ┃ May 30, 2026 · 3:15 PM · 34 min                               │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  ┃ Engineering Standup                              [QUEUED]  [>] │ │
│  ┃ May 29, 2026 · 9:00 AM · 15 min                               │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  ┃ Budget Discussion                                [FAILED]  [>] │ │
│  ┃ May 28, 2026 · 4:00 PM · 58 min                               │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│  EMPTY STATE (shown when list is empty)                              │
│                                                                      │
│                    [  ☁  icon placeholder  ]                         │
│                    No meetings yet                                   │
│          Upload or record your first meeting to get started          │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

### Card Anatomy

```
┌───┬──────────────────────────────────────────────────────────┬────┐
│ ┃ │  Title (--text-h3, 17px, weight 500)                     │ >  │
│ ┃ │  Date · Time · Duration (--text-mono, 13px)   [STATUS]   │    │
│ ┃ │                                                          │    │
└───┴──────────────────────────────────────────────────────────┴────┘
  ↑                                                    ↑         ↑
  3px accent bar                              status pill     chevron
  colored by status                           right-aligned   16px
```

### Arrangement Decision: **Vertical List** (not Grid)

- **Default**: Single-column vertical list on all breakpoints
- **Wide Desktop** (>1200px): Optional 2-column grid expansion
- **Rationale**: Meetings are scanned sequentially by time. A vertical list with horizontal cards maximizes scanability of title + date + status in a single eye sweep.

### Status Badge Positioning

- Badges sit **inline-right** within the card content area, before the chevron
- Each badge is a pill shape: `--text-xs` uppercase, status-colored bg/text/border
- The 3px **left accent bar** provides redundant status encoding (accessibility)

### Responsive Behavior

| Breakpoint | Behavior |
|---|---|
| Desktop >1024px | Full layout, 1200px max-width, 40px padding |
| Tablet 640–1024px | Single column, 24px padding, cards stretch full width |
| Mobile <640px | Single column, 16px padding, card min-height reduces to 64px |

---

## 2. MeetingUpload Wireframe

### Structural Layout (Desktop — >1024px)

```
┌──────────────────────────────────────────────────────────────────────┐
│  HEADER: MeetingMind branding                                        │
│  Section Title: "Upload or Record"                                   │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─ FILE DROPZONE (60%) ──────────────┐  ┌─ LIVE RECORDER (40%) ──┐ │
│  │                                     │  │                         │ │
│  │         ┌───────────────┐           │  │      ┌──────────┐      │ │
│  │         │  ☁ upload     │           │  │      │          │      │ │
│  │         │   cloud icon  │           │  │      │   ⏺ MIC  │      │ │
│  │         └───────────────┘           │  │      │  56px ⌀  │      │ │
│  │                                     │  │      └──────────┘      │ │
│  │   "Drop audio file or click         │  │    "Start Recording"   │ │
│  │         to browse"                  │  │                         │ │
│  │                                     │  │  ┌─ Waveform ────────┐ │ │
│  │   MP3, WAV, M4A, WebM — Max 500MB  │  │  │ ▁▃▅▇▅▃▁▃▅▇▅▃▁   │ │ │
│  │                                     │  │  └───────────────────┘ │ │
│  │   - - - - - - - - - - - - - - - -  │  │                         │ │
│  │   ↑ 2px dashed border, 20px radius  │  │      00 : 00           │ │
│  │     min-height: 200px               │  │    (mono timer)        │ │
│  │                                     │  │                         │ │
│  │                                     │  │   [⏸ Pause] [⏹ Stop]  │ │
│  │                                     │  │    40px circular btns   │ │
│  └─────────────────────────────────────┘  └─────────────────────────┘ │
│           ↑ 24px gap between panels ↑                                │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│  UPLOAD QUEUE                                                        │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │ 📄 team-meeting-jun02.mp3    24.1 MB   [████████░░] 78%       │  │
│  ├────────────────────────────────────────────────────────────────┤  │
│  │ 📄 client-call-may30.wav     156.2 MB  [░░░░░░░░░░] Queued    │  │
│  └────────────────────────────────────────────────────────────────┘  │
│  ↑ 3px progress bars, --radius-full ends                             │
│  ↑ slide-up-reveal entrance, staggered 50ms                         │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

### Dropzone Structure

- **Dimensions**: min-height 200px, full width of left panel
- **Border**: 2px dashed, 8px dash / 6px gap pattern
- **Border-radius**: 20px (`--radius-xl`) — largest radius in system
- **Center content**: Cloud icon (24px) + instructional text + format note
- **States**:
  - Default → dashed border
  - Drag-over → solid primary border + ghost tint background
  - File accepted → 300ms green flash on border

### Live Recorder Controls

- **Record Button**: 56px circular, centered in panel
  - Default: mic icon
  - Active recording: red bg, pulse ring animation, icon swaps to stop square
- **Waveform**: 4px height horizontal bar with amplitude segments
- **Timer**: `00:00` in JetBrains Mono, centered below waveform
- **Control buttons**: Pause + Stop, each 40px circular

### Grid Structure

| Panel | Width | Notes |
|---|---|---|
| File Dropzone | 60% | Left panel |
| Live Recorder | 40% | Right panel |
| Gap | 24px | `--space-6` between panels |
| Upload Queue | 100% | Full width, below both panels |

### Responsive Behavior

| Breakpoint | Behavior |
|---|---|
| Desktop >1024px | Side-by-side 60/40 split |
| Tablet 640–1024px | Panels stack vertically, dropzone on top |
| Mobile <640px | Stacked, dropzone min-height reduces to 140px |

---

## 3. MeetingDetail Wireframe

### Structural Layout (Desktop — >1024px)

```
┌──────────────────────────────────────────────────────────────────────┐
│  HEADER BAR                                                          │
│  ← Back to Meetings              Q3 Planning Review       [COMPLETE]│
│                                  Jun 2, 2026 · 2:30 PM · 47 min     │
│  ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─  │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│  PIPELINE PROGRESS STEPPER (horizontal)                              │
│                                                                      │
│    (✓)───────(✓)───────(✓)───────(●)- - - -(○)                      │
│   TRANS-    SUMMA-    DECI-     ACTIONS   REVIEW                     │
│   CRIBING   RIZING    SIONS    (active)  (pending)                   │
│                                                                      │
│  [████████████████████████████████████████░░░░░░░░░░░░░░░░░] 70%    │
│                                              ~2m 15s remaining       │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─ SUMMARY (full width) ────────────────────────────────────────┐  │
│  │  ◆ Summary                                                     │  │
│  │  ──────────────────────────────────────────────────────────    │  │
│  │  Lorem ipsum summary paragraph one spanning full width...      │  │
│  │                                                                │  │
│  │  Second paragraph of the AI-generated meeting summary with     │  │
│  │  key discussion points highlighted...                          │  │
│  │                                                                │  │
│  │  Third paragraph covering final outcomes...                    │  │
│  │                                                                │  │
│  │  [BUDGET] [Q3 TARGETS] [HIRING] [ROADMAP]  ← topic tag pills  │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                          ↕ 24px gap                                  │
│  ┌─ DECISIONS (50%) ──────────┐  ┌─ ACTION ITEMS (50%) ──────────┐ │
│  │  Decisions              [4] │  │  Action Items             [3] │ │
│  │  ──────────────────────────│  │  ─────────────────────────────│ │
│  │  ┃ Approved Q3 budget of  │  │  ○ Draft revised budget       │ │
│  │  ┃ $2.4M for engineering  │  │    proposal                   │ │
│  │  ┃ Discussed during budget│  │    Sarah K. · Jun 15           │ │
│  │  ┃ review segment  12:34  │  │  ─────────────────────────────│ │
│  │  │─────────────────────── │  │  ○ Schedule vendor demo       │ │
│  │  ┃ Moved launch date to   │  │    for new tool               │ │
│  │  ┃ Q4 to accommodate      │  │    Mike R. · Jun 20           │ │
│  │  ┃ hiring pipeline         │  │  ─────────────────────────────│ │
│  │  ┃ Timeline discussion     │  │  ○ Update project roadmap    │ │
│  │  ┃               15:22    │  │    with new milestones         │ │
│  │  │─────────────────────── │  │    Unassigned · —             │ │
│  │  ┃ Approved remote-first  │  │                               │ │
│  │  ┃ policy for engineering │  │                               │ │
│  │  │─────────────────────── │  │                               │ │
│  │  ┃ Paused ML integration  │  │                               │ │
│  │  ┃ until Q4               │  │                               │ │
│  └────────────────────────────┘  └───────────────────────────────┘ │
│                          ↕ 24px gap                                  │
│  ┌─ QUESTIONS (full width) ──────────────────────────────────────┐  │
│  ┃  Open Questions                                            [2] │  │
│  ┃  ──────────────────────────────────────────────────────────    │  │
│  ┃  ? What is the timeline for the new hire onboarding?           │  │
│  ┃    — raised by John D.                                         │  │
│  ┃  ──────────────────────────────────────────────────────────    │  │
│  ┃  ? Should we revisit the Q3 OKR targets given budget changes? │  │
│  ┃    — raised by Sarah K.                                        │  │
│  └────────────────────────────────────────────────────────────────┘  │
│  ↑ 3px left accent border on entire card (callout style)             │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

### Pipeline Progress Stepper — Structure Decision

**Desktop**: **Horizontal** stepper (chosen)

```
Node Legend:
  (✓) = Completed  — solid filled circle, checkmark icon
  (●) = Active     — primary colored circle, pulse ring animation
  (○) = Pending    — outlined circle, ghost icon

Track Legend:
  ─── = Completed segment  — solid 2px line
  - - = Pending segment    — dashed 2px line

Node size: 36px diameter
Label position: Below each node
Label style: --text-xs, uppercase
```

**Mobile (<640px)**: Switches to **Vertical** stepper

```
  (✓) TRANSCRIBING ✓
   │
  (✓) SUMMARIZING ✓
   │
  (✓) DECISIONS ✓
   │
  (●) ACTIONS ← active
   ┊
  (○) REVIEW
```

### Result Panels — Screen Real Estate Allocation

| Panel | Width | Position | Rationale |
|---|---|---|---|
| Summary | 100% | Row 1 | Full-width for comfortable reading of multi-paragraph text |
| Decisions | 50% | Row 2, Left | Paired with Action Items for cross-referencing |
| Action Items | 50% | Row 2, Right | Structured rows benefit from side-by-side comparison with Decisions |
| Questions | 100% | Row 3 | Full-width, distinguished with 3px left callout border |

- All panels separated by `--space-6` (24px) vertical gap
- 2-column grid uses `--space-6` (24px) horizontal gap

### Panel Internal Structure

```
┌─────────────────────────────────────────────┐  ← 1px border, 10px radius
│  ┌─ HEADER ──────────────────────────────┐  │
│  │  [icon]  Panel Title           [count]│  │  ← --space-4 padding
│  └───────────────────────────────────────┘  │
│  ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─  │  ← 1px separator
│  ┌─ BODY ────────────────────────────────┐  │
│  │  Content rows / paragraphs            │  │  ← --space-5 padding
│  │  separated by 1px subtle borders      │  │
│  └───────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```

### Responsive Behavior

| Breakpoint | Pipeline | Panels | Padding |
|---|---|---|---|
| Desktop >1024px | Horizontal stepper | 2-column grid for Decisions + Actions | 40px |
| Tablet 640–1024px | Horizontal stepper | All panels stack single column | 24px |
| Mobile <640px | **Vertical** stepper | All panels stack single column | 16px |

---

## 4. User Flow Summary

```
                    ┌──────────────┐
                    │  App Entry   │
                    └──────┬───────┘
                           │
                    ┌──────▼───────┐
              ┌─────│ MeetingUpload │─────┐
              │     └──────┬───────┘      │
         [drop file]       │        [start recording]
              │            │              │
              ▼            │              ▼
        Upload Queue       │      Live Waveform
              │            │        + Timer
              └────────────┼──────────────┘
                           │
                    ┌──────▼───────┐
                    │  Processing  │
                    │  (pipeline)  │
                    └──────┬───────┘
                           │
                    ┌──────▼───────┐
                    │ MeetingList  │
                    │ (browse all) │
                    └──────┬───────┘
                           │
                    [click card]
                           │
                    ┌──────▼───────┐
                    │MeetingDetail │
                    │ (full view)  │
                    └──────────────┘
```

---

## 5. Grid Constants (shared across all views)

| Token | Value | Usage |
|---|---|---|
| Max content width | 1200px | All views |
| Desktop padding | 40px (`--space-8`) | Horizontal page margins |
| Tablet padding | 24px (`--space-6`) | Horizontal page margins |
| Mobile padding | 16px (`--space-4`) | Horizontal page margins |
| Column gap | 24px (`--space-6`) | Multi-column panel layouts |
| Vertical section gap | 24px (`--space-6`) | Between major sections |
| Card padding (body) | 20px (`--space-5`) | Inside card content area |
| Card padding (header) | 16px (`--space-4`) | Inside card header/footer |
| Card border-radius | 10px (`--radius-md`) | All cards and panels |
| Dropzone border-radius | 20px (`--radius-xl`) | Upload dropzone only |

---

*These wireframes define the structural skeleton of MeetingMind. All measurements reference tokens from [design.md](file:///c:/Users/saini/Desktop/meetingmind/Agent/design.md). Colors, gradients, shadows, and animations should be applied during the high-fidelity design phase.*
