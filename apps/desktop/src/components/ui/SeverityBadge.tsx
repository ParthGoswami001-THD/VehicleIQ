import type { Severity, Urgency } from "@/types";

const CLASSES: Record<string, string> = {
  critical: "bg-qnx-critical/15 text-qnx-critical border-qnx-critical/30",
  warning:  "bg-qnx-warning/15  text-qnx-warning  border-qnx-warning/30",
  advisory: "bg-qnx-advisory/15 text-qnx-advisory border-qnx-advisory/30",
  high:     "bg-qnx-warning/15  text-qnx-warning  border-qnx-warning/30",
  medium:   "bg-qnx-advisory/15 text-qnx-advisory border-qnx-advisory/30",
  low:      "bg-qnx-healthy/10  text-qnx-healthy  border-qnx-healthy/20",
  normal:   "bg-qnx-healthy/10  text-qnx-healthy  border-qnx-healthy/20",
  healthy:  "bg-qnx-healthy/10  text-qnx-healthy  border-qnx-healthy/20",
};

export function SeverityBadge({ value }: { value: Severity | Urgency | string }) {
  const cls = CLASSES[value?.toLowerCase()] ?? CLASSES.normal;
  return (
    <span className={`inline-flex items-center rounded px-1.5 py-0.5 font-mono text-[10px] font-medium border ${cls}`}>
      {value?.toUpperCase()}
    </span>
  );
}

export function healthColor(score: number): string {
  if (score >= 85) return "#00E676";
  if (score >= 65) return "#FFD600";
  if (score >= 40) return "#FF8C00";
  return "#FF3D3D";
}

export function severityHex(s?: string | null): string {
  switch (s?.toLowerCase()) {
    case "critical": return "#FF3D3D";
    case "warning":  return "#FF8C00";
    case "advisory": return "#FFD600";
    default:         return "#00E676";
  }
}
