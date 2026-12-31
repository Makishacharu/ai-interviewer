import { useEffect, useState } from "react";
import {
  ArrowUpRight, BarChart3, BriefcaseBusiness, Clock3, FileText,
  Database, History, LayoutDashboard, LogOut, Menu, MessageCircle, ShieldCheck, Sparkles,
  Trash2, UserRound, VideoOff,
} from "lucide-react";
import { NavLink, Redirect, Route, Switch, useHistory } from "react-router-dom";
import { z } from "zod";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { api, errorMessage } from "./services/api";
import { CandidateProfile, Feedback, Interview, InterviewReport, Resume, User } from "./types";
import InterviewRoom from "./pages/InterviewRoom";

const roles = [
  "AI/ML Engineer", "Python Developer", "Data Scientist", "Data Analyst",
  "Frontend Developer", "Backend Developer", "Full Stack Developer", "Software Developer",
];
const experiences = ["Fresher", "0–1 Year", "1–3 Years", "3+ Years"];
const difficulties = ["Beginner", "Intermediate", "Advanced"];
const durationOptions = [5, 10, 15, 20, 25, 30];

const authSchema = z.object({
  name: z.string().optional(),
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(8, "Use at least 8 characters."),
});
type AuthFields = z.infer<typeof authSchema>;

const profileUrl = z.string().max(2083).url("Enter a valid URL.").or(z.literal(""));
const candidateProfileSchema = z.object({
  phone_number: z.string().max(32, "Use 32 characters or fewer."),
  location: z.string().max(120, "Use 120 characters or fewer."),
  target_role: z.string().max(120, "Use 120 characters or fewer."),
  years_experience: z.string().max(40, "Use 40 characters or fewer."),
  education: z.string().max(160, "Use 160 characters or fewer."),
  graduation_year: z.string().max(4, "Use 4 characters or fewer."),
  linkedin_url: profileUrl,
  github_url: profileUrl,
  portfolio_url: profileUrl,
  skills: z.string().max(1000, "Use 1,000 characters or fewer."),
  professional_summary: z.string().max(1500, "Use 1,500 characters or fewer."),
});
type CandidateProfileFields = z.infer<typeof candidateProfileSchema>;
const emptyCandidateProfile: CandidateProfileFields = {
  phone_number: "",
  location: "",
  target_role: "",
  years_experience: "",
  education: "",
  graduation_year: "",
  linkedin_url: "",
  github_url: "",
  portfolio_url: "",
  skills: "",
  professional_summary: "",
};

function candidateProfileFormValues(profile: CandidateProfile): CandidateProfileFields {
  return {
    phone_number: profile.phone_number ?? "",
    location: profile.location ?? "",
    target_role: profile.target_role ?? "",
    years_experience: profile.years_experience ?? "",
    education: profile.education ?? "",
    graduation_year: profile.graduation_year ?? "",
    linkedin_url: profile.linkedin_url ?? "",
    github_url: profile.github_url ?? "",
    portfolio_url: profile.portfolio_url ?? "",
    skills: profile.skills ?? "",
    professional_summary: profile.professional_summary ?? "",
  };
}

