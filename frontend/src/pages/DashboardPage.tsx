import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  ArrowRight,
  Award,
  Bot,
  CheckCircle2,
  CheckSquare,
  Compass,
  FolderGit2,
  Map,
  Rocket,
  Sparkles,
  Target,
} from "lucide-react";
import { api } from "../services/api";
import type { DashboardResponse } from "../types/api";
import {
  ErrorAlert,
  PageHeader,
  SkeletonDashboard,
} from "../components/UIPrimitives";

export default function DashboardPage() {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = () => {
    setLoading(true);
    setError(null);
    api
      .getDashboard()
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  if (loading) return <SkeletonDashboard />;
  if (error || !data) {
    return <ErrorAlert message={error || "Could not load dashboard."} onRetry={loadDashboard} />;
  }

  if (data.is_new_user_state) {
    return (
      <div className="max-w-4xl mx-auto">
        <PageHeader
          title={`Welcome to SkillLens, ${data.user.full_name}`}
          subtitle="Your workspace is ready. Complete onboarding to unlock career recommendations, skill gap diagnostics, and your personalised roadmap."
        />
        <div className="saas-card p-8 border-[#3B82F6]/35 space-y-6">
          <div className="flex items-start gap-4">
            <div className="w-12 h-12 rounded-xl bg-[#3B82F6]/15 border border-[#3B82F6]/30 flex items-center justify-center text-[#22D3EE] shrink-0">
              <Rocket className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-white">Start Your Career Intelligence Journey</h2>
              <p className="text-sm text-slate-300 mt-1.5 leading-relaxed">
                SkillLens displays real analytics from your saved profile and roadmap. Complete onboarding to populate
                your Career Readiness, Skill Gap Radar, and Personalised Learning Roadmap.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {[
              { step: "1. Onboarding", desc: "Add education, technical skills, interests & weekly hours.", to: "/onboarding" },
              { step: "2. Career Match", desc: "Explore your top 3 AI career matches & skill gaps.", to: "/careers" },
              { step: "3. Roadmap", desc: "Generate your 4, 8, or 12-week action plan.", to: "/roadmap" },
            ].map((item) => (
              <Link
                key={item.step}
                to={item.to}
                className="p-4 rounded-xl bg-[#101827] border border-slate-700 hover:border-[#3B82F6] transition block"
              >
                <div className="text-xs font-bold text-[#22D3EE]">{item.step}</div>
                <div className="text-xs text-slate-300 mt-1.5">{item.desc}</div>
              </Link>
            ))}
          </div>

          <div className="flex flex-wrap gap-3">
            <Link
              to="/onboarding"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold"
            >
              Complete 6-Step Onboarding <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/analyze"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#101827] hover:bg-slate-800 border border-slate-700 text-slate-200 text-sm font-semibold"
            >
              Or Import Resume / GitHub
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const skillChartData = data.skill_proficiency_overview.slice(0, 8).map((s) => ({
    name: s.name,
    Proficiency: s.proficiency,
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${data.user.full_name}`}
        subtitle={`${data.profile.academic_year || "Student"} ${data.profile.degree || ""} · ${
          data.target_role ? `Target Role: ${data.target_role.role_name}` : "Select a target career role"
        }`}
        action={
          <Link
            to={data.recommended_next_action.route}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold"
          >
            <Sparkles className="w-4 h-4" />
            {data.recommended_next_action.title}
          </Link>
        }
      />

      {/* AI Master User Profile Overview */}
      {data.master_profile && (
        <div className="saas-card p-6 space-y-4 border-[#22D3EE]/25">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-[#22D3EE]" />
              <h2 className="text-base font-bold text-white">
                AI Master Profile (v{data.master_profile.profile_version})
              </h2>
            </div>
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="px-2.5 py-1 rounded-full bg-[#101827] border border-slate-700 text-[#22D3EE]">
                Strongest: {data.master_profile.career_assessment.strongest_area || "Developing"}
              </span>
              <Link
                to="/assessment"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#101827] hover:bg-slate-800 border border-slate-700 text-slate-200 font-semibold"
              >
                <CheckSquare className="w-3.5 h-3.5 text-[#22D3EE]" /> Adaptive Assessment
              </Link>
              <Link
                to="/chatbot"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#3B82F6]/20 hover:bg-[#3B82F6]/30 border border-[#3B82F6]/40 text-white font-semibold"
              >
                <Bot className="w-3.5 h-3.5 text-[#22D3EE]" /> Ask AI Career Coach
              </Link>
            </div>
          </div>
          <p className="text-sm text-slate-300 leading-relaxed">
            {data.master_profile.professional_summary}
          </p>
          {data.master_profile.project_portfolio.length > 0 && (
            <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
              <FolderGit2 className="w-3.5 h-3.5 text-[#22D3EE]" />
              <span>GitHub & Resume Projects:</span>
              {data.master_profile.project_portfolio.slice(0, 4).map((p) => (
                <span
                  key={p.project_name}
                  className="px-2 py-0.5 rounded-md bg-[#101827] border border-slate-800 text-slate-200"
                >
                  {p.project_name}
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Top KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="saas-card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Profile Completion</span>
            <CheckCircle2 className="w-4 h-4 text-[#22D3EE]" />
          </div>
          <div className="text-3xl font-extrabold text-white mt-2">{data.profile_completion_pct}%</div>
          <div className="w-full h-1.5 bg-[#101827] rounded-full mt-2.5 overflow-hidden">
            <div
              className="h-full bg-[#22D3EE]"
              style={{ width: `${data.profile_completion_pct}%` }}
            />
          </div>
        </div>

        <div className="saas-card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Career Readiness</span>
            <Target className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-3xl font-extrabold text-emerald-400 mt-2">
            {data.readiness_score !== null && data.readiness_score !== undefined
              ? `${data.readiness_score}%`
              : "—"}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            {data.target_role ? data.target_role.role_name : "No target role selected"}
          </div>
        </div>

        <div className="saas-card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Top Career Match</span>
            <Compass className="w-4 h-4 text-[#3B82F6]" />
          </div>
          <div className="text-lg font-bold text-white mt-2 truncate">
            {data.top_career_recommendation
              ? data.top_career_recommendation.role_name
              : "Not run yet"}
          </div>
          <div className="text-xs text-[#22D3EE] mt-1">
            {data.top_career_recommendation
              ? `${data.top_career_recommendation.compatibility_score}% Compatibility`
              : "Run Career Intelligence →"}
          </div>
        </div>

        <div className="saas-card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Roadmap Tasks</span>
            <Map className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-3xl font-extrabold text-white mt-2">
            {data.completed_tasks}{" "}
            <span className="text-base font-normal text-slate-400">
              / {data.completed_tasks + data.pending_tasks}
            </span>
          </div>
          <div className="text-xs text-slate-400 mt-1">
            {data.pending_tasks} pending task(s)
          </div>
        </div>
      </div>

      {/* Recommended Next Action Banner */}
      <div className="saas-card p-5 border-[#3B82F6]/35 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="text-xs font-bold uppercase tracking-wider text-[#22D3EE]">
            Recommended Next Action
          </div>
          <div className="text-base font-semibold text-white mt-1">
            {data.recommended_next_action.title}
          </div>
          <p className="text-xs text-slate-400 mt-1">{data.recommended_next_action.description}</p>
        </div>
        <Link
          to={data.recommended_next_action.route}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-xs font-semibold shrink-0"
        >
          Go Now <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="saas-card p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-white">Skill Proficiency Overview (0–5)</h3>
            <Link to="/skill-gap" className="text-xs text-[#22D3EE] hover:underline">
              Analyze Gaps →
            </Link>
          </div>
          {skillChartData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={skillChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E2D47" />
                  <XAxis dataKey="name" tick={{ fill: "#9CA3AF", fontSize: 11 }} />
                  <YAxis domain={[0, 5]} tick={{ fill: "#9CA3AF", fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#101827",
                      borderColor: "#334155",
                      borderRadius: 12,
                    }}
                  />
                  <Bar dataKey="Proficiency" fill="#3B82F6" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex items-center justify-center text-xs text-slate-400">
              No skills recorded yet. Add skills in Onboarding or sync your Resume / GitHub.
            </div>
          )}
        </div>

        <div className="saas-card p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-white">Weekly Learning Progress</h3>
            <Link to="/roadmap" className="text-xs text-[#22D3EE] hover:underline">
              Open Roadmap →
            </Link>
          </div>
          {data.weekly_learning_progress.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.weekly_learning_progress}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E2D47" />
                  <XAxis dataKey="week" tick={{ fill: "#9CA3AF", fontSize: 11 }} />
                  <YAxis tick={{ fill: "#9CA3AF", fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#101827",
                      borderColor: "#334155",
                      borderRadius: 12,
                    }}
                  />
                  <Bar dataKey="planned_hours" name="Planned Hrs" fill="#283A5A" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="logged_hours" name="Logged Hrs" fill="#22D3EE" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex flex-col items-center justify-center text-center gap-3 text-xs text-slate-400">
              <span>No active roadmap yet.</span>
              <Link to="/roadmap" className="px-4 py-2 rounded-xl bg-[#3B82F6] text-white font-semibold">
                Generate 4 / 8 / 12-Week Roadmap
              </Link>
            </div>
          )}
        </div>
      </div>

      {/* Recent Activity */}
      <div className="saas-card p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Activity className="w-4 h-4 text-emerald-400" />
            Recent Activity & Achievements
          </h3>
          <Link to="/progress" className="text-xs text-[#22D3EE] hover:underline">
            Full Analytics →
          </Link>
        </div>
        {data.recent_achievements.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {data.recent_achievements.slice(0, 6).map((ev) => (
              <div
                key={ev.event_id}
                className="p-3 rounded-xl bg-[#101827] border border-slate-800 flex items-center justify-between gap-3 text-xs"
              >
                <div className="min-w-0">
                  <div className="text-slate-200 truncate">{ev.reason}</div>
                  <div className="text-slate-500 mt-0.5">{ev.activity_date}</div>
                </div>
                {ev.delta !== 0 && (
                  <span
                    className={`px-2 py-0.5 rounded-md font-bold shrink-0 ${
                      ev.delta > 0 ? "bg-emerald-500/15 text-emerald-300" : "bg-amber-500/15 text-amber-300"
                    }`}
                  >
                    {ev.delta > 0 ? "+" : ""}{ev.delta}%
                  </span>
                )}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-400 py-6 text-center">
            Activity events appear here as you update your profile and complete roadmap tasks.
          </p>
        )}
      </div>

      {/* Assessment History */}
      <div className="saas-card p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Award className="w-4 h-4 text-[#22D3EE]" />
            Adaptive Assessment History
          </h3>
          <Link to="/assessment" className="text-xs text-[#22D3EE] hover:underline">
            Take Assessment →
          </Link>
        </div>
        {data.assessment_history?.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {data.assessment_history.slice(0, 6).map((a) => (
              <div
                key={a.assessment_id}
                className="p-3 rounded-xl bg-[#101827] border border-slate-800 flex items-center justify-between text-xs"
              >
                <div>
                  <div className="font-semibold text-white">{a.target_role_name}</div>
                  <div className="text-slate-400">{a.skills_tested.join(", ")}</div>
                </div>
                <span className="font-bold text-[#22D3EE]">
                  {a.submitted && a.overall_score !== null ? `${a.overall_score}%` : "Pending"}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-400 py-4 text-center">
            No adaptive assessments completed yet. Launch an assessment tailored to your Master Profile!
          </p>
        )}
      </div>
    </div>
  );
}
