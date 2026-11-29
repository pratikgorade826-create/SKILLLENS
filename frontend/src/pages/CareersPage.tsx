import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, CheckCircle2, Compass, Layers, RefreshCw } from "lucide-react";
import { api } from "../services/api";
import type { CareerRecommendResponse, CareerRole } from "../types/api";
import { ErrorAlert, PageHeader, SkeletonDashboard } from "../components/UIPrimitives";
import { useToast } from "../context/ToastContext";

export default function CareersPage() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [data, setData] = useState<CareerRecommendResponse | null>(null);
  const [allRoles, setAllRoles] = useState<CareerRole[]>([]);
  const [loading, setLoading] = useState(true);
  const [recomputing, setRecomputing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = async (forceRecompute = false) => {
    if (forceRecompute) setRecomputing(true);
    else setLoading(true);
    setError(null);
    try {
      const [recRes, rolesRes] = await Promise.all([
        forceRecompute ? api.recommendCareers() : api.getSavedRecommendations(),
        api.getCareerRoles(),
      ]);
      setData(recRes);
      setAllRoles(rolesRes.roles);
      if (forceRecompute) showToast("Career recommendations refreshed.", "success");
    } catch (err: any) {
      setError(err.message || "Failed to load career recommendations.");
    } finally {
      setLoading(false);
      setRecomputing(false);
    }
  };

  useEffect(() => {
    loadData(false);
  }, []);

  const handleSelectRole = async (roleId: string) => {
    try {
      await api.updateProfile({ target_role_id: roleId });
    } catch {
      // navigate even if partial
    }
    navigate(`/skill-gap?role=${encodeURIComponent(roleId)}`);
  };

  if (loading) return <SkeletonDashboard />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Career Intelligence"
        subtitle="Top 3 career recommendations computed via Skill Alignment (35%), Interest (25%), Education/Experience (20%), and Preferences (20%)."
        action={
          <button
            type="button"
            disabled={recomputing}
            onClick={() => loadData(true)}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
          >
            <RefreshCw className={`w-4 h-4 ${recomputing ? "animate-spin" : ""}`} />
            Recalculate Recommendations
          </button>
        }
      />

      <ErrorAlert message={error} onRetry={() => loadData(true)} />

      {data && (
        <>
          <div className="p-3.5 rounded-xl bg-[#172338] border border-slate-700 text-xs text-slate-300">
            <strong className="text-[#22D3EE]">Compatibility Score Notice:</strong>{" "}
            {data.compatibility_disclaimer}
          </div>

          {/* Top 3 Recommendations */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            {data.recommendations.map((rec, idx) => (
              <div
                key={rec.role_id}
                className={`saas-card p-6 flex flex-col justify-between space-y-5 ${
                  idx === 0 ? "border-[#3B82F6]/60 shadow-lg shadow-[#3B82F6]/10" : ""
                }`}
              >
                <div className="space-y-4">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-[11px] uppercase tracking-wider font-bold text-[#22D3EE]">
                        #{idx + 1} Match · {rec.category}
                      </span>
                      <h2 className="text-xl font-bold text-white mt-1">{rec.role_name}</h2>
                    </div>
                    <Compass className="w-5 h-5 text-[#3B82F6] shrink-0" />
                  </div>

                  <p className="text-xs text-slate-400 leading-relaxed">{rec.role_description}</p>

                  {/* Compatibility Score */}
                  <div className="grid grid-cols-2 gap-3">
                    <div className="p-3 rounded-xl bg-[#101827] border border-slate-800">
                      <div className="text-[11px] text-slate-400">Compatibility Score</div>
                      <div className="text-2xl font-extrabold text-[#22D3EE]">
                        {rec.compatibility_score}%
                      </div>
                    </div>
                    <div className="p-3 rounded-xl bg-[#101827] border border-slate-800">
                      <div className="text-[11px] text-slate-400">Verified Readiness</div>
                      <div className="text-2xl font-extrabold text-emerald-400">
                        {rec.readiness_score}%
                      </div>
                    </div>
                  </div>

                  {/* Formula Breakdown */}
                  <div className="grid grid-cols-2 gap-1.5 text-[11px] text-slate-400 bg-[#101827] p-2.5 rounded-xl border border-slate-800">
                    <span>Skills (35%): <strong className="text-white">{rec.score_breakdown.skill_alignment}%</strong></span>
                    <span>Interests (25%): <strong className="text-white">{rec.score_breakdown.interest_alignment}%</strong></span>
                    <span>Edu/Exp (20%): <strong className="text-white">{rec.score_breakdown.education_experience_alignment}%</strong></span>
                    <span>Prefs (20%): <strong className="text-white">{rec.score_breakdown.preference_alignment}%</strong></span>
                  </div>

                  <div>
                    <div className="text-xs font-semibold uppercase text-slate-400 mb-2">
                      Why Recommended
                    </div>
                    <ul className="space-y-1.5 text-xs text-slate-200">
                      {rec.why_recommended.map((w, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                          <span>{w}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="space-y-2.5 pt-2 border-t border-slate-800">
                    <div>
                      <div className="text-[11px] font-semibold text-slate-400 mb-1">Existing Strengths</div>
                      <div className="flex flex-wrap gap-1.5">
                        {rec.existing_strengths.length > 0 ? (
                          rec.existing_strengths.map((s) => (
                            <span
                              key={s}
                              className="px-2 py-0.5 rounded-md text-[11px] bg-emerald-500/15 text-emerald-300 border border-emerald-500/25"
                            >
                              {s}
                            </span>
                          ))
                        ) : (
                          <span className="text-xs text-slate-500">Build baseline skills in roadmap</span>
                        )}
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] font-semibold text-slate-400 mb-1">Required Skills</div>
                      <div className="flex flex-wrap gap-1.5">
                        {rec.required_skills.map((s) => (
                          <span
                            key={s}
                            className="px-2 py-0.5 rounded-md text-[11px] bg-[#101827] text-slate-300 border border-slate-700"
                          >
                            {s}
                          </span>
                        ))}
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] font-semibold text-slate-400 mb-1">Missing / Gap Skills</div>
                      <div className="flex flex-wrap gap-1.5">
                        {rec.missing_skills.length > 0 ? (
                          rec.missing_skills.map((s) => (
                            <span
                              key={s}
                              className="px-2 py-0.5 rounded-md text-[11px] bg-amber-500/15 text-amber-300 border border-amber-500/25"
                            >
                              {s}
                            </span>
                          ))
                        ) : (
                          <span className="text-xs text-emerald-300">Core skills covered!</span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="pt-3 border-t border-slate-800 space-y-3">
                  <div className="text-xs text-slate-300">
                    <strong className="text-[#22D3EE]">Next Action: </strong>
                    {rec.next_recommended_action}
                  </div>
                  <button
                    type="button"
                    onClick={() => handleSelectRole(rec.role_id)}
                    className="w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-xs font-semibold"
                  >
                    Analyze Skill Gaps for {rec.role_name}
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {/* Full 10-Role Career Catalogue */}
      <div className="saas-card p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-[#22D3EE]" />
          <h3 className="text-base font-bold text-white">Explore All 10 Supported Career Roles</h3>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {allRoles.map((r) => (
            <div key={r.role_id} className="p-4 rounded-xl bg-[#101827] border border-slate-800 flex flex-col justify-between gap-3">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-white text-sm">{r.role_name}</span>
                  <span className="text-[11px] text-[#22D3EE]">{r.category}</span>
                </div>
                <p className="text-xs text-slate-400 mt-1">{r.role_description}</p>
                <div className="mt-2 text-[11px] text-slate-400">
                  <strong>Foundations:</strong> {r.educational_foundations.slice(0, 2).join(" · ")}
                </div>
              </div>
              <button
                type="button"
                onClick={() => handleSelectRole(r.role_id)}
                className="self-start text-xs font-semibold text-[#3B82F6] hover:text-[#22D3EE]"
              >
                Inspect Skill Gaps →
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
