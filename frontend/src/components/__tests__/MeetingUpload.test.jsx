/**
 * MeetingUpload — renders dropzone + live record controls.
 *
 * MediaRecorder + AudioContext are shimmed in `src/test/setup.js`. We only
 * assert the rendered UI surface; the real upload flow is covered by the
 * backend API tests.
 */

import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import MeetingUpload from '../MeetingUpload';

vi.mock('../../api', () => ({
  uploadMeeting: vi.fn().mockResolvedValue({ id: 1, title: 'mock' }),
}));

describe('MeetingUpload', () => {
  it('renders the upload dropzone with browse instructions', () => {
    render(<MeetingUpload />);
    expect(screen.getByText(/click to browse/i)).toBeInTheDocument();
  });

  it('renders the live recording control', () => {
    render(<MeetingUpload />);
    expect(
      screen.getByRole('button', { name: /start recording/i }),
    ).toBeInTheDocument();
  });

  it('shows the page title and subtitle', () => {
    render(<MeetingUpload />);
    expect(screen.getByText(/Upload or Record/i)).toBeInTheDocument();
    expect(screen.getByText(/transcribed on-device/i)).toBeInTheDocument();
  });

  it('shows the empty queue message when no files are pending', () => {
    render(<MeetingUpload />);
    expect(screen.getByText(/No files queued/i)).toBeInTheDocument();
  });

  it('lists supported audio formats in the dropzone hint', () => {
    render(<MeetingUpload />);
    expect(screen.getByText(/MP3.*WAV.*M4A.*MP4/i)).toBeInTheDocument();
  });

  it('advertises the real 100 MB upload limit', () => {
    render(<MeetingUpload />);
    expect(screen.getByText(/MAX 100MB/i)).toBeInTheDocument();
  });
});
