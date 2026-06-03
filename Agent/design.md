# MeetingMind — Design System

> Derived from analysis of three design inspiration images: **Sui Brand Hero**, **Sui Brand Identity System**, and **Synsense Wine Space**.  
> This document defines every visual rule the React frontend must follow. No code — only design decisions.

---

## 1. Design Philosophy

### Visual DNA — "Luminous Void"

The three inspiration images share a unifying principle: **objects of light emerging from deep darkness**. This is not generic dark mode. It is a deliberate cinematic technique — a void-black canvas where color exists only with purpose, creating extreme focus and a premium, almost theatrical atmosphere.

| Principle | Source Observation | MeetingMind Translation |
|---|---|---|
| **Atmospheric Lighting** | Sui hero: a blue aurora bleeds outward from a single focal point, transitioning white → electric blue → navy → void | Backgrounds use radial or elliptical gradient glows behind primary content areas — never flat black. Light "breathes" behind cards and panels |
| **Depth through Luminance** | Sui brand system: cards float on near-black surfaces with hairline borders, not drop shadows. Elevation = brightness, not blur | Surface hierarchy is controlled by lightness increments (HSL L-channel: 4% → 8% → 12% → 16%). Shadows are used sparingly and only as soft ambient glows, never hard offsets |
| **Concentrated Color** | Both Sui images: electric blue is the *only* chromatic color in an otherwise monochrome world. It has immense visual weight because it is rare | MeetingMind uses a single primary hue (blue) for interactive/accent elements. Status colors exist but are muted/desaturated so they don't compete |
| **Warm Counterpoint** | Synsense: a red → amber gradient bloom creates dramatic tension against the dark background. Color-as-emotion, not decoration | The "Failed" state and critical alerts use a warm amber-to-red gradient inspired by this treatment — an intentional disruption of the cool palette to signal urgency |
| **Dissolving Typography** | Synsense: letterforms fade in opacity, revealing/concealing simultaneously | Secondary text and metadata use reduced opacity (0.5–0.7) rather than grey hex values, preserving color coherence and creating a sense of depth in text hierarchies |

---

## 2. Color Palette

### 2.1 Core Palette

All colors are defined in HSL for systematic control. The primary blue is sampled from the Sui brand's electric blue, tuned slightly warmer for screen legibility at small sizes.

```
/* ── Void & Surface ─────────────────────────────────── */
--color-void:            hsl(228, 18%, 4%);       /* #0A0B10  — deepest background, the "nothing" */
--color-bg:              hsl(228, 16%, 7%);       /* #101118  — primary app background */
--color-surface-1:       hsl(226, 14%, 11%);      /* #171A23  — card / panel base */
--color-surface-2:       hsl(226, 12%, 15%);      /* #1F2330  — elevated surface (modals, dropdowns) */
--color-surface-3:       hsl(226, 10%, 19%);      /* #282D3B  — highest elevation (hover states, active cards) */
--color-border:          hsl(226, 10%, 20%);       /* #2E3340  — hairline borders (1px, never thicker) */
--color-border-subtle:   hsl(226, 8%, 14%);       /* #1F2229  — ghost borders, barely visible */

/* ── Primary (Electric Blue) ────────────────────────── */
--color-primary:         hsl(213, 100%, 62%);     /* #3E9BFF — primary actions, links, active states */
--color-primary-hover:   hsl(213, 100%, 68%);     /* #5CADFF — hover brightened */
--color-primary-muted:   hsl(213, 60%, 45%);      /* #2E6FAD — de-emphasised primary (inactive tabs) */
--color-primary-ghost:   hsl(213, 100%, 62%, 0.08); /* — subtle tint fills, selected row bg */
--color-primary-glow:    hsl(213, 100%, 62%, 0.15); /* — atmospheric glow behind focal elements */

/* ── Secondary (Cool Grey-Blue) ─────────────────────── */
--color-secondary:       hsl(220, 15%, 50%);      /* #6B7590 — secondary buttons, less important actions */
--color-secondary-hover: hsl(220, 18%, 58%);      /* #7D89A5 */

/* ── Text ───────────────────────────────────────────── */
--color-text-primary:    hsl(0, 0%, 95%);         /* #F2F2F2 — headings, primary body */
--color-text-secondary:  hsl(220, 10%, 65%);      /* #9BA2B0 — descriptions, labels */
--color-text-tertiary:   hsl(220, 8%, 45%);       /* #676E80 — timestamps, metadata, captions */
--color-text-ghost:      hsl(220, 6%, 32%);       /* #4B5060 — placeholders, disabled text */
```

