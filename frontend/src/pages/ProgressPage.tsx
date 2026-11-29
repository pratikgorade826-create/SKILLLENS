import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Award, CheckCircle2, Clock, Flame, Layers, Loader2, Sparkles } from "lucide-react";
import { api } from "../services/api";
import type { ProgressAnalysisResponse, ProgressAnalyticsResponse } from "../types/api";
import {
  ErrorAlert,
  PageHeader,
  SkeletonDashboard,
} from "../components/UIPrimitives";
import { useToast } from "../context/ToastContext";

export default function ProgressPage() {
  const { showToast } = useToast();
  const [data, setData] = useState<ProgressAnalyticsResponse | null>(null);
  const [aiAnalysis, setAiAnalysis] = useState<ProgressAnalysisResponse | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = () => {
    setLoading(true);
    setError(null);
    api
      .getProgressAnalytics()
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  const handleAnalyzeProgress = async () => {
    setAnalyzing(true);
    setError(null);
    try {
      const res = await api.analyzeProgress();
      setAiAnalysis(res);
      showToast(
        res.roadmap_updated
          ? `Progress analyzed and ${res.adjusted_tasks_count} pending task(s) adapted!`
          : "AI Progress Analysis ready!",
        "success"
      );
      if (res.roadmap_updated) loadAnalytics();
    } catch (err: any) {
      setError(err.message || "Failed to analyze progress.");
    } finally {
      setAnalyzing(false);
    }
  };

  if (loading) return <SkeletonDashboard />;
  if (error || !data) {
    return <ErrorAlert message={error || "Progress analytics unavailable."} onRetry={loadAnalytics} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Progress & Learning Analytics"
        subtitle="Real-time metrics computed strictly from stored roadmap tasks, logged hours, and active days."
        action={
          <button
            type="button"
            disabled={analyzing}
            onClick={handleAnalyzeProgress}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
          >
            {analyzing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            AI Progress Analysis & Adjust Roadmap
          </button>
        }
      />

      {aiAnalysis && (
        <div className="saas-card p-6 space-y-3 border-[#22D3EE]/35">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-bold text-white">AI Progress & Roadmap Diagnosis</h3>
            <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#3B82F6]/20 text-[#22D3EE] border border-[#3B82F6]/40">
              {aiAnalysis.analysis.momentum_status}
            </span>
          </div>
          <p className="text-sm text-slate-200 leading-relaxed">{aiAnalysis.analysis.progress_summary}</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs pt-2 border-t border-slate-800">
            <div>
              <div className="font-semibold text-emerald-300 mb-1">Strengths Observed</div>
              <ul className="list-disc list-inside text-slate-300 space-y-1">
                {aiAnalysis.analysis.strengths_observed.map((s, i) => <li key={i}>{s}</li>)}
              </ul>
            </div>
            <div>
              <div className="font-semibold text-[#22D3EE] mb-1">Roadmap Adjustments & Focus</div>
              <ul className="list-disc list-inside text-slate-300 space-y-1">
                {aiAnalysis.analysis.roadmap_adjustments_made.map((a, i) => <li key={i}>{a}</li>)}
              </ul>
              <div className="mt-2 text-white">
                <strong>Next Week Focus:</strong> {aiAnalysis.analysis.next_week_focus}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Top Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="saas-card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Roadmap Completion</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-3xl font-extrabold text-emerald-400 mt-2">
            {data.overall_completion_pct}%
          </div>
          <div className="text-xs text-slate-400 mt-1">
            {data.completed_tasks} completed · {data.in_progress_tasks} in progress · {data.pending_tasks} pending
          </div>
        </div>

        <div className="saas-card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Total Learning Hours</span>
            <Clock className="w-4 h-4 text-[#22D3EE]" />
          </div>
          <div className="text-3xl font-extrabold text-white mt-2">{data.total_learning_hours}h</div>
          <div className="text-xs text-slate-400 mt-1">Logged across completed tasks</div>
        </div>

        <div className="saas-card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Milestones Completed</span>
            <Layers className="w-4 h-4 text-[#3B82F6]" />
          </div>
          <div className="text-3xl font-extrabold text-white mt-2">
            {data.milestones_completed} / {data.total_milestones}
          </div>
          <div className="text-xs text-slate-400 mt-1">Weekly roadmap checkpoints</div>
        </div>

        <div className="saas-card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Active Learning Streak</span>
            <Flame className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-3xl font-extrabold text-amber-400 mt-2">
            {data.learning_streak_days} day{data.learning_streak_days === 1 ? "" : "s"}
          </div>
          <div className="text-xs text-slate-400 mt-1">Consecutive active UTC days</div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="saas-card p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Weekly Learning Hours</h3>
          {data.weekly_learning_hours.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.weekly_learning_hours}>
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
                  <Bar dataKey="logged_hours" name="Logged Hrs" fill="#3B82F6" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex items-center justify-center text-xs text-slate-400">
              Generate a roadmap to track weekly learning hours.
            </div>
          )}
        </div>

        <div className="saas-card p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Skill Proficiency Levels (0–5)</h3>
          {data.skill_improvement_summary.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.skill_improvement_summary}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E2D47" />
                  <XAxis dataKey="skill" tick={{ fill: "#9CA3AF", fontSize: 11 }} />
                  <YAxis domain={[0, 5]} tick={{ fill: "#9CA3AF", fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#101827",
                      borderColor: "#334155",
                      borderRadius: 12,
                    }}
                  />
                  <Bar dataKey="proficiency" name="Proficiency" fill="#22D3EE" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex items-center justify-center text-xs text-slate-400">
              Add skills in onboarding or complete roadmap tasks to track proficiency.
            </div>
          )}
        </div>
      </div>

      {/* Skill Summary */}
      <div className="saas-card p-5">
        <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
          <Award className="w-4 h-4 text-[#22D3EE]" /> Skill Improvement Summary
        </h3>
        {data.skill_improvement_summary.length > 0 ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {data.skill_improvement_summary.map((s) => (
              <div key={s.skill} className="p-3.5 rounded-xl bg-[#101827] border border-slate-800 flex items-center justify-between">
                <div className="font-semibold text-white text-sm">{s.skill}</div>
                <div className="text-xs font-bold text-[#22D3EE]">{s.proficiency}/5</div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-400 py-4 text-center">No skill records yet.</p>
        )}
      </div>
    </div>
  );
}
