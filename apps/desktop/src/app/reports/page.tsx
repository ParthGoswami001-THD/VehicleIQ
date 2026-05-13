"use client";
import { useState, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { useFleet } from "@/hooks/useFleet";
import { ReportView } from "@/components/reports/ReportView";

function ReportsPageInner() {
  const params          = useSearchParams();
  const { data: fleet } = useFleet();
  const [vin, setVin]   = useState(params.get("vin") ?? "");

  return (
    <>
      <div className="mb-6 flex flex-wrap items-baseline gap-4">
        <h1 className="font-mono text-xl font-bold tracking-wider text-qnx-text">REPORTS</h1>
        <select
          value={vin}
          onChange={(e) => setVin(e.target.value)}
          className="rounded-qnx border border-qnx-border bg-qnx-surface px-3 py-1.5 font-mono text-xs
                     text-qnx-text focus:outline-none focus:ring-1 focus:ring-qnx-amber"
        >
          <option value="">— Select vehicle —</option>
          {(fleet ?? []).map((v) => (
            <option key={v.vin} value={v.vin}>
              {[v.oem, v.model].filter(Boolean).join(" ") || v.vin} ({v.vin})
            </option>
          ))}
        </select>
      </div>

      <ReportView vin={vin} />
    </>
  );
}

export default function ReportsPage() {
  return (
    <Suspense>
      <ReportsPageInner />
    </Suspense>
  );
}
