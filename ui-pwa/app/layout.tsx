import type { Metadata, Viewport } from "next";
import "./globals.css";
import { BottomNav } from "@/components/BottomNav";
import { Providers } from "@/components/Providers";
import { OfflineBanner } from "@/components/OfflineBanner";
import { ClientRoot } from "@/components/ClientRoot";
import { AuthSessionStrip } from "@/components/AuthSessionStrip";
import { DataStatusBar } from "@/components/DataStatusBar";

export const metadata: Metadata = {
  title: "KotMoKouran",
  description: "Real-time power outage monitoring for Mauritius",
  manifest: "/manifest.json",
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "KotMoKouran",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
  themeColor: "#f59e0b",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <link rel="apple-touch-icon" href="/icons/icon-192.png" />
        <script
          dangerouslySetInnerHTML={{
            __html: `
(function () {
  if (!("serviceWorker" in navigator)) return;
  var h = location.hostname;
  var isLocal = h === "localhost" || h === "127.0.0.1" || h === "[::1]";
  if (isLocal) {
    navigator.serviceWorker.getRegistrations().then(function (regs) {
      regs.forEach(function (r) { r.unregister(); });
    });
    if (typeof caches !== "undefined" && caches.keys) {
      caches.keys().then(function (keys) {
        keys.forEach(function (k) { caches.delete(k); });
      });
    }
    return;
  }
  window.addEventListener("load", function () {
    navigator.serviceWorker.register("/sw.js");
  });
})();
            `,
          }}
        />
      </head>
      <body className="min-h-screen pb-24">
        <Providers>
          <ClientRoot>
            <OfflineBanner />
            <main className="container mx-auto px-4 py-4 max-w-2xl">
              <AuthSessionStrip />
              <DataStatusBar />
              {children}
            </main>
            <footer className="container mx-auto max-w-2xl px-4 pb-2 text-center text-[11px] text-gray-400 dark:text-gray-500 leading-relaxed">
              Data from CEB public outage listings. KotMoKouran is not affiliated with the
              Central Electricity Board. Times use Mauritius (UTC+4) where labelled.
            </footer>
            <BottomNav />
          </ClientRoot>
        </Providers>
      </body>
    </html>
  );
}
