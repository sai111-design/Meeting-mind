/* ============================================================
   MeetingMind — sample data (from wireframes.md)
   ============================================================ */

// Pipeline stages shown in the stepper (design.md §7.2)
const PIPELINE_STAGES = ["Transcribing", "Summarizing", "Decisions", "Actions", "Review"];

const SUMMARY_PARAS = [
  "The quarterly planning review opened with a finance walkthrough confirming the engineering budget for Q3. After comparing headcount projections against the current hiring pipeline, the group agreed the original launch window was no longer realistic and adjusted the roadmap accordingly.",
  "Discussion then moved to operating model. The team reached consensus on a remote-first policy for engineering and deferred the machine-learning integration so that near-term capacity could be concentrated on the core release.",
  "The session closed with owners assigned for the revised budget proposal, a vendor evaluation, and a roadmap update, leaving two questions open for the next review.",
];

const TRANSCRIPT = [
  { ts: "00:42", speaker: "Sarah K.", line: "Let's start with the budget. Finance has signed off on the engineering allocation, so we're working with two-point-four million for Q3." },
  { ts: "03:18", speaker: "John D.", line: "That's good news. My concern is whether we can actually staff against it — the hiring pipeline is thinner than we modelled in April." },
  { ts: "07:55", speaker: "Mike R.", line: "Agreed. If we can't backfill the two senior roles by mid-June, the August launch is going to slip no matter what." },
  { ts: "12:34", speaker: "Sarah K.", line: "Then let's make it official: we approve the two-point-four million engineering budget, but we tie the launch date to hiring." },
  { ts: "15:22", speaker: "John D.", line: "I'd move the launch to Q4. It gives recruiting a real runway and we stop pretending the dates are firm." },
  { ts: "19:07", speaker: "Mike R.", line: "On location — I think we commit to remote-first for the engineering org. The candidate pool triples and it solves half the staffing problem." },
  { ts: "24:40", speaker: "Sarah K.", line: "Works for me. And the ML integration we scoped last quarter — I'd pause that until Q4 so the team isn't split." },
  { ts: "31:12", speaker: "John D.", line: "One thing we should track: what's the timeline for onboarding the new hires once offers go out?" },
  { ts: "38:55", speaker: "Sarah K.", line: "And given the budget shift, should we revisit the Q3 OKR targets? They were set before any of this." },
  { ts: "44:30", speaker: "Mike R.", line: "Let's flag both for the next review. I'll get the roadmap updated with the new milestones in the meantime." },
];

const DECISIONS = [
  { decision: "Approved Q3 engineering budget of $2.4M", context: "Confirmed during the finance walkthrough at the top of the meeting.", ts: "12:34" },
  { decision: "Moved launch date to Q4 to accommodate the hiring pipeline", context: "Timeline discussion — original window deemed unrealistic against headcount.", ts: "15:22" },
  { decision: "Adopted remote-first policy for the engineering org", context: "Expands the candidate pool and eases near-term staffing pressure.", ts: "19:07" },
  { decision: "Paused ML integration until Q4", context: "Keeps near-term capacity focused on the core release.", ts: "24:40" },
];

const ACTIONS = [
  { task: "Draft revised budget proposal", owner: "Sarah K.", due: "Jun 15", ts: "13:10" },
  { task: "Schedule vendor demo for the new tooling", owner: "Mike R.", due: "Jun 20", ts: "27:02" },
  { task: "Update project roadmap with new milestones", owner: null, due: null, ts: "44:30" },
];

const QUESTIONS = [
  { question: "What is the timeline for new-hire onboarding once offers go out?", by: "John D." },
  { question: "Should we revisit the Q3 OKR targets given the budget changes?", by: "Sarah K." },
];

const RESULTS = {
  summary: SUMMARY_PARAS,
  topics: ["Budget", "Q3 Targets", "Hiring", "Roadmap"],
  decisions: DECISIONS,
  actions: ACTIONS,
  questions: QUESTIONS,
  transcript: TRANSCRIPT,
};

