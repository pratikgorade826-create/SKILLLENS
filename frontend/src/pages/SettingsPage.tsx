import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  CheckCircle2,
  FileUp,
  Github,
  Loader2,
  RefreshCw,
  Save,
  Sparkles,
  UserCog,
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

export default function SettingsPage() {
  const { refreshUser } = useAuth();
  const { showToast } = useToast();
  const [status, setStatus] = useState<OnboardingStatusResponse | null>(null);
  const [roles, setRoles] = useState<CareerRole[]>([]);

  const [githubUrl, setGithubUrl] = useState("");
  const [preferredRoles, setPreferredRoles] = useState<string[]>([]);
  const [experienceLevel, setExperienceLevel] = useState<ExperienceLevel>("Beginner");
  const [weeklyHours, setWeeklyHours] = useState(10);
  const [durationWeeks, setDurationWeeks] = useState<4 | 8 | 12>(8);
  const [careerGoals, setCareerGoals] = useState("");
  const [learningStyle, setLearningStyle] = useState<LearningStyle>("Hands-on Projects");
  const [resumeFile, setResumeFile] = useState<File | null>(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [reanalysisRes, setReanalysisRes] = useState<OnboardingAnalyzeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadSettings = async () => {
    setLoading(true);
    try {
      const [st, rRes] = await Promise.all([api.getOnboardingStatus(), api.getCareerRoles()]);
      setStatus(st);
      setRoles(rRes.roles);
      setGithubUrl(st.github.github_url || "");
      setPreferredRoles(st.preferences.preferred_roles || []);
      setExperienceLevel(st.preferences.experience_level || "Beginner");
      setWeeklyHours(st.preferences.weekly_learning_hours || 10);
      setDurationWeeks(st.preferences.target_duration_weeks || 8);
      setCareerGoals(st.preferences.career_goals || "");
      setLearningStyle(st.preferences.preferred_learning_style || "Hands-on Projects");
    } catch (err: any) {
      setError(err.message || "Failed to load profile settings.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSettings();
  }, []);

  const handleReplaceResume = async () => {
    if (!resumeFile) return;
    setSaving(true);
    setError(null);
    try {
      const st = await api.uploadOnboardingResume(resumeFile);
      setStatus(st);
      setResumeFile(null);
      showToast(`Replaced resume with '${st.resume.original_filename}'. Click Regenerate Master Profile to update AI insights!`, "success");
    } catch (err: any) {
      setError(err.message || "Resume replacement failed.");
    } finally {
      setSaving(false);
    }
  };

  const handleSavePreferencesAndGithub = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      let st = await api.saveOnboardingPreferences({
        preferred_roles: preferredRoles.length ? preferredRoles : [roles[0]?.role_name || "AI/ML Engineer"],
        experience_level: experienceLevel,
        weekly_learning_hours: weeklyHours,
        target_duration_weeks: durationWeeks,
        career_goals: careerGoals.trim() || "Advance career readiness through practical projects",
        preferred_learning_style: learningStyle,
      });
      if (githubUrl.trim() && githubUrl.trim() !== status?.github.github_url) {
        st = await api.connectOnboardingGithub(githubUrl.trim());
      }
      setStatus(st);
      await refreshUser();
      showToast("Preferences & GitHub URL saved! You can regenerate your Master Profile below.", "success");
    } catch (err: any) {
      setError(err.message || "Failed to save profile updates.");
    } finally {
      setSaving(false);
    }
  };

  const handleRegenerateMasterProfile = async () => {
    setRegenerating(true);
    setError(null);
    try {
      const res = await api.runOnboardingMasterAnalysis(true);
      setReanalysisRes(res);
      const st = await api.getOnboardingStatus();
      setStatus(st);
      await refreshUser();
      showToast(`Master Profile upgraded to v${res.master_profile.profile_version}! Completed progress & assessments preserved.`, "success");
    } catch (err: any) {
      setError(err.message || "Failed to regenerate Master Profile.");
    } finally {
      setRegenerating(false);
    }
  };

  if (loading) return <SkeletonDashboard />;
  if (!status) return <ErrorAlert message={error || "Settings unavailable."} />;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <PageHeader
        title="Profile Settings & Master Profile Reanalysis"
        subtitle="Replace your resume, update your GitHub URL or weekly hours, and regenerate your Master Profile while preserving completed tasks and assessment history."
        action={
          <Link
            to="/onboarding"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#172338] hover:bg-[#1E2D47] border border-slate-700 text-xs font-semibold text-white"
          >
            <UserCog className="w-4 h-4 text-[#22D3EE]" /> Full Onboarding Wizard
          </Link>
        }
      />

      <ErrorAlert message={error} />

      {/* Current Master Profile Status & Regenerate Action */}
      <div className="saas-card p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-[#3B82F6]/35">
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#22D3EE]">
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            Master Profile v{status.profile_version} Active
          </div>
          <div className="text-xs text-slate-400">
            Resume: <strong className="text-slate-200">{status.resume.original_filename || "None"}</strong> ·
            GitHub: <strong className="text-slate-200">@{status.github.github_username || "None"}</strong>
          </div>
        </div>
        <button
          type="button"
          disabled={regenerating}
          onClick={handleRegenerateMasterProfile}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
        >
          {regenerating ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
          Regenerate Master Profile
        </button>
      </div>

      {reanalysisRes?.reanalysis_summary && (
        <div className="saas-card p-5 border-emerald-500/35 space-y-2 text-xs">
          <div className="font-bold text-emerald-300 flex items-center gap-1.5">
            <Sparkles className="w-4 h-4" />
            Reanalysis Complete (Master Profile v{reanalysisRes.reanalysis_summary.profile_version})
          </div>
          <div className="text-slate-300">
            Preserved <strong>{reanalysisRes.reanalysis_summary.preserved_completed_tasks}</strong> completed roadmap task(s) and{" "}
            <strong>{reanalysisRes.reanalysis_summary.preserved_assessments_count}</strong> historical assessment(s).
          </div>
          {reanalysisRes.reanalysis_summary.still_relevant_pending_tasks.length > 0 && (
            <div className="text-slate-400">
              Still-relevant pending tasks: {reanalysisRes.reanalysis_summary.still_relevant_pending_tasks.join(" · ")}
            </div>
          )}
        </div>
      )}

      {/* Replace Resume Card */}
      <div className="saas-card p-6 space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-white">
          <FileUp className="w-4 h-4 text-[#22D3EE]" />
          <span>Replace Uploaded Resume (PDF or DOCX)</span>
        </div>
        <div className="flex flex-col sm:flex-row gap-3 items-start sm:items-center">
          <input
            type="file"
            accept=".pdf,.docx"
            onChange={(e) => setResumeFile(e.target.files?.[0] || null)}
            className="text-xs text-slate-300 file:mr-3 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-[#101827] file:text-white"
          />
          <button
            type="button"
            disabled={!resumeFile || saving}
            onClick={handleReplaceResume}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold disabled:opacity-40"
          >
            Upload Replacement Resume
          </button>
        </div>
      </div>

      {/* Update GitHub URL & Preferences */}
      <form onSubmit={handleSavePreferencesAndGithub} className="saas-card p-6 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="sm:col-span-2">
            <label className="block text-xs text-slate-300 mb-1.5 flex items-center gap-1.5">
              <Github className="w-3.5 h-3.5 text-[#22D3EE]" /> GitHub Profile URL
            </label>
            <input
              value={githubUrl}
              onChange={(e) => setGithubUrl(e.target.value)}
              placeholder="https://github.com/username"
              className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1.5">Experience Level</label>
            <select
              value={experienceLevel}
              onChange={(e) => setExperienceLevel(e.target.value as ExperienceLevel)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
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
              className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1.5">Preferred Target Role</label>
            <select
              value={preferredRoles[0] || ""}
              onChange={(e) => setPreferredRoles([e.target.value])}
              className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
            >
              {roles.map((r) => (
                <option key={r.role_id} value={r.role_name}>{r.role_name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1.5">Preferred Learning Style</label>
            <select
              value={learningStyle}
              onChange={(e) => setLearningStyle(e.target.value as LearningStyle)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
            >
              <option value="Hands-on Projects">Hands-on Projects</option>
              <option value="Structured Courses">Structured Courses</option>
              <option value="Documentation & Reading">Documentation & Reading</option>
              <option value="Mixed">Mixed</option>
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs text-slate-300 mb-1.5">Career Goals</label>
            <textarea
              rows={2}
              value={careerGoals}
              onChange={(e) => setCareerGoals(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
            />
          </div>
        </div>

        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
          >
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
            Save Profile Updates
          </button>
        </div>
      </form>
    </div>
  );
}
