# Stage 7 — High-Fidelity Mockups & Frontend Implementation

This plan outlines the steps to upgrade our wireframes to high-fidelity mockups using Stitch MCP and to implement the production React frontend for MeetingMind from scratch, strictly adhering to the `Agent/design.md` specifications.

## User Review Required

> [!IMPORTANT]
> The user explicitly requested that all styling be done with **Vanilla CSS** and no component libraries (e.g. Tailwind). I will add `react-router-dom` for client-side routing and `lucide-react` for the SVG icons specified in the design document. Please confirm this is acceptable.

## Proposed Changes

### Phase 1: High-Fidelity Mockups (Stitch MCP)
- Use `upload_design_md` to upload `Agent/design.md` (via base64) to the MeetingMind Stitch project (`16977418701199341433`).
- Use `create_design_system_from_design_md` to establish the "Luminous Void" design system in Stitch.
- Use `generate_screen_from_text` to generate high-fidelity mockups for the core screens defined in `Agent/wireframes.md`:
  - MeetingUpload
  - MeetingList
  - MeetingDetail
  - PipelineProgress
- This step ensures Stitch MCP is used as the design-time aid to visually realize the UI before coding.

### Phase 2: Frontend Implementation (React + Vite)
We will build out the frontend components using React and vanilla CSS. All files will be placed in `frontend/src/`. 

#### 1. Core Services & Hooks
- **[NEW]** `src/api.js`: Axios or Fetch-based API client for REST calls (`/api/meetings`, `/api/meetings/{id}/transcript`).
- **[NEW]** `src/hooks/useWebSocket.js`: Custom hook to manage the WebSocket connection (`/ws/meetings/{id}`) for real-time pipeline progress updates.

#### 2. Components & Colocated CSS
- **[NEW]** `src/components/MeetingUpload.jsx` & `MeetingUpload.css`:
  - Contains the file dropzone.
  - Implements the `MediaRecorder` API for live audio recording.
  - Displays the upload queue.
- **[NEW]** `src/components/PipelineProgress.jsx` & `PipelineProgress.css`:
  - Consumes `useWebSocket` to visualize the 5-stage pipeline in real-time (Transcribing, Summarizing, Decisions, Actions, Review).
- **[NEW]** `src/components/MeetingList.jsx` & `MeetingList.css`:
  - Fetches and displays all past/current meetings with status badges and filter controls.
- **[NEW]** `src/components/MeetingDetail.jsx` & `MeetingDetail.css`:
  - The primary consumption surface. Includes sub-panels for Summary, Decisions, Action Items, and Open Questions.
- **[MODIFY]** `src/App.jsx` & `src/main.jsx`:
  - Setup routing (e.g., `/` for upload/list, `/meetings/:id` for detail view).
- **[NEW]** `src/index.css`:
  - Define all CSS custom properties (variables) mapped directly from `Agent/design.md` (colors, typography, spacing, border-radii, gradients).

#### 3. Playbook Update
- **[MODIFY]** `Agent/progress.md`:
  - Log completion of Stage 7 tasks.

## Verification Plan

### Automated / Browser Verification
- Ensure the Vite dev server starts successfully.
- Verify that `index.css` accurately reflects the design tokens from `design.md`.
- Test the `MediaRecorder` logic for capturing and uploading audio.
- Test WebSocket connection logic to ensure real-time UI updates function correctly without memory leaks.

### Manual Verification
- Review the high-fidelity mockups in the Stitch UI to ensure they capture the "Luminous Void" aesthetic.
- Verify that the frontend components visually match the design system tokens in the browser.
