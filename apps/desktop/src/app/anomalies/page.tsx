import type { Metadata } from "next";
import { AnomalyFeed } from "@/components/anomaly/AnomalyFeed";

export const metadata: Metadata = { title: "Anomalies" };

export default function AnomaliesPage() {
  return (
    <>
      <div className="mb-6 flex items-baseline gap-3">
        <h1 className="font-mono text-xl font-bold tracking-wider text-qnx-text">ANOMALY FEED</h1>
        <span className="font-mono text-xs text-qnx-text-dim">— REAL-TIME</span>
      </div>
      <AnomalyFeed />
    </>
  );
}
