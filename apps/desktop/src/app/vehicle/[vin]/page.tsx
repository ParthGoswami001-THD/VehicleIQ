"use client";
import { use } from "react";
import Link from "next/link";
import { useVehicle } from "@/hooks/useVehicle";
import { useWebSocket } from "@/hooks/useWebSocket";
import { SignalChart } from "@/components/vehicle/SignalChart";
import { TwinGrid } from "@/components/vehicle/TwinGrid";
import { AnomalyPanel } from "@/components/vehicle/AnomalyPanel";
import { MaintenanceList } from "@/components/vehicle/MaintenanceList";
import { HealthRing } from "@/components/ui/HealthRing";
import { healthColor } from "@/components/ui/SeverityBadge";

export default function VehicleDetailPage({ params }: { params: Promise<{ vin: string }> }) {
  const { vin }     = use(params);
  const { data, isLoading } = useVehicle(vin);
  const { status }  = useWebSocket(`vehicle/${vin}`);

  if (isLoading) {
    return <div className="grid gap-4"><div className="qnx-card h-32 animate-pulse" /></div>;
  }
  if (!data) {
    return <p className="text-qnx-critical">Vehicle {vin} not found.</p>;
  }

  const label = [data.oem, data.model].filter(Boolean).join(" ") || vin;
  const score = data.health_score;

  return (
    <div className="space-y-4">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 font-mono text-xs text-qnx-text-dim">
        <Link href="/" className="hover:text-qnx-amber transition-colors">FLEET</Link>
        <span>/</span>
        <span className="text-qnx-text">{vin}</span>
      </div>

      {/* Header card */}
      <div className="qnx-card flex flex-wrap items-center gap-6 p-5">
        <div className="relative">
          <HealthRing score={score} size={80} strokeWidth={6} />
          <span
            className="absolute inset-0 flex items-center justify-center num text-lg font-bold"
            style={{ color: healthColor(score) }}
          >
            {Math.round(score)}
          </span>
        </div>
        <div>
          <h1 className="text-xl font-bold text-qnx-text">{label}</h1>
          <p className="font-mono text-xs text-qnx-text-dim">{vin}</p>
          {data.year && <p className="font-mono text-xs text-qnx-muted">{data.year}</p>}
        </div>
        <div className="ml-auto flex items-center gap-4">
          <Link
            href={`/reports?vin=${vin}`}
            className="rounded-qnx border border-qnx-border px-3 py-1.5 font-mono text-xs text-qnx-text-dim
                       hover:border-qnx-amber hover:text-qnx-amber transition-colors"
          >
            AI REPORT
          </Link>
          <span className={`font-mono text-[10px] ${status === "connected" ? "text-qnx-healthy" : "text-qnx-muted"}`}>
            {status === "connected" ? "● LIVE" : "○ OFFLINE"}
          </span>
        </div>
      </div>

      {/* Signal chart */}
      <SignalChart vin={vin} />

      {/* Twin + anomalies + maintenance */}
      {data.twin_state && Object.keys(data.twin_state).length > 0 && (
        <TwinGrid twinState={data.twin_state} />
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <AnomalyPanel vin={vin} />
        <MaintenanceList vin={vin} />
      </div>
    </div>
  );
}
