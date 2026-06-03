/**
 * Centralised API client for all MeetingMind REST calls.
 * Wraps fetch with base URL configuration and error handling.
 */

const BASE_URL = '/api';

/**
 * Generic request helper — throws on non-OK responses with parsed detail.
 */
async function request(path, options = {}) {
  const url = `${BASE_URL}${path}`;
  const response = await fetch(url, options);

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {
      /* response may not be JSON */
    }
    throw new Error(detail);
  }

  /* 204 No Content — no body to parse */
  if (response.status === 204) return null;

  return response.json();
}

/**
 * Upload an audio file and create a meeting.
 * @param {File} file - The audio file to upload
 * @param {string} title - Meeting title
 * @returns {Promise<Object>} Created meeting record
 */
export async function uploadMeeting(file, title = 'Untitled Meeting') {
  const form = new FormData();
  form.append('file', file);
  form.append('title', title);

  return request('/meetings', {
    method: 'POST',
    body: form,
  });
}

/**
 * Fetch all meetings (ordered by most recent first).
 * @returns {Promise<{meetings: Array, count: number}>}
 */
export async function fetchMeetings() {
  return request('/meetings');
}

/**
 * Fetch a single meeting with full insights.
 * @param {number} meetingId
 * @returns {Promise<Object>} Full meeting detail with transcript, summary, decisions, etc.
 */
export async function fetchMeeting(meetingId) {
  return request(`/meetings/${meetingId}`);
}

/**
 * Delete a meeting and its audio file.
 * @param {number} meetingId
 * @returns {Promise<null>}
 */
export async function deleteMeeting(meetingId) {
  return request(`/meetings/${meetingId}`, { method: 'DELETE' });
}

/**
 * Fetch transcript and segments for a meeting.
 * @param {number} meetingId
 * @returns {Promise<Object>}
 */
export async function fetchTranscript(meetingId) {
  return request(`/meetings/${meetingId}/transcript`);
}

/**
 * Update the completion flag on an action item.
 * @param {number} meetingId
 * @param {number} actionId
 * @param {boolean} done
 * @returns {Promise<{done: boolean}>}
 */
export async function updateActionItemDone(meetingId, actionId, done) {
  return request(`/meetings/${meetingId}/action-items/${actionId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ done }),
  });
}
