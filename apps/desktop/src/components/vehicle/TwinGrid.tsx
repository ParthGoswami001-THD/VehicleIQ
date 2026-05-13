"use client";
import { HealthRing } from "@/components/ui/HealthRing";
import { SeverityBadge, healthColor } from "@/components/ui/SeverityBadge";
import type { TwinComponent } from "@/types";

export function TwinGrid({ twinState }: { twinState: Record<string, TwinComponent> }) {
  const components = Object.values(twinState);

  return (
    <div className="qnx-card p-4">
      <h2 className="mb-3 font-mono text-xs font-bold tracking-wider text-qnx-text-dim">
        DIGITAL TWIN
      </h2>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {components.map((comp) => (
          <div
            key={comp.name}
            className="flex flex-col items-center gap-2 rounded-qnx border border-qnx-border bg-qnx-surface p-3 text-center"
          >
            <div className="relative">
              <HealthRing score={comp.health_score} size={48} strokeWidth={4} />
              <span
                className="absolute inset-0 flex items-center justify-center num text-xs font-bold"
                style={{ color: healthColor(comp.health_score) }}
              >
                {Math.round(comp.health_score)}
              </span>
            </div>
            <p className="text-xs font-medium text-qnx-text leading-tight">{comp.name}</p>
            <SeverityBadge value={comp.status} />
          </div>
        ))}
      </div>
    </div>
  );
}
