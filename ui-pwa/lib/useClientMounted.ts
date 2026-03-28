"use client";

import { useSyncExternalStore } from "react";

const emptySubscribe = () => () => {};

/**
 * false on the server and during hydration; true after the client has committed.
 * Use so query-driven text (isLoading, counts) matches SSR and first paint.
 */
export function useClientMounted(): boolean {
  return useSyncExternalStore(emptySubscribe, () => true, () => false);
}