function AuthPage({ onLogin }: { onLogin: (user: User, token: string) => void }) {
  const [signup, setSignup] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { register, handleSubmit, formState: { errors } } = useForm<AuthFields>({
    resolver: zodResolver(authSchema),
    defaultValues: { name: "", email: "", password: "" },
  });
  const submit = handleSubmit(async (values) => {
    if (signup && !values.name?.trim()) {
      setError("Enter your name to create an account.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post(`/auth/${signup ? "register" : "login"}`, values);
      onLogin(data.user, data.access_token);
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setBusy(false);
    }
  });
  return (
    <main className="auth-page">
      <section className="auth-story">
        <div className="brand brand-light"><span className="brand-mark">N</span> northstar</div>
        <div className="story-copy">
          <div className="eyebrow eyebrow-light"><Sparkles size={14} /> YOUR NEXT CHAPTER STARTS HERE</div>
          <h1>Practice with purpose.<br /><span>Show up ready.</span></h1>
          <p>A private space to sharpen your story, build confidence, and prepare for the conversations that matter.</p>
        </div>
        <div className="story-foot"><ShieldCheck size={16} /> Your practice stays yours. Local-first and private by design.</div>
      </section>
      <section className="auth-form-wrap">
        <div className="auth-form">
          <div className="eyebrow">WELCOME TO NORTHSTAR</div>
          <h2>{signup ? "Create your account" : "Good to see you again"}</h2>
          <p className="muted">{signup ? "Start building confidence for your next interview." : "Sign in to pick up where you left off."}</p>
          <form onSubmit={submit} className="form-stack">
            {signup && <label>Your name<input autoComplete="name" {...register("name")} placeholder="e.g. Alex Morgan" />{errors.name && <small className="field-error">{errors.name.message}</small>}</label>}
            <label>Email address<input type="email" autoComplete="email" {...register("email")} placeholder="you@example.com" />{errors.email && <small className="field-error">{errors.email.message}</small>}</label>
            <label>Password<input type="password" autoComplete={signup ? "new-password" : "current-password"} {...register("password")} placeholder="At least 8 characters" />{errors.password && <small className="field-error">{errors.password.message}</small>}</label>
            {error && <div className="notice notice-error">{error}</div>}
            <button className="button button-primary button-wide" disabled={busy}>{busy ? "One moment…" : signup ? "Create account" : "Sign in"} <ArrowUpRight size={17} /></button>
          </form>
          <p className="auth-switch">{signup ? "Already have an account?" : "New to Northstar?"} <button className="text-button" onClick={() => { setSignup(!signup); setError(""); }}>{signup ? "Sign in" : "Create account"}</button></p>
          <div className="privacy-note"><ShieldCheck size={15} /> Your resume and interview history are only visible to you.</div>
        </div>
      </section>
    </main>
  );
}

function Dashboard({ user }: { user: User }) {
  const history = useHistory();
  const [items, setItems] = useState<Interview[]>([]);
  const [resume, setResume] = useState<Resume | null>(null);
  const [role, setRole] = useState(roles[1]);
  const [experience, setExperience] = useState(experiences[0]);
  const [difficulty, setDifficulty] = useState(difficulties[1]);
  const [durationMinutes, setDurationMinutes] = useState(30);
  const [mode, setMode] = useState<"text" | "video" | "chat" | "">("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.get<Interview[]>("/interviews").then(({ data }) => setItems(data)).catch((reason) => setError(errorMessage(reason)));
  }, []);

  async function upload(file?: File) {
    if (!file) return;
    setError("");
    setNotice("");
    const body = new FormData();
    body.append("file", file);
    try {
      const { data } = await api.post<Resume>("/resumes", body);
      setResume(data);
      setNotice("Resume parsed. Review the extracted details before your interview.");
    } catch (reason) { setError(errorMessage(reason)); }
  }

  async function saveResume() {
    if (!resume) return;
    try {
      const { data } = await api.patch<Resume>(`/resumes/${resume.id}`, { parsed_data: resume.parsed_data });
      setResume(data);
      setNotice("Your corrected resume details are saved.");
    } catch (reason) { setError(errorMessage(reason)); }
  }

  async function start() {
    if (!mode) { setError("Choose an interview style before starting."); return; }
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post<Interview>("/interviews", {
        resume_id: resume?.id ?? null, role, experience, difficulty, mode,
        duration_minutes: durationMinutes,
      });
      await api.post(`/interviews/${data.id}/start`);
      history.push(`/interviews/${data.id}`);
    } catch (reason) { setError(errorMessage(reason)); setBusy(false); }
  }

  const completed = items.filter((item) => item.status === "completed");
  const average = completed.length
    ? Math.round(completed.reduce((sum, item) => sum + (item.score ?? 0), 0) / completed.length)
    : null;
  const updateParsedField = (field: string, value: string) => {
    setResume((current) => current ? { ...current, parsed_data: { ...current.parsed_data, [field]: value } } : null);
  };
  const updateParsedList = (field: string, value: string) => {
    setResume((current) => current ? {
      ...current,
      parsed_data: { ...current.parsed_data, [field]: value.split(",").map((item) => item.trim()).filter(Boolean) },
    } : null);
  };

  return (
    <>
      <div className="welcome-row">
        <div><div className="eyebrow">YOUR PRACTICE SPACE</div><h1>Good morning, {user.name.split(" ")[0]}.</h1><p className="muted">A little preparation goes a long way. Let's make today count.</p></div>
        <button className="button button-primary" onClick={() => document.getElementById("setup")?.scrollIntoView({ behavior: "smooth" })}>Start an interview <ArrowUpRight size={17} /></button>
      </div>
      <section className="stat-grid">
        <Stat icon={<BriefcaseBusiness />} label="Practice sessions" value={String(items.length).padStart(2, "0")} hint="All your attempts" />
        <Stat icon={<BarChart3 />} label="Average score" value={average === null ? "—" : `${average}`} hint={average === null ? "Your first score is waiting" : "Across completed sessions"} />
        <Stat icon={<Clock3 />} label="Last session" value={items[0] ? new Date(items[0].created_at).toLocaleDateString() : "—"} hint={items[0]?.role ?? "Ready when you are"} />
      </section>
      <div className="dashboard-grid">
        <section className="panel setup-panel" id="setup">
          <div className="section-heading"><div><div className="eyebrow">YOUR NEXT PRACTICE</div><h2>Set up an interview</h2></div><span className="step-pill">MAX 30 MIN</span></div>
          <div className="setup-section">
            <div className="subheading"><span className="step-number">01</span><div><h3>Choose a role</h3><p>What would you like to practice for?</p></div></div>
            <div className="role-grid">{roles.map((item) => <button key={item} className={`choice-card ${role === item ? "selected" : ""}`} onClick={() => setRole(item)}>{item}</button>)}</div>
          </div>
          <div className="selection-row">
            <SelectCards title="Experience" items={experiences} value={experience} onChange={setExperience} />
            <SelectCards title="Difficulty" items={difficulties} value={difficulty} onChange={setDifficulty} />
          </div>
          <div className="duration-row"><label className="duration-select"><span className="eyebrow">Interview duration</span><select value={durationMinutes} onChange={(event) => setDurationMinutes(Number(event.target.value))} aria-label="Interview duration">{durationOptions.map((minutes) => <option key={minutes} value={minutes}>{minutes} minutes</option>)}</select></label><p>Choose a time limit from 5 to 30 minutes. The session ends when time runs out.</p></div>
          <div className="setup-section resume-box">
            <div className="subheading"><span className="step-number">02</span><div><h3>Add your resume <span className="optional">Optional</span></h3><p>We'll use your real projects to personalize questions.</p></div></div>
            <label className="upload-area"><FileText size={22} /><span><b>{resume?.filename ?? "Choose a PDF or DOCX file"}</b><small>Private to your account · Up to 5 MB</small></span><input type="file" accept=".pdf,.docx" onChange={(event) => upload(event.target.files?.[0])} /></label>
            {resume && <div className="parsed-grid">
              <label>Name<input value={String(resume.parsed_data.name ?? "")} onChange={(event) => updateParsedField("name", event.target.value)} /></label>
              <label>Email<input value={String(resume.parsed_data.email ?? "")} onChange={(event) => updateParsedField("email", event.target.value)} /></label>
              {(["skills", "education", "experience", "projects", "certifications"] as const).map((field) => <label key={field}>{field.charAt(0).toUpperCase() + field.slice(1)}<input value={Array.isArray(resume.parsed_data[field]) ? resume.parsed_data[field].join(", ") : String(resume.parsed_data[field] ?? "")} onChange={(event) => updateParsedList(field, event.target.value)} placeholder="Separate entries with commas" /></label>)}
              <button className="button button-subtle" onClick={saveResume}>Save corrections</button>
            </div>}
          </div>
          <div className="setup-section mode-section">
            <div className="subheading"><span className="step-number">03</span><div><h3>Choose your interview style</h3><p>Questions begin after you choose a mode.</p></div></div>
            <div className="mode-grid">
              <button className={`mode-card ${mode === "text" ? "selected" : ""}`} onClick={() => setMode("text")}><span className="mode-icon"><FileText /></span><span><b>Text interview</b><small>Adaptive AI questions at your own pace</small></span>{mode === "text" && <span className="radio-dot" />}</button>
              <button className={`mode-card ${mode === "video" ? "selected" : ""}`} onClick={() => setMode("video")}><span className="mode-icon"><Sparkles /></span><span><b>Voice &amp; video</b><small>Maya speaks adaptive AI questions</small></span>{mode === "video" && <span className="radio-dot" />}</button>
              <button className={`mode-card chat-mode-card ${mode === "chat" ? "selected" : ""}`} onClick={() => setMode("chat")}><span className="mode-icon"><MessageCircle /></span><span><b>Chat interview</b><small>A natural back-and-forth; Maya follows up on your answers</small></span>{mode === "chat" && <span className="radio-dot" />}</button>
            </div>
          </div>
          {error && <div className="notice notice-error">{error}</div>}
          {notice && <div className="notice notice-success">{notice}</div>}
          <div className="start-row"><span><ShieldCheck size={15} /> Your answers are private. No recordings are stored.</span><button className="button button-primary" onClick={start} disabled={busy}>{busy ? "Preparing…" : "Begin interview"} <ArrowUpRight size={17} /></button></div>
        </section>
        <aside className="side-column">
          <section className="side-card navy-card"><div className="eyebrow eyebrow-light">A SMALL REMINDER</div><h3>Confidence comes from showing up.</h3><p>Practice is a safe place to find your words, learn from the hard questions, and try again.</p><span className="decorative-star">✳</span></section>
          <section className="panel recent-panel"><div className="section-heading"><div><div className="eyebrow">YOUR JOURNEY</div><h2>Recent sessions</h2></div><History size={19} className="muted-icon" /></div>
            {items.length ? items.slice(0, 4).map((item) => <div key={item.id} className="recent-item"><div className="recent-symbol"><BriefcaseBusiness size={16} /></div><div className="recent-copy"><b>{item.role}</b><small>{new Date(item.created_at).toLocaleDateString()} · {item.mode}</small></div><span className="recent-score">{item.score === null ? "In progress" : `${Math.round(item.score)}`}</span></div>) : <div className="empty-note">Your completed practice sessions will show up here.</div>}
            <NavLink to="/history" className="link-arrow">View all sessions <ArrowUpRight size={15} /></NavLink>
          </section>
          <div className="notice notice-neutral"><ShieldCheck size={17} /><span><b>Practice, not a hiring decision.</b><br />Feedback is for learning and answer content only.</span></div>
        </aside>
      </div>
    </>
  );
}

