import React from "react";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import type { PriorityLevel, SkillClassification, VerificationStatus } from "../types/api";

export function PageHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">{title}</h1>
        <p className="text-sm text-slate-400 mt-1 max-w-2xl leading-relaxed">{subtitle}</p>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function ErrorAlert({
  message,
  onRetry,
}: {
  message: string | null;
  onRetry?: () => void;
}) {
  if (!message) return null;
  return (
    <div className="mb-5 px-4 py-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-start justify-between gap-3 text-sm text-rose-200">
      <div className="flex items-start gap-2.5">
        <AlertCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="px-3 py-1 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 text-xs font-semibold text-rose-100 shrink-0"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function SuccessToast({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <div className="mb-5 px-4 py-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center gap-2.5 text-sm text-emerald-200">
      <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
      <span>{message}</span>
    </div>
  );
}

export function LoadingState({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="saas-card p-10 flex flex-col items-center justify-center text-slate-400 gap-3">
      <Loader2 className="w-7 h-7 animate-spin text-[#3B82F6]" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function SkeletonDashboard() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="h-8 w-64 rounded-lg bg-[#172338]" />
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map((n) => (
          <div key={n} className="saas-card p-5 h-28 bg-[#172338]" />
        ))}
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="saas-card p-5 h-64 bg-[#172338]" />
        <div className="saas-card p-5 h-64 bg-[#172338]" />
      </div>
    </div>
  );
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
}: {
  icon: React.ElementType;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="saas-card p-10 text-center flex flex-col items-center justify-center max-w-xl mx-auto">
      <div className="w-12 h-12 rounded-xl bg-[#3B82F6]/15 border border-[#3B82F6]/30 flex items-center justify-center text-[#22D3EE] mb-4">
        <Icon className="w-6 h-6" />
      </div>
      <h3 className="text-base font-semibold text-white">{title}</h3>
      <p className="text-sm text-slate-400 mt-1.5 leading-relaxed">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  danger = false,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  danger?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="saas-card p-6 max-w-md w-full shadow-2xl border-slate-700">
        <h3 className="text-lg font-bold text-white">{title}</h3>
        <p className="text-sm text-slate-300 mt-2 leading-relaxed">{description}</p>
        <div className="mt-6 flex items-center justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-medium border border-slate-700"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className={`px-4 py-2 rounded-xl text-white text-sm font-semibold ${
              danger ? "bg-rose-600 hover:bg-rose-500" : "bg-[#3B82F6] hover:bg-blue-500"
            }`}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

export function VerificationBadge({ status }: { status: VerificationStatus }) {
  const styles: Record<VerificationStatus, { label: string; cls: string }> = {
    assessment_verified: {
      label: "Assessment Verified",
      cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    },
    project_supported: {
      label: "Project Evidence",
      cls: "bg-[#22D3EE]/15 text-[#22D3EE] border-[#22D3EE]/30",
    },
    resume_claimed: {
      label: "Resume Claimed",
      cls: "bg-[#3B82F6]/15 text-blue-300 border-[#3B82F6]/30",
    },
    unverified: {
      label: "Self-Reported",
      cls: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    },
  };
  const cfg = styles[status] || styles.unverified;
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-medium border ${cfg.cls}`}>
      {cfg.label}
    </span>
  );
}

export function ClassificationBadge({ classification }: { classification: SkillClassification }) {
  const styles: Record<SkillClassification, string> = {
    Strong: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    Developing: "bg-[#3B82F6]/15 text-blue-300 border-[#3B82F6]/30",
    Beginner: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    "Not Assessed": "bg-slate-700/60 text-slate-300 border-slate-600",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${styles[classification]}`}>
      {classification}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: PriorityLevel }) {
  const map: Record<PriorityLevel, string> = {
    Critical: "bg-rose-500/15 text-rose-300 border-rose-500/30",
    High: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    Medium: "bg-[#22D3EE]/15 text-[#22D3EE] border-[#22D3EE]/30",
    Low: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-semibold border ${map[priority]}`}>
      {priority}
    </span>
  );
}
