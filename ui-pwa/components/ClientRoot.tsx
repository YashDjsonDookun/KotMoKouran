"use client";

import { useSyncExternalStore, type ReactNode } from "react";

const emptySubscribe = () => () => {};

/**
 * Renders a stable placeholder on the server and during hydration, then mounts real
 * children only in the browser after hydration completes. Prevents hydration mismatches
 * from client-only data (queries, Date.now, Intl, nav state) without per-page guards.
 */
export function ClientRoot({ children }: { children: ReactNode }) {
  const mounted = useSyncExternalStore(
    emptySubscribe,
    () => true,
    () => false
  );

  if (!mounted) {
    return (
      <div
        className="min-h-[50vh] w-full max-w-2xl mx-auto rounded-xl bg-gray-100 dark:bg-gray-900/80 animate-pulse"
        aria-busy="true"
        aria-label="Loading application"
      />
    );
  }

  return <>{children}</>;
}