const MEETINGS = [
  {
    id: "q3-planning",
    title: "Q3 Planning Review",
    date: "Jun 2, 2026", time: "2:30 PM", duration: "47 min",
    status: "complete",
    // pipeline: all stages done
    activeStage: 5, progress: 100, eta: null, completedIn: "3m 12s",
    results: RESULTS,
  },
  {
    id: "design-sprint",
    title: "Design Sprint Kickoff",
    date: "Jun 1, 2026", time: "10:00 AM", duration: "62 min",
    status: "processing",
    // Transcribing/Summarizing/Decisions done, Actions active, Review pending
    activeStage: 3, progress: 70, eta: "~2m 15s remaining", completedIn: null,
    results: {
      summary: [
        "Kickoff for the new design sprint covering scope, the research timeline, and the prototype review cadence. The team aligned on a two-week structure and confirmed which surfaces are in scope for the first round.",
      ],
      topics: ["Sprint Scope", "Research", "Prototype"],
      decisions: [
        { decision: "Run the sprint over two weeks with a mid-point review", context: "Balances research depth against the release window.", ts: "08:20" },
        { decision: "Scope the first round to onboarding and dashboard only", context: "Keeps the prototype tight enough to test in one session.", ts: "14:05" },
      ],
      actions: null, // still extracting
      questions: null,
      transcript: null,
    },
  },
  {
    id: "client-onboarding",
    title: "Client Onboarding Call",
    date: "May 30, 2026", time: "3:15 PM", duration: "34 min",
    status: "complete",
    activeStage: 5, progress: 100, eta: null, completedIn: "2m 04s",
    results: {
      summary: [
        "Onboarding call with the new client covering account setup, the integration timeline, and points of contact. Both sides confirmed the kickoff milestones and agreed on a weekly check-in for the first month.",
        "The client raised one open item about data residency that needs a follow-up from the security team.",
      ],
      topics: ["Onboarding", "Integration", "Timeline"],
      decisions: [
        { decision: "Weekly check-ins for the first month of onboarding", context: "Agreed by both teams to de-risk the integration.", ts: "06:40" },
        { decision: "Security team to own the data-residency follow-up", context: "Client raised residency requirements during setup.", ts: "21:15" },
      ],
      actions: [
        { task: "Send integration credentials and sandbox access", owner: "Mike R.", due: "Jun 2", ts: "09:30" },
        { task: "Prepare data-residency brief for the client", owner: "Sarah K.", due: "Jun 5", ts: "22:00" },
      ],
      questions: [
        { question: "Which regions must client data be stored in for compliance?", by: "Client" },
      ],
      transcript: [
        { ts: "01:10", speaker: "Mike R.", line: "Welcome aboard — today we'll cover account setup, the integration plan, and who to contact for what." },
        { ts: "06:40", speaker: "Sarah K.", line: "I'd suggest weekly check-ins for the first month while the integration settles." },
        { ts: "21:15", speaker: "Client", line: "Before we go further — we have data-residency requirements we'll need to confirm." },
        { ts: "22:00", speaker: "Sarah K.", line: "Understood. I'll prepare a residency brief and loop in our security team this week." },
      ],
    },
  },
  {
    id: "eng-standup",
    title: "Engineering Standup",
    date: "May 29, 2026", time: "9:00 AM", duration: "15 min",
    status: "queued",
    activeStage: 0, progress: 0, eta: "Waiting to start", completedIn: null,
    results: null,
  },
  {
    id: "budget-discussion",
    title: "Budget Discussion",
    date: "May 28, 2026", time: "4:00 PM", duration: "58 min",
    status: "failed",
    // Transcribing + Summarizing done, failed at Decisions (stage index 2)
    activeStage: 2, failedStage: 2, progress: 45, eta: null, completedIn: null,
    failReason: "Decision extraction failed — the LLM provider returned a rate-limit error after the daily quota was reached. Partial results below were retained.",
    results: {
      summary: [
        "Budget discussion covering the proposed reallocation across teams for the back half of the year. Transcription and the high-level summary completed before extraction was interrupted.",
      ],
      topics: ["Budget", "Reallocation"],
      decisions: null, // failed here
      actions: null,
      questions: null,
      transcript: [
        { ts: "02:05", speaker: "Sarah K.", line: "We need to talk about reallocating the back-half budget across the three teams." },
        { ts: "11:48", speaker: "John D.", line: "Marketing is asking for more, but I'd want to see the pipeline numbers before we commit anything." },
        { ts: "26:30", speaker: "Mike R.", line: "Engineering can absorb a small cut if we push the tooling spend to next year." },
      ],
    },
  },
];

const UPLOAD_QUEUE_SEED = [
  { id: "u1", name: "team-meeting-jun02.mp3", size: "24.1 MB", progress: 78, state: "uploading" },
  { id: "u2", name: "client-call-may30.wav", size: "156.2 MB", progress: 0, state: "queued" },
];

Object.assign(window, { MEETINGS, PIPELINE_STAGES, UPLOAD_QUEUE_SEED });