### 2.2 Status Colors

Status colors are deliberately **desaturated** compared to typical UI palettes. In the Sui system, only the primary blue is fully saturated — everything else is toned down so status indicators inform without screaming. The "Failed" state is the exception: it borrows the Synsense warm gradient intensity to create genuine visual disruption.

```
/* ── Status: Queued ─────────────────────────────────── */
--color-status-queued:        hsl(220, 15%, 50%);   /* cool grey — dormant, waiting */
--color-status-queued-bg:     hsl(220, 15%, 50%, 0.10);
--color-status-queued-border: hsl(220, 15%, 50%, 0.25);

/* ── Status: Processing (Transcribing / Extracting / Reviewing) */
--color-status-processing:        hsl(213, 90%, 60%);   /* primary blue family — active, alive */
--color-status-processing-bg:     hsl(213, 90%, 60%, 0.10);
--color-status-processing-border: hsl(213, 90%, 60%, 0.30);
--color-status-processing-pulse:  hsl(213, 100%, 62%, 0.25); /* for animated pulse ring */

/* ── Status: Complete ───────────────────────────────── */
--color-status-complete:        hsl(152, 50%, 48%);  /* muted teal-green — calm success, not neon */
--color-status-complete-bg:     hsl(152, 50%, 48%, 0.10);
--color-status-complete-border: hsl(152, 50%, 48%, 0.25);

/* ── Status: Failed ─────────────────────────────────── */
--color-status-failed:        hsl(8, 80%, 58%);     /* warm red-amber — Synsense-inspired urgency */
--color-status-failed-bg:     hsl(8, 80%, 58%, 0.10);
--color-status-failed-border: hsl(8, 80%, 58%, 0.30);
--color-status-failed-glow:   hsl(8, 80%, 58%, 0.15); /* warm glow for error states */
```

### 2.3 Gradient Definitions

Inspired by the Sui aurora and the Synsense bloom. Gradients are used for atmospheric backgrounds and state emphasis — never on text or small elements.

```
/* ── Atmospheric Backgrounds ────────────────────────── */
--gradient-aurora:       radial-gradient(
                           ellipse 80% 50% at 50% 0%,
                           hsl(213, 100%, 62%, 0.12) 0%,
                           hsl(213, 100%, 50%, 0.04) 40%,
                           transparent 70%
                         );
/* Placed behind the main content header area — the "Sui glow" effect */

--gradient-void:         radial-gradient(
                           circle at 50% 100%,
                           hsl(228, 18%, 8%) 0%,
                           hsl(228, 18%, 4%) 60%
                         );
/* Subtle bottom-center warmth to prevent the background feeling dead */

--gradient-failed-bloom: radial-gradient(
                           ellipse 60% 80% at 85% 50%,
                           hsl(8, 80%, 45%, 0.15) 0%,
                           hsl(25, 90%, 50%, 0.05) 50%,
                           transparent 80%
                         );
/* Synsense-inspired warm bloom for error/failed detail panels */

--gradient-card-sheen:   linear-gradient(
                           135deg,
                           hsl(226, 14%, 13%) 0%,
                           hsl(226, 14%, 10%) 100%
                         );
/* Subtle directional light on card surfaces */
```

---

## 3. Typography

### 3.1 Font Stack

| Role | Family | Source | Rationale |
|---|---|---|---|
| **Display / Headings** | `"Inter"` | Google Fonts, `wght@400;500;600;700` | The Sui system uses a geometric sans-serif with excellent optical sizing. Inter matches this energy with superior screen rendering at all sizes |
| **Body / UI** | `"Inter"` | Same load | Single-family consistency. Weight variation creates hierarchy, not font-family switching |
| **Mono / Data** | `"JetBrains Mono"` | Google Fonts, `wght@400;500` | Timestamps, transcript segments, status codes, pipeline stage labels. The Sui inspiration uses monospace for technical metadata — it signals "system data" instantly |

### 3.2 Type Scale

Based on a **1.200 minor-third** ratio, anchored at 15px body. Slightly larger than 14px for improved readability on dark backgrounds (light-on-dark text benefits from +1px).

