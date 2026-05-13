"use client";
import { useState } from "react";
import Link from "next/link";
import { useMaintenance } from "@/hooks/useMaintenance";
import { SeverityBadge } from "@/components/ui/SeverityBadge";
import type { Urgency } from "@/types";

const URGENCIES: Array<Urgency | "all"> = ["all", "critical", "high", "medium", "low"];

function rulBar(days: number | undefined): { width: string; color: string } {
  if (!days || days <= 0)  return { width: "100%", color: "#FF3D3D" };
  if (days <= 7)           return { width: "85%",  color: "#FF3D3D" };
  if (days <= 30)          return { width: "60%",  color: "#FF8C00" };
  if (days <= 90)          return { width: "35%",  color: "#FFD600" };
  return                          { width: "15%",  color: "#00E676" };
}

export function MaintenanceCalendar() {
  const [filter, setFilter] = useState<Urgency | "all">("all");
  const { data, isLoading } = useMaintenance();

  const records = (data ?? [])
    .filter((r) => filter === "all" || r.urgency === filter)
    .sort((a, b) => (a.rul_days ?? 9999) - (b.rul_days ?? 9999));

  return (
    <section className="space-y-4">
      {/* Filter */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-mono text-xs text-qnx-text-dim">URGENCY</span>
        {URGENCIES.map((u) => (
          <button key={u} onClick={() => setFilter(u)}
            className={`
              rounded-qnx border px-3 py-1 font-mono text-xs tracking-wider transition-colors
              ${filter === u
                ? "border-qnx-amber bg-qnx-amber/10 text-qnx-amber"
                : "border-qnx-border text-qnx-text-dim hover:border-qnx-amber/40 hover:text-qnx-text"}
            `}
          >
            {u.toUpperCase()}
          </button>
        ))}
        <span className="ml-auto num text-xs text-qnx-text-dim">{records.length} items</span>
      </div>

      {isLoading && (
        <div className="space-y-2">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="qnx-card h-16 animate-pulse" />
          ))}
        </div>
      )}

      {!isLoading && records.length === 0 && (
        <div className="qnx-card p-12 text-center">
          <p className="font-mono text-qnx-healthy">✓ NO MAINTENANCE REQUIRED</p>
        </div>
      )}

      <div className="space-y-2">
        {records.map((r) => {
          const bar = rulBar(r.rul_days);
          return (
            <div key={r.id} className="qnx-card p-4 space-y-2">
              <div className="flex flex-wrap items-center gap-3">
                <SeverityBadge value={r.urgency} />
                <span className="font-semibold text-sm text-qnx-text">{r.component}</span>
                <Link
                  href={`/vehicle/${r.vin}`}
                  className="font-mono text-xs text-qnx-cyan hover:text-qnx-amber transition-colors"
                >
                  {r.vin}
                </Link>
                <span className="ml-auto num text-sm font-bold" style={{ color: bar.color }}>
                  {r.rul_days === 0 ? "OVERDUE" : r.rul_days != null ? `${r.rul_days} days` : "N/A"}
                </span>
              </div>

              {/* RUL progress bar */}
              <div className="h-1 w-full rounded-full bg-qnx-border overflow-hidden">
                <div
                  className="h-full rounded-full transition-all"
                  style={{ width: bar.width, backgroundColor: bar.color }}
                />
              </div>

              {r.basis && (
                <p className="text-xs text-qnx-text-dim">{r.basis}</p>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
