"use client";
import { useState } from "react";
import Link from "next/link";
import { useAnomalies, useAcknowledgeAnomaly } from "@/hooks/useAnomalies";
import { useWebSocket } from "@/hooks/useWebSocket";
import { SeverityBadge } from "@/components/ui/SeverityBadge";
import { formatDistanceToNow } from "date-fns";
import type { Severity } from "@/types";

const SEVERITIES: Array<Severity | "all"> = ["all", "critical", "warning", "advisory"];

export function AnomalyFeed() {
  const [filter, setFilter] = useState<Severity | "all">("all");
  const { status }          = useWebSocket("fleet");
  const { data, isLoading } = useAnomalies({ severity: filter === "all" ? undefined : filter });
  const acknowledge          = useAcknowledgeAnomaly();
  const items                = data?.items ?? [];

  return (
    <section className="space-y-4">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center gap-3">
        <span className="font-mono text-xs text-qnx-text-dim">SEVERITY</span>
        {SEVERITIES.map((s) => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={`
              rounded-qnx border px-3 py-1 font-mono text-xs tracking-wider transition-colors
              ${filter === s
                ? "border-qnx-amber bg-qnx-amber/10 text-qnx-amber"
                : "border-qnx-border text-qnx-text-dim hover:border-qnx-amber/40 hover:text-qnx-text"}
            `}
          >
            {s.toUpperCase()}
          </button>
        ))}
        <div className="ml-auto flex items-center gap-2">
          <span className={`h-2 w-2 rounded-full ${status === "connected" ? "bg-qnx-healthy animate-pulse" : "bg-qnx-muted"}`} />
          <span className="font-mono text-xs text-qnx-text-dim">
            {data?.total ?? 0} open anomalies
          </span>
        </div>
      </div>

      {isLoading && (
        <div className="space-y-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="qnx-card h-16 animate-pulse" />
          ))}
        </div>
      )}

      {!isLoading && items.length === 0 && (
        <div className="qnx-card p-12 text-center">
          <p className="font-mono text-qnx-healthy">✓ NO OPEN ANOMALIES</p>
          <p className="mt-1 text-xs text-qnx-muted">All systems nominal</p>
        </div>
      )}

      <div className="space-y-2">
        {items.map((a) => (
          <div
            key={a.id}
            className="qnx-card flex flex-wrap items-start gap-4 p-4 transition-all hover:border-qnx-border/80"
          >
            <div className="mt-0.5">
              <SeverityBadge value={a.severity} />
            </div>

            <div className="flex-1 min-w-0">
              <div className="flex flex-wrap items-baseline gap-2">
                <span className="text-sm font-semibold text-qnx-text">
                  {a.fault_type.replace(/_/g, " ").toUpperCase()}
                </span>
                <Link
                  href={`/vehicle/${a.vin}`}
                  className="font-mono text-xs text-qnx-cyan hover:text-qnx-amber transition-colors"
                >
                  {a.vin}
                </Link>
              </div>
              {a.claude_explanation && (
                <p className="mt-1 text-xs text-qnx-text-dim leading-relaxed">{a.claude_explanation}</p>
              )}
              <p className="mt-1.5 font-mono text-[10px] text-qnx-muted">
                {a.path} · detected {formatDistanceToNow(new Date(a.detected_at), { addSuffix: true })}
              </p>
            </div>

            <div className="flex items-center gap-2">
              {a.value != null && (
                <span className="num rounded bg-qnx-surface px-2 py-0.5 text-xs text-qnx-warning">
                  {a.value.toFixed(2)}
                </span>
              )}
              {!a.resolved_at && (
                <button
                  onClick={() => acknowledge.mutate({ id: a.id, by: "fleet-manager" })}
                  disabled={acknowledge.isPending}
                  className="rounded-qnx border border-qnx-border px-2 py-1 font-mono text-xs text-qnx-text-dim
                             hover:border-qnx-amber hover:text-qnx-amber transition-colors disabled:opacity-50"
                >
                  ACKNOWLEDGE
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
