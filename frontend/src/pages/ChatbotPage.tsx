import React, { useEffect, useState } from "react";
import { Bot, Loader2, Send, Sparkles, User } from "lucide-react";
import { api } from "../services/api";
import type { ChatMessageItem } from "../types/api";
import { ErrorAlert, PageHeader, SkeletonDashboard } from "../components/UIPrimitives";

const STARTER_QUESTIONS = [
  "Which skill should I learn next?",
  "Analyze my current GitHub portfolio",
  "Am I ready for a software engineering internship?",
  "What should I study this week?",
  "How can I improve my resume?",
];

export default function ChatbotPage() {
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [input, setInput] = useState("");
  const [loadingInit, setLoadingInit] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getChatHistory()
      .then(setMessages)
      .catch((e) => setError(e.message))
      .finally(() => setLoadingInit(false));
  }, []);

  const handleSend = async (textOverride?: string) => {
    const q = (textOverride ?? input).trim();
    if (!q || sending) return;
    if (!textOverride) setInput("");
    setSending(true);
    setError(null);

    try {
      const res = await api.sendChatMessage(q);
      setMessages(res.history);
    } catch (err: any) {
      setError(err.message || "Failed to send message.");
    } finally {
      setSending(false);
    }
  };

  if (loadingInit) return <SkeletonDashboard />;

  return (
    <div className="max-w-4xl mx-auto space-y-5">
      <PageHeader
        title="AI Career Coach"
        subtitle="Personalized guidance grounded directly in your Master Profile, resume, GitHub repositories, assessment scores, roadmap, and learning progress."
      />

      <ErrorAlert message={error} />

      {/* Starter Prompt Pills */}
      <div className="flex flex-wrap gap-2">
        {STARTER_QUESTIONS.map((q) => (
          <button
            key={q}
            type="button"
            disabled={sending}
            onClick={() => handleSend(q)}
            className="px-3 py-1.5 rounded-full bg-[#172338] hover:bg-[#1E2D47] border border-slate-700 text-xs text-slate-200 transition disabled:opacity-50"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Chat Transcript */}
      <div className="saas-card p-5 space-y-4 min-h-[380px] max-h-[540px] overflow-y-auto">
        {messages.length === 0 ? (
          <div className="py-12 text-center space-y-2">
            <Sparkles className="w-8 h-8 text-[#22D3EE] mx-auto" />
            <div className="text-sm font-semibold text-white">Ask Your Master-Profile Career Assistant</div>
            <p className="text-xs text-slate-400 max-w-md mx-auto">
              Every response inspects your actual GitHub portfolio, uploaded resume, assessment history, and roadmap tasks.
            </p>
          </div>
        ) : (
          messages.map((m) => (
            <div
              key={m.id}
              className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}
            >
              {m.role === "assistant" && (
                <div className="w-8 h-8 rounded-xl bg-[#3B82F6]/20 border border-[#3B82F6]/35 flex items-center justify-center shrink-0">
                  <Bot className="w-4 h-4 text-[#22D3EE]" />
                </div>
              )}
              <div
                className={`max-w-[85%] rounded-2xl p-4 space-y-2.5 text-sm leading-relaxed ${
                  m.role === "user"
                    ? "bg-[#3B82F6] text-white"
                    : "bg-[#101827] border border-slate-800 text-slate-200"
                }`}
              >
                <div className="whitespace-pre-wrap">{m.content}</div>
                {m.referenced_profile_facts?.length > 0 && (
                  <div className="pt-2 border-t border-slate-800/80 flex flex-wrap gap-1.5">
                    {m.referenced_profile_facts.map((fact, idx) => (
                      <span
                        key={idx}
                        className="px-2 py-0.5 rounded-md text-[11px] bg-[#172338] text-[#22D3EE] border border-slate-700"
                      >
                        {fact}
                      </span>
                    ))}
                  </div>
                )}
                {m.suggested_followups?.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {m.suggested_followups.map((fu) => (
                      <button
                        key={fu}
                        type="button"
                        onClick={() => handleSend(fu)}
                        className="text-[11px] px-2.5 py-1 rounded-lg bg-[#172338] hover:bg-slate-800 text-slate-300 border border-slate-700"
                      >
                        {fu}
                      </button>
                    ))}
                  </div>
                )}
              </div>
              {m.role === "user" && (
                <div className="w-8 h-8 rounded-xl bg-slate-800 flex items-center justify-center shrink-0">
                  <User className="w-4 h-4 text-slate-300" />
                </div>
              )}
            </div>
          ))
        )}
      </div>

      {/* Message Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="flex gap-2.5"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your skill gaps, GitHub portfolio, roadmap tasks, or career readiness..."
          className="flex-1 px-4 py-3 rounded-xl bg-[#172338] border border-slate-700 text-sm text-white"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-[#3B82F6] hover:bg-blue-500 text-white text-sm font-semibold disabled:opacity-50"
        >
          {sending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
          Ask Coach
        </button>
      </form>
    </div>
  );
}
