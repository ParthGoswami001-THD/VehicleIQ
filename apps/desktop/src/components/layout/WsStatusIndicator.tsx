"use client";
import type { WsStatus } from "@/hooks/useWebSocket";

const CONFIG: Record<WsStatus, { label: string; dot: string }> = {
  connected:    { label: "LIVE",         dot: "bg-qnx-healthy animate-pulse" },
  connecting:   { label: "CONNECTING",   dot: "bg-qnx-advisory animate-pulse-amber" },
  disconnected: { label: "OFFLINE",      dot: "bg-qnx-text-dim" },
  error:        { label: "WS ERROR",     dot: "bg-qnx-critical" },
};

export function WsStatusIndicator({ status }: { status: WsStatus }) {
  const { label, dot } = CONFIG[status];
  return (
    <div className="flex items-center gap-1.5 font-mono text-xs text-qnx-text-dim">
      <span className={`h-2 w-2 rounded-full ${dot}`} />
      <span>{label}</span>
    </div>
  );
}