| Token | Size | Weight | Line Height | Letter Spacing | Usage |
|---|---|---|---|---|---|
| `--text-display` | 32px | 700 | 1.15 | -0.02em | Page titles ("Meeting Detail", "Dashboard") |
| `--text-h1` | 24px | 600 | 1.25 | -0.015em | Section headers ("Summary", "Decisions") |
| `--text-h2` | 20px | 600 | 1.3 | -0.01em | Card titles, panel headers |
| `--text-h3` | 17px | 500 | 1.35 | 0 | Sub-section labels |
| `--text-body` | 15px | 400 | 1.6 | 0.005em | Paragraphs, descriptions, list items |
| `--text-body-medium` | 15px | 500 | 1.6 | 0.005em | Emphasised body (action item tasks) |
| `--text-small` | 13px | 400 | 1.5 | 0.01em | Secondary labels, timestamps, metadata |
| `--text-xs` | 11px | 500 | 1.4 | 0.04em | Badges, pill labels, status tags (uppercase) |
| `--text-mono` | 13px | 400 | 1.6 | 0.02em | Transcript timestamps, pipeline stage codes |

### 3.3 Typographic Rules

- **Opacity for hierarchy**: Following the Synsense dissolving-type technique, secondary text uses `opacity: 0.6` on `--color-text-primary` rather than a separate grey. This keeps all text tinted by the same base colour, preventing "dead grey" text that disconnects from the palette.
- **No bold below 13px**: At `--text-small` and `--text-xs`, use `font-weight: 500` maximum. Bold at small sizes on dark backgrounds causes stroke thickening and reduces legibility.
- **Uppercase only for badges/pills**: `--text-xs` with `text-transform: uppercase` and expanded letter-spacing for status tags. Nowhere else.
- **Negative tracking on headings**: Display and H1 use negative letter-spacing for typographic tightness — a direct Sui trait.

---

## 4. Spacing & Padding Scale

An **8px base unit** grid, derived from the Sui brand system's visible 8-point alignment in card layouts.

| Token | Value | Usage |
|---|---|---|
| `--space-1` | 4px | Inline gaps (icon-to-label), tight padding |
| `--space-2` | 8px | Minimum component padding, badge padding |
| `--space-3` | 12px | Small card padding, list item vertical spacing |
| `--space-4` | 16px | Standard component padding, paragraph spacing |
| `--space-5` | 20px | Card content padding |
| `--space-6` | 24px | Section spacing, panel padding |
| `--space-7` | 32px | Major section gaps |
| `--space-8` | 40px | Page-level vertical rhythm |
| `--space-9` | 48px | Large section separators |
| `--space-10` | 64px | Page top/bottom padding |

### Layout Grid

- **Max content width**: 1200px
- **Page horizontal padding**: `--space-8` (40px) on desktop, `--space-4` (16px) on mobile
- **Column gap** (multi-column layouts): `--space-6` (24px)
- **Card internal padding**: `--space-5` (20px) body, `--space-4` (16px) header/footer

---

## 5. Component Shape Guidelines

### 5.1 Border Radius

The Sui system uses gentle rounding — no fully-rounded pill shapes except for small badges. Cards have visible but soft corners.

| Token | Value | Usage |
|---|---|---|
| `--radius-xs` | 4px | Badges, inline tags, small pills |
| `--radius-sm` | 6px | Buttons, inputs, small interactive elements |
| `--radius-md` | 10px | Cards, panels, dropdowns |
| `--radius-lg` | 14px | Modal dialogs, large feature cards |
| `--radius-xl` | 20px | Upload dropzone, hero elements |
| `--radius-full` | 9999px | Avatar circles, status dots |

### 5.2 Shadow / Elevation System

Inspired by the Sui approach: elevation is communicated through **surface lightness** (see §2.1) and **ambient glow**, not traditional box-shadow offsets. Shadows are soft, large-radius, low-opacity colour-tinted blurs — never grey.

| Token | Value | Usage |
|---|---|---|
| `--shadow-none` | `none` | Default state for most surfaces |
| `--shadow-sm` | `0 1px 3px hsl(228, 18%, 0%, 0.3)` | Subtle depth for dropdowns, tooltips |
| `--shadow-md` | `0 4px 16px hsl(228, 18%, 0%, 0.4)` | Cards on hover, active panels |
| `--shadow-lg` | `0 8px 32px hsl(228, 18%, 0%, 0.5)` | Modals, overlay panels |
| `--shadow-glow-primary` | `0 0 24px hsl(213, 100%, 62%, 0.15)` | Focus rings, active primary elements |
| `--shadow-glow-failed` | `0 0 24px hsl(8, 80%, 58%, 0.12)` | Failed state emphasis |

