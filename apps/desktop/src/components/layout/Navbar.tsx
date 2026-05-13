"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { WsStatusIndicator } from "./WsStatusIndicator";
import { useWebSocket } from "@/hooks/useWebSocket";
import { useAuth } from "@/components/auth/AuthProvider";
import { signOutUser } from "@/lib/firebase";

const NAV = [
  { href: "/",            label: "FLEET" },
  { href: "/anomalies",   label: "ANOMALIES" },
  { href: "/maintenance", label: "MAINTENANCE" },
  { href: "/reports",     label: "REPORTS" },
];

export function Navbar() {
  const path      = usePathname();
  const { user }  = useAuth();
  const { status } = useWebSocket("fleet");

  return (
    <header className="sticky top-0 z-50 border-b border-qnx-border bg-qnx-surface/90 backdrop-blur">
      <div className="mx-auto flex h-12 max-w-screen-2xl items-center gap-6 px-6">
        {/* Wordmark */}
        <Link href="/" className="flex items-center gap-2">
          <span className="font-mono text-xs font-bold tracking-[0.2em] text-qnx-amber">VEHICLE</span>
          <span className="h-3 w-px bg-qnx-border" />
          <span className="font-mono text-xs font-bold tracking-[0.2em] text-qnx-text-dim">IQ</span>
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

        {/* Right: WS indicator + signed-in user */}
        <div className="flex items-center gap-4">
          <WsStatusIndicator status={status} />
          {user && (
            <div className="flex items-center gap-3">
              {user.photoURL && (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={user.photoURL} alt="" className="h-6 w-6 rounded-full border border-qnx-border" />
              )}
              <span className="hidden font-mono text-[10px] text-qnx-text-dim sm:block max-w-[160px] truncate">
                {user.email}
              </span>
              <button
                onClick={() => signOutUser()}
                className="rounded-qnx border border-qnx-border px-2 py-0.5 font-mono text-[10px]
                           text-qnx-text-dim hover:border-qnx-critical hover:text-qnx-critical transition-colors"
              >
                SIGN OUT
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
