"use client";
import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { getHealthReport, requestPdfReport, sendChat } from "@/lib/api";
import { HealthRing } from "@/components/ui/HealthRing";
import { healthColor } from "@/components/ui/SeverityBadge";
import type { ChatMessage } from "@/types";

export function ReportView({ vin }: { vin: string }) {
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([]);
  const [input, setInput]             = useState("");

  const { data: report, isLoading } = useQuery({
    queryKey: ["report", vin],
    queryFn:  () => getHealthReport(vin),
    enabled:  !!vin,
  });

  const pdfMutation = useMutation({
    mutationFn: () => requestPdfReport(vin),
    onSuccess:  (data) => {
      if (data.download_url) window.open(data.download_url, "_blank");
    },
  });

  const chatMutation = useMutation({
    mutationFn: (message: string) => sendChat(vin, { message, history: chatHistory }),
    onSuccess:  (data) => {
      setChatHistory((prev) => [
        ...prev,
        { role: "assistant", content: data.response },
      ]);
    },
  });

  const handleSend = () => {
    const msg = input.trim();
    if (!msg || chatMutation.isPending) return;
    setChatHistory((prev) => [...prev, { role: "user", content: msg }]);
    setInput("");
    chatMutation.mutate(msg);
  };

  if (!vin) {
    return (
      <p className="text-qnx-text-dim text-sm">Select a vehicle from the fleet to view its report.</p>
    );
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {/* Left — health report */}
      <div className="space-y-4">
        {isLoading ? (
          <div className="qnx-card h-40 animate-pulse" />
        ) : report ? (
          <>
            {/* Score */}
            <div className="qnx-card flex items-center gap-5 p-5">
              <div className="relative">
                <HealthRing score={report.health_score} size={72} strokeWidth={6} />
                <span
                  className="absolute inset-0 flex items-center justify-center num text-base font-bold"
                  style={{ color: healthColor(report.health_score) }}
                >
                  {Math.round(report.health_score)}
                </span>
              </div>
              <div>
                <p className="font-mono text-xs text-qnx-text-dim">HEALTH SCORE</p>
                <p className="num text-2xl font-bold" style={{ color: healthColor(report.health_score) }}>
                  {report.health_score.toFixed(1)}%
                </p>
                {report.cached && (
                  <p className="font-mono text-[10px] text-qnx-muted">CACHED REPORT</p>
                )}
              </div>
            </div>

            {/* AI summary */}
            <div className="qnx-card p-5">
              <p className="mb-2 font-mono text-xs text-qnx-text-dim">AI SUMMARY</p>
              <p className="text-sm text-qnx-text leading-relaxed">{report.summary}</p>
            </div>

            {/* PDF export */}
            <button
              onClick={() => pdfMutation.mutate()}
              disabled={pdfMutation.isPending}
              className="w-full rounded-qnx border border-qnx-amber px-4 py-2 font-mono text-xs text-qnx-amber
                         hover:bg-qnx-amber/10 transition-colors disabled:opacity-50"
            >
              {pdfMutation.isPending ? "GENERATING PDF…" : "EXPORT PDF REPORT"}
            </button>
          </>
        ) : (
          <p className="text-qnx-text-dim text-xs">No report available.</p>
        )}
      </div>

      {/* Right — AI chat */}
      <div className="qnx-card flex flex-col" style={{ minHeight: "400px" }}>
        <div className="border-b border-qnx-border p-3">
          <p className="font-mono text-xs text-qnx-text-dim">AI ASSISTANT · {vin}</p>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {chatHistory.length === 0 && (
            <p className="text-xs text-qnx-muted">Ask anything about this vehicle's health…</p>
          )}
          {chatHistory.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`
                  max-w-[80%] rounded-qnx px-3 py-2 text-xs leading-relaxed
                  ${msg.role === "user"
                    ? "bg-qnx-amber/15 text-qnx-amber"
                    : "bg-qnx-surface border border-qnx-border text-qnx-text"}
                `}
              >
                {msg.content}
              </div>
            </div>
          ))}
          {chatMutation.isPending && (
            <div className="flex justify-start">
              <div className="qnx-card px-3 py-2 text-xs text-qnx-text-dim animate-pulse-amber">
                Thinking…
              </div>
            </div>
          )}
        </div>

        {/* Input */}
        <div className="border-t border-qnx-border p-3 flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Ask about coolant temperature, battery voltage…"
            className="flex-1 rounded-qnx border border-qnx-border bg-qnx-surface px-3 py-1.5 font-mono text-xs text-qnx-text
                       placeholder:text-qnx-muted focus:outline-none focus:ring-1 focus:ring-qnx-amber"
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || chatMutation.isPending}
            className="rounded-qnx bg-qnx-amber px-3 py-1.5 font-mono text-xs font-bold text-black
                       hover:bg-qnx-amber-glow transition-colors disabled:opacity-50"
          >
            SEND
          </button>
        </div>
      </div>
    </div>
  );
}