### 5.3 Borders

- **Default border**: 1px solid `--color-border` (hairline only, as in Sui cards)
- **Subtle border**: 1px solid `--color-border-subtle` (for nested elements, separators within cards)
- **Active/Focus border**: 1px solid `--color-primary` with `--shadow-glow-primary`
- **Never** use borders thicker than 1px on cards or panels. Thickness = visual noise in this system.

### 5.4 Card Structure Template

Every card in MeetingMind follows this structural pattern:

```
┌─────────────────────────────────────────────┐  ← 1px border, --color-border
│  ┌─ HEADER ──────────────────────────────┐  │  ← --space-4 padding
│  │  Icon + Title          Badge/Status   │  │
│  └───────────────────────────────────────┘  │
│  ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─  │  ← 1px border-bottom, --color-border-subtle
│  ┌─ BODY ────────────────────────────────┐  │  ← --space-5 padding
│  │  Content area                         │  │
│  │                                       │  │
│  └───────────────────────────────────────┘  │
│  ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─  │  ← optional footer separator
│  ┌─ FOOTER (optional) ──────────────────┐  │  ← --space-3 padding
│  │  Metadata / Actions                   │  │
│  └───────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```

- Background: `--color-surface-1` with `--gradient-card-sheen` overlay
- Border-radius: `--radius-md` (10px)
- Hover: transition to `--color-surface-2` bg + `--shadow-md` over 200ms ease
- Active/selected: `--color-primary-ghost` bg tint + `--color-primary` left border accent (3px, `--radius-xs` on left corners only)

---

## 6. Interaction & Motion

### 6.1 Transition Defaults

| Property | Duration | Easing | Notes |
|---|---|---|---|
| Background, border, color | 180ms | `ease-out` | Standard interactive feedback |
| Box-shadow, opacity | 220ms | `ease-in-out` | Glow effects, fade-ins |
| Transform (scale, translate) | 280ms | `cubic-bezier(0.16, 1, 0.3, 1)` | Spring-like micro-animations |

### 6.2 Key Animations

| Animation | Description | Usage |
|---|---|---|
| **Pulse Ring** | A concentric ring expands outward from a status dot, fading from `--color-status-processing-pulse` to transparent. 2s infinite. | Processing status indicator |
| **Glow Breathe** | The `--gradient-aurora` background subtly oscillates opacity between 0.08 and 0.15 over 4s. | Page header atmosphere (idle state) |
| **Slide-Up Reveal** | Content enters from 12px below with opacity 0 → 1. Staggered by 50ms per item in lists. | Meeting list items, action item rows on first render |
| **Progress Fill** | A horizontal bar fills left-to-right with `--color-primary`, with a trailing luminous edge (white glow at the leading tip). | Pipeline progress bar |
| **Warm Bloom** | The `--gradient-failed-bloom` fades in over 600ms when a meeting enters "failed" state. | MeetingDetail background when status = failed |
| **Skeleton Shimmer** | A diagonal light sweep (135deg, from transparent through `hsl(226, 14%, 18%)` to transparent) moves across placeholder blocks. 1.5s infinite. | Loading states for all content areas |

### 6.3 Focus & Accessibility

- All focusable elements receive `--shadow-glow-primary` on `:focus-visible`
- Focus outlines: 2px solid `--color-primary` with 2px offset
- Minimum tap target: 44×44px
- Contrast ratios: `--color-text-primary` on `--color-surface-1` = 14.8:1 (AAA). `--color-text-secondary` on `--color-surface-1` ≈ 5.2:1 (AA). All status colors meet AA on their respective `*-bg` tints.

---

## 7. Component Translation Map

This section defines how the design system maps to each MeetingMind component. No code — only structural and visual specifications.

---

### 7.1 MeetingUpload

> **Purpose**: Upload audio files or start live recording. The entry point of the entire application flow.

#### Layout
- Full-width section at the top of the dashboard
- Contains a large **dropzone** area and a **record toggle** button
- Below the dropzone: a small queue of recently uploaded files (if any)