function Stat({ icon, label, value, hint }: { icon: React.ReactNode; label: string; value: string; hint: string }) {
  return <div className="panel stat-card"><div className="stat-top"><span className="stat-icon">{icon}</span><span className="stat-label">{label}</span></div><div className="stat-value">{value}</div><div className="stat-hint">{hint}</div></div>;
}

function SelectCards({ title, items, value, onChange }: { title: string; items: string[]; value: string; onChange: (value: string) => void }) {
  return <div className="select-card"><div className="eyebrow">{title}</div><div className="segmented">{items.map((item) => <button key={item} className={value === item ? "active" : ""} onClick={() => onChange(item)}>{item}</button>)}</div></div>;
}

function HistoryPage() {
  const [items, setItems] = useState<Interview[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [clearing, setClearing] = useState(false);
  useEffect(() => { api.get<Interview[]>("/interviews").then(({ data }) => setItems(data)).catch((reason) => setError(errorMessage(reason))); }, []);

  async function deleteSession(item: Interview) {
    if (!window.confirm(`Delete this ${item.role} interview and its report? This cannot be undone.`)) return;
    setDeletingId(item.id);
    setError("");
    setNotice("");
    try {
      await api.delete(`/interviews/${item.id}`);
      setItems((current) => current.filter((entry) => entry.id !== item.id));
      setNotice("Interview and report deleted from history.");
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setDeletingId(null);
    }
  }

  async function clearHistory() {
    if (!items.length || !window.confirm(`Delete all ${items.length} interviews and reports? This cannot be undone.`)) return;
    setClearing(true);
    setError("");
    setNotice("");
    try {
      await api.delete("/interviews");
      setItems([]);
      setNotice("All interview history has been deleted.");
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setClearing(false);
    }
  }

  const deleteBusy = clearing || deletingId !== null;
  return <section className="panel history-panel">
    <div className="history-title-row">
      <div><div className="eyebrow">ALL YOUR PRACTICE, IN ONE PLACE</div><h1>Interview history</h1></div>
      {items.length > 0 && <button className="button button-subtle" onClick={clearHistory} disabled={deleteBusy}><Trash2 size={15} />{clearing ? "Clearing…" : "Clear all history"}</button>}
    </div>
    <p className="muted">Every attempt is a step forward. Revisit your feedback whenever you're ready.</p>
    {error && <div className="notice notice-error">{error}</div>}
    {notice && <div className="notice notice-success">{notice}</div>}
    {items.length ? <div className="history-table"><div className="history-head"><span>ROLE</span><span>DATE</span><span>MODE</span><span>STATUS</span><span>SCORE</span><span>ACTIONS</span></div>
      {items.map((item) => <div className="history-row" key={item.id}>
        <b>{item.role}</b>
        <span>{new Date(item.created_at).toLocaleDateString()}</span>
        <span className="capitalize">{item.mode}</span>
        <span><i className={`status-dot ${item.status}`} />{item.status === "completed" ? "Completed" : item.status.replace("_", " ")}</span>
        <b>{item.score === null ? "—" : Math.round(item.score)}</b>
        <div className="history-row-actions">
          {item.status === "completed" ? <NavLink to={`/reports/${item.id}`} className="link-arrow">View report <ArrowUpRight size={14} /></NavLink> : <NavLink to={`/interviews/${item.id}`} className="link-arrow">Continue <ArrowUpRight size={14} /></NavLink>}
          <button className="history-delete-button" onClick={() => void deleteSession(item)} disabled={deleteBusy} aria-label={`Delete ${item.role} interview from history`} title="Delete from history"><Trash2 size={15} /></button>
        </div>
      </div>)}
    </div> : !error && <div className="empty-state"><div className="empty-icon"><History /></div><h3>Your next step starts with one session</h3><p>Start a practice interview and your progress will live here.</p><NavLink className="button button-primary" to="/">Set up an interview</NavLink></div>}
  </section>;
}

function ReportPage({ id }: { id: string }) {
  const [report, setReport] = useState<InterviewReport | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get(`/interviews/${id}/report`).then(({ data }) => setReport(data)).catch((reason) => setError(errorMessage(reason))); }, [id]);
  async function download() {
    setBusy(true);
    try {
      const { data } = await api.get(`/reports/${id}/pdf`, { responseType: "blob" });
      const url = URL.createObjectURL(data);
      const link = document.createElement("a");
      link.href = url; link.download = `interview-report-${id}.pdf`; link.click();
      URL.revokeObjectURL(url);
    } catch (reason) { setError(errorMessage(reason)); }
    finally { setBusy(false); }
  }
  if (error) return <div className="notice notice-error">{error}<NavLink className="link-arrow" to="/history">Go to history</NavLink></div>;
  if (!report) return <div className="loading-state">Preparing your report…</div>;
  return <section className="report-page">
    <div className="report-heading"><div><div className="eyebrow">YOUR PRACTICE REFLECTION</div><h1>Interview report</h1><p className="muted">{report.role} · {report.difficulty}</p></div><button className="button button-primary" onClick={download} disabled={busy}><FileText size={17} />{busy ? "Preparing PDF…" : "Download PDF"}</button></div>
    <div className="report-score-grid"><div className="panel score-panel"><div className="eyebrow">PRACTICE SCORE</div><div className="big-score">{Math.round(report.score)}<span>/100</span></div><p>Use this as a practice signal, not a measure of your potential.</p></div><div className="panel score-context"><div className="eyebrow">YOUR PROGRESS</div><h3>{report.score_change === null ? "A strong first step." : report.score_change >= 0 ? `Up ${report.score_change} points from your last session.` : `${Math.abs(report.score_change)} points below your previous session.`}</h3><p>{report.previous_score === null ? "Complete another practice session to see how your scores change over time." : `Previous session score: ${Math.round(report.previous_score)}/100`}</p><div className="provider-note"><ShieldCheck size={15} />{report.provider.startsWith("ollama:") ? `Ollama · ${report.provider.slice(7)}` : "Local mock feedback · heuristic only"}</div></div></div>
    <div className="panel skill-score-panel"><div className="eyebrow">PRACTICE DIMENSIONS</div><div className="skill-score-grid">{Object.entries(report.skill_scores).map(([skill, score]) => <div key={skill}><span>{skill.replace(/_/g, " ")}</span><b>{Math.round(score)}</b><i><span style={{ width: `${score}%` }} /></i></div>)}</div></div>
    <div className="report-layout"><div className="panel question-feedback"><div className="eyebrow">QUESTION-BY-QUESTION</div><h2>Your responses</h2>
      {report.answers.map((item, index) => <article className="feedback-item" key={`${index}-${item.question}`}><div className="feedback-question"><span className="step-number">{String(index + 1).padStart(2, "0")}</span><div><small>{item.is_followup ? "FOLLOW-UP" : "QUESTION"}</small><h3>{item.question}</h3></div><b className="feedback-score">{item.skipped ? "Skipped" : `${Math.round(item.score)}`}</b></div>
        <div className="answer-quote">{item.answer || "No answer submitted."}</div>
        <div className="feedback-tip"><Sparkles size={16} /><span>{item.feedback.improvement_tip || "Try a concise answer with a relevant example."}</span></div>
        {!item.skipped && <FeedbackDetails feedback={item.feedback} />}
      </article>)}
    </div><aside className="panel plan-card"><div className="eyebrow">YOUR NEXT SEVEN DAYS</div><h2>A little practice, every day.</h2>{report.learning_plan.map((task, index) => <div className="plan-row" key={task}><span>{String(index + 1).padStart(2, "0")}</span><p>{task}</p></div>)}<div className="resume-tips"><div className="eyebrow">RESUME IDEAS</div>{report.resume_tips.map((tip) => <p key={tip}>{tip}</p>)}</div><div className="notice notice-neutral"><ShieldCheck size={16} />Tips do not invent candidate experience or achievements.</div></aside></div>
  </section>;
}

