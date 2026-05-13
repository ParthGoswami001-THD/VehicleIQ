import type { Metadata } from "next";
import { MaintenanceCalendar } from "@/components/maintenance/MaintenanceCalendar";

export const metadata: Metadata = { title: "Maintenance" };

export default function MaintenancePage() {
  return (
    <>
      <div className="mb-6 flex items-baseline gap-3">
        <h1 className="font-mono text-xl font-bold tracking-wider text-qnx-text">MAINTENANCE</h1>
        <span className="font-mono text-xs text-qnx-text-dim">— RUL PREDICTIONS</span>
      </div>
      <MaintenanceCalendar />
    </>
  );
}
