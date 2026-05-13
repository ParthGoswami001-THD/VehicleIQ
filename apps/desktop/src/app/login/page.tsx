"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { signInWithGoogle } from "@/lib/firebase";
import { useAuth } from "@/components/auth/AuthProvider";

export default function LoginPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [signing, setSigning] = useState(false);
  const [error,   setError]   = useState("");

  useEffect(() => {
    if (!loading && user) router.replace("/");
  }, [user, loading, router]);

  async function handleGoogleSignIn() {
    setSigning(true);
    setError("");
    try {
      await signInWithGoogle();
      router.replace("/");
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Sign-in failed");
      setSigning(false);
    }
  }

  return (
    <div className="flex h-screen flex-col items-center justify-center bg-qnx-bg bg-qnx-grid bg-qnx-grid-size">
      {/* Logo */}
      <div className="mb-10 flex items-center gap-3">
        <span className="font-mono text-2xl font-bold tracking-[0.3em] text-qnx-amber">VEHICLE</span>
        <span className="h-8 w-px bg-qnx-border" />
        <span className="font-mono text-2xl font-bold tracking-[0.3em] text-qnx-text-dim">IQ</span>
      </div>

      {/* Card */}
      <div className="w-full max-w-sm rounded-qnx border border-qnx-border bg-qnx-card p-8 shadow-qnx-card">
        <h1 className="mb-1 font-mono text-sm font-bold tracking-widest text-qnx-text">
          FLEET ACCESS
        </h1>
        <p className="mb-8 font-mono text-xs text-qnx-text-dim">
          Sign in to access the VehicleIQ dashboard
        </p>

        <button
          onClick={handleGoogleSignIn}
          disabled={signing || loading}
          className="flex w-full items-center justify-center gap-3 rounded-qnx border border-qnx-amber
                     bg-qnx-amber/10 px-4 py-3 font-mono text-sm font-bold text-qnx-amber
                     transition-all hover:bg-qnx-amber/20 hover:shadow-qnx-amber
                     disabled:cursor-not-allowed disabled:opacity-50"
        >
          {signing ? (
            <>
              <div className="h-4 w-4 animate-spin rounded-full border-2 border-qnx-amber border-t-transparent" />
              SIGNING IN…
            </>
          ) : (
            <>
              {/* Google G icon */}
              <svg width="18" height="18" viewBox="0 0 24 24">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
              </svg>
              CONTINUE WITH GOOGLE
            </>
          )}
        </button>

        {error && (
          <p className="mt-4 rounded-qnx bg-qnx-critical/10 px-3 py-2 font-mono text-xs text-qnx-critical border border-qnx-critical/30">
            {error}
          </p>
        )}
      </div>

      <p className="mt-8 font-mono text-[10px] text-qnx-muted">
        VehicleIQ v1.0.0 · Universal SDV Health Platform
      </p>
    </div>
  );
}
