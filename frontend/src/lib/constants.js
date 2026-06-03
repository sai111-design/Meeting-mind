/**
 * Shared pipeline + status constants.
 * Mirrors the 5-stage stepper from the design mockups.
 */

export const PIPELINE_STAGES = [
  'Transcribing',
  'Summarizing',
  'Decisions',
  'Actions',
  'Review',
];

export const STATUS_LABEL = {
  queued: 'Queued',
  processing: 'Processing',
  complete: 'Complete',
  failed: 'Failed',
};

/* Backend status strings that should collapse to "processing" in the UI. */
export const PROCESSING_BACKEND_STATUSES = new Set([
  'transcribing',
  'transcribed',
  'extracting',
  'reviewing',
]);

/* Maps a backend status to the active pipeline-stage index (0–5). */
export const STAGE_INDEX_BY_STATUS = {
  queued: 0,
  transcribing: 0,
  transcribed: 1,
  extracting: 2,
  reviewing: 4,
  complete: 5,
  failed: 0,
};

/* Coarse progress percentage by backend status — used for the live bar. */
export const PROGRESS_BY_STATUS = {
  queued: 0,
  transcribing: 15,
  transcribed: 35,
  extracting: 55,
  reviewing: 80,
  complete: 100,
  failed: 0,
};
