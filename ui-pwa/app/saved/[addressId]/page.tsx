"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, History } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import { fetchAddressHistory } from "@/lib/api";
import { formatMauritiusDateTime } from "@/lib/outageTimes";

export default function SavedAddressHistoryPage() {
  const params = useParams();
  const addressId = typeof params.addressId === "string" ? params.addressId : "";
  const { session } = useAuth();

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["address-history", addressId],
    queryFn: () => fetchAddressHistory(addressId),
    enabled: !!session && Boolean(addressId),
  });

  if (!session) {
    return (
      <div className="space-y-4 py-6 text-center">
        <p className="text-sm text-gray-500">Log in to view address history.</p>
        <Link href="/login" className="text-sm text-brand-600 font-medium">
          Log in
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <Link
        href="/saved"
        className="inline-flex items-center gap-1.5 text-sm text-brand-600 hover:text-brand-700"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to saved
      </Link>

      {isError && (
        <p className="text-sm text-red-600">
          Could not load history.{" "}
          <button type="button" className="underline" onClick={() => refetch()}>
            Retry
          </button>
        </p>
      )}

      {isLoading && <p className="text-sm text-gray-400">Loading…</p>}

      {data && (
        <>
          <header>
            <h1 className="text-lg font-bold flex items-center gap-2">
              <History className="w-5 h-5 text-brand-500" />
              Outage history
            </h1>
            <p className="text-sm text-gray-600 dark:text-gray-300 mt-1">
              {data.address.label || "Saved address"}
            </p>
            <p className="text-xs text-gray-500 mt-0.5">{data.address.full_address_raw}</p>
          </header>

          {data.entries.length === 0 ? (
            <p className="text-sm text-gray-400 text-center py-8">
              No matching outages yet. After the next sync, events that match this address will
              appear here.
            </p>
          ) : (
            <ul className="space-y-3">
              {data.entries.map((e) => (
                <li
                  key={e.event_id}
                  className="rounded-xl border border-gray-200 dark:border-gray-800 p-3 text-sm"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <Link
                      href={`/outage/${encodeURIComponent(e.event_id)}`}
                      className="font-medium text-brand-600 hover:text-brand-700"
                    >
                      {e.district}
                      {e.locality ? ` · ${e.locality}` : ""}
                    </Link>
                    <span
                      className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                        e.is_currently_relevant
                          ? "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-200"
                          : "bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400"
                      }`}
                    >
                      {e.status}
                      {e.is_currently_relevant ? " · match" : ""}
                    </span>
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    Last matched:{" "}
                    {e.last_matched_at
                      ? formatMauritiusDateTime(e.last_matched_at) ?? e.last_matched_at
                      : "—"}
                  </p>
                  {e.start_time && (
                    <p className="text-xs text-gray-400 mt-0.5">
                      Scheduled: {formatMauritiusDateTime(e.start_time) ?? e.start_time}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}
