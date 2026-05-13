"use client";
import { useAnomalies, useAcknowledgeAnomaly } from "@/hooks/useAnomalies";
import { SeverityBadge } from "@/components/ui/SeverityBadge";
import { formatDistanceToNow } from "date-fns";

export function AnomalyPanel({ vin }: { vin: string }) {
  const { data, isLoading }  = useAnomalies({ vin });
  const acknowledge           = useAcknowledgeAnomaly();
  const anomalies             = data?.items ?? [];

  return (
    <div className="qnx-card p-4">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="font-mono text-xs font-bold tracking-wider text-qnx-text-dim">
          OPEN ANOMALIES
        </h2>
        <span className="num text-xs text-qnx-text-dim">{data?.total ?? 0} total</span>
      </div>

      {isLoading && <div className="h-20 animate-pulse rounded bg-qnx-surface" />}

      {!isLoading && anomalies.length === 0 && (
        <p className="py-4 text-center font-mono text-xs text-qnx-healthy">
          ✓ NO OPEN ANOMALIES
        </p>
      )}

      <div className="space-y-2">
        {anomalies.slice(0, 5).map((a) => (
          <div
            key={a.id}
            className="flex items-start gap-3 rounded-qnx border border-qnx-border bg-qnx-surface p-3"
          >
            <SeverityBadge value={a.severity} />
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold text-qnx-text">
                {a.fault_type.replace(/_/g, " ").toUpperCase()}
              </p>
              {a.claude_explanation && (
                <p className="mt-0.5 text-xs text-qnx-text-dim leading-relaxed">
                  {a.claude_explanation}
                </p>
              )}
              <p className="mt-1 font-mono text-[10px] text-qnx-muted">
                {formatDistanceToNow(new Date(a.detected_at), { addSuffix: true })}
              </p>
            </div>
            {!a.resolved_at && (
              <button
                onClick={() => acknowledge.mutate({ id: a.id, by: "fleet-manager" })}
                disabled={acknowledge.isPending}
                className="shrink-0 rounded px-2 py-0.5 font-mono text-[10px] text-qnx-text-dim
                           border border-qnx-border hover:border-qnx-amber hover:text-qnx-amber transition-colors"
              >
                ACK
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
