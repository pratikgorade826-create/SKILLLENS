import React, { useEffect, useState } from "react";
import { SlidersHorizontal } from "lucide-react";
import { api } from "../services/api";
import type { CareerRole, SimulatorResponse } from "../types/api";
import { ErrorAlert, PageHeader, SkeletonDashboard } from "../components/UIPrimitives";

export default function SimulatorPage() {
  const [roles, setRoles] = useState<CareerRole[]>([]);
  const [roleId, setRoleId] = useState("ai-ml-engineer");
  const [overrides, setOverrides] = useState<Record<string, number>>({});
  const [result, setResult] = useState<SimulatorResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getCareerRoles(), api.getProfile()])
      .then(([rRes, pRes]) => {
        setRoles(rRes.roles);
        if (pRes.profile.target_role_id) setRoleId(pRes.profile.target_role_id);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const simInputs = Object.entries(overrides).map(([skill, target_proficiency]) => ({
      skill,
      target_proficiency,
    }));
    api
      .runSimulator(roleId, simInputs)
      .then(setResult)
      .catch((e) => setError(e.message));
  }, [roleId, overrides]);

  if (loading) return <SkeletonDashboard />;

  const activeRole = roles.find((r) => r.role_id === roleId);

  return (
    <div className="space-y-6">
      <PageHeader
        title="What-If Career Readiness Simulator"
        subtitle="Preview how improving specific skills impacts your role readiness and career compatibility before committing weeks of study."
      />

      <ErrorAlert message={error} />

      <div className="saas-card p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <SlidersHorizontal className="w-5 h-5 text-[#22D3EE]" />
          <select
            value={roleId}
            onChange={(e) => {
              setRoleId(e.target.value);
              setOverrides({});
            }}
            className="px-3.5 py-2 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
          >
            {roles.map((r) => (
              <option key={r.role_id} value={r.role_id}>{r.role_name}</option>
            ))}
          </select>
        </div>
        <button
          type="button"
          onClick={() => setOverrides({})}
          className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200"
        >
          Reset Sliders
        </button>
      </div>

      {result && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="saas-card p-5">
            <div className="text-xs text-slate-400">Projected Role Readiness</div>
            <div className="flex items-baseline gap-3 mt-1">
              <span className="text-3xl font-extrabold text-emerald-400">{result.projected_readiness}%</span>
              <span className="text-xs text-slate-400">
                (current {result.current_readiness}%{" "}
                {result.readiness_delta >= 0 ? `+${result.readiness_delta}%` : `${result.readiness_delta}%`})
              </span>
            </div>
          </div>
          <div className="saas-card p-5">
            <div className="text-xs text-slate-400">Projected Compatibility Score</div>
            <div className="flex items-baseline gap-3 mt-1">
              <span className="text-3xl font-extrabold text-[#22D3EE]">{result.projected_compatibility}%</span>
              <span className="text-xs text-slate-400">
                (current {result.current_compatibility}%{" "}
                {result.compatibility_delta >= 0 ? `+${result.compatibility_delta}%` : `${result.compatibility_delta}%`})
              </span>
            </div>
          </div>
        </div>
      )}

      {activeRole && result && (
        <div className="saas-card p-6 space-y-4">
          <h3 className="text-sm font-semibold text-white">Adjust Target Proficiencies (0–5 Scale)</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {result.skill_comparison.map((sc) => {
              const val = overrides[sc.skill] ?? sc.current_proficiency;
              return (
                <div key={sc.skill} className="p-4 rounded-xl bg-[#101827] border border-slate-800 space-y-2">
                  <div className="flex justify-between text-xs">
                    <span className="font-semibold text-white">{sc.skill}</span>
                    <span className="text-[#22D3EE]">
                      {val}/5 <span className="text-slate-400">(target {sc.required_proficiency}/5)</span>
                    </span>
                  </div>
                  <input
                    type="range"
                    min={1}
                    max={5}
                    step={0.5}
                    value={Math.max(1, val)}
                    onChange={(e) =>
                      setOverrides((prev) => ({ ...prev, [sc.skill]: Number(e.target.value) }))
                    }
                    className="w-full accent-[#3B82F6]"
                  />
                </div>
              );
            })}
          </div>
          <p className="text-xs text-slate-400 pt-2">{result.disclaimer}</p>
        </div>
      )}
    </div>
  );
}
