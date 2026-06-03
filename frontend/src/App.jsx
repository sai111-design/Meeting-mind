/**
 * Root application shell — atmospheric backdrop, sticky header, and routes.
 */

import { useEffect, useState, useCallback, useMemo } from 'react';
import { Routes, Route, useLocation, Navigate, useNavigate } from 'react-router-dom';
import { fetchMeetings, deleteMeeting } from './api';
import { adaptMeetingSummary } from './lib/adapters';
import Atmosphere from './components/Atmosphere';
import AppHeader from './components/AppHeader';
import MeetingList from './components/MeetingList';
import MeetingUpload from './components/MeetingUpload';
import MeetingDetail from './components/MeetingDetail';
import './App.css';

function useMeetings() {
  const [meetings, setMeetings] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      setLoading(true);
      const data = await fetchMeetings();
      setMeetings((data.meetings || []).map(adaptMeetingSummary));
    } catch (err) {
      console.error('Failed to load meetings:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const remove = useCallback(async (id) => {
    /* Optimistic removal — restore the row on failure. */
    const snapshot = meetings;
    setMeetings((prev) => prev.filter((m) => m.id !== id));
    try {
      await deleteMeeting(id);
    } catch (err) {
      console.error('Failed to delete meeting:', err);
      setMeetings(snapshot);
      alert(`Couldn't delete meeting: ${err.message || err}`);
    }
  }, [meetings]);

  useEffect(() => { load(); }, [load]);

  return { meetings, loading, refresh: load, remove };
}

export default function App() {
  const location = useLocation();
  const navigate = useNavigate();
  const { meetings, loading, refresh, remove } = useMeetings();

  /* Re-fetch when navigating back to the list. */
  useEffect(() => {
    if (location.pathname === '/') refresh();
  }, [location.pathname, refresh]);

  const handleUploadComplete = useCallback(
    (apiMeeting) => {
      /* After a successful upload, return to the list and refresh. */
      refresh();
      navigate('/');
      return apiMeeting;
    },
    [refresh, navigate],
  );

  const atmosphereMode = useMemo(() => {
    if (location.pathname.startsWith('/meetings/')) return null; // detail renders its own
    if (location.pathname === '/upload') return 'breathe';
    return 'static';
  }, [location.pathname]);

  return (
    <div className="app-shell">
      {atmosphereMode ? <Atmosphere mode={atmosphereMode} /> : null}
      <AppHeader />
      <Routes>
        <Route
          path="/"
          element={<MeetingList meetings={meetings} loading={loading} onDelete={remove} />}
        />
        <Route
          path="/upload"
          element={<MeetingUpload onUploadComplete={handleUploadComplete} />}
        />
        <Route path="/meetings/:id" element={<MeetingDetail />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}
