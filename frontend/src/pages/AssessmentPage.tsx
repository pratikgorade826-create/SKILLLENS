import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  Clock,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";
import { api } from "../services/api";
import type {
  AssessmentGenerateResponse,
  AssessmentHistoryItem,
  AssessmentSubmitResponse,
  CareerRole,
} from "../types/api";
import {
  ConfirmDialog,
  ErrorAlert,
  PageHeader,
  SkeletonDashboard,
} from "../components/UIPrimitives";
import { useToast } from "../context/ToastContext";

export default function AssessmentPage() {
  const { showToast } = useToast();
  const [roles, setRoles] = useState<CareerRole[]>([]);
  const [history, setHistory] = useState<AssessmentHistoryItem[]>([]);
  const [selectedRole, setSelectedRole] = useState("");
  const [numQuestions, setNumQuestions] = useState(6);

  const [session, setSession] = useState<AssessmentGenerateResponse | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [currentIdx, setCurrentIdx] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const [confirmSubmit, setConfirmSubmit] = useState(false);

  const [result, setResult] = useState<AssessmentSubmitResponse | null>(null);
  const [loadingInit, setLoadingInit] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoadingInit(true);
    try {
      const [rolesRes, histRes, profRes] = await Promise.all([
        api.getCareerRoles(),
        api.getAssessmentHistory(),
        api.getProfile(),
      ]);
      setRoles(rolesRes.roles);
      setHistory(histRes);
      setSelectedRole(profRes.profile.target_role_id || rolesRes.roles[0]?.role_id || "ai-ml-engineer");
    } catch (err: any) {
      setError(err.message || "Failed to load assessment setup.");
    } finally {
      setLoadingInit(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (!session || result || secondsLeft === null) return;
    if (secondsLeft <= 0) {
      handleSubmitConfirmed();
      return;
    }
    const timer = window.setInterval(() => setSecondsLeft((s) => (s !== null ? s - 1 : null)), 1000);
    return () => window.clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [session, result, secondsLeft]);

  const handleStart = async () => {
    setGenerating(true);
    setError(null);
    setResult(null);
    setAnswers({});
    setCurrentIdx(0);
    try {
      const latestSubmitted = history.find((h) => h.submitted);
      const res = await api.generateAssessment({
        target_role_id: selectedRole || undefined,
        num_questions: numQuestions,
        timer_minutes: 15,
        previous_assessment_id: latestSubmitted?.assessment_id,
      });
      setSession(res);
      setSecondsLeft((res.timer_minutes || 15) * 60);
      showToast(`Generated ${res.questions.length} Master-Profile-aligned questions!`, "success");
    } catch (err: any) {
      setError(err.message || "Failed to generate assessment.");
    } finally {
      setGenerating(false);
    }
  };

  const handleSubmitConfirmed = async () => {
    if (!session) return;
    setConfirmSubmit(false);
    setSubmitting(true);
    setError(null);
    try {
      const formatted = Object.entries(answers).map(([question_id, answer]) => ({
        question_id,
        answer,
      }));
      const res = await api.submitAssessment({
        assessment_id: session.assessment_id,
        answers: formatted,
      });
      setResult(res);
      setHistory(await api.getAssessmentHistory());
      showToast(`Assessment evaluated: ${res.overall_score}%! Skill confidence updated.`, "success");
    } catch (err: any) {
      setError(err.message || "Failed to evaluate assessment.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loadingInit) return <SkeletonDashboard />;

  const formatTime = (sec: number) => `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <PageHeader
        title="Adaptive AI Skill Assessment"
        subtitle="Questions are calibrated from your Master Profile, resume skills, GitHub projects, experience level, and past assessment results."
      />

      <ErrorAlert message={error} />

      {/* Launcher Card */}
      {!session && !result && (
        <div className="saas-card p-6 space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Target Career Role</label>
              <select
                value={selectedRole}
                onChange={(e) => setSelectedRole(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              >
                {roles.map((r) => (
                  <option key={r.role_id} value={r.role_id}>{r.role_name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1.5">Question Count (5–8)</label>
              <select
                value={numQuestions}
                onChange={(e) => setNumQuestions(Number(e.target.value))}
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#101827] border border-slate-700 text-sm text-white"
              >
                <option value={5}>5 Questions</option>
                <option value={6}>6 Questions</option>
                <option value={7}>7 Questions</option>
                <option value={8}>8 Questions</option>
              </select>
            </div>
          </div>

          <button
            type="button"
            disabled={generating}
            onClick={handleStart}
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-60"
          >
            {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            Generate Adaptive Assessment
          </button>

          {history.length > 0 && (
            <div className="pt-4 border-t border-slate-800 space-y-2">
              <div className="text-xs font-bold uppercase tracking-wider text-slate-400">Past Assessments</div>
              <div className="space-y-2">
                {history.slice(0, 5).map((h) => (
                  <div key={h.assessment_id} className="p-3 rounded-xl bg-[#101827] border border-slate-800 flex items-center justify-between text-xs">
                    <div>
                      <span className="font-semibold text-white">{h.target_role_name}</span>
                      <span className="text-slate-400"> · {h.skills_tested.join(", ")}</span>
                    </div>
                    <span className="font-bold text-[#22D3EE]">
                      {h.submitted && h.overall_score !== null ? `${h.overall_score}%` : "In progress"}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Active Quiz Session */}
      {session && !result && (
        <div className="saas-card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
            <div>
              <div className="text-xs text-[#22D3EE] font-semibold">
                {session.target_role_name} · {session.experience_level}
              </div>
              <div className="text-sm font-bold text-white mt-0.5">
                Question {currentIdx + 1} of {session.questions.length}
              </div>
            </div>
            {secondsLeft !== null && (
              <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#101827] border border-slate-700 text-xs font-mono text-amber-300">
                <Clock className="w-3.5 h-3.5" /> {formatTime(secondsLeft)}
              </div>
            )}
          </div>

          {/* Navigation Dots */}
          <div className="flex flex-wrap gap-2">
            {session.questions.map((q, idx) => {
              const answered = Boolean(answers[q.question_id]);
              return (
                <button
                  key={q.question_id}
                  type="button"
                  onClick={() => setCurrentIdx(idx)}
                  className={`w-9 h-9 rounded-lg text-xs font-bold border ${
                    idx === currentIdx
                      ? "bg-[#3B82F6] border-[#3B82F6] text-white"
                      : answered
                      ? "bg-emerald-500/15 border-emerald-500/40 text-emerald-300"
                      : "bg-[#101827] border-slate-700 text-slate-400"
                  }`}
                >
                  {idx + 1}
                </button>
              );
            })}
          </div>

          {(() => {
            const q = session.questions[currentIdx];
            return (
              <div className="space-y-4">
                <div className="flex flex-wrap gap-2 text-[11px]">
                  <span className="px-2.5 py-0.5 rounded-full bg-[#3B82F6]/15 text-blue-300">{q.skill}</span>
                  <span className="px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-300">{q.question_type}</span>
                  <span className="px-2.5 py-0.5 rounded-full bg-slate-800 text-[#22D3EE] capitalize">{q.difficulty}</span>
                </div>
                <p className="text-base font-semibold text-white leading-relaxed">{q.question}</p>
                <div className="space-y-2.5">
                  {q.options.map((opt) => {
                    const selected = answers[q.question_id] === opt;
                    return (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => setAnswers((prev) => ({ ...prev, [q.question_id]: opt }))}
                        className={`w-full text-left p-4 rounded-xl border text-sm transition ${
                          selected
                            ? "bg-[#3B82F6]/20 border-[#3B82F6] text-white"
                            : "bg-[#101827] border-slate-800 text-slate-300 hover:border-slate-600"
                        }`}
                      >
                        {opt}
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })()}

          <div className="flex justify-between pt-3 border-t border-slate-800">
            <button
              type="button"
              disabled={currentIdx === 0}
              onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
              className="px-4 py-2 rounded-xl bg-[#101827] border border-slate-700 text-xs font-semibold text-slate-300 disabled:opacity-40"
            >
              Previous
            </button>
            <div className="flex gap-2">
              {currentIdx < session.questions.length - 1 ? (
                <button
                  type="button"
                  onClick={() => setCurrentIdx((i) => i + 1)}
                  className="px-4 py-2 rounded-xl bg-[#3B82F6] text-xs font-semibold text-white"
                >
                  Next Question
                </button>
              ) : (
                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => setConfirmSubmit(true)}
                  className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white"
                >
                  {submitting ? "Evaluating..." : "Submit Assessment"}
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Evaluated Results */}
      {result && (
        <div className="space-y-5">
          <div className="saas-card p-6 flex flex-wrap items-center justify-between gap-4 border-emerald-500/30">
            <div>
              <div className="text-xs font-bold uppercase text-emerald-400 flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4" /> Assessment Evaluated
              </div>
              <div className="text-3xl font-extrabold text-white mt-1">
                {result.overall_score}%{" "}
                <span className="text-sm font-normal text-slate-400">
                  ({result.correct_count}/{result.total_questions} correct)
                </span>
              </div>
            </div>
            <button
              type="button"
              onClick={() => {
                setSession(null);
                setResult(null);
              }}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#3B82F6] text-xs font-semibold text-white"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Take Another Assessment
            </button>
          </div>

          {/* Adaptive Skill Guidance */}
          <div className="saas-card p-5 space-y-3">
            <h3 className="text-sm font-bold text-white">Master Profile & Roadmap Adaptation</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {result.adaptive_recommendations.map((rec) => (
                <div key={rec.skill} className="p-3.5 rounded-xl bg-[#101827] border border-slate-800 text-xs space-y-1">
                  <div className="flex justify-between font-bold text-white">
                    <span>{rec.skill}</span>
                    <span className="text-[#22D3EE]">{rec.score_pct}% ({rec.tier})</span>
                  </div>
                  <p className="text-slate-300">{rec.recommendation}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Explanations */}
          <div className="space-y-3">
            {result.question_results.map((qr, i) => (
              <div key={qr.question_id} className="saas-card p-5 space-y-2 text-xs">
                <div className="flex items-start justify-between gap-2">
                  <div className="font-semibold text-sm text-white">
                    Q{i + 1}. {qr.question}
                  </div>
                  {qr.is_correct ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
                  ) : (
                    <XCircle className="w-5 h-5 text-rose-400 shrink-0" />
                  )}
                </div>
                <div className="text-slate-300">
                  <strong>Your Answer:</strong> {qr.user_answer}
                </div>
                {!qr.is_correct && (
                  <div className="text-emerald-300">
                    <strong>Correct Answer:</strong> {qr.correct_answer}
                  </div>
                )}
                <div className="text-slate-400 pt-1">{qr.explanation}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      <ConfirmDialog
        open={confirmSubmit}
        title="Submit Assessment?"
        description={`You have answered ${Object.keys(answers).length} of ${session?.questions.length || 0} questions. Once submitted, your score will update your Master Profile confidence.`}
        confirmLabel="Submit Answers"
        onConfirm={handleSubmitConfirmed}
        onCancel={() => setConfirmSubmit(false)}
      />
    </div>
  );
}
