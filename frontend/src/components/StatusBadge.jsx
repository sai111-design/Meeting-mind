/**
 * StatusBadge — colored pill with dot for a meeting's UI status.
 */

import { STATUS_LABEL } from '../lib/constants';

export default function StatusBadge({ status }) {
  return (
    <span className={`status-badge status-${status}`}>
      <span className="status-dot" />
      {STATUS_LABEL[status] || status}
    </span>
  );
}