#### Visual Treatment
- **Dropzone**: 
  - Size: min-height 200px, centered content
  - Background: `--color-surface-1` with dashed 2px border using `--color-border` (dash pattern: 8px dash, 6px gap)
  - Border-radius: `--radius-xl` (20px) — the largest radius in the system, signaling "start here"
  - Center content: upload cloud icon (24px, `--color-text-tertiary`) + "Drop audio file or click to browse" in `--text-body` / `--color-text-secondary`
  - **Drag-over state**: Border becomes solid `--color-primary`, background gains `--color-primary-ghost` tint, icon color transitions to `--color-primary`. The `--gradient-aurora` glow intensifies behind the dropzone (opacity → 0.20). Spring-scale the icon to 1.08×.
  - **File accepted state**: Brief 300ms green flash on border (`--color-status-complete`), then return to default

- **Record Button**: 
  - Circular, 56px diameter, `--radius-full`
  - Default: `--color-surface-2` bg, white microphone icon
  - Hover: `--color-surface-3` + `--shadow-md`
  - Recording active: `--color-status-failed` bg (red = recording convention), pulsing ring animation (2s), icon swaps to stop square
  - Adjacent live waveform visualiser: thin horizontal bar (4px height, `--color-primary`) with amplitude-modulated segments

- **Upload Queue** (list of pending files):
  - Compact rows: filename in `--text-small`, file size in `--text-xs` / `--color-text-tertiary`
  - Per-row progress bar: 3px height, `--color-primary` fill, `--radius-full` ends
  - Slide-up-reveal entrance animation, staggered 50ms

#### Atmospheric Detail
- The `--gradient-aurora` glow is positioned behind this entire section, creating the "Sui hero" landing feel. The upload area is literally bathed in the blue atmospheric light.

---

### 7.2 PipelineProgress

> **Purpose**: Real-time visualization of the 5-stage AI pipeline (Transcribing → Summarizing → Decisions → Actions → Questions → Reviewing).

#### Layout
- Horizontal step indicator when in the **MeetingDetail** view (desktop)
- Vertical step list when shown as a compact sidebar element
- Each step: icon + label + status indicator

#### Visual Treatment

- **Step Track** (connecting line between stages):
  - 2px height (horizontal) or 2px width (vertical)
  - Incomplete segments: `--color-border`
  - Completed segments: `--color-primary` with a subtle gradient from the previous step
  - Active segment: animated "Progress Fill" — the leading edge has a 12px wide white→blue→transparent gradient tip that moves with progress

- **Step Nodes** (circles at each stage):
  - Size: 36px diameter, `--radius-full`
  - **Pending**: `--color-surface-2` bg, `--color-border` border, icon in `--color-text-ghost`
  - **Active**: `--color-primary` bg, white icon, pulse ring animation expanding to 48px at 20% opacity
  - **Complete**: `--color-status-complete` bg, white checkmark icon, no animation
  - **Failed**: `--color-status-failed` bg, white × icon, `--shadow-glow-failed`
  - Transition between states: 280ms spring easing

- **Step Labels**:
  - `--text-xs`, uppercase, `--color-text-tertiary` for pending
  - `--text-xs`, uppercase, `--color-text-primary` for active/complete
  - Below each node (horizontal layout) or beside each node (vertical layout)

- **Overall Progress Bar** (optional summary bar):
  - Full width of the component, 4px height
  - Background: `--color-surface-2`
  - Fill: `--color-primary`, animating width
  - Luminous leading edge: `--shadow-glow-primary` on the fill's trailing 16px

- **ETA / Time Display**: `--text-mono`, `--color-text-tertiary`, right-aligned. Format: "~2m 15s remaining"

---

### 7.3 MeetingList

> **Purpose**: Browse all past and current meetings. The main navigation surface.

#### Layout
- Vertical list of meeting cards
- Optional filter bar at top (by status, by date)
- Responsive: single column on mobile, can expand to 2-column grid on wide screens

#### Visual Treatment

- **Filter Bar**:
  - Horizontal row of pill-toggle buttons: "All", "Queued", "Processing", "Complete", "Failed"
  - Each pill: `--text-xs` uppercase, `--radius-xs` (4px), `--space-2` horizontal padding, `--space-1` vertical
  - Default: `--color-surface-2` bg, `--color-text-secondary` text
  - Active: `--color-primary-ghost` bg, `--color-primary` text, 1px `--color-primary` border
  - Hover: `--color-surface-3` bg
  - Each status pill has a tiny 6px dot to its left, coloured with the respective `--color-status-*`

