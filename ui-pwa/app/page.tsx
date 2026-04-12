"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { Zap, Clock, AlertTriangle, RefreshCw, CheckCircle } from "lucide-react";
import {
  fetchActiveOutages,
  fetchUpcomingOutages,
  fetchRecentClearedOutages,
} from "@/lib/api";
import type { OutageEvent } from "@/lib/api";
import { OutageCard } from "@/components/OutageCard";
import { useAuth } from "@/components/AuthProvider";
import { useClientMounted } from "@/lib/useClientMounted";

function preferDistrictsFirst<T extends { district?: string }>(
  items: T[] | undefined,
  preferred: string[]
): T[] {
  if (!items?.length || !preferred.length) return items ?? [];
  const pref = new Set(preferred);
  return [...items].sort((a, b) => {
    const pa = pref.has(a.district || "") ? 0 : 1;
    const pb = pref.has(b.district || "") ? 0 : 1;
    if (pa !== pb) return pa - pb;
    return (a.district || "").localeCompare(b.district || "");
  });
}

export default function HomePage() {
  const mounted = useClientMounted();
  const { profile } = useAuth();
  const preferred = profile?.preferred_districts ?? [];

  const {
    data: active,
    isLoading: loadingActive,
    isError: errorActive,
    refetch: refetchActive,
  } = useQuery({
    queryKey: ["outages", "active"],
    queryFn: ({ signal }) => fetchActiveOutages(signal),
    refetchInterval: 60_000,
  });

  const {
    data: upcoming,
    isLoading: loadingUpcoming,
    isError: errorUpcoming,
    refetch: refetchUpcoming,
  } = useQuery({
    queryKey: ["outages", "upcoming"],
    queryFn: ({ signal }) => fetchUpcomingOutages(signal),
    refetchInterval: 60_000,
  });

  const {
    data: clearedRecent,
    isLoading: loadingCleared,
    isError: errorCleared,
    refetch: refetchCleared,
  } = useQuery({
    queryKey: ["outages", "cleared", "recent", 48],
    queryFn: ({ signal }) => fetchRecentClearedOutages(48, signal),
    refetchInterval: 120_000,
  });

  const loadingActiveUi = !mounted || loadingActive;
  const loadingUpcomingUi = !mounted || loadingUpcoming;
  const loadingClearedUi = !mounted || loadingCleared;

  const activeSorted = useMemo(
    () => preferDistrictsFirst(active, preferred),
    [active, preferred]
  );
  const upcomingSorted = useMemo(
    () => preferDistrictsFirst(upcoming, preferred),
    [upcoming, preferred]
  );
  const clearedSorted = useMemo(
    () => preferDistrictsFirst(clearedRecent, preferred),
    [clearedRecent, preferred]
  );

  return (
    <div className="space-y-6">
      <header className="text-center py-4">
        <h1 className="text-2xl font-bold text-brand-600">KotMoKouran</h1>
        <p className="text-sm text-gray-500 dark:text-gray-400">
          Power outage monitoring for Mauritius
        </p>
        <p className="text-[11px] text-gray-400 dark:text-gray-500 mt-1">
          Viewing outages here is open to everyone—sign in only if you want saved places and alerts.
          {preferred.length > 0 ? (
            <span className="block mt-0.5 text-brand-600 dark:text-brand-400">
              Showing your districts first (edit on Saved).
            </span>
          ) : null}
        </p>
        <p className="text-xs text-gray-400 dark:text-gray-500 max-w-md mx-auto mt-2 leading-relaxed">
          The <strong className="text-gray-600 dark:text-gray-400">When data was updated</strong>{" "}
          box above shows the last CEB fetch, last full sync, and the next check estimate.
          Each card highlights <strong className="text-gray-600 dark:text-gray-400">cut</strong>{" "}
          and <strong className="text-gray-600 dark:text-gray-400">back</strong> times (Mauritius,
          UTC+4). “CEB wording” is copied from the official listing.
        </p>
      </header>

      <div className="grid grid-cols-3 gap-2 sm:gap-4">
        <div className="bg-red-50 dark:bg-red-950 rounded-xl p-3 sm:p-4 text-center">
          <Zap className="w-7 h-7 sm:w-8 sm:h-8 mx-auto text-red-500 mb-1" />
          <p className="text-xl sm:text-2xl font-bold text-red-600">
            {loadingActiveUi ? "…" : errorActive ? "!" : (active?.length ?? 0)}
          </p>
          <p className="text-[10px] sm:text-xs text-red-500 leading-tight">Active</p>
        </div>
        <div className="bg-amber-50 dark:bg-amber-950 rounded-xl p-3 sm:p-4 text-center">
          <Clock className="w-7 h-7 sm:w-8 sm:h-8 mx-auto text-amber-500 mb-1" />
          <p className="text-xl sm:text-2xl font-bold text-amber-600">
            {loadingUpcomingUi ? "…" : errorUpcoming ? "!" : (upcoming?.length ?? 0)}
          </p>
          <p className="text-[10px] sm:text-xs text-amber-500 leading-tight">Upcoming</p>
        </div>
        <div className="bg-emerald-50 dark:bg-emerald-950 rounded-xl p-3 sm:p-4 text-center">
          <CheckCircle className="w-7 h-7 sm:w-8 sm:h-8 mx-auto text-emerald-600 mb-1" />
          <p className="text-xl sm:text-2xl font-bold text-emerald-700 dark:text-emerald-400">
            {loadingClearedUi ? "…" : errorCleared ? "!" : (clearedRecent?.length ?? 0)}
          </p>
          <p className="text-[10px] sm:text-xs text-emerald-600 dark:text-emerald-400 leading-tight">
            Cleared (48h)
          </p>
        </div>
      </div>

      <section>
        <h2 className="text-lg font-semibold mb-3 flex items-center gap-2">
          <Zap className="w-5 h-5 text-red-500" />
          Active Outages
        </h2>
        {errorActive ? (
          <div className="text-center py-6">
            <AlertTriangle className="w-8 h-8 mx-auto text-red-400 mb-2" />
            <p className="text-sm text-gray-500 mb-2">Failed to load active outages</p>
            <button onClick={() => refetchActive()} className="text-sm text-brand-500 flex items-center gap-1 mx-auto">
              <RefreshCw className="w-4 h-4" /> Retry
            </button>
          </div>
        ) : loadingActiveUi ? (
          <p className="text-gray-400 text-sm">Loading...</p>
        ) : activeSorted.length > 0 ? (
          <div className="space-y-3">
            {activeSorted.map((outage: OutageEvent) => (
              <OutageCard key={outage.event_id} outage={outage} />
            ))}
          </div>
        ) : (
          <p className="text-gray-400 text-sm text-center py-6">
            No active outages right now
          </p>
        )}
      </section>

      <section>
        <h2 className="text-lg font-semibold mb-3 flex items-center gap-2">
          <Clock className="w-5 h-5 text-amber-500" />
          Upcoming Outages
        </h2>
        {errorUpcoming ? (
          <div className="text-center py-6">
            <AlertTriangle className="w-8 h-8 mx-auto text-amber-400 mb-2" />
            <p className="text-sm text-gray-500 mb-2">Failed to load upcoming outages</p>
            <button onClick={() => refetchUpcoming()} className="text-sm text-brand-500 flex items-center gap-1 mx-auto">
              <RefreshCw className="w-4 h-4" /> Retry
            </button>
          </div>
        ) : loadingUpcomingUi ? (
          <p className="text-gray-400 text-sm">Loading...</p>
        ) : upcomingSorted.length > 0 ? (
          <div className="space-y-3">
            {upcomingSorted.slice(0, 5).map((outage: OutageEvent) => (
              <OutageCard key={outage.event_id} outage={outage} />
            ))}
          </div>
        ) : (
          <p className="text-gray-400 text-sm text-center py-6">
            No upcoming outages scheduled
          </p>
        )}
      </section>

      <section>
        <h2 className="text-lg font-semibold mb-1 flex items-center gap-2">
          <CheckCircle className="w-5 h-5 text-emerald-600" />
          Recently cleared
        </h2>
        <p className="text-xs text-gray-500 mb-3">
          Outages that ended in the last 48 hours — useful to see if your area was affected.
        </p>
        {errorCleared ? (
          <div className="text-center py-4">
            <p className="text-sm text-gray-500 mb-2">Failed to load cleared outages</p>
            <button
              type="button"
              onClick={() => refetchCleared()}
              className="text-sm text-brand-500"
            >
              Retry
            </button>
          </div>
        ) : loadingClearedUi ? (
          <p className="text-gray-400 text-sm">Loading…</p>
        ) : clearedSorted.length > 0 ? (
          <div className="space-y-3">
            {clearedSorted.slice(0, 8).map((outage: OutageEvent) => (
              <OutageCard key={outage.event_id} outage={outage} />
            ))}
          </div>
        ) : (
          <p className="text-gray-400 text-sm text-center py-6">
            No outages cleared in the last 48 hours
          </p>
        )}
      </section>
    </div>
  );
}
