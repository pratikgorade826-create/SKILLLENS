import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  Award,
  Briefcase,
  CheckCircle2,
  Compass,
  ExternalLink,
  FileText,
  FolderGit2,
  Github,
  GraduationCap,
  Info,
  Loader2,
  Map,
  RefreshCw,
  Rocket,
  SlidersHorizontal,
  Sparkles,
  Target,
  UploadCloud,
  User,
} from "lucide-react";
import { api } from "../services/api";
import type {
  CareerRole,
  ExperienceLevel,
  LearningStyle,
  OnboardingAnalyzeResponse,
  OnboardingStatusResponse,
} from "../types/api";
import { ErrorAlert, PageHeader, SkeletonDashboard } from "../components/UIPrimitives";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const STEPS = [
  { num: 1, title: "Personal & Academic", icon: User },
  { num: 2, title: "Resume Upload", icon: UploadCloud },
  { num: 3, title: "GitHub Profile", icon: Github },
  { num: 4, title: "Career Preferences", icon: SlidersHorizontal },
  { num: 5, title: "AI Master Profile", icon: Sparkles },
];

const EDUCATION_LEVELS = ["B.Tech", "B.E.", "B.Sc / BS", "BCA", "M.Tech", "MCA", "M.Sc", "Diploma", "Other"];
const DOMAINS = [
  "Artificial Intelligence & Machine Learning",
  "Data Science & Analytics",
  "Full Stack & Web Development",
  "Backend & Distributed Systems",
  "Cloud & DevOps Engineering",
  "Cybersecurity",
  "Mobile App Development",
];
const LEARNING_STYLES: LearningStyle[] = [
  "Hands-on Projects",
  "Structured Courses",
  "Documentation & Reading",
  "Mixed",
];
const MAX_FILE_BYTES = 5 * 1024 * 1024;

