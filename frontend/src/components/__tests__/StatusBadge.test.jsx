/**
 * StatusBadge — the user-facing pipeline progress indicator.
 *
 * Note: the original Stage 8 spec named a "PipelineProgress" component for
 * status-indicator tests. That UI was inlined into MeetingDetail during the
 * Stage 7 design revision; StatusBadge is now the standalone unit that
 * renders meeting status on every card, so the indicator tests live here.
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import StatusBadge from '../StatusBadge';

describe('StatusBadge', () => {
  it('renders the queued label with the queued status class', () => {
    const { container } = render(<StatusBadge status="queued" />);
    expect(screen.getByText('Queued')).toBeInTheDocument();
    expect(container.querySelector('.status-queued')).not.toBeNull();
  });

  it('renders the processing label', () => {
    render(<StatusBadge status="processing" />);
    expect(screen.getByText('Processing')).toBeInTheDocument();
  });

  it('renders the complete label', () => {
    render(<StatusBadge status="complete" />);
    expect(screen.getByText('Complete')).toBeInTheDocument();
  });

  it('renders the failed label', () => {
    render(<StatusBadge status="failed" />);
    expect(screen.getByText('Failed')).toBeInTheDocument();
  });

  it('falls back to the raw status string when unknown', () => {
    render(<StatusBadge status="reviewing" />);
    expect(screen.getByText('reviewing')).toBeInTheDocument();
  });

  it('always renders the status-dot marker', () => {
    const { container } = render(<StatusBadge status="complete" />);
    expect(container.querySelector('.status-dot')).not.toBeNull();
  });
});
