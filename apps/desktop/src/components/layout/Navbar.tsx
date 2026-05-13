"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { WsStatusIndicator } from "./WsStatusIndicator";
import { useWebSocket } from "@/hooks/useWebSocket";

const NAV = [
  { href: "/",            label: "FLEET" },
  { href: "/anomalies",   label: "ANOMALIES" },
  { href: "/maintenance", label: "MAINTENANCE" },
  { href: "/reports",     label: "REPORTS" },
];

export function Navbar() {
  const path   = usePathname();
  const { status } = useWebSocket("fleet");

  return (
    <header className="sticky top-0 z-50 border-b border-qnx-border bg-qnx-surface/90 backdrop-blur">
      <div className="mx-auto flex h-12 max-w-screen-2xl items-center gap-6 px-6">
        {/* Wordmark */}
        <Link href="/" className="flex items-center gap-2">
          <span className="font-mono text-xs font-bold tracking-[0.2em] text-qnx-amber">
            VEHICLE
          </span>
          <span className="h-3 w-px bg-qnx-border" />
          <span className="font-mono text-xs font-bold tracking-[0.2em] text-qnx-text-dim">
            IQ
          </span>
        </Link>

        {/* Navigation */}
        <nav className="flex flex-1 items-center gap-1">
          {NAV.map(({ href, label }) => {
            const active = href === "/" ? path === "/" : path.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                className={`
                  rounded-qnx px-3 py-1 font-mono text-xs tracking-wider transition-colors
                  ${active
                    ? "bg-qnx-amber/10 text-qnx-amber"
                    : "text-qnx-text-dim hover:text-qnx-text hover:bg-qnx-card"}
                `}
              >
                {label}
              </Link>
            );
          })}
        </nav>

        {/* WS status */}
        <WsStatusIndicator status={status} />
      </div>
    </header>
  );
}