export default function OnboardingPage() {
  const { user, refreshUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [step, setStep] = useState(1);
  const [initialLoading, setInitialLoading] = useState(true);
  const [roles, setRoles] = useState<CareerRole[]>([]);
  const [status, setStatus] = useState<OnboardingStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Step 1: Personal & Academic
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [educationLevel, setEducationLevel] = useState("B.Tech");
  const [college, setCollege] = useState("");
  const [degree, setDegree] = useState("Computer Science & Engineering");
  const [graduationYear, setGraduationYear] = useState(2027);
  const [careerInterest, setCareerInterest] = useState("");
  const [careerDomain, setCareerDomain] = useState(DOMAINS[0]);
  const [savingPersonal, setSavingPersonal] = useState(false);

  // Step 2: Resume Upload
  const [dragActive, setDragActive] = useState(false);
  const [uploadingResume, setUploadingResume] = useState(false);

  // Step 3: GitHub
  const [githubUrl, setGithubUrl] = useState("");
  const [connectingGithub, setConnectingGithub] = useState(false);

  // Step 4: Preferences
  const [preferredRoles, setPreferredRoles] = useState<string[]>(["AI/ML Engineer"]);
  const [experienceLevel, setExperienceLevel] = useState<ExperienceLevel>("Beginner");
  const [weeklyHours, setWeeklyHours] = useState(10);
  const [targetDuration, setTargetDuration] = useState<4 | 8 | 12>(8);
  const [careerGoals, setCareerGoals] = useState("");
  const [learningStyle, setLearningStyle] = useState<LearningStyle>("Hands-on Projects");
  const [savingPrefs, setSavingPrefs] = useState(false);

  // Step 5: Master Profile Analysis
  const [analyzingMaster, setAnalyzingMaster] = useState(false);
  const [analyzeResult, setAnalyzeResult] = useState<OnboardingAnalyzeResponse | null>(null);

  const applyStatusToState = (st: OnboardingStatusResponse) => {
    setStatus(st);
    if (st.personal_info.full_name) setFullName(st.personal_info.full_name);
    if (st.personal_info.education_level) setEducationLevel(st.personal_info.education_level);
    if (st.personal_info.college) setCollege(st.personal_info.college);
    if (st.personal_info.degree) setDegree(st.personal_info.degree);
    if (st.personal_info.graduation_year) setGraduationYear(st.personal_info.graduation_year);
    if (st.personal_info.career_interest) setCareerInterest(st.personal_info.career_interest);
    if (st.personal_info.career_domain) setCareerDomain(st.personal_info.career_domain);
    if (st.github.github_url) setGithubUrl(st.github.github_url);
    if (st.preferences.preferred_roles?.length) setPreferredRoles(st.preferences.preferred_roles);
    if (st.preferences.experience_level) setExperienceLevel(st.preferences.experience_level);
    if (st.preferences.weekly_learning_hours) setWeeklyHours(st.preferences.weekly_learning_hours);
    if (st.preferences.target_duration_weeks) setTargetDuration(st.preferences.target_duration_weeks);
    if (st.preferences.career_goals) setCareerGoals(st.preferences.career_goals);
    if (st.preferences.preferred_learning_style) setLearningStyle(st.preferences.preferred_learning_style);
  };

  useEffect(() => {
    Promise.all([api.getOnboardingStatus(), api.getCareerRoles()])
      .then(([st, roleRes]) => {
        setRoles(roleRes.roles);
        applyStatusToState(st);
        setStep(st.recommended_step || 1);
      })
      .catch((err) => setError(err.message || "Failed to load onboarding state."))
      .finally(() => setInitialLoading(false));
  }, []);

  const handleSavePersonal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fullName.trim() || !college.trim() || !degree.trim() || !careerInterest.trim()) {
      setError("Please fill in your full name, college/university, degree, and career interest.");
      return;
    }
    setSavingPersonal(true);
    setError(null);
    try {
      const updated = await api.saveOnboardingPersonal({
        full_name: fullName.trim(),
        education_level: educationLevel,
        college: college.trim(),
        degree: degree.trim(),
        graduation_year: Number(graduationYear) || 2027,
        career_interest: careerInterest.trim(),
        career_domain: careerDomain,
      });
      applyStatusToState(updated);
      showToast("Personal & academic information saved!", "success");
      setStep(2);
    } catch (err: any) {
      setError(err.message || "Could not save personal information.");
    } finally {
      setSavingPersonal(false);
    }
  };

  const handleResumeUpload = async (file: File | null) => {
    if (!file) return;
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".pdf") && !lower.endsWith(".docx")) {
      setError("Unsupported file format. Please upload a .pdf or .docx resume.");
      return;
    }
    if (file.size === 0) {
      setError("Uploaded file is empty.");
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setError("File exceeds 5 MB limit.");
      return;
    }

    setUploadingResume(true);
    setError(null);
    try {
      const updated = await api.uploadOnboardingResume(file);
      applyStatusToState(updated);
      showToast(`Parsed and stored '${updated.resume.original_filename}' securely!`, "success");
    } catch (err: any) {
      setError(err.message || "Failed to extract text from uploaded resume.");
    } finally {
      setUploadingResume(false);
    }
  };

  const handleConnectGithub = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!githubUrl.trim()) {
      setError("Please enter your public GitHub profile URL (e.g. https://github.com/username).");
      return;
    }
    setConnectingGithub(true);
    setError(null);
    try {
      const updated = await api.connectOnboardingGithub(githubUrl.trim());
      applyStatusToState(updated);
      showToast(`Connected @${updated.github.github_username} (${updated.github.analyzed_repos_count} repos inspected)!`, "success");
    } catch (err: any) {
      setError(err.message || "Could not fetch public GitHub profile. Verify the URL and try again.");
    } finally {
      setConnectingGithub(false);
    }
  };

  const handleSavePreferences = async (e: React.FormEvent) => {
    e.preventDefault();
    if (preferredRoles.length === 0) {
      setError("Select at least one preferred career role.");
      return;
    }
    if (!careerGoals.trim()) {
      setError("Please describe your career goals briefly.");
      return;
    }
    setSavingPrefs(true);
    setError(null);
    try {
      const updated = await api.saveOnboardingPreferences({
        preferred_roles: preferredRoles,
        experience_level: experienceLevel,
        weekly_learning_hours: weeklyHours,
        target_duration_weeks: targetDuration,
        career_goals: careerGoals.trim(),
        preferred_learning_style: learningStyle,
      });
      applyStatusToState(updated);
      showToast("Career preferences saved!", "success");
      setStep(5);
    } catch (err: any) {
      setError(err.message || "Failed to save career preferences.");
    } finally {
      setSavingPrefs(false);
    }
  };

  const handleAnalyzeMasterProfile = async () => {
    setAnalyzingMaster(true);
    setError(null);
    try {
      const res = await api.runOnboardingMasterAnalysis(Boolean(status?.has_master_profile));
      setAnalyzeResult(res);
      const updatedSt = await api.getOnboardingStatus();
      applyStatusToState(updatedSt);
      await refreshUser();
      showToast("AI Master Profile created! Your personalized dashboard is now unlocked.", "success");
    } catch (err: any) {
      setError(err.message || "AI Profile Analysis failed. Your inputs are saved — click Retry below.");
    } finally {
      setAnalyzingMaster(false);
    }
  };

  const toggleRole = (roleName: string) => {
    setPreferredRoles((prev) =>
      prev.includes(roleName) ? prev.filter((r) => r !== roleName) : [...prev, roleName].slice(0, 4)
    );
  };

  if (initialLoading) return <SkeletonDashboard />;

  // Profile Completion Summary Screen (Section 9)
  if (analyzeResult) {
    const mp = analyzeResult.master_profile;
    const bestProj = mp.project_portfolio[0];
    return (
      <div className="max-w-5xl mx-auto space-y-6">
        <PageHeader
          title="Your AI Master Profile Is Ready"
          subtitle={`Personalized Master Profile v${mp.profile_version} generated from your onboarding inputs, resume, and GitHub repositories.`}
          action={
            <button
              type="button"
              onClick={async () => {
                await refreshUser();
                navigate("/dashboard");
              }}
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold shadow-lg shadow-emerald-600/20"
            >
              <Rocket className="w-4 h-4" /> Go to My Personalized Dashboard
              <ArrowRight className="w-4 h-4" />
            </button>
          }
        />

        {/* Professional Summary */}
        <div className="saas-card p-6 space-y-3 border-[#22D3EE]/30">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-bold text-[#22D3EE]">
              <Sparkles className="w-4 h-4" />
              Professional Summary ({mp.personal_and_academic.experience_level} Level)
            </div>
            <span className="text-xs px-2.5 py-1 rounded-full bg-[#101827] border border-slate-700 text-slate-300">
              Strongest Area: <strong className="text-white">{mp.career_assessment.strongest_area}</strong>
            </span>
          </div>
          <p className="text-sm text-slate-200 leading-relaxed">{mp.professional_summary}</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Top Technical Skills */}
          <div className="saas-card p-6 space-y-3">
            <div className="flex items-center gap-2 text-sm font-bold text-white">
              <Award className="w-4 h-4 text-[#22D3EE]" />
              Top Evidenced Technical Skills ({mp.technical_skills.length})
            </div>
            <div className="space-y-2">
              {mp.technical_skills.slice(0, 8).map((s) => (
                <div key={s.skill_name} className="p-3 rounded-xl bg-[#101827] border border-slate-800 flex items-center justify-between gap-2 text-xs">
                  <div>
                    <div className="font-semibold text-white">{s.skill_name}</div>
                    <div className="text-slate-400">{s.category} · {s.evidence_source}</div>
                  </div>
                  <span className="px-2 py-0.5 rounded-full bg-[#172338] border border-slate-700 text-[#22D3EE] font-semibold">
                    {s.confidence_level}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Strongest Project & Main Skill Gaps */}
          <div className="space-y-6">
            <div className="saas-card p-6 space-y-3">
              <div className="flex items-center gap-2 text-sm font-bold text-white">
                <FolderGit2 className="w-4 h-4 text-[#22D3EE]" />
                Strongest Project Highlight
              </div>
              {bestProj ? (
                <div className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-sm text-white">{bestProj.project_name}</span>
                    {bestProj.github_url && (
                      <a href={bestProj.github_url} target="_blank" rel="noreferrer" className="text-[#22D3EE] inline-flex items-center gap-1">
                        GitHub <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                  </div>
                  <p className="text-slate-300">{bestProj.description}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {bestProj.technologies_used.slice(0, 6).map((t) => (
                      <span key={t} className="px-2 py-0.5 rounded bg-[#172338] text-slate-300 border border-slate-700">{t}</span>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="text-xs text-slate-400">Add a flagship project from your roadmap next.</div>
              )}
            </div>

            <div className="saas-card p-6 space-y-3">
              <div className="flex items-center gap-2 text-sm font-bold text-white">
                <Target className="w-4 h-4 text-amber-400" />
                Main Skill Gaps Identified
              </div>
              <ul className="space-y-1.5 text-xs text-slate-300">
                {mp.career_assessment.skill_gaps.slice(0, 5).map((g, i) => (
                  <li key={i} className="p-2.5 rounded-lg bg-[#101827] border border-slate-800">• {g}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        {/* Top 3 Career Matches */}
        <div className="saas-card p-6 space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-white">
            <Compass className="w-4 h-4 text-[#22D3EE]" />
            Top 3 AI Career Matches
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {analyzeResult.top_career_matches.map((rec, idx) => (
              <div key={rec.role_id} className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-[#22D3EE]">#{idx + 1} Match</span>
                  <span className="font-bold text-emerald-400">{rec.compatibility_score}% Match</span>
                </div>
                <div className="font-bold text-sm text-white">{rec.role_name}</div>
                <p className="text-xs text-slate-400">{rec.why_recommended[0]}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Roadmap Preview */}
        {analyzeResult.roadmap_preview && (
          <div className="saas-card p-6 space-y-3">
            <div className="flex items-center gap-2 text-sm font-bold text-white">
              <Map className="w-4 h-4 text-[#22D3EE]" />
              Personalised {analyzeResult.roadmap_preview.duration_weeks}-Week Roadmap Preview ({analyzeResult.roadmap_preview.role_name})
            </div>
            <p className="text-xs text-slate-300">{analyzeResult.roadmap_preview.roadmap_summary}</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {analyzeResult.roadmap_preview.weeks.slice(0, 2).map((w) => (
                <div key={w.week_number} className="p-3.5 rounded-xl bg-[#101827] border border-slate-800 text-xs space-y-1">
                  <div className="font-bold text-[#22D3EE]">Week {w.week_number}: {w.learning_focus}</div>
                  <div className="text-slate-400">{w.tasks.length} tasks · {w.estimated_hours} hrs</div>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="flex justify-end">
          <button
            type="button"
            onClick={async () => {
              await refreshUser();
              navigate("/dashboard");
            }}
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold"
          >
            Go to My Personalized Dashboard <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    );
  }

  const allFourReady = Boolean(
    status?.has_personal_info && status?.has_resume && status?.has_github && status?.has_preferences
  );

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <PageHeader
        title="Mandatory SkillLens Onboarding"
        subtitle="Complete all 5 steps (including your Resume PDF/DOCX and GitHub profile) so Gemini AI can synthesize your personalized Master Profile and unlock your dashboard."
      />

      {/* Stepper */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
        {STEPS.map((s) => {
          const Icon = s.icon;
          const active = step === s.num;
          const completed =
            (s.num === 1 && status?.has_personal_info) ||
            (s.num === 2 && status?.has_resume) ||
            (s.num === 3 && status?.has_github) ||
            (s.num === 4 && status?.has_preferences) ||
            (s.num === 5 && status?.has_master_profile);
          return (
            <button
              key={s.num}
              type="button"
              onClick={() => setStep(s.num)}
              className={`p-3 rounded-xl border text-left transition ${
                active
                  ? "bg-[#3B82F6]/20 border-[#3B82F6] text-white"
                  : completed
                  ? "bg-emerald-500/10 border-emerald-500/35 text-emerald-200"
                  : "bg-[#172338] border-slate-800 text-slate-400"
              }`}
            >
              <div className="flex items-center justify-between">
                <Icon className="w-4 h-4" />
                <span className="text-[11px] font-bold">
                  {completed ? "✓" : `0${s.num}`}
                </span>
              </div>
              <div className="text-xs font-semibold mt-1.5 truncate">{s.title}</div>
            </button>
          );
        })}
      </div>

      <ErrorAlert message={error} />

      {/* STEP 1: Personal & Academic Information */}
      {step === 1 && (
        <form onSubmit={handleSavePersonal} className="saas-card p-6 space-y-4">
          <div className="flex items-center gap-2 text-base font-bold text-white">
            <GraduationCap className="w-5 h-5 text-[#22D3EE]" />
            <span>Step 1 — Personal & Academic Information</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Full Name</label>
              <input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Education Level</label>
              <select
                value={educationLevel}
                onChange={(e) => setEducationLevel(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              >
                {EDUCATION_LEVELS.map((ed) => (
                  <option key={ed} value={ed}>{ed}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">College / University</label>
              <input
                value={college}
                onChange={(e) => setCollege(e.target.value)}
                placeholder="e.g. COEP Technological University"
                required
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Degree & Specialization</label>
              <input
                value={degree}
                onChange={(e) => setDegree(e.target.value)}
                placeholder="e.g. Computer Science & Engineering"
                required
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Graduation Year</label>
              <input
                type="number"
                min={2015}
                max={2036}
                value={graduationYear}
                onChange={(e) => setGraduationYear(Number(e.target.value))}
                required
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Preferred Career Domain</label>
              <select
                value={careerDomain}
                onChange={(e) => setCareerDomain(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              >
                {DOMAINS.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-300 mb-1.5">Current Career Interest</label>
            <input
              value={careerInterest}
              onChange={(e) => setCareerInterest(e.target.value)}
              placeholder="e.g. Building scalable backend APIs and AI applications"
              required
              className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
            />
          </div>

          <div className="flex justify-end pt-2">
            <button
              type="submit"
              disabled={savingPersonal}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
            >
              {savingPersonal && <Loader2 className="w-4 h-4 animate-spin" />}
              Save & Continue to Resume <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </form>
      )}

      {/* STEP 2: Mandatory Resume Upload */}
      {step === 2 && (
        <div className="saas-card p-6 space-y-5">
          <div className="flex items-center gap-2 text-base font-bold text-white">
            <FileText className="w-5 h-5 text-[#22D3EE]" />
            <span>Step 2 — Mandatory Resume Upload (PDF or DOCX)</span>
          </div>
          <p className="text-xs text-slate-400">
            Your resume is stored securely on the backend and extracted to build your evidence-backed Master Profile. Never exposed publicly.
          </p>

          <div
            onDragEnter={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={(e) => {
              e.preventDefault();
              setDragActive(false);
            }}
            onDrop={(e) => {
              e.preventDefault();
              setDragActive(false);
              handleResumeUpload(e.dataTransfer.files?.[0] || null);
            }}
            onClick={() => fileInputRef.current?.click()}
            className={`cursor-pointer rounded-2xl border-2 border-dashed p-8 text-center transition ${
              dragActive
                ? "border-[#22D3EE] bg-[#22D3EE]/10"
                : status?.has_resume
                ? "border-emerald-500/40 bg-emerald-500/5"
                : "border-slate-700 bg-[#101827] hover:border-[#3B82F6]"
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx"
              onChange={(e) => handleResumeUpload(e.target.files?.[0] || null)}
              className="hidden"
            />
            {uploadingResume ? (
              <div className="space-y-2">
                <Loader2 className="w-7 h-7 animate-spin text-[#22D3EE] mx-auto" />
                <div className="text-sm font-semibold text-white">Extracting & validating resume...</div>
              </div>
            ) : status?.has_resume ? (
              <div className="space-y-2">
                <CheckCircle2 className="w-7 h-7 text-emerald-400 mx-auto" />
                <div className="text-sm font-bold text-white">{status.resume.original_filename}</div>
                <div className="text-xs text-slate-400">
                  {status.resume.char_count} characters extracted · Click or drop to replace resume
                </div>
              </div>
            ) : (
              <div className="space-y-2">
                <UploadCloud className="w-7 h-7 text-[#22D3EE] mx-auto" />
                <div className="text-sm font-semibold text-white">Drag & drop your resume here, or click to browse</div>
                <div className="text-xs text-slate-400">Supports PDF and DOCX (max 5 MB)</div>
              </div>
            )}
          </div>

          {status?.has_resume && (
            <div className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-2 text-xs">
              <div className="font-semibold text-[#22D3EE]">
                Detected Resume Technologies: {status.resume.detected_skills_preview.join(", ") || "Pending deep AI analysis"}
              </div>
              <div className="text-slate-400 line-clamp-3">{status.resume.text_preview}</div>
            </div>
          )}

          <div className="flex justify-between pt-2">
            <button
              type="button"
              onClick={() => setStep(1)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#101827] border border-slate-700 text-xs font-semibold text-slate-300"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Back
            </button>
            <button
              type="button"
              disabled={!status?.has_resume}
              onClick={() => setStep(3)}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-40"
            >
              Continue to GitHub <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* STEP 3: Mandatory GitHub Profile */}
      {step === 3 && (
        <div className="saas-card p-6 space-y-5">
          <div className="flex items-center gap-2 text-base font-bold text-white">
            <Github className="w-5 h-5 text-[#22D3EE]" />
            <span>Step 3 — Mandatory GitHub Profile Connection</span>
          </div>
          <p className="text-xs text-slate-400">
            Provide your public GitHub profile URL (e.g. https://github.com/username). SkillLens inspects public repos, READMEs, languages, and frameworks without claiming private repo access.
          </p>

          <form onSubmit={handleConnectGithub} className="flex flex-col sm:flex-row gap-3">
            <input
              value={githubUrl}
              onChange={(e) => setGithubUrl(e.target.value)}
              placeholder="https://github.com/username"
              required
              className="flex-1 px-4 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
            />
            <button
              type="submit"
              disabled={connectingGithub}
              className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
            >
              {connectingGithub ? <Loader2 className="w-4 h-4 animate-spin" /> : <Github className="w-4 h-4" />}
              {status?.has_github ? "Re-Fetch GitHub" : "Inspect GitHub"}
            </button>
          </form>

          {status?.has_github && (
            <div className="space-y-3 p-4 rounded-xl bg-[#101827] border border-slate-800 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-bold text-emerald-300">
                  ✓ Connected @{status.github.github_username} ({status.github.analyzed_repos_count} repositories inspected)
                </span>
                <a href={status.github.github_url} target="_blank" rel="noreferrer" className="text-[#22D3EE] inline-flex items-center gap-1">
                  Open GitHub <ExternalLink className="w-3 h-3" />
                </a>
              </div>
              {status.github.repositories.length > 0 && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {status.github.repositories.slice(0, 4).map((r) => (
                    <div key={r.full_name} className="p-2.5 rounded-lg bg-[#172338] border border-slate-800 space-y-1">
                      <div className="font-semibold text-white">{r.name}</div>
                      <div className="text-[11px] text-slate-400">
                        {r.languages_used.join(", ") || r.language || "Code"} · {r.activity_status}
                      </div>
                    </div>
                  ))}
                </div>
              )}
              {status.github.limitations.length > 0 && (
                <div className="text-[11px] text-amber-300 flex items-start gap-1.5">
                  <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                  <span>{status.github.limitations[0]}</span>
                </div>
              )}
            </div>
          )}

          <div className="flex justify-between pt-2">
            <button
              type="button"
              onClick={() => setStep(2)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#101827] border border-slate-700 text-xs font-semibold text-slate-300"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Back
            </button>
            <button
              type="button"
              disabled={!status?.has_github}
              onClick={() => setStep(4)}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-40"
            >
              Continue to Preferences <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* STEP 4: Career Preferences */}
      {step === 4 && (
        <form onSubmit={handleSavePreferences} className="saas-card p-6 space-y-5">
          <div className="flex items-center gap-2 text-base font-bold text-white">
            <Briefcase className="w-5 h-5 text-[#22D3EE]" />
            <span>Step 4 — Additional Career Preferences</span>
          </div>

          <div>
            <label className="block text-xs text-slate-300 mb-2">Preferred Career Roles (select 1–4)</label>
            <div className="flex flex-wrap gap-2">
              {roles.map((r) => {
                const selected = preferredRoles.includes(r.role_name);
                return (
                  <button
                    key={r.role_id}
                    type="button"
                    onClick={() => toggleRole(r.role_name)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition ${
                      selected
                        ? "bg-[#3B82F6]/20 border-[#3B82F6] text-white"
                        : "bg-[#101827] border-slate-700 text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {r.role_name}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Experience Level</label>
              <select
                value={experienceLevel}
                onChange={(e) => setExperienceLevel(e.target.value as ExperienceLevel)}
                className="w-full px-3 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              >
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Weekly Learning Hours</label>
              <input
                type="number"
                min={1}
                max={60}
                value={weeklyHours}
                onChange={(e) => setWeeklyHours(Number(e.target.value))}
                className="w-full px-3 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Roadmap Duration</label>
              <select
                value={targetDuration}
                onChange={(e) => setTargetDuration(Number(e.target.value) as 4 | 8 | 12)}
                className="w-full px-3 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              >
                <option value={4}>4 Weeks</option>
                <option value={8}>8 Weeks</option>
                <option value={12}>12 Weeks</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Preferred Learning Style</label>
              <select
                value={learningStyle}
                onChange={(e) => setLearningStyle(e.target.value as LearningStyle)}
                className="w-full px-3 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              >
                {LEARNING_STYLES.map((st) => (
                  <option key={st} value={st}>{st}</option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-300 mb-1.5">Career Goals</label>
            <textarea
              rows={3}
              value={careerGoals}
              onChange={(e) => setCareerGoals(e.target.value)}
              placeholder="e.g. Land a software engineering or AI/ML internship in 6 months with strong deployed portfolio projects."
              required
              className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
            />
          </div>

          <div className="flex justify-between pt-2">
            <button
              type="button"
              onClick={() => setStep(3)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#101827] border border-slate-700 text-xs font-semibold text-slate-300"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Back
            </button>
            <button
              type="submit"
              disabled={savingPrefs}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
            >
              {savingPrefs && <Loader2 className="w-4 h-4 animate-spin" />}
              Save Preferences & Proceed <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </form>
      )}

      {/* STEP 5: AI Profile Analysis */}
      {step === 5 && (
        <div className="saas-card p-6 space-y-5">
          <div className="flex items-center gap-2 text-base font-bold text-white">
            <Sparkles className="w-5 h-5 text-[#22D3EE]" />
            <span>Step 5 — Generate Your AI Master Profile</span>
          </div>
          <p className="text-sm text-slate-300 leading-relaxed">
            SkillLens will synthesize your onboarding details, uploaded resume, public GitHub profile & repositories,
            and career preferences into one personalized <strong>Master Profile</strong> powering Assessments, Career Matches, Skill Gaps, Roadmaps, Projects, and AI Career Coach.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            {[
              { label: "Personal & Academic", ok: status?.has_personal_info, info: status?.personal_info.degree || "Pending", s: 1 },
              { label: "Resume PDF / DOCX", ok: status?.has_resume, info: status?.resume.original_filename || "Not uploaded", s: 2 },
              { label: "GitHub Repositories", ok: status?.has_github, info: status?.has_github ? `@${status.github.github_username}` : "Not connected", s: 3 },
              { label: "Career Preferences", ok: status?.has_preferences, info: status?.preferences.preferred_roles?.join(", ") || "Pending", s: 4 },
            ].map((chk) => (
              <button
                key={chk.label}
                type="button"
                onClick={() => setStep(chk.s)}
                className={`p-3.5 rounded-xl border text-left ${
                  chk.ok
                    ? "bg-emerald-500/10 border-emerald-500/35 text-emerald-200"
                    : "bg-rose-500/10 border-rose-500/35 text-rose-200"
                }`}
              >
                <div className="font-bold">{chk.ok ? "✓ " : "Missing: "}{chk.label}</div>
                <div className="text-[11px] opacity-80 mt-1 truncate">{chk.info}</div>
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <button
              type="button"
              onClick={() => setStep(4)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#101827] border border-slate-700 text-xs font-semibold text-slate-300"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Back
            </button>
            <button
              type="button"
              disabled={!allFourReady || analyzingMaster}
              onClick={handleAnalyzeMasterProfile}
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold shadow-lg shadow-[#3B82F6]/25 disabled:opacity-50"
            >
              {analyzingMaster ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" /> Generating Master Profile...
                </>
              ) : error ? (
                <>
                  <RefreshCw className="w-4 h-4" /> Retry Analyze My Profile
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" /> Analyze My Profile
                </>
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
