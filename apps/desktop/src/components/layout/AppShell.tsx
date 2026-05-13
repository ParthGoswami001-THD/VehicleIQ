"use client";
import { usePathname } from "next/navigation";
import { Navbar } from "./Navbar";
import { AuthGuard } from "@/components/auth/AuthGuard";

const PUBLIC_ROUTES = ["/login"];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isPublic = PUBLIC_ROUTES.includes(pathname);

  if (isPublic) {
    // Login page renders without navbar or auth guard
    return <>{children}</>;
  }

  return (
    <AuthGuard>
      <Navbar />
      <main className="mx-auto max-w-screen-2xl px-6 py-6">{children}</main>
    </AuthGuard>
  );
}
