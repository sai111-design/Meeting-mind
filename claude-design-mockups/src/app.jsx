/* ============================================================
   MeetingMind — app root + router
   ============================================================ */
const { useState: useStateApp } = React;

function App() {
  const [view, setView] = useStateApp("list");      // list | upload | detail
  const [meetingId, setMeetingId] = useStateApp(null);

  const navigate = (v) => setView(v);
  const openMeeting = (id) => { setMeetingId(id); setView("detail"); };

  // Atmosphere: detail view renders its own state-aware atmosphere
  const showGlobalAtmosphere = view !== "detail";
  const atmosphereMode = view === "upload" ? "breathe" : "static";

  return (
    <div className="app-shell">
      {showGlobalAtmosphere ? <Atmosphere mode={atmosphereMode} /> : null}
      <AppHeader view={view} onNavigate={navigate} />
      {view === "list" ? <MeetingList onOpen={openMeeting} /> : null}
      {view === "upload" ? <MeetingUpload onNavigate={navigate} /> : null}
      {view === "detail" ? <MeetingDetail meetingId={meetingId} onNavigate={navigate} /> : null}
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
