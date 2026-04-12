"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, Bell, BellOff, History, FileText } from "lucide-react";
import { addWatch, fetchOutageDetail, fetchWatches, removeWatch } from "@/lib/api";
import { OutageCard } from "@/components/OutageCard";
import { useAuth } from "@/components/AuthProvider";
import { formatMauritiusDateTime } from "@/lib/outageTimes";

export default function OutageDetailPage() {
  const params = useParams();
  const eventId = typeof params.eventId === "string" ? params.eventId : "";
  const { session } = useAuth();
  const queryClient = useQueryClient();

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["outage", eventId],
    queryFn: ({ signal }) => fetchOutageDetail(eventId, signal),
    enabled: Boolean(eventId),
  });

  const { data: watches } = useQuery({
    queryKey: ["watches"],
    queryFn: fetchWatches,
    enabled: !!session,
  });

  const watching = watches?.some((w) => w.event_id === eventId) ?? false;

  const watchMut = useMutation({
    mutationFn: async () => {
      if (watching) await removeWatch(eventId);
      else await addWatch(eventId);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["watches"] });
    },
  });

  return (
    <div className="space-y-6">
      <Link
        href="/"
        className="inline-flex items-center gap-1.5 text-sm text-brand-600 hover:text-brand-700"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to home
      </Link>

      {isError && (
        <p className="text-sm text-red-600">
          Could not load this outage.{" "}
          <button type="button" className="underline" onClick={() => refetch()}>
            Retry
          </button>
        </p>
      )}

      {isLoading && (
        <p className="text-sm text-gray-400">Loading outage…</p>
      )}

      {data?.event && (
        <>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex-1 min-w-0">
              <OutageCard outage={data.event} linkToDetail={false} />
            </div>
            {session ? (
              <button
                type="button"
                disabled={watchMut.isPending}
                onClick={() => watchMut.mutate()}
                className={`shrink-0 inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border transition-colors ${
                  watching
                    ? "border-brand-500 bg-brand-50 text-brand-800 dark:bg-brand-950 dark:text-brand-200"
                    : "border-gray-200 dark:border-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-900"
                }`}
              >
                {watching ? (
                  <>
                    <BellOff className="w-4 h-4" />
                    Unwatch
                  </>
                ) : (
                  <>
                    <Bell className="w-4 h-4" />
                    Watch updates
                  </>
                )}
              </button>
            ) : null}
          </div>
          {session && (
            <p className="text-[11px] text-gray-500 -mt-1 mb-1">
              When SMTP is enabled on the server, we email your account about updates to this outage
              (shared cooldown with subscription alerts).
            </p>
          )}
          {data.event.cleared_at && (
            <p className="text-xs text-gray-500">
              <span className="font-medium">Cleared (Mauritius time): </span>
              {formatMauritiusDateTime(data.event.cleared_at) ?? data.event.cleared_at}
            </p>
          )}
          {data.event.description_raw && (
            <section className="rounded-xl border border-gray-200 dark:border-gray-800 p-4">
              <h2 className="text-sm font-semibold flex items-center gap-2 mb-2">
                <FileText className="w-4 h-4 text-gray-400" />
                Description
              </h2>
              <p className="text-sm text-gray-600 dark:text-gray-300 whitespace-pre-wrap">
                {data.event.description_raw}
              </p>
            </section>
          )}

          <section className="rounded-xl border border-gray-200 dark:border-gray-800 p-4">
            <h2 className="text-sm font-semibold flex items-center gap-2 mb-3">
              <History className="w-4 h-4 text-gray-400" />
              Change history
              <span className="text-xs font-normal text-gray-400">
                ({data.versions.length} snapshot{data.versions.length === 1 ? "" : "s"})
              </span>
            </h2>
            {data.versions.length === 0 ? (
              <p className="text-sm text-gray-400">No version history stored yet.</p>
            ) : (
              <ul className="space-y-3">
                {data.versions.map((v) => (
                  <li
                    key={v.version_id}
                    className="text-sm border-l-2 border-brand-200 dark:border-brand-800 pl-3"
                  >
                    <p className="font-medium text-gray-800 dark:text-gray-200">
                      {formatMauritiusDateTime(v.seen_at) ?? v.seen_at}
                    </p>
                    {v.changed_fields && (
                      <p className="text-xs text-gray-500 mt-0.5">
                        Updated: {v.changed_fields}
                      </p>
                    )}
                    {v.raw_reference_path && (
                      <p className="text-xs text-gray-400 mt-0.5 font-mono truncate">
                        {v.raw_reference_path}
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </div>
  );
}
