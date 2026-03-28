"use client";

import { useSyncExternalStore } from "react";
import { WifiOff } from "lucide-react";

function subscribe(cb: () => void) {
  window.addEventListener("online", cb);
  window.addEventListener("offline", cb);
  return () => {
    window.removeEventListener("online", cb);
    window.removeEventListener("offline", cb);
  };
}

function getSnapshot() {
  return navigator.onLine;
}

function getServerSnapshot() {
  return true;
}

export function OfflineBanner() {
  const online = useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);

  if (online) return null;

  return (
    <div role="alert" className="bg-yellow-500 text-yellow-900 text-center text-xs py-1.5 px-3 flex items-center justify-center gap-1.5">
      <WifiOff className="w-3.5 h-3.5" />
      <span>You are offline. Data may be stale.</span>
    </div>
  );
}
