/**
 * Top header — brand mark + nav links + primary upload CTA.
 */

import { Link, useLocation, useNavigate } from 'react-router-dom';
import Icons from '../lib/icons';

export default function AppHeader() {
  const location = useLocation();
  const navigate = useNavigate();
  const onList = location.pathname === '/';

  return (
    <header className="app-header">
      <Link to="/" className="brand" aria-label="MeetingMind home">
        <span className="brand-mark">
          <Icons.Logo size={16} />
        </span>
        <span className="brand-name">
          <b>Meeting</b>
          <span>Mind</span>
        </span>
      </Link>
      <nav className="header-nav">
        <Link
          to="/"
          className={'header-link hide-sm' + (onList ? ' active' : '')}
        >
          Meetings
        </Link>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => navigate('/upload')}
        >
          <Icons.UploadCloud size={16} />
          Upload / Record
        </button>
      </nav>
    </header>
  );
}
