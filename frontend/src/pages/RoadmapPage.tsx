import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  BookOpen,
  CheckCircle2,
  Clock,
  ExternalLink,
  FolderGit2,
  Loader2,
  RefreshCw,
  Search,
  Sparkles,
} from "lucide-react";
import { api } from "../services/api";
import type { CareerRole, LearningRoadmap, TaskStatus } from "../types/api";
import {
  ConfirmDialog,
  EmptyState,
  ErrorAlert,
  PageHeader,
  SkeletonDashboard,
} from "../components/UIPrimitives";
import { useToast } from "../context/ToastContext";

export default function RoadmapPage() {
  const [searchParams] = useSearchParams();
  const { showToast } = useToast();

  const [roles, setRoles] = useState<CareerRole[]>([]);
  const [roleId, setRoleId] = useState(searchParams.get("role") || "ai-ml-engineer");
  const [weeklyHours, setWeeklyHours] = useState(10);
  const [durationWeeks, setDurationWeeks] = useState<4 | 8 | 12>(8);

  const [roadmap, setRoadmap] = useState<LearningRoadmap | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [updatingTaskId, setUpdatingTaskId] = useState<string | null>(null);
  const [confirmRegen, setConfirmRegen] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getCareerRoles(), api.getProfile(), api.getRoadmap()])
      .then(([rolesRes, profRes, mapRes]) => {
        setRoles(rolesRes.roles);
        if (!searchParams.get("role") && profRes.profile.target_role_id) {
          setRoleId(profRes.profile.target_role_id);
        }
        if (profRes.profile.weekly_learning_hours) {
          setWeeklyHours(profRes.profile.weekly_learning_hours);
        }
        if ([4, 8, 12].includes(profRes.profile.target_duration_weeks)) {
          setDurationWeeks(profRes.profile.target_duration_weeks);
        }
        if (mapRes.exists && mapRes.roadmap) {
          setRoadmap(mapRes.roadmap);
          setRoleId(mapRes.roadmap.role_id);
          setWeeklyHours(mapRes.roadmap.weekly_hours);
          if ([4, 8, 12].includes(mapRes.roadmap.duration_weeks)) {
            setDurationWeeks(mapRes.roadmap.duration_weeks as 4 | 8 | 12);
          }
        }
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [searchParams]);

  const handleGenerate = async () => {
    setConfirmRegen(false);
    setGenerating(true);
    setError(null);
    try {
      const fresh = await api.generateRoadmap(roleId, weeklyHours, durationWeeks);
      setRoadmap(fresh);
      showToast(`Generated ${durationWeeks}-week ${fresh.role_name} roadmap!`, "success");
    } catch (e: any) {
      setError(e.message || "Failed to generate roadmap.");
    } finally {
      setGenerating(false);
    }
  };

  const handleStatusChange = async (taskId: string, status: TaskStatus, estHours: number) => {
    setUpdatingTaskId(taskId);
    setError(null);
    try {
      const res = await api.updateTaskStatus(
        taskId,
        status,
        status === "completed" ? estHours : undefined
      );
      setRoadmap(res.roadmap);
      showToast(
        `Task updated to '${status.replace("_", " ")}' (${res.analytics.overall_completion_pct}% overall).`,
        "success"
      );
    } catch (e: any) {
      setError(e.message || "Could not update task status.");
    } finally {
      setUpdatingTaskId(null);
    }
  };

  if (loading) return <SkeletonDashboard />;

  const allTasks = roadmap?.weeks.flatMap((w) => w.tasks) || [];
  const completedTasks = allTasks.filter((t) => t.status === "completed").length;
  const completionPct = allTasks.length > 0 ? Math.round((completedTasks / allTasks.length) * 100) : 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Learning Roadmap"
        subtitle="Personalised 4, 8, or 12-week execution timeline aligned with your weekly hours and verified skill gaps."
      />

      <ErrorAlert message={error} />

      {/* Generator Controls */}
      <div className="saas-card p-5 grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
        <div>
          <label className="block text-xs text-slate-400 mb-1.5">Target Career</label>
          <select
            value={roleId}
            onChange={(e) => setRoleId(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
          >
            {roles.map((r) => (
              <option key={r.role_id} value={r.role_id}>
                {r.role_name}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs text-slate-400 mb-1.5">
            Weekly Availability: <strong className="text-[#22D3EE]">{weeklyHours}h/week</strong>
          </label>
          <input
            type="range"
            min={4}
            max={35}
            value={weeklyHours}
            onChange={(e) => setWeeklyHours(Number(e.target.value))}
            className="w-full accent-[#3B82F6]"
          />
        </div>

        <div>
          <label className="block text-xs text-slate-400 mb-1.5">Target Duration</label>
          <select
            value={durationWeeks}
            onChange={(e) => setDurationWeeks(Number(e.target.value) as 4 | 8 | 12)}
            className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
          >
            <option value={4}>4 Weeks (Sprint)</option>
            <option value={8}>8 Weeks (Core Track)</option>
            <option value={12}>12 Weeks (Deep Mastery)</option>
          </select>
        </div>

        <button
          type="button"
          disabled={generating}
          onClick={() => (roadmap ? setConfirmRegen(true) : handleGenerate())}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
        >
          {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
          {roadmap ? "Regenerate Roadmap" : "Generate Roadmap"}
        </button>
      </div>

      {!roadmap ? (
        <EmptyState
          icon={Sparkles}
          title="No Learning Roadmap Generated Yet"
          description="Choose your target role, weekly available hours, and 4/8/12-week duration above to generate a structured roadmap."
          action={
            <button
              type="button"
              disabled={generating}
              onClick={handleGenerate}
              className="px-5 py-2.5 rounded-xl bg-[#3B82F6] text-white text-sm font-semibold"
            >
              Generate My Roadmap
            </button>
          }
        />
      ) : (
        <div className="space-y-5">
          {roadmap.adaptive_notes.length > 0 && (
            <div className="p-4 rounded-xl bg-[#172338] border border-[#22D3EE]/35 text-xs text-slate-200 space-y-1">
              <div className="font-bold text-[#22D3EE]">Adaptive Learning Engine Log</div>
              {roadmap.adaptive_notes.map((n, i) => (
                <div key={i}>• {n}</div>
              ))}
            </div>
          )}

          {/* Summary Bar */}
          <div className="saas-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div className="text-xs font-bold uppercase text-[#22D3EE]">
                {roadmap.role_name} · {roadmap.duration_weeks} Weeks · {roadmap.weekly_hours} hrs/week
              </div>
              <p className="text-sm text-slate-200 mt-1">{roadmap.roadmap_summary}</p>
            </div>
            <div className="shrink-0 text-right">
              <div className="text-2xl font-extrabold text-white">{completionPct}%</div>
              <div className="text-xs text-slate-400">
                {completedTasks} / {allTasks.length} tasks done
              </div>
            </div>
          </div>

          {/* Weekly Timeline */}
          <div className="space-y-4">
            {roadmap.weeks.map((wk) => (
              <div key={wk.week_number} className="saas-card p-6 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800 pb-4">
                  <div>
                    <div className="flex items-center gap-2 text-xs font-bold text-[#22D3EE]">
                      <span>WEEK {wk.week_number}</span>
                      <span className="px-2 py-0.5 rounded bg-[#101827] border border-slate-700 text-slate-300">
                        {wk.phase}
                      </span>
                    </div>
                    <h3 className="text-lg font-bold text-white mt-1">{wk.learning_focus}</h3>
                  </div>
                  <div className="inline-flex items-center gap-1.5 text-xs text-slate-400">
                    <Clock className="w-3.5 h-3.5 text-[#22D3EE]" />
                    <span>{wk.estimated_hours} hrs planned</span>
                  </div>
                </div>

                {/* Tasks List with Pending / In Progress / Completed */}
                <div className="space-y-2.5">
                  {wk.tasks.map((t) => (
                    <div
                      key={t.task_id}
                      className={`p-4 rounded-xl border transition flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                        t.status === "completed"
                          ? "bg-emerald-500/10 border-emerald-500/35"
                          : t.status === "in_progress"
                          ? "bg-[#3B82F6]/10 border-[#3B82F6]/40"
                          : "bg-[#101827] border-slate-800"
                      }`}
                    >
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          {t.status === "completed" && (
                            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                          )}
                          <span className="font-semibold text-sm text-white">{t.title}</span>
                          <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-800 text-slate-300">
                            {t.skill} · {t.estimated_hours}h
                          </span>
                          {t.adaptive_tag && (
                            <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-[#22D3EE]/15 text-[#22D3EE]">
                              {t.adaptive_tag}
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-slate-400">{t.description}</p>
                      </div>

                      <div className="flex items-center gap-2 shrink-0">
                        <select
                          disabled={updatingTaskId === t.task_id}
                          value={t.status}
                          onChange={(e) =>
                            handleStatusChange(t.task_id, e.target.value as TaskStatus, t.estimated_hours)
                          }
                          aria-label={`Status for ${t.title}`}
                          className="px-3 py-1.5 rounded-lg bg-[#172338] border border-slate-700 text-xs font-semibold text-white"
                        >
                          <option value="pending">Pending</option>
                          <option value="in_progress">In Progress</option>
                          <option value="completed">Completed</option>
                        </select>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Objectives, Exercises & Trusted Resources */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 pt-2 text-xs">
                  <div className="p-3.5 rounded-xl bg-[#101827] border border-slate-800 space-y-2">
                    <div className="font-semibold text-slate-300 flex items-center gap-1.5">
                      <FolderGit2 className="w-3.5 h-3.5 text-[#22D3EE]" /> Milestone & Exercises
                    </div>
                    <div className="text-emerald-300 font-medium">{wk.milestone}</div>
                    <ul className="list-disc list-inside text-slate-400 space-y-1">
                      {wk.practical_exercises.map((ex, i) => (
                        <li key={i}>{ex}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="p-3.5 rounded-xl bg-[#101827] border border-slate-800 space-y-2">
                    <div className="font-semibold text-slate-300 flex items-center gap-1.5">
                      <BookOpen className="w-3.5 h-3.5 text-[#3B82F6]" /> Verified Learning Resources
                    </div>
                    <div className="space-y-1.5">
                      {wk.resources.map((res, i) => (
                        <div key={i} className="flex items-center justify-between gap-2">
                          <span className="text-slate-300 truncate">
                            {res.title} ({res.provider})
                          </span>
                          {res.url ? (
                            <a
                              href={res.url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-[#22D3EE] hover:underline shrink-0"
                            >
                              Open <ExternalLink className="w-3 h-3" />
                            </a>
                          ) : (
                            <span className="inline-flex items-center gap-1 text-slate-400 shrink-0">
                              <Search className="w-3 h-3" /> {res.suggested_search_term}
                            </span>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <ConfirmDialog
        open={confirmRegen}
        title="Generate a New Roadmap?"
        description="Regenerating creates a fresh roadmap based on your current role, weekly hours, and latest skill profile."
        confirmLabel="Regenerate"
        onConfirm={handleGenerate}
        onCancel={() => setConfirmRegen(false)}
      />
    </div>
  );
}