function FeedbackDetails({ feedback }: { feedback: Partial<Feedback> }) {
  const sections = [
    { title: "What worked", items: feedback.correct_points },
    { title: "To strengthen", items: feedback.missing_points },
    { title: "Claims to review", items: feedback.incorrect_points },
    { title: "Answer evidence", items: feedback.evidence },
  ].filter((section) => section.items?.length);
  return <div className="feedback-details">
    {feedback.dimensions && <div className="feedback-dimensions">{Object.entries(feedback.dimensions).map(([name, score]) => <span key={name}>{name.replace(/_/g, " ")} <b>{Math.round(score)}</b></span>)}</div>}
    {sections.map((section) => <div className="feedback-detail-section" key={section.title}><b>{section.title}</b><ul>{section.items?.map((item, index) => <li key={`${section.title}-${index}`}>{item}</li>)}</ul></div>)}
    {feedback.sources?.length ? <div className="feedback-sources"><b>Retrieved rubric references:</b> {feedback.sources.join(" · ")}</div> : null}
  </div>;
}

function ProfilePage({ user }: { user: User }) {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loadAttempt, setLoadAttempt] = useState(0);
  const { register, handleSubmit, reset, formState: { errors } } = useForm<CandidateProfileFields>({
    resolver: zodResolver(candidateProfileSchema),
    defaultValues: emptyCandidateProfile,
  });

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError("");
    api.get<CandidateProfile>("/profile").then(({ data }) => {
      if (active) reset(candidateProfileFormValues(data));
    }).catch((reason) => {
      if (active) setLoadError(errorMessage(reason));
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, [loadAttempt, reset]);

  async function saveProfile(values: CandidateProfileFields) {
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      const { data } = await api.put<CandidateProfile>("/profile", values);
      reset(candidateProfileFormValues(data));
      setSuccess("Your profile details have been saved.");
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setSaving(false);
    }
  }

  return <div className="profile-page">
    <header className="profile-page-heading">
      <div><div className="eyebrow">YOUR ACCOUNT</div><h1>Profile &amp; privacy</h1><p className="muted">Manage your account and choose which professional details to save.</p></div>
      <span className="profile-private-badge"><ShieldCheck size={16} /> PRIVATE BY DESIGN</span>
    </header>
    <section className="panel profile-account-card">
      <div className="profile-account-avatar">{user.name.charAt(0).toUpperCase()}</div>
      <div className="profile-account-copy"><span>Signed-in account</span><b>{user.name}</b><small>{user.email}</small></div>
      <span className="profile-account-status"><i /> Account active</span>
    </section>
    <section className="panel profile-editor">
      <div className="profile-editor-heading"><div><div className="eyebrow">OPTIONAL CANDIDATE DETAILS</div><h2>Your professional profile</h2><p className="muted">Every field is optional. Add only what you’re comfortable saving.</p></div><span className="optional-fields-badge">All fields optional</span></div>
      {loading && <div className="loading-state profile-loading">Loading your saved profile…</div>}
      {loadError && <div className="notice notice-error">{loadError}<button className="button button-subtle" onClick={() => setLoadAttempt((attempt) => attempt + 1)}>Try again</button></div>}
      {!loading && !loadError && <form className="profile-form" onSubmit={handleSubmit(saveProfile)} noValidate>
        <fieldset className="profile-form-fields" disabled={saving}>
          <div className="profile-section-heading"><h3>Contact &amp; career</h3><span>Optional</span></div>
          <div className="profile-form-grid">
            <label className="profile-field">Phone number<input type="tel" maxLength={32} placeholder="Optional" {...register("phone_number")} />{errors.phone_number && <small className="field-error">{errors.phone_number.message}</small>}</label>
            <label className="profile-field">Current location<input maxLength={120} placeholder="City, country" {...register("location")} />{errors.location && <small className="field-error">{errors.location.message}</small>}</label>
            <label className="profile-field">Target role<input maxLength={120} placeholder="Role you are preparing for" {...register("target_role")} />{errors.target_role && <small className="field-error">{errors.target_role.message}</small>}</label>
            <label className="profile-field">Years of experience<input maxLength={40} placeholder="e.g. 2 years, entry-level" {...register("years_experience")} />{errors.years_experience && <small className="field-error">{errors.years_experience.message}</small>}</label>
          </div>
          <div className="profile-section-heading"><h3>Education &amp; skills</h3><span>Optional</span></div>
          <div className="profile-form-grid">
            <label className="profile-field">Highest education<input maxLength={160} placeholder="Degree or qualification" {...register("education")} />{errors.education && <small className="field-error">{errors.education.message}</small>}</label>
            <label className="profile-field">Graduation year<input maxLength={4} inputMode="numeric" placeholder="e.g. 2025" {...register("graduation_year")} />{errors.graduation_year && <small className="field-error">{errors.graduation_year.message}</small>}</label>
            <label className="profile-field profile-field-wide">Skills<textarea maxLength={1000} rows={3} placeholder="Separate skills with commas" {...register("skills")} />{errors.skills && <small className="field-error">{errors.skills.message}</small>}</label>
          </div>
          <div className="profile-section-heading"><h3>Professional links</h3><span>Optional</span></div>
          <div className="profile-form-grid">
            <label className="profile-field">LinkedIn URL<input type="url" maxLength={2083} placeholder="https://linkedin.com/in/…" {...register("linkedin_url")} />{errors.linkedin_url && <small className="field-error">{errors.linkedin_url.message}</small>}</label>
            <label className="profile-field">GitHub URL<input type="url" maxLength={2083} placeholder="https://github.com/…" {...register("github_url")} />{errors.github_url && <small className="field-error">{errors.github_url.message}</small>}</label>
            <label className="profile-field profile-field-wide">Portfolio or personal website<input type="url" maxLength={2083} placeholder="https://…" {...register("portfolio_url")} />{errors.portfolio_url && <small className="field-error">{errors.portfolio_url.message}</small>}</label>
          </div>
          <div className="profile-section-heading"><h3>About you</h3><span>Optional</span></div>
          <div className="profile-form-grid">
            <label className="profile-field profile-field-wide">Professional summary<textarea maxLength={1500} rows={4} placeholder="A short introduction about your work or goals" {...register("professional_summary")} />{errors.professional_summary && <small className="field-error">{errors.professional_summary.message}</small>}</label>
          </div>
        </fieldset>
        {error && <div className="notice notice-error">{error}</div>}
        {success && <div className="notice notice-success">{success}</div>}
        <div className="profile-save-row"><span>Changes are saved only when you choose Save profile.</span><button className="button button-primary" disabled={saving}>{saving ? "Saving…" : "Save profile"}</button></div>
      </form>}
    </section>
    <section className="profile-privacy">
      <div className="profile-privacy-heading"><div className="eyebrow">PRIVACY AT A GLANCE</div><h2>You stay in control</h2></div>
      <div className="profile-privacy-grid">
        <article className="profile-privacy-card"><span className="privacy-card-icon"><Database size={18} /></span><h3>Stored locally</h3><p>Profile details, resumes, and written answers stay in this app’s local database and are only available to your account.</p></article>
        <article className="profile-privacy-card"><span className="privacy-card-icon"><UserRound size={18} /></span><h3>Optional by choice</h3><p>Leave any profile field blank. You can update or clear your details whenever you like.</p></article>
        <article className="profile-privacy-card"><span className="privacy-card-icon"><VideoOff size={18} /></span><h3>No saved recordings</h3><p>Camera video stays in your browser. Microphone audio is sent to the local backend for offline transcription, then deleted.</p></article>
      </div>
    </section>
  </div>;
}

