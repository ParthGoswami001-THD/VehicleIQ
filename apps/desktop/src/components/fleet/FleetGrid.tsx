"use client";
import { useState } from "react";
import { useFleet } from "@/hooks/useFleet";
import { useWebSocket } from "@/hooks/useWebSocket";
import { VehicleCard } from "./VehicleCard";
import type { Severity } from "@/types";

const FILTERS: Array<{ label: string; value: Severity | "all" }> = [
  { label: "ALL",      value: "all" },
  { label: "CRITICAL", value: "critical" },
  { label: "WARNING",  value: "warning" },
  { label: "ADVISORY", value: "advisory" },
  { label: "HEALTHY",  value: "normal" },
];

export function FleetGrid() {
  const { data, isLoading, error } = useFleet();
  const { status }  = useWebSocket("fleet");
  const [filter, setFilter] = useState<Severity | "all">("all");

  const vehicles = (data ?? []).filter((v) => {
    if (filter === "all")    return true;
    if (filter === "normal") return v.open_anomaly_count === 0;
    return v.severity_max === filter;
  });

  return (
    <section>
      {/* Filter bar */}
      <div className="mb-6 flex flex-wrap items-center gap-2">
        <span className="font-mono text-xs text-qnx-text-dim mr-2">FILTER</span>
        {FILTERS.map(({ label, value }) => (
          <button
            key={value}
            onClick={() => setFilter(value)}
            className={`
              rounded-qnx border px-3 py-1 font-mono text-xs tracking-wider transition-all
              ${filter === value
                ? "border-qnx-amber bg-qnx-amber/10 text-qnx-amber"
                : "border-qnx-border text-qnx-text-dim hover:border-qnx-amber/40 hover:text-qnx-text"}
            `}
          >
            {label}
          </button>
        ))}
        <div className="ml-auto num text-xs text-qnx-text-dim">
          {vehicles.length} / {data?.length ?? 0} vehicles
        </div>
      </div>

      {isLoading && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="qnx-card h-36 animate-pulse" />
          ))}
        </div>
      )}

      {error && (
        <div className="qnx-card p-6 text-center text-qnx-critical">
          Failed to load fleet — {(error as Error).message}
        </div>
      )}

      {!isLoading && !error && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {vehicles.map((v) => <VehicleCard key={v.vin} vehicle={v} />)}
          {vehicles.length === 0 && (
            <p className="col-span-full text-center text-qnx-text-dim">No vehicles match the filter.</p>
          )}
        </div>
      )}
    </section>
  );
}
