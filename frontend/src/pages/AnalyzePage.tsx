import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  Award,
  Briefcase,
  Check,
  CheckCircle2,
  Compass,
  Copy,
  Download,
  ExternalLink,
  FileText,
  FolderGit2,
  GitBranch,
  Github,
  GraduationCap,
  History,
  Info,
  Layers,
  Loader2,
  Pin,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Star,
  Target,
  UploadCloud,
  Users,
  X,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api";
import type {
  CombinedProfileAnalysisResponse,
  CombinedSkillCategory,
  ProfileAnalysisListItem,
} from "../types/api";
import { ErrorAlert, PageHeader } from "../components/UIPrimitives";
import { useToast } from "../context/ToastContext";

const MAX_FILE_BYTES = 5 * 1024 * 1024;

const SKILL_CATEGORIES: CombinedSkillCategory[] = [
  "Programming Languages",
  "Frontend Development",
  "Backend Development",
  "Databases",
  "AI and Machine Learning",
  "Cloud and DevOps",
  "Developer Tools",
  "Other Technical Skills",
];

function SourceBadge({ source }: { source: "Resume" | "GitHub" | "Both" }) {
  const cls =
    source === "Both"
      ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
      : source === "GitHub"
      ? "bg-cyan-500/15 text-cyan-300 border-cyan-500/30"
      : "bg-blue-500/15 text-blue-300 border-blue-500/30";
  return (
    <span className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${cls}`}>
      {source}
    </span>
  );
}

function ConfidenceBadge({ level }: { level: string }) {
  const cls =
    level === "High"
      ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
      : level === "Medium"
      ? "bg-amber-500/15 text-amber-300 border-amber-500/30"
      : "bg-slate-700/60 text-slate-300 border-slate-600";
  return (
    <span className={`px-2 py-0.5 rounded-full text-[11px] font-medium border ${cls}`}>
      {level}
    </span>
  );
}

function validateGithubInput(raw: string): string | null {
  const trimmed = raw.trim();
  if (!trimmed) return "Please enter your GitHub profile URL or username.";
  if (/^https?:\/\//i.test(trimmed)) {
    try {
      const parsed = new URL(trimmed);
      if (!parsed.hostname.toLowerCase().includes("github.com")) {
        return "GitHub URL must point to github.com (e.g. https://github.com/username).";
      }
      const segs = parsed.pathname.split("/").filter(Boolean);
      if (!segs.length || !/^[A-Za-z0-9-]+$/.test(segs[0])) {
        return "Could not extract a valid GitHub username from that URL.";
      }
      return null;
    } catch {
      return "Please enter a valid GitHub profile URL.";
    }
  }
  if (!/^[A-Za-z0-9-]+$/.test(trimmed)) {
    return "Enter a valid GitHub profile URL (https://github.com/username) or username.";
  }
  return null;
}

export default function AnalyzePage() {
  const { showToast } = useToast();
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const formRef = useRef<HTMLDivElement | null>(null);

  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [githubUrl, setGithubUrl] = useState("");
  const [applyToProfile, setApplyToProfile] = useState(true);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [result, setResult] = useState<CombinedProfileAnalysisResponse | null>(null);
  const [history, setHistory] = useState<ProfileAnalysisListItem[]>([]);
  const [loadingHistoryId, setLoadingHistoryId] = useState<string | null>(null);
  const [copiedSummary, setCopiedSummary] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  const loadHistory = async () => {
    try {
      const items = await api.getProfileAnalyses();
      setHistory(items);
    } catch {
      // History stays empty if none saved yet
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const validateAndSetFile = (file: File | null) => {
    if (!file) return;
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".pdf") && !lower.endsWith(".docx")) {
      setError("Unsupported file format. Please upload a .pdf or .docx resume.");
      return;
    }
    if (file.size === 0) {
      setError("The uploaded file appears to be empty.");
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setError("File exceeds the 5 MB limit. Please upload a smaller PDF or DOCX.");
      return;
    }
    setError(null);
    setResumeFile(file);
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    const dropped = e.dataTransfer.files?.[0] || null;
    validateAndSetFile(dropped);
  };

  const handleAnalyzeSubmit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!resumeFile) {
      setError("Please upload your resume (.pdf or .docx) before running the combined analysis.");
      return;
    }
    const ghErr = validateGithubInput(githubUrl);
    if (ghErr) {
      setError(ghErr);
      return;
    }

    setError(null);
    setResult(null);
    setLoading(true);
    try {
      const response = await api.analyzeCombinedProfile(resumeFile, githubUrl.trim(), applyToProfile);
      setResult(response);
      await loadHistory();
      showToast("Combined Resume & GitHub profile analysis complete!", "success");
    } catch (err: any) {
      setError(err.message || "Combined profile analysis failed. Please verify your inputs and retry.");
    } finally {
      setLoading(false);
    }
  };

  const handleLoadHistoryItem = async (id: string) => {
    setLoadingHistoryId(id);
    setError(null);
    try {
      const detail = await api.getProfileAnalysisDetail(id);
      setResult(detail);
      setGithubUrl(detail.github_profile_url);
      showToast(`Loaded analysis report for @${detail.github_username}`, "info");
    } catch (err: any) {
      setError(err.message || "Failed to load saved analysis.");
    } finally {
      setLoadingHistoryId(null);
    }
  };

  const handleCopySummary = async () => {
    if (!result) return;
    try {
      await navigator.clipboard.writeText(result.analysis.professional_summary);
      setCopiedSummary(true);
      showToast("Professional summary copied to clipboard!", "success");
      window.setTimeout(() => setCopiedSummary(false), 2000);
    } catch {
      showToast("Clipboard access unavailable; copy directly from the summary card.", "error");
    }
  };

  const handleDownloadPdf = async () => {
    if (!result) return;
    setDownloadingPdf(true);
    try {
      const blob = await api.downloadProfileAnalysisPdf(result.id);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `SkillLens_Profile_Report_${result.github_username}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      showToast("Downloaded PDF profile report!", "success");
    } catch (err: any) {
      showToast(err.message || "Failed to download PDF report.", "error");
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handleReanalyze = () => {
    if (resumeFile && !validateGithubInput(githubUrl)) {
      handleAnalyzeSubmit();
      return;
    }
    formRef.current?.scrollIntoView({ behavior: "smooth" });
    showToast("Select your resume PDF/DOCX and click Analyze My Profile to re-run.", "info");
  };

  const skillsByCategory = useMemo(() => {
    if (!result) return [];
    return SKILL_CATEGORIES.map((cat) => ({
      category: cat,
      items: result.analysis.technical_skills.filter((s) => s.category === cat),
    })).filter((grp) => grp.items.length > 0);
  }, [result]);

  const skillSourceChartData = useMemo(() => {
    if (!result) return [];
    const skills = result.analysis.technical_skills;
    return [
      { source: "Both (Verified)", count: skills.filter((s) => s.evidence_source === "Both").length },
      { source: "GitHub Only", count: skills.filter((s) => s.evidence_source === "GitHub").length },
      { source: "Resume Only", count: skills.filter((s) => s.evidence_source === "Resume").length },
    ];
  }, [result]);

  const summaryWordCount = useMemo(() => {
    if (!result?.analysis.professional_summary) return 0;
    return result.analysis.professional_summary.trim().split(/\s+/).filter(Boolean).length;
  }, [result]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Resume & GitHub Analyzer"
        subtitle="Upload your PDF/DOCX resume alongside your public GitHub profile URL. SkillLens combines both sources using Gemini AI to produce a personalized, evidence-based career & portfolio intelligence report."
        action={
          result && (
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={handleCopySummary}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#172338] hover:bg-slate-800 border border-slate-700 text-xs font-semibold text-slate-200"
              >
                {copiedSummary ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5 text-[#22D3EE]" />}
                {copiedSummary ? "Copied" : "Copy Professional Summary"}
              </button>
              <button
                type="button"
                onClick={handleDownloadPdf}
                disabled={downloadingPdf}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#172338] hover:bg-slate-800 border border-slate-700 text-xs font-semibold text-slate-200 disabled:opacity-50"
              >
                {downloadingPdf ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5 text-[#22D3EE]" />}
                Download Analysis as PDF
              </button>
              <button
                type="button"
                onClick={handleReanalyze}
                disabled={loading}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-xs font-semibold text-white disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
                Re-analyze Profile
              </button>
            </div>
          )
        }
      />

      <ErrorAlert message={error} onRetry={resumeFile && githubUrl ? () => handleAnalyzeSubmit() : undefined} />

      {/* Unified Upload + GitHub Input Card */}
      <div ref={formRef} className="saas-card p-6 space-y-5">
        <form onSubmit={handleAnalyzeSubmit} className="space-y-5">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Drag & Drop Resume Zone */}
            <div className="space-y-2">
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                1. Upload Resume (PDF or DOCX · Max 5 MB)
              </label>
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
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    fileInputRef.current?.click();
                  }
                }}
                className={`cursor-pointer rounded-2xl border-2 border-dashed p-6 transition-colors flex flex-col items-center justify-center text-center min-h-[156px] ${
                  dragActive
                    ? "border-[#22D3EE] bg-[#22D3EE]/10"
                    : resumeFile
                    ? "border-emerald-500/40 bg-emerald-500/5"
                    : "border-slate-700 bg-[#101827] hover:border-[#3B82F6]/60"
                }`}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx"
                  onChange={(e) => validateAndSetFile(e.target.files?.[0] || null)}
                  className="hidden"
                />
                {resumeFile ? (
                  <div className="space-y-2">
                    <div className="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center mx-auto">
                      <FileText className="w-5 h-5 text-emerald-400" />
                    </div>
                    <div className="text-sm font-semibold text-white break-all">{resumeFile.name}</div>
                    <div className="text-xs text-slate-400">
                      {(resumeFile.size / 1024).toFixed(1)} KB · Ready for combined analysis
                    </div>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        setResumeFile(null);
                        if (fileInputRef.current) fileInputRef.current.value = "";
                      }}
                      className="inline-flex items-center gap-1 text-xs text-rose-300 hover:text-rose-200 px-2.5 py-1 rounded-lg bg-rose-500/10"
                    >
                      <X className="w-3 h-3" /> Remove file
                    </button>
                  </div>
                ) : (
                  <div className="space-y-1.5">
                    <div className="w-10 h-10 rounded-xl bg-[#3B82F6]/15 border border-[#3B82F6]/30 flex items-center justify-center mx-auto">
                      <UploadCloud className="w-5 h-5 text-[#22D3EE]" />
                    </div>
                    <div className="text-sm font-semibold text-slate-200">
                      Drag & drop your resume here, or click to browse
                    </div>
                    <div className="text-xs text-slate-400">
                      Supports text-based <span className="text-slate-200">.PDF</span> and{" "}
                      <span className="text-slate-200">.DOCX</span> documents
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* GitHub URL Input + Sync Option */}
            <div className="space-y-4 flex flex-col justify-between">
              <div className="space-y-2">
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                  2. Public GitHub Profile URL
                </label>
                <div className="relative">
                  <Github className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
                  <input
                    type="text"
                    value={githubUrl}
                    onChange={(e) => setGithubUrl(e.target.value)}
                    placeholder="https://github.com/yourusername"
                    className="w-full pl-10 pr-4 py-3 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-[#3B82F6]"
                  />
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">
                  Analyzes public repositories, README files, detected frameworks, languages, pinned repos, recent
                  commit activity, and contributor collaboration. Private repositories are never accessed.
                </p>
              </div>

              <div className="space-y-3 pt-1">
                <label className="flex items-center gap-2.5 text-xs text-slate-300 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={applyToProfile}
                    onChange={(e) => setApplyToProfile(e.target.checked)}
                    className="rounded border-slate-600 bg-[#101827] text-[#3B82F6]"
                  />
                  <span>Sync cross-verified skills & GitHub profile link to my SkillLens profile</span>
                </label>

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold transition shadow-lg shadow-[#3B82F6]/20 disabled:opacity-50"
                >
                  {loading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Analyzing Resume & GitHub...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-4 h-4" />
                      Analyze My Profile
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        </form>

        {/* Saved Analysis History Bar */}
        {history.length > 0 && !loading && (
          <div className="pt-3 border-t border-slate-800/80 flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-400 mr-1">
              <History className="w-3.5 h-3.5 text-[#22D3EE]" />
              Saved Reports:
            </span>
            {history.slice(0, 6).map((h) => {
              const active = result?.id === h.id;
              return (
                <button
                  key={h.id}
                  type="button"
                  disabled={loadingHistoryId === h.id}
                  onClick={() => handleLoadHistoryItem(h.id)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs border transition ${
                    active
                      ? "bg-[#3B82F6]/20 border-[#3B82F6]/50 text-white"
                      : "bg-[#101827] border-slate-800 text-slate-300 hover:border-slate-600"
                  }`}
                >
                  {loadingHistoryId === h.id && <Loader2 className="w-3 h-3 animate-spin" />}
                  <span>@{h.github_username}</span>
                  <span className="text-slate-500">· {h.resume_filename.slice(0, 18)}</span>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Empty State */}
      {!result && !loading && (
        <div className="saas-card p-10 text-center space-y-2">
          <div className="w-12 h-12 rounded-2xl bg-[#3B82F6]/10 border border-[#3B82F6]/25 flex items-center justify-center mx-auto">
            <Layers className="w-6 h-6 text-[#22D3EE]" />
          </div>
          <h2 className="text-lg font-bold text-white">Upload Your Resume & Enter Your GitHub URL</h2>
          <p className="text-sm text-slate-400 max-w-xl mx-auto">
            Click <strong className="text-slate-200">Analyze My Profile</strong> above to inspect your GitHub
            repositories, compare them against your resume claims, and receive a full 9-section career intelligence dashboard.
          </p>
        </div>
      )}

      {/* Full 9-Section Analysis Dashboard */}
      {result && !loading && (
        <div className="space-y-6">
          {/* Evidence Limitations Disclosure */}
          {result.analysis.evidence_limitations.length > 0 && (
            <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 flex items-start gap-3 text-xs text-amber-200">
              <Info className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
              <div className="space-y-1">
                <div className="font-semibold text-amber-100">Evidence Scope & Limitations</div>
                <ul className="list-disc pl-4 space-y-0.5 text-amber-200/90">
                  {result.analysis.evidence_limitations.map((lim, i) => (
                    <li key={i}>{lim}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {/* SECTION 1: Professional Summary */}
          <section className="saas-card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-[#22D3EE]" />
                <h2 className="text-lg font-bold text-white">1. Professional Summary</h2>
              </div>
              <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
                <span className="px-2.5 py-1 rounded-lg bg-[#101827] border border-slate-800">
                  Resume: <strong className="text-slate-200">{result.resume_filename}</strong>
                </span>
                <a
                  href={result.github_profile_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#101827] border border-slate-800 text-[#22D3EE] hover:underline"
                >
                  <Github className="w-3.5 h-3.5" />@{result.github_username}
                  <ExternalLink className="w-3 h-3" />
                </a>
                <span className="px-2.5 py-1 rounded-lg bg-[#101827] border border-slate-800">
                  {summaryWordCount} words
                </span>
              </div>
            </div>

            <p className="text-sm sm:text-base text-slate-200 leading-relaxed bg-[#101827] p-5 rounded-xl border border-slate-800">
              {result.analysis.professional_summary}
            </p>
          </section>

          {/* SECTION 9 Snapshot / SECTION 2 Education & Experience */}
          <section className="saas-card p-6 space-y-4">
            <div className="flex items-center gap-2">
              <GraduationCap className="w-5 h-5 text-[#22D3EE]" />
              <h2 className="text-lg font-bold text-white">2. Education & Experience</h2>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {/* Education */}
              <div className="space-y-3">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  Educational Qualifications
                </h3>
                {result.analysis.education.length === 0 ? (
                  <div className="p-4 rounded-xl bg-[#101827] border border-slate-800 text-xs text-slate-400">
                    No structured education entries were extracted from the uploaded resume.
                  </div>
                ) : (
                  result.analysis.education.map((ed, idx) => (
                    <div key={idx} className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-1.5">
                      <div className="flex items-start justify-between gap-2">
                        <div className="font-semibold text-sm text-white">{ed.degree}</div>
                        <SourceBadge source={ed.evidence_source} />
                      </div>
                      {ed.institution && (
                        <div className="text-xs text-[#22D3EE]">{ed.institution}</div>
                      )}
                      {ed.duration_or_year && (
                        <div className="text-[11px] text-slate-400">{ed.duration_or_year}</div>
                      )}
                      {ed.details && <p className="text-xs text-slate-300 leading-relaxed">{ed.details}</p>}
                    </div>
                  ))
                )}
              </div>

              {/* Experience / Certs / Hackathons / Leadership */}
              <div className="space-y-3">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                  <Briefcase className="w-3.5 h-3.5" />
                  Internships, Certifications, Achievements & Leadership
                </h3>
                {result.analysis.experience.length === 0 ? (
                  <div className="p-4 rounded-xl bg-[#101827] border border-slate-800 text-xs text-slate-400">
                    No internships, certifications, or hackathon records extracted from the uploaded resume.
                  </div>
                ) : (
                  result.analysis.experience.map((exp, idx) => (
                    <div key={idx} className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-1.5">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="font-semibold text-sm text-white">{exp.title}</div>
                          {exp.organization && (
                            <div className="text-xs text-slate-400">
                              {exp.organization}
                              {exp.duration ? ` · ${exp.duration}` : ""}
                            </div>
                          )}
                        </div>
                        <span className="px-2 py-0.5 rounded-md text-[11px] font-medium bg-[#3B82F6]/15 text-blue-300 border border-[#3B82F6]/30 shrink-0">
                          {exp.entry_type}
                        </span>
                      </div>
                      {exp.highlights.length > 0 && (
                        <ul className="list-disc pl-4 space-y-0.5 text-xs text-slate-300">
                          {exp.highlights.map((h, i) => (
                            <li key={i}>{h}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          </section>

          {/* SECTION 3: Technical Skills */}
          <section className="saas-card p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Layers className="w-5 h-5 text-[#22D3EE]" />
                <h2 className="text-lg font-bold text-white">
                  3. Technical Skills ({result.analysis.technical_skills.length})
                </h2>
              </div>
              <span className="text-xs text-slate-400">
                Confidence reflects evidence coverage, never invented skill mastery
              </span>
            </div>

            {skillSourceChartData.some((d) => d.count > 0) && (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 items-center bg-[#101827] p-4 rounded-xl border border-slate-800">
                <div className="lg:col-span-2 h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={skillSourceChartData} layout="vertical" margin={{ left: 20, right: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                      <XAxis type="number" allowDecimals={false} stroke="#94A3B8" fontSize={11} />
                      <YAxis type="category" dataKey="source" stroke="#CBD5E1" fontSize={11} width={110} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#172338",
                          borderColor: "#334155",
                          borderRadius: 10,
                          color: "#F8FAFC",
                        }}
                      />
                      <Bar dataKey="count" fill="#22D3EE" radius={[0, 6, 6, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <div className="space-y-2 text-xs">
                  {skillSourceChartData.map((row) => (
                    <div key={row.source} className="flex items-center justify-between p-2.5 rounded-lg bg-[#172338]">
                      <span className="text-slate-300">{row.source}</span>
                      <span className="font-bold text-white">{row.count} skills</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {skillsByCategory.map((group) => (
                <div key={group.category} className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-3">
                  <div className="text-xs font-bold uppercase tracking-wider text-[#22D3EE]">
                    {group.category}
                  </div>
                  <div className="space-y-2.5">
                    {group.items.map((sk) => (
                      <div key={`${group.category}-${sk.skill_name}`} className="p-3 rounded-lg bg-[#172338]/70 border border-slate-800/80 space-y-1">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-sm text-white">{sk.skill_name}</span>
                          <div className="flex items-center gap-1.5">
                            <SourceBadge source={sk.evidence_source} />
                            <ConfidenceBadge level={sk.confidence_level} />
                          </div>
                        </div>
                        <p className="text-xs text-slate-300 leading-relaxed">{sk.evidence_description}</p>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* SECTION 4: Project Portfolio & GitHub Telemetry */}
          <section className="saas-card p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <FolderGit2 className="w-5 h-5 text-[#22D3EE]" />
                <h2 className="text-lg font-bold text-white">4. Project Portfolio Analysis</h2>
              </div>
              <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
                <span>Public Repos: {result.github_summary.public_repos_count ?? 0}</span>
                <span>· Analyzed: {result.github_summary.analyzed_repos_count ?? 0}</span>
                {result.github_summary.pinned_repos?.length > 0 && (
                  <span>· Pinned: {result.github_summary.pinned_repos.length}</span>
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {result.analysis.projects.map((proj, idx) => (
                <div key={idx} className="p-5 rounded-xl bg-[#101827] border border-slate-800 space-y-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="font-bold text-base text-white">{proj.project_name}</h3>
                        {proj.github_url && (
                          <a
                            href={proj.github_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-[#22D3EE] hover:text-cyan-300"
                            title="Open repository on GitHub"
                          >
                            <ExternalLink className="w-4 h-4" />
                          </a>
                        )}
                      </div>
                      <p className="text-xs text-slate-300 mt-1">{proj.project_objective}</p>
                    </div>
                    <div className="flex flex-col items-end gap-1 shrink-0">
                      <SourceBadge source={proj.evidence_source} />
                      <span className="px-2 py-0.5 rounded-md text-[11px] bg-slate-800 text-slate-300 border border-slate-700">
                        {proj.activity_status}
                      </span>
                    </div>
                  </div>

                  {proj.technologies_used.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {proj.technologies_used.map((t) => (
                        <span
                          key={t}
                          className="px-2 py-0.5 rounded-md text-[11px] bg-[#172338] text-slate-200 border border-slate-700"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  )}

                  <div className="text-xs text-slate-300">
                    <strong className="text-slate-200">Problem Solved: </strong>
                    {proj.problem_solved}
                  </div>

                  {proj.features_identified.length > 0 && (
                    <div className="text-xs text-slate-300">
                      <strong className="text-slate-200">Evidence-Backed Features:</strong>
                      <ul className="list-disc pl-4 mt-1 space-y-0.5">
                        {proj.features_identified.map((f, i) => (
                          <li key={i}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-slate-800/80 text-xs">
                    <div>
                      <div className="font-semibold text-emerald-300 mb-1">Strengths</div>
                      <ul className="list-disc pl-4 space-y-0.5 text-slate-300">
                        {proj.project_strengths.map((s, i) => (
                          <li key={i}>{s}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <div className="font-semibold text-amber-300 mb-1">Possible Improvements</div>
                      <ul className="list-disc pl-4 space-y-0.5 text-slate-300">
                        {proj.possible_improvements.map((im, i) => (
                          <li key={i}>{im}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Raw GitHub Repository Inspection Signals */}
            {result.github_summary.repos && result.github_summary.repos.length > 0 && (
              <div className="space-y-2.5 pt-2">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  Inspected Public GitHub Repositories
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
                  {result.github_summary.repos.map((r) => (
                    <div key={r.full_name} className="p-3.5 rounded-xl bg-[#101827] border border-slate-800 text-xs space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <a
                          href={r.html_url}
                          target="_blank"
                          rel="noreferrer"
                          className="font-semibold text-white hover:text-[#22D3EE] inline-flex items-center gap-1"
                        >
                          {r.is_pinned && <Pin className="w-3 h-3 text-amber-400" />}
                          {r.name}
                        </a>
                        <span className="px-2 py-0.5 rounded text-[10px] bg-slate-800 text-slate-300">
                          {r.activity_status}
                        </span>
                      </div>
                      <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-400">
                        <span className="inline-flex items-center gap-1">
                          <Star className="w-3 h-3 text-amber-400" /> {r.stars}
                        </span>
                        <span className="inline-flex items-center gap-1">
                          <GitBranch className="w-3 h-3" /> {r.forks} forks
                        </span>
                        {r.recent_commits_count !== null && r.recent_commits_count !== undefined && (
                          <span>{r.recent_commits_count}+ recent commits</span>
                        )}
                        {r.contributors_count !== null && r.contributors_count !== undefined && (
                          <span className="inline-flex items-center gap-1">
                            <Users className="w-3 h-3" /> {r.contributors_count} contributors
                          </span>
                        )}
                      </div>
                      {r.analysis_note && (
                        <div className="text-[11px] text-amber-300/90">{r.analysis_note}</div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </section>

          {/* SECTION 5 & SECTION 6: Strengths & Skill Gaps */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Strengths */}
            <section className="saas-card p-6 space-y-4">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
                <h2 className="text-lg font-bold text-white">5. Strengths</h2>
              </div>
              <div className="space-y-2.5">
                {result.analysis.strengths.map((st, idx) => (
                  <div
                    key={idx}
                    className="p-3.5 rounded-xl bg-emerald-500/5 border border-emerald-500/20 flex items-start gap-2.5 text-sm text-slate-200"
                  >
                    <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                    <span>{st}</span>
                  </div>
                ))}
              </div>
            </section>

            {/* Skill Gaps */}
            <section className="saas-card p-6 space-y-4">
              <div className="flex items-center gap-2">
                <Target className="w-5 h-5 text-amber-400" />
                <h2 className="text-lg font-bold text-white">6. Skill Gaps & Evidence Needed</h2>
              </div>
              <div className="space-y-3">
                {result.analysis.skill_gaps.map((gap, idx) => (
                  <div key={idx} className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-sm text-white">{gap.area}</span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${
                          gap.gap_type === "Missing Evidence"
                            ? "bg-slate-700/60 text-slate-200 border-slate-600"
                            : "bg-amber-500/15 text-amber-300 border-amber-500/30"
                        }`}
                      >
                        {gap.gap_type}
                      </span>
                    </div>
                    <p className="text-xs text-slate-300">{gap.description}</p>
                    <p className="text-xs text-[#22D3EE]">
                      <strong>Suggestion:</strong> {gap.suggestion}
                    </p>
                  </div>
                ))}
              </div>
            </section>
          </div>

          {/* SECTION 7: Career Recommendations */}
          <section className="saas-card p-6 space-y-4">
            <div className="flex items-center gap-2">
              <Compass className="w-5 h-5 text-[#22D3EE]" />
              <h2 className="text-lg font-bold text-white">7. Top Career Recommendations</h2>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              {result.analysis.career_recommendations.map((rec, idx) => (
                <div key={idx} className="p-5 rounded-xl bg-[#101827] border border-slate-800 space-y-3 flex flex-col justify-between">
                  <div className="space-y-2.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-[#22D3EE]">RANK #{idx + 1}</span>
                    </div>
                    <h3 className="text-base font-bold text-white">{rec.role_name}</h3>
                    <p className="text-xs text-slate-300 leading-relaxed">{rec.why_it_matches}</p>

                    {rec.supporting_evidence.length > 0 && (
                      <div>
                        <div className="text-[11px] font-semibold text-slate-400 mb-1">Supporting Evidence</div>
                        <ul className="list-disc pl-4 space-y-0.5 text-xs text-emerald-300">
                          {rec.supporting_evidence.map((ev, i) => (
                            <li key={i}>{ev}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {rec.required_additional_skills.length > 0 && (
                      <div>
                        <div className="text-[11px] font-semibold text-slate-400 mb-1">
                          Skills to Strengthen
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {rec.required_additional_skills.map((sk) => (
                            <span
                              key={sk}
                              className="px-2 py-0.5 rounded-md text-[11px] bg-amber-500/10 text-amber-300 border border-amber-500/20"
                            >
                              {sk}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {rec.learning_path.length > 0 && (
                    <div className="pt-3 border-t border-slate-800">
                      <div className="text-[11px] font-semibold text-slate-400 mb-1">
                        Beginner-to-Advanced Path
                      </div>
                      <ol className="list-decimal pl-4 space-y-1 text-xs text-slate-300">
                        {rec.learning_path.map((step, i) => (
                          <li key={i}>{step}</li>
                        ))}
                      </ol>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </section>

          {/* SECTION 8: Resume vs GitHub Comparison */}
          <section className="saas-card p-6 space-y-4">
            <div className="flex items-center gap-2">
              <GitBranch className="w-5 h-5 text-[#22D3EE]" />
              <h2 className="text-lg font-bold text-white">8. Resume vs GitHub Comparison</h2>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 rounded-xl bg-emerald-500/5 border border-emerald-500/25 space-y-2">
                <div className="text-xs font-bold uppercase text-emerald-300">
                  Verified in Resume & GitHub
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {result.analysis.resume_github_comparison.verified_skills.length > 0 ? (
                    result.analysis.resume_github_comparison.verified_skills.map((s) => (
                      <span
                        key={s}
                        className="px-2.5 py-1 rounded-lg text-xs bg-emerald-500/15 text-emerald-200"
                      >
                        {s}
                      </span>
                    ))
                  ) : (
                    <span className="text-xs text-slate-400">No overlapping technologies detected yet.</span>
                  )}
                </div>
              </div>

              <div className="p-4 rounded-xl bg-blue-500/5 border border-blue-500/25 space-y-2">
                <div className="text-xs font-bold uppercase text-blue-300">
                  Mentioned Only in Resume
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {result.analysis.resume_github_comparison.resume_only_skills.length > 0 ? (
                    result.analysis.resume_github_comparison.resume_only_skills.map((s) => (
                      <span key={s} className="px-2.5 py-1 rounded-lg text-xs bg-blue-500/15 text-blue-200">
                        {s}
                      </span>
                    ))
                  ) : (
                    <span className="text-xs text-slate-400">All resume skills also appear on GitHub.</span>
                  )}
                </div>
              </div>

              <div className="p-4 rounded-xl bg-cyan-500/5 border border-cyan-500/25 space-y-2">
                <div className="text-xs font-bold uppercase text-cyan-300">
                  Visible in GitHub Only
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {result.analysis.resume_github_comparison.github_only_skills.length > 0 ? (
                    result.analysis.resume_github_comparison.github_only_skills.map((s) => (
                      <span key={s} className="px-2.5 py-1 rounded-lg text-xs bg-cyan-500/15 text-cyan-200">
                        {s}
                      </span>
                    ))
                  ) : (
                    <span className="text-xs text-slate-400">No unlisted GitHub-only skills found.</span>
                  )}
                </div>
              </div>
            </div>

            {(result.analysis.resume_github_comparison.project_differences.length > 0 ||
              result.analysis.resume_github_comparison.items_to_verify.length > 0) && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-1">
                <div className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-1.5 text-xs">
                  <div className="font-semibold text-white">Resume vs Public Repo Project Differences</div>
                  <ul className="list-disc pl-4 space-y-1 text-slate-300">
                    {result.analysis.resume_github_comparison.project_differences.map((d, i) => (
                      <li key={i}>{d}</li>
                    ))}
                    {result.analysis.resume_github_comparison.project_differences.length === 0 && (
                      <li>No major project discrepancies identified.</li>
                    )}
                  </ul>
                </div>

                <div className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-1.5 text-xs">
                  <div className="font-semibold text-amber-300 flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5" /> Items Recommended for Verification
                  </div>
                  <ul className="list-disc pl-4 space-y-1 text-slate-300">
                    {result.analysis.resume_github_comparison.items_to_verify.map((v, i) => (
                      <li key={i}>{v}</li>
                    ))}
                    {result.analysis.resume_github_comparison.items_to_verify.length === 0 && (
                      <li>No inconsistencies requiring follow-up verification.</li>
                    )}
                  </ul>
                </div>
              </div>
            )}
          </section>

          {/* SECTION 9: Overall Profile Assessment */}
          <section className="saas-card p-6 space-y-4 border-[#3B82F6]/30">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Award className="w-5 h-5 text-[#22D3EE]" />
                <h2 className="text-lg font-bold text-white">9. Overall Profile Assessment</h2>
              </div>
              <span className="px-3 py-1 rounded-full text-xs font-bold bg-[#3B82F6]/20 text-[#22D3EE] border border-[#3B82F6]/40">
                Level: {result.analysis.overall_assessment.experience_level}
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="p-4 rounded-xl bg-[#101827] border border-slate-800">
                <div className="text-xs text-slate-400">Strongest Technical Area</div>
                <div className="text-sm font-bold text-emerald-300 mt-1">
                  {result.analysis.overall_assessment.strongest_area}
                </div>
              </div>
              <div className="p-4 rounded-xl bg-[#101827] border border-slate-800">
                <div className="text-xs text-slate-400">Most Impressive Project</div>
                <div className="text-sm font-bold text-[#22D3EE] mt-1">
                  {result.analysis.overall_assessment.best_project}
                </div>
              </div>
              <div className="p-4 rounded-xl bg-[#101827] border border-slate-800">
                <div className="text-xs text-slate-400">Main Improvement Area</div>
                <div className="text-sm font-bold text-amber-300 mt-1">
                  {result.analysis.overall_assessment.improvement_area}
                </div>
              </div>
            </div>

            <div className="p-4 rounded-xl bg-[#101827] border border-slate-800 text-sm text-slate-200 leading-relaxed">
              {result.analysis.overall_assessment.summary}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