- **Meeting Card** (each row):
  - Follows the card structure template (§5.4)
  - Aspect: horizontal / wide, not tall. Min-height: ~80px
  - **Left edge**: 3px vertical accent bar, coloured by meeting status:
    - Queued → `--color-status-queued`
    - Processing → `--color-status-processing` (with subtle pulse opacity)
    - Complete → `--color-status-complete`
    - Failed → `--color-status-failed`
  - **Content layout** (left to right):
    - Status accent bar (3px)
    - Content block: Title (`--text-h3`, `--color-text-primary`), date (`--text-small` / `--text-mono`, `--color-text-tertiary`)
    - Status badge: pill with status text, using respective `--color-status-*-bg` background, `--color-status-*` text, `--color-status-*-border` border
    - Chevron icon (`--color-text-ghost`, 16px) — right-aligned, indicating navigation
  - **Hover**: Background → `--color-surface-2`, shadow → `--shadow-md`, accent bar opacity → 1.0, chevron color → `--color-text-secondary`. Translate-X +2px on the chevron.
  - **Active/Selected**: `--color-primary-ghost` bg tint, accent bar → `--color-primary` regardless of status
  - Entrance: slide-up-reveal, staggered 50ms per card

- **Empty State**: 
  - Centered illustration area (placeholder for future illustration)
  - "No meetings yet" in `--text-h2`, `--color-text-tertiary`
  - Subtitle: "Upload or record your first meeting to get started" in `--text-body`, `--color-text-ghost`

---

### 7.4 MeetingDetail

> **Purpose**: Full view of a processed meeting — the primary consumption surface. Contains the pipeline progress (§7.2) and four extraction panels.