function Shell({ user, onLogout, children }: { user: User; onLogout: () => void; children: React.ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const links = [
    { to: "/", text: "Overview", icon: <LayoutDashboard size={18} />, exact: true },
    { to: "/history", text: "Interview history", icon: <History size={18} /> },
    { to: "/profile", text: "Profile & privacy", icon: <UserRound size={18} /> },
  ];
  return <div className="app-shell">
    <aside className={`sidebar ${menuOpen ? "open" : ""}`}><NavLink to="/" className="brand"><span className="brand-mark">N</span><span>northstar<small>INTERVIEW PRACTICE</small></span></NavLink><div className="nav-caption">WORKSPACE</div><nav>{links.map((link) => <NavLink exact={link.exact} to={link.to} onClick={() => setMenuOpen(false)} className={(isActive) => `nav-link ${isActive ? "active" : ""}`} key={link.to}>{link.icon}{link.text}</NavLink>)}</nav><div className="sidebar-bottom"><div className="sidebar-tip"><Sparkles size={17} /><p><b>Progress over perfection.</b><br />Every answer is a chance to learn.</p></div><div className="sidebar-user"><div className="user-avatar">{user.name.charAt(0).toUpperCase()}</div><div className="user-meta"><b>{user.name}</b><small>{user.email}</small></div><button title="Sign out" className="icon-button" onClick={onLogout}><LogOut size={17} /></button></div></div></aside>
    <main className="main-area"><header className="topbar"><button className="icon-button mobile-menu" onClick={() => setMenuOpen(!menuOpen)} aria-label="Toggle menu"><Menu size={20} /></button><div className="breadcrumb">Workspace <span>/</span> <b>{location.pathname.includes("history") ? "History" : location.pathname.includes("reports") ? "Your report" : location.pathname.includes("interviews") ? "Practice room" : "Overview"}</b></div><div className="topbar-right"><span className="local-badge"><span /> LOCAL &amp; PRIVATE</span><div className="top-avatar">{user.name.charAt(0).toUpperCase()}</div></div></header><div className="page-content">{children}</div><footer className="app-footer"><span>Northstar · Your practice, your pace.</span><span>Local-first by design <ShieldCheck size={14} /></span></footer></main>
  </div>;
}

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [checking, setChecking] = useState(Boolean(localStorage.getItem("interview_token")));
  useEffect(() => {
    if (!localStorage.getItem("interview_token")) return;
    api.get<User>("/auth/me").then(({ data }) => setUser(data)).catch(() => localStorage.removeItem("interview_token")).finally(() => setChecking(false));
  }, []);
  function login(nextUser: User, token: string) {
    localStorage.setItem("interview_token", token);
    setUser(nextUser);
  }
  function logout() {
    localStorage.removeItem("interview_token");
    setUser(null);
  }
  if (checking) return <div className="loading-state">Opening your practice space…</div>;
  if (!user) return <AuthPage onLogin={login} />;
  return <Shell user={user} onLogout={logout}>
    <Switch>
      <Route exact path="/" render={() => <Dashboard user={user} />} />
      <Route exact path="/history" component={HistoryPage} />
      <Route exact path="/interviews/:id" component={InterviewRoute} />
      <Route exact path="/reports/:id" component={ReportRoute} />
      <Route exact path="/profile" render={() => <ProfilePage user={user} />} />
      <Route exact path="/settings" render={() => <ProfilePage user={user} />} />
      <Redirect to="/" />
    </Switch>
  </Shell>;
}

function InterviewRoute() {
  const history = useHistory();
  const [id, setId] = useState<number | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const match = window.location.pathname.match(/\/interviews\/(\d+)/);
    if (!match) { setError("Interview not found."); return; }
    setId(Number(match[1]));
  }, []);
  if (error) return <div className="notice notice-error">{error}</div>;
  return id === null ? <div className="loading-state">Opening interview…</div> : <InterviewRoom id={id} onComplete={() => history.push(`/reports/${id}`)} />;
}

function ReportRoute() {
  const match = window.location.pathname.match(/\/reports\/(\d+)/);
  return match ? <ReportPage id={match[1]} /> : <Redirect to="/history" />;
}
