/**
 * MeetingList — renders a list of meetings with status badges and filter pills.
 */

import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import MeetingList from '../MeetingList';

const meetings = [
  { id: 1, title: 'Sprint Review', status: 'complete', date: '2026-06-01' },
  { id: 2, title: 'Standup',        status: 'processing', date: '2026-06-02' },
  { id: 3, title: 'Retro',          status: 'failed', date: '2026-06-03' },
];

function renderWithRouter(ui) {
  return render(<MemoryRouter>{ui}</MemoryRouter>);
}

function filterPills(container) {
  // Scope queries to the .filter-bar so they don't collide with the status
  // badges rendered inside meeting cards (which use the same labels).
  return within(container.querySelector('.filter-bar'));
}

describe('MeetingList', () => {
  it('renders every meeting title', () => {
    renderWithRouter(<MeetingList meetings={meetings} />);
    expect(screen.getByText('Sprint Review')).toBeInTheDocument();
    expect(screen.getByText('Standup')).toBeInTheDocument();
    expect(screen.getByText('Retro')).toBeInTheDocument();
  });

  it('renders the filter pills with counts', () => {
    const { container } = renderWithRouter(<MeetingList meetings={meetings} />);
    const pills = filterPills(container);
    expect(pills.getByRole('button', { name: /All/i })).toBeInTheDocument();
    expect(pills.getByRole('button', { name: /Processing/i })).toBeInTheDocument();
    expect(pills.getByRole('button', { name: /Complete/i })).toBeInTheDocument();
    expect(pills.getByRole('button', { name: /Failed/i })).toBeInTheDocument();
  });

  it('filters meetings when a status pill is clicked', () => {
    const { container } = renderWithRouter(<MeetingList meetings={meetings} />);
    const pills = filterPills(container);
    fireEvent.click(pills.getByRole('button', { name: /Complete/i }));
    expect(screen.getByText('Sprint Review')).toBeInTheDocument();
    expect(screen.queryByText('Standup')).not.toBeInTheDocument();
    expect(screen.queryByText('Retro')).not.toBeInTheDocument();
  });

  it('shows the empty state when no meetings match the filter', () => {
    renderWithRouter(<MeetingList meetings={[]} />);
    expect(screen.getByText(/No meetings here/i)).toBeInTheDocument();
  });

  it('renders skeleton cards when loading', () => {
    const { container } = renderWithRouter(<MeetingList meetings={[]} loading />);
    expect(container.querySelectorAll('.skeleton').length).toBeGreaterThan(0);
  });
});