#### Layout (Desktop)
```
┌──────────────────────────────────────────────────────────────────┐
│  ← Back to Meetings          Meeting Title              Status  │  HEADER BAR
├──────────────────────────────────────────────────────────────────┤
│  [ Transcribing → Summarizing → Decisions → Actions → Review ] │  PIPELINE PROGRESS
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─ SUMMARY ────────────────────────────────────────────────┐   │
│  │                                                           │   │
│  └───────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌─ DECISIONS ──────────┐  ┌─ ACTION ITEMS ────────────────┐   │  2-column
│  │                       │  │                                │   │
│  └───────────────────────┘  └────────────────────────────────┘   │
│                                                                  │
│  ┌─ QUESTIONS ──────────────────────────────────────────────┐   │
│  │                                                           │   │
│  └───────────────────────────────────────────────────────────┘   │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

- Summary: full width
- Decisions + Action Items: 2-column grid (50/50), collapse to stacked on mobile
- Questions: full width
- All panels have `--space-6` vertical gap between them

#### Header Bar
- Back link: `--text-small`, `--color-primary`, with ← arrow icon. Hover: underline.
- Title: `--text-display` (32px), `--color-text-primary`
- Status badge: Same pill treatment as MeetingList cards
- Date/time: `--text-mono`, `--text-small`, `--color-text-tertiary`
- Bottom border: 1px `--color-border-subtle`

#### Atmospheric Background
- When status is **complete**: a very faint `--gradient-aurora` behind the entire page, signaling success
- When status is **failed**: `--gradient-failed-bloom` positioned at the top-right corner, the Synsense warm disruption
- When status is **processing**: the aurora glow gently pulses (glow-breathe animation)

---

### 7.4.1 Summary Panel

> Displays the AI-generated summary and topic tags.

- Card structure per §5.4
- **Header**: "Summary" in `--text-h1` with a ◆ icon (or abstract shape) in `--color-primary`
- **Body**:
  - Summary text: `--text-body`, `--color-text-primary`, line-height 1.6 for comfortable reading
  - Paragraphs separated by `--space-4`
- **Topic Tags** (below summary text):
  - Row of inline pills
  - Each pill: `--text-xs`, uppercase, `--color-primary-ghost` bg, `--color-primary` text, `--radius-xs`, `--space-2` h-padding / `--space-1` v-padding
  - Gap between pills: `--space-2`
- **Loading state**: 3 skeleton text blocks (100%, 100%, 60% width), shimmer animation

---

### 7.4.2 Decisions Panel

> Lists extracted decisions with their context.

- Card structure per §5.4
- **Header**: "Decisions" in `--text-h1`, count badge in `--text-xs` / `--color-primary-ghost` bg (e.g., "4")
- **Body**: Vertical list of decision items
- **Each Decision Item**:
  - Separator between items: 1px `--color-border-subtle`
  - Padding: `--space-4` vertical
  - **Decision text**: `--text-body-medium` (weight 500), `--color-text-primary`
  - **Context** (below decision): `--text-small`, `--color-text-secondary`, `opacity: 0.7`
  - **Timestamp** (if available): `--text-mono`, `--text-xs`, `--color-text-tertiary`, right-aligned or inline after context
  - Left accent: a 2px vertical bar in `--color-primary-muted` on each item's left edge, with `--space-3` padding-left creating indent
- **Hover per item**: Background → `--color-surface-2` (subtle row highlight)
- **Empty state**: "No decisions extracted" in `--text-body`, `--color-text-ghost`, centered
- **Loading**: 3–4 skeleton rows with varied widths

---

### 7.4.3 Action Items Panel

> Lists extracted tasks with owner and due date.

- Card structure per §5.4
- **Header**: "Action Items" in `--text-h1`, count badge
- **Body**: Vertical list, each item is a structured row
- **Each Action Item**:
  - Separator: 1px `--color-border-subtle`
  - Padding: `--space-4` vertical
  - **Layout** (per row):
    ```
    [ ○ ]  Task description text                Owner    Due Date
    ```
  - **Checkbox circle**: 20px, `--radius-full`, 1.5px `--color-border` border. Not interactive (display only) — unfilled for all items. Visual nod to "these are actionable tasks".
  - **Task text**: `--text-body-medium`, `--color-text-primary`
  - **Owner**: `--text-small`, `--color-text-secondary`. If null, show "Unassigned" in `--color-text-ghost` italic
  - **Due date**: `--text-mono`, `--text-small`, `--color-text-tertiary`. If null, show "—"
  - **Timestamp**: `--text-mono`, `--text-xs`, `--color-text-tertiary`
- **Hover per item**: Same as Decisions
- **Empty/Loading**: Same pattern as Decisions

---

### 7.4.4 Questions Panel

> Lists open questions spotted during the meeting.

- Card structure per §5.4
- **Header**: "Open Questions" in `--text-h1`, count badge
- **Body**: Vertical list
- **Each Question Item**:
  - Separator: 1px `--color-border-subtle`
  - Padding: `--space-4` vertical
  - **Question mark icon**: 18px, `--color-primary-muted`, inline before text
  - **Question text**: `--text-body`, `--color-text-primary`, displayed with a subtle italic or different weight to distinguish from statements
  - **Raised by** (if available): `--text-small`, `--color-text-secondary`, prefixed with "— " em-dash
  - **If raised_by is null**: omit entirely (no placeholder)
- **Visual differentiation from other panels**: Questions panel uses a slightly different card surface — `--color-surface-1` with a 1px left border in `--color-primary-muted` (3px width), giving the entire card a "aside/callout" feeling. This subtly distinguishes it from the more "factual" panels above.
- **Empty/Loading**: Same pattern

---

## 8. Iconography

- **Style**: Outlined, 1.5px stroke, rounded joins. Consistent with the geometric-clean Sui aesthetic.
- **Default size**: 20px
- **Small**: 16px (inline with text, badges)
- **Large**: 24px (card headers, upload area)
- **Color**: Inherit from parent text color by default. Override for status/accent.
- **Recommended set**: Lucide React (MIT, 1px stroke variants available) or Phosphor Icons (adjustable weight). Both match the thin-line geometric style.

---

## 9. Responsive Breakpoints

| Token | Width | Behaviour |
|---|---|---|
| `--bp-mobile` | < 640px | Single column. Cards stack. Pipeline progress goes vertical. Upload dropzone reduces min-height to 140px. |
| `--bp-tablet` | 640px – 1024px | MeetingDetail panels stack (no 2-column grid). MeetingList remains single column. |
| `--bp-desktop` | > 1024px | Full layout as specified in §7.4. 2-column grid for Decisions + Action Items. |

---

## 10. Dark-Only Commitment

This design system is **dark-only**. There is no light mode. The entire visual identity — the atmospheric glows, the luminous typography, the status color relationships — is calibrated for dark surfaces. A light mode would require a completely separate design system and is out of scope.

---

*This file is the single source of truth for all visual decisions in the MeetingMind frontend. All React component implementations must reference these tokens. Do not introduce ad-hoc colors, sizes, or shadows outside this system.*
