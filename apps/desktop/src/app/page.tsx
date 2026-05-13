import type { Metadata } from "next";
import { FleetGrid } from "@/components/fleet/FleetGrid";

export const metadata: Metadata = { title: "Fleet Overview" };

export default function FleetPage() {
  return (
    <>
      <div className="mb-6 flex items-baseline gap-3">
        <h1 className="font-mono text-xl font-bold tracking-wider text-qnx-text">
          FLEET OVERVIEW
        </h1>
        <span className="font-mono text-xs text-qnx-text-dim">
          — LIVE TELEMETRY
        </span>
      </div>
      <FleetGrid />
    </>
  );
}
