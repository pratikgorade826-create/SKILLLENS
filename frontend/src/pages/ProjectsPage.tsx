import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  ExternalLink,
  FolderGit2,
  Loader2,
  Sparkles,
  Wrench,
} from "lucide-react";
import { api } from "../services/api";
import type {
  CareerRole,
  FreeResourceItem,
  ProjectEvaluationResult,
  UserProjectRecord,
} from "../types/api";
import {
  EmptyState,
  ErrorAlert,
  PageHeader,
  SkeletonDashboard,
} from "../components/UIPrimitives";
import { useToast } from "../context/ToastContext";

export default function ProjectsPage() {
  const { showToast } = useToast();
  const [tab, setTab] = useState<"recommended" | "evaluator">("recommended");
  const [roles, setRoles] = useState<CareerRole[]>([]);
  const [roleId, setRoleId] = useState("ai-ml-engineer");
  const [difficulty, setDifficulty] = useState<string>("");

  const [recommended, setRecommended] = useState<UserProjectRecord[]>([]);
  const [freeResources, setFreeResources] = useState<FreeResourceItem[]>([]);
  const [evaluated, setEvaluated] = useState<ProjectEvaluationResult[]>([]);
  const [latestEval, setLatestEval] = useState<ProjectEvaluationResult | null>(null);

  const [repoUrl, setRepoUrl] = useState("");
  const [addToPortfolio, setAddToPortfolio] = useState(true);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getCareerRoles(), api.getProfile(), api.getProjects()])
      .then(([rRes, pRes, projRes]) => {
        setRoles(rRes.roles);
        if (pRes.profile.target_role_id) setRoleId(pRes.profile.target_role_id);
        setRecommended(projRes.recommended_projects || []);
        setEvaluated(projRes.evaluated_repositories || []);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const handleRecommend = async () => {
    setGenerating(true);
    setError(null);
    try {
      const res = await api.recommendProjects(roleId, difficulty || undefined);
      setRecommended(res.projects);
      setFreeResources(res.free_resources || []);
      showToast(`Recommended ${res.projects.length} projects for ${res.role_name}.`, "success");
    } catch (e: any) {
      setError(e.message || "Could not generate project recommendations.");
    } finally {
      setGenerating(false);
    }
  };

  const handleProjectStatus = async (
    projectId: string,
    status: "recommended" | "in_progress" | "completed"
  ) => {
    try {
      const updated = await api.updateProjectStatus(projectId, status);
      setRecommended((prev) => prev.map((p) => (p.project_id === projectId ? updated : p)));
      showToast(`Project marked as ${status.replace("_", " ")}.`, "success");
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleEvaluateRepo = async (e: React.FormEvent) => {
    e.preventDefault();
    setEvaluating(true);
    setError(null);
    try {
      const res = await api.evaluateRepository(repoUrl.trim(), roleId, addToPortfolio);
      setLatestEval(res);
      if (addToPortfolio) {
        const list = await api.getProjects();
        setEvaluated(list.evaluated_repositories || []);
      }
      showToast(`Evaluated ${res.repo_name}: ${res.overall_score}/100`, "success");
    } catch (err: any) {
      setError(err.message || "Repository evaluation failed.");
    } finally {
      setEvaluating(false);
    }
  };

  if (loading) return <SkeletonDashboard />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Portfolio Project Recommender & Evaluator"
        subtitle="Discover practical projects tailored to your career goal and skill gaps, or inspect public GitHub repositories against an engineering rubric."
      />

      {/* Tabs */}
      <div className="flex gap-2 border-b border-slate-800 pb-3">
        <button
          type="button"
          onClick={() => setTab("recommended")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold transition ${
            tab === "recommended"
              ? "bg-[#3B82F6] text-white"
              : "bg-[#172338] text-slate-300 hover:text-white"
          }`}
        >
          Recommended Projects ({recommended.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("evaluator")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold transition ${
            tab === "evaluator"
              ? "bg-[#3B82F6] text-white"
              : "bg-[#172338] text-slate-300 hover:text-white"
          }`}
        >
          GitHub Repository Evaluator ({evaluated.length})
        </button>
      </div>

      <ErrorAlert message={error} />

      {tab === "recommended" && (
        <div className="space-y-5">
          <div className="saas-card p-5 grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Career Goal</label>
              <select
                value={roleId}
                onChange={(e) => setRoleId(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              >
                {roles.map((r) => (
                  <option key={r.role_id} value={r.role_id}>{r.role_name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Difficulty Filter</label>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              >
                <option value="">All Tiers (Tailored to Experience)</option>
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
            </div>
            <button
              type="button"
              disabled={generating}
              onClick={handleRecommend}
              className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
            >
              {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              Recommend Projects
            </button>
          </div>

          {recommended.length === 0 ? (
            <EmptyState
              icon={Wrench}
              title="No Recommended Projects Saved Yet"
              description="Click 'Recommend Projects' above to generate curated beginner-to-advanced portfolio blueprints matched to your skill gaps."
              action={
                <button
                  type="button"
                  onClick={handleRecommend}
                  className="px-5 py-2.5 rounded-xl bg-[#3B82F6] text-white text-sm font-semibold"
                >
                  Recommend Projects Now
                </button>
              }
            />
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {recommended.map((proj) => (
                <div key={proj.project_id} className="saas-card p-6 flex flex-col justify-between space-y-4">
                  <div className="space-y-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[#22D3EE]/15 text-[#22D3EE]">
                          {proj.difficulty}
                        </span>
                        <h3 className="text-lg font-bold text-white mt-2">{proj.title}</h3>
                      </div>
                      <select
                        value={proj.status}
                        onChange={(e) =>
                          handleProjectStatus(
                            proj.project_id,
                            e.target.value as "recommended" | "in_progress" | "completed"
                          )
                        }
                        className="px-2.5 py-1.5 rounded-lg bg-[#101827] border border-slate-700 text-xs text-white"
                      >
                        <option value="recommended">Saved</option>
                        <option value="in_progress">In Progress</option>
                        <option value="completed">Completed</option>
                      </select>
                    </div>

                    <p className="text-xs text-slate-300 leading-relaxed">{proj.description}</p>
                    {proj.why_recommended && (
                      <p className="text-xs text-[#22D3EE]">{proj.why_recommended}</p>
                    )}

                    <div className="flex flex-wrap gap-1.5">
                      {proj.technologies.map((tech) => (
                        <span
                          key={tech}
                          className="px-2 py-0.5 rounded-md text-[11px] bg-[#101827] border border-slate-700 text-slate-200"
                        >
                          {tech}
                        </span>
                      ))}
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-slate-800 text-xs">
                      <div>
                        <div className="font-semibold text-slate-300 mb-1">Learning Outcomes</div>
                        <ul className="list-disc list-inside text-slate-400 space-y-1">
                          {proj.learning_outcomes.map((o, i) => (
                            <li key={i}>{o}</li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <div className="font-semibold text-slate-300 mb-1">Implementation Milestones</div>
                        <ul className="space-y-1 text-slate-400">
                          {proj.implementation_milestones.map((m, i) => (
                            <li key={i} className="flex items-start gap-1.5">
                              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                              <span>{m}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {freeResources.length > 0 && (
            <div className="saas-card p-6 space-y-3">
              <h3 className="text-sm font-bold text-white">Verified Free Learning Resources</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {freeResources.map((res, idx) => (
                  <div key={idx} className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-1.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-white">{res.title}</span>
                      <span className="px-2 py-0.5 rounded bg-[#172338] text-[#22D3EE]">{res.skill}</span>
                    </div>
                    <p className="text-slate-400">{res.why_helpful}</p>
                    {res.url ? (
                      <a
                        href={res.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-[#3B82F6] hover:text-[#22D3EE] font-semibold"
                      >
                        Open {res.provider} <ExternalLink className="w-3 h-3" />
                      </a>
                    ) : (
                      <span className="text-slate-400">Search: {res.suggested_search_term}</span>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {tab === "evaluator" && (
        <div className="space-y-6">
          <form onSubmit={handleEvaluateRepo} className="saas-card p-6 space-y-4">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              <div className="lg:col-span-2">
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Public GitHub Repository URL
                </label>
                <input
                  value={repoUrl}
                  onChange={(e) => setRepoUrl(e.target.value)}
                  placeholder="https://github.com/username/repository"
                  required
                  className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Target Role</label>
                <select
                  value={roleId}
                  onChange={(e) => setRoleId(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
                >
                  {roles.map((r) => (
                    <option key={r.role_id} value={r.role_id}>{r.role_name}</option>
                  ))}
                </select>
              </div>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-4">
              <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={addToPortfolio}
                  onChange={(e) => setAddToPortfolio(e.target.checked)}
                  className="accent-[#3B82F6] w-4 h-4"
                />
                Add evaluated repository & demonstrated skills to my portfolio
              </label>
              <button
                type="submit"
                disabled={evaluating}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
              >
                {evaluating ? <Loader2 className="w-4 h-4 animate-spin" /> : <FolderGit2 className="w-4 h-4" />}
                Evaluate Public Repository
              </button>
            </div>
          </form>

          {latestEval && (
            <div className="saas-card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <a
                  href={latestEval.repo_url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-lg font-bold text-[#22D3EE] hover:underline inline-flex items-center gap-2"
                >
                  {latestEval.repo_name} <ExternalLink className="w-4 h-4" />
                </a>
                <div className="text-2xl font-extrabold text-emerald-400">{latestEval.overall_score}/100</div>
              </div>
              <p className="text-xs text-slate-400">{latestEval.execution_disclaimer}</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div>
                  <div className="font-semibold text-emerald-300 mb-1">Strengths</div>
                  <ul className="list-disc list-inside text-slate-300 space-y-1">
                    {latestEval.evaluation.strengths.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
                <div>
                  <div className="font-semibold text-amber-300 mb-1">Actionable Improvements</div>
                  <ul className="list-disc list-inside text-slate-300 space-y-1">
                    {latestEval.evaluation.actionable_improvements.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
              </div>
            </div>
          )}

          {freeResources.length > 0 && (
            <div className="saas-card p-6 space-y-3">
              <h3 className="text-sm font-bold text-white">Verified Free Learning Resources</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {freeResources.map((res, idx) => (
                  <div key={idx} className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-1.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-white">{res.title}</span>
                      <span className="px-2 py-0.5 rounded bg-[#172338] text-[#22D3EE]">{res.skill}</span>
                    </div>
                    <p className="text-slate-400">{res.why_helpful}</p>
                    {res.url ? (
                      <a
                        href={res.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-[#3B82F6] hover:text-[#22D3EE] font-semibold"
                      >
                        Open {res.provider} <ExternalLink className="w-3 h-3" />
                      </a>
                    ) : (
                      <span className="text-slate-400">Search: {res.suggested_search_term}</span>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
