import type { Metadata, Viewport } from "next";
import { QueryProvider } from "@/components/ui/QueryProvider";
import { Navbar } from "@/components/layout/Navbar";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "VehicleIQ", template: "%s | VehicleIQ" },
  description: "Universal SDV Health Platform — Fleet Manager Dashboard",
  manifest: "/manifest.json",
};

export const viewport: Viewport = {
  themeColor: "#FF6D00",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>
        <QueryProvider>
          <Navbar />
          <main className="mx-auto max-w-screen-2xl px-6 py-6">{children}</main>
        </QueryProvider>
      </body>
    </html>
  );
}
