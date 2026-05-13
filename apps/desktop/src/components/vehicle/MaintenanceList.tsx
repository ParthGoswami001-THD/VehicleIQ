"use client";
import { useMaintenance } from "@/hooks/useMaintenance";
import { SeverityBadge } from "@/components/ui/SeverityBadge";

export function MaintenanceList({ vin }: { vin: string }) {
  const { data, isLoading } = useMaintenance(vin);
  const records = (data ?? []).sort((a, b) => (a.rul_days ?? 9999) - (b.rul_days ?? 9999));

  return (
    <div className="qnx-card p-4">
      <h2 className="mb-3 font-mono text-xs font-bold tracking-wider text-qnx-text-dim">
        MAINTENANCE / RUL
      </h2>

      {isLoading && <div className="h-16 animate-pulse rounded bg-qnx-surface" />}

      {!isLoading && records.length === 0 && (
        <p className="py-4 text-center font-mono text-xs text-qnx-healthy">
          ✓ ALL COMPONENTS IN SPEC
        </p>
      )}

      <div className="space-y-2">
        {records.map((r) => (
          <div key={r.id} className="flex items-center gap-3 rounded-qnx border border-qnx-border bg-qnx-surface px-3 py-2">
            <SeverityBadge value={r.urgency} />
            <span className="flex-1 text-xs font-medium text-qnx-text">{r.component}</span>
            <span className="num text-xs font-bold" style={{
              color: r.rul_days === 0 ? "#FF3D3D" : r.rul_days! <= 7 ? "#FF8C00" : "#7E95B0"
            }}>
              {r.rul_days === 0 ? "OVERDUE" : r.rul_days != null ? `${r.rul_days}d` : "—"}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
