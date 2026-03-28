/** CEB / national grid times are published for Mauritius. */
export const MAURITIUS_TZ = "Indian/Mauritius";

export function parseOutageIso(iso: string | null | undefined): Date | null {
  if (iso == null || typeof iso !== "string" || !iso.trim()) return null;
  const d = new Date(iso.trim());
  return Number.isNaN(d.getTime()) ? null : d;
}

/** e.g. Sat, 28 Mar 2026, 14:00 (24h, Mauritius) */
export function formatMauritiusDateTime(iso: string | null | undefined): string | null {
  const d = parseOutageIso(iso);
  if (!d) return null;
  return new Intl.DateTimeFormat("en-MU", {
    timeZone: MAURITIUS_TZ,
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(d);
}

/** Rough duration since start (for live “ongoing” line). Only use after mount on the client. */
export function formatElapsedSinceStart(startIso: string | null | undefined, nowMs: number): string | null {
  const start = parseOutageIso(startIso);
  if (!start) return null;
  const ms = Math.max(0, nowMs - start.getTime());
  const totalMin = Math.floor(ms / 60_000);
  const h = Math.floor(totalMin / 60);
  const m = totalMin % 60;
  if (h >= 72) {
    const d = Math.floor(h / 24);
    const rh = h % 24;
    return `${d}d ${rh}h`;
  }
  if (h > 0) return `${h}h ${m}m`;
  if (m < 1) return "< 1 min";
  return `${m} min`;
}

/** Human-readable duration from milliseconds (always positive). */
export function formatMsAsDuration(ms: number): string {
  const totalMin = Math.max(0, Math.ceil(ms / 60_000));
  const h = Math.floor(totalMin / 60);
  const m = totalMin % 60;
  if (h >= 72) {
    const d = Math.floor(h / 24);
    const rh = h % 24;
    return `${d}d ${rh}h`;
  }
  if (h > 0) return `${h}h ${m}m`;
  if (m < 1) return "< 1 min";
  return `${m} min`;
}

/** e.g. "in 2h 15m" when target is after now; otherwise null. */
export function formatTimeRemainingUntil(
  iso: string | null | undefined,
  nowMs: number
): string | null {
  const t = parseOutageIso(iso);
  if (!t) return null;
  const ms = t.getTime() - nowMs;
  if (ms <= 0) return null;
  return `in ${formatMsAsDuration(ms)}`;
}

/** e.g. "45 min ago" when target is before now. */
export function formatTimeAgo(iso: string | null | undefined, nowMs: number): string | null {
  const t = parseOutageIso(iso);
  if (!t) return null;
  const ms = nowMs - t.getTime();
  if (ms <= 0) return null;
  return `${formatMsAsDuration(ms)} ago`;
}
