"use client";
import Link from "next/link";
import { HealthRing } from "@/components/ui/HealthRing";
import { SeverityBadge, healthColor } from "@/components/ui/SeverityBadge";
import type { FleetVehicle } from "@/types";
import { formatDistanceToNow } from "date-fns";

export function VehicleCard({ vehicle }: { vehicle: FleetVehicle }) {
  const { vin, oem, model, health_score, last_seen, open_anomaly_count, severity_max } = vehicle;
  const label = [oem, model].filter(Boolean).join(" ") || vin;
  const ago   = last_seen ? formatDistanceToNow(new Date(last_seen), { addSuffix: true }) : "—";

  return (
    <Link
      href={`/vehicle/${vin}`}
      className="qnx-card flex flex-col gap-3 p-4 transition-all hover:border-qnx-amber/50 hover:shadow-qnx-amber group"
    >
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold text-qnx-text group-hover:text-qnx-amber transition-colors">
            {label}
          </p>
          <p className="font-mono text-[10px] text-qnx-text-dim">{vin}</p>
        </div>
        {open_anomaly_count > 0 && (
          <SeverityBadge value={severity_max ?? "advisory"} />
        )}
      </div>

      {/* Health ring */}
      <div className="flex items-center gap-3">
        <div className="relative flex-shrink-0">
          <HealthRing score={health_score} size={56} strokeWidth={5} />
          <span
            className="absolute inset-0 flex items-center justify-center num text-sm font-bold"
            style={{ color: healthColor(health_score) }}
          >
            {Math.round(health_score)}
          </span>
        </div>
        <div className="min-w-0 flex-1">
          <p className="num text-xs text-qnx-text-dim">Health</p>
          <p className="num text-lg font-bold" style={{ color: healthColor(health_score) }}>
            {health_score.toFixed(1)}%
          </p>
        </div>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between border-t border-qnx-border pt-2">
        <span className="font-mono text-[10px] text-qnx-muted">{ago}</span>
        {open_anomaly_count > 0 ? (
          <span className="num text-xs font-medium text-qnx-warning">
            {open_anomaly_count} alert{open_anomaly_count > 1 ? "s" : ""}
          </span>
        ) : (
          <span className="font-mono text-[10px] text-qnx-healthy">NOMINAL</span>
        )}
      </div>
    </Link>
  );
}
