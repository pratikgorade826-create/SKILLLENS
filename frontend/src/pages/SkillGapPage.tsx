import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowRight, CheckCircle2, Info, Target } from "lucide-react";
import { api } from "../services/api";
import type { CareerRole, SkillGapReport } from "../types/api";
import {
  ClassificationBadge,
  ErrorAlert,
  PageHeader,
  PriorityBadge,
  SkeletonDashboard,
} from "../components/UIPrimitives";

export default function SkillGapPage() {
  const [searchParams] = useSearchParams();
  const [roles, setRoles] = useState<CareerRole[]>([]);
  const [selectedRole, setSelectedRole] = useState<string>(
    searchParams.get("role") || "ai-ml-engineer"
  );
  const [report, setReport] = useState<SkillGapReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getCareerRoles().then((r) => setRoles(r.roles)).catch(() => {});
    if (!searchParams.get("role")) {
      api.getProfile().then((p) => {
        if (p.profile.target_role_id) setSelectedRole(p.profile.target_role_id);
      }).catch(() => {});
    }
  }, [searchParams]);

  const loadAnalysis = (roleId: string) => {
    setLoading(true);
    setError(null);
    api
      .analyzeSkillGaps(roleId)
      .then(setReport)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAnalysis(selectedRole);
  }, [selectedRole]);

  const chartData =
    report?.items.slice(0, 8).map((i) => ({
      skill: i.skill,
      Claimed: i.claimed_proficiency ?? 0,
      Demonstrated: i.demonstrated_proficiency ?? i.current_proficiency,
      Required: i.required_proficiency,
    })) || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Skill Gap Analyzer"
        subtitle="Compares your current skills and project experience against target career competencies to highlight exact learning priorities."
        action={
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={selectedRole}
              onChange={(e) => setSelectedRole(e.target.value)}
              className="px-3.5 py-2.5 rounded-xl bg-[#172338] border border-slate-700 text-sm text-white"
            >
              {roles.map((r) => (
                <option key={r.role_id} value={r.role_id}>
                  {r.role_name}
                </option>
              ))}
            </select>
            <Link
              to={`/roadmap?role=${encodeURIComponent(selectedRole)}`}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold"
            >
              Generate Roadmap
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        }
      />

      <ErrorAlert message={error} onRetry={() => loadAnalysis(selectedRole)} />

      {loading ? (
        <SkeletonDashboard />
      ) : (
        report && (
          <div className="space-y-6">
            {/* Summary Banner */}
            <div className="saas-card p-6 grid grid-cols-1 lg:grid-cols-4 gap-6 items-center">
              <div className="lg:col-span-3 space-y-2">
                <div className="flex items-center gap-2 text-xs font-bold uppercase text-[#22D3EE]">
                  <Target className="w-4 h-4" />
                  Target Role: {report.role_name} · {report.assessed_skills_count} Covered ·{" "}
                  {report.unassessed_skills_count} Gaps / Missing
                </div>
                <p className="text-sm text-slate-200 leading-relaxed">
                  {report.explanation.executive_summary}
                </p>
              </div>
              <div className="p-4 rounded-xl bg-[#101827] border border-slate-800 text-center">
                <div className="text-xs text-slate-400">Role Readiness</div>
                <div className="text-4xl font-extrabold text-emerald-400 mt-1">
                  {report.readiness_score}%
                </div>
              </div>
            </div>

            {/* Scoring Model Disclosure */}
            <div className="p-3.5 rounded-xl bg-[#172338] border border-slate-700 flex items-start gap-2.5 text-xs text-slate-300">
              <Info className="w-4 h-4 text-[#22D3EE] shrink-0 mt-0.5" />
              <span>
                <strong>Skill Gap Model:</strong> Compares your recorded skill proficiency and GitHub/resume project background
                against the required competency level for each skill in {report.role_name}.
              </span>
            </div>

            {/* Visualizations */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="saas-card p-5">
                <h3 className="text-sm font-semibold text-white mb-3">
                  Competency Radar (Demonstrated vs Required)
                </h3>
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart data={chartData}>
                      <PolarGrid stroke="#283A5A" />
                      <PolarAngleAxis dataKey="skill" tick={{ fill: "#CBD5E1", fontSize: 11 }} />
                      <PolarRadiusAxis angle={30} domain={[0, 5]} tick={{ fill: "#9CA3AF", fontSize: 10 }} />
                      <Radar name="Required" dataKey="Required" stroke="#22D3EE" fill="#22D3EE" fillOpacity={0.18} />
                      <Radar name="Demonstrated" dataKey="Demonstrated" stroke="#3B82F6" fill="#3B82F6" fillOpacity={0.45} />
                      <Legend />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#101827",
                          borderColor: "#334155",
                          borderRadius: 12,
                        }}
                      />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="saas-card p-5">
                <h3 className="text-sm font-semibold text-white mb-3">
                  Claimed vs Demonstrated vs Target (0–5)
                </h3>
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} layout="vertical" margin={{ left: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E2D47" />
                      <XAxis type="number" domain={[0, 5]} tick={{ fill: "#9CA3AF", fontSize: 11 }} />
                      <YAxis dataKey="skill" type="category" width={110} tick={{ fill: "#E5E7EB", fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#101827",
                          borderColor: "#334155",
                          borderRadius: 12,
                        }}
                      />
                      <Legend />
                      <Bar dataKey="Claimed" fill="#F59E0B" radius={[0, 4, 4, 0]} />
                      <Bar dataKey="Demonstrated" fill="#3B82F6" radius={[0, 4, 4, 0]} />
                      <Bar dataKey="Required" fill="#22D3EE" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Skill Comparison Cards */}
            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-white">Detailed Skill Gap Comparison</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {report.items.map((item) => {
                  const pct = Math.min(100, Math.round((item.current_proficiency / item.required_proficiency) * 100));
                  return (
                    <div key={item.skill} className="saas-card p-5 space-y-3">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="font-bold text-white text-base">{item.skill}</div>
                          <div className="text-xs text-slate-400 capitalize">{item.importance} competency</div>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <ClassificationBadge classification={item.classification} />
                          <PriorityBadge priority={item.priority} />
                        </div>
                      </div>

                      {/* Horizontal Progress Bar */}
                      <div>
                        <div className="flex justify-between text-xs text-slate-300 mb-1">
                          <span>Current: {item.current_proficiency}/5</span>
                          <span>Target: {item.required_proficiency}/5 (Gap: {item.gap})</span>
                        </div>
                        <div className="w-full h-2 rounded-full bg-[#101827] overflow-hidden">
                          <div
                            className={`h-full ${
                              item.classification === "Strong"
                                ? "bg-emerald-500"
                                : item.classification === "Not Assessed"
                                ? "bg-slate-500"
                                : "bg-[#3B82F6]"
                            }`}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>

                      <div className="grid grid-cols-3 gap-2 text-[11px] bg-[#101827] p-2.5 rounded-xl border border-slate-800">
                        <div>
                          <div className="text-slate-400">Claimed</div>
                          <div className="font-semibold text-white">
                            {item.claimed_proficiency !== null && item.claimed_proficiency !== undefined
                              ? `${item.claimed_proficiency}/5`
                              : "None"}
                          </div>
                        </div>
                        <div>
                          <div className="text-slate-400">Demonstrated</div>
                          <div className="font-semibold text-[#22D3EE]">
                            {item.demonstrated_proficiency !== null && item.demonstrated_proficiency !== undefined
                              ? `${item.demonstrated_proficiency}/5`
                              : "Unassessed"}
                          </div>
                        </div>
                        <div>
                          <div className="text-slate-400">Confidence</div>
                          <div className="font-semibold text-white">
                            {item.confidence_score !== null && item.confidence_score !== undefined
                              ? `${item.confidence_score}%`
                              : "N/A"}
                          </div>
                        </div>
                      </div>

                      <div className="text-[11px] text-slate-400 space-y-1">
                        <div>
                          <strong className="text-slate-200">Coverage:</strong> {item.evidence_breakdown.coverage_label}
                        </div>
                        {item.evidence_breakdown.unavailable_sources.length > 0 && (
                          <div>
                            <strong className="text-slate-300">Unavailable evidence:</strong>{" "}
                            {item.evidence_breakdown.unavailable_sources.join(", ")}
                          </div>
                        )}
                      </div>

                      <div className="text-xs text-slate-200 pt-2 border-t border-slate-800 flex items-start gap-2">
                        <CheckCircle2 className="w-3.5 h-3.5 text-[#22D3EE] shrink-0 mt-0.5" />
                        <span>{item.recommended_improvement}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )
      )}
    </div>
  );
}
