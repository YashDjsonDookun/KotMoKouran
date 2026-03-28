"use client";

import { useQuery } from "@tanstack/react-query";
import { RefreshCw, Server } from "lucide-react";
import { fetchAppMeta } from "@/lib/api";
import { formatMauritiusDateTime } from "@/lib/outageTimes";
import { useClientMounted } from "@/lib/useClientMounted";

const API_HINT =
  typeof process !== "undefined" && process.env.NEXT_PUBLIC_API_URL
    ? process.env.NEXT_PUBLIC_API_URL
    : "http://localhost:8000";

function formatMetaInstant(iso: string | null | undefined): string {
  if (!iso) return "—";
  return formatMauritiusDateTime(iso) ?? iso;
}

export function DataStatusBar() {
  const mounted = useClientMounted();
  const { data, isLoading, isError, refetch, dataUpdatedAt } = useQuery({
    queryKey: ["app-meta"],
    queryFn: ({ signal }) => fetchAppMeta(signal),
    refetchInterval: 45_000,
    retry: 2,
  });

  const fetchAt = data?.last_source_fetch?.fetched_at ?? null;
  const pipe = data?.last_pipeline_run;
  const pipelineAt = pipe?.finished_at ?? pipe?.started_at ?? null;
  const nextAt = data?.next_data_check_estimate_utc ?? null;
  const fastMin = data?.scheduler.fast_poll_minutes ?? 5;
  const fetchOk = data?.last_source_fetch?.http_status === 200;
  const fetchErr = data?.last_source_fetch?.error_text;

  const loadingUi = !mounted || isLoading;

  return (
    <section
      className="mb-4 rounded-xl border border-amber-200/90 bg-amber-50/90 dark:border-amber-800/60 dark:bg-amber-950/40 text-left shadow-sm"
      aria-label="CEB data refresh status"
    >
      <div className="px-3 py-3 sm:px-4 sm:py-3.5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-amber-200/70 dark:border-amber-800/50 pb-2 mb-3">
          <h2 className="text-xs font-bold uppercase tracking-wider text-amber-950 dark:text-amber-100">
            When data was updated
          </h2>
          <span className="text-[10px] text-amber-900/70 dark:text-amber-200/70">
            Times in Mauritius (UTC+4)
          </span>
        </div>

        {loadingUi && (
          <p className="text-sm text-gray-700 dark:text-gray-300 py-1">
            Loading refresh times from the server…
          </p>
        )}

        {mounted && isError && (
          <div className="space-y-2 text-sm">
            <p className="text-red-700 dark:text-red-300 font-medium">
              Could not reach the API for refresh times.
            </p>
            <p className="text-xs text-gray-600 dark:text-gray-400 leading-relaxed">
              Check that the backend is running and that{" "}
              <code className="rounded bg-gray-200/80 dark:bg-gray-800 px-1 py-0.5 text-[11px]">
                NEXT_PUBLIC_API_URL
              </code>{" "}
              points to it (currently targeting{" "}
              <code className="rounded bg-gray-200/80 dark:bg-gray-800 px-1 py-0.5 text-[11px] break-all">
                {API_HINT}
              </code>
              ).
            </p>
            <button
              type="button"
              onClick={() => refetch()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-amber-700"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Retry
            </button>
          </div>
        )}

        {mounted && !isLoading && !isError && data && (
          <>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 sm:gap-4">
              <div className="min-w-0">
                <p className="text-[10px] font-semibold uppercase tracking-wide text-gray-600 dark:text-gray-400 mb-0.5">
                  Last CEB page fetch
                </p>
                <p className="text-sm font-semibold text-gray-900 dark:text-gray-100 leading-snug break-words">
                  {fetchAt ? formatMetaInstant(fetchAt) : "Not logged yet"}
                </p>
                {data.last_source_fetch != null && (
                  <p className="text-[11px] text-gray-600 dark:text-gray-400 mt-0.5">
                    {fetchOk ? "HTTP OK" : `HTTP ${data.last_source_fetch.http_status}`}
                    {fetchErr ? ` · ${fetchErr.slice(0, 100)}` : ""}
                  </p>
                )}
                {!fetchAt && (
                  <p className="text-[11px] text-amber-800/80 dark:text-amber-200/80 mt-1">
                    Run the pipeline once (admin or CLI) to record fetches.
                  </p>
                )}
              </div>

              <div className="min-w-0">
                <p className="text-[10px] font-semibold uppercase tracking-wide text-gray-600 dark:text-gray-400 mb-0.5">
                  Last full sync
                </p>
                <p className="text-sm font-semibold text-gray-900 dark:text-gray-100 leading-snug break-words">
                  {pipelineAt ? formatMetaInstant(pipelineAt) : "Not logged yet"}
                </p>
                {pipe && (
                  <p className="text-[11px] text-gray-600 dark:text-gray-400 mt-0.5">
                    {pipe.status}
                    {pipe.records_processed != null ? ` · ${pipe.records_processed} records` : ""}
                  </p>
                )}
              </div>

              <div className="min-w-0">
                <p className="text-[10px] font-semibold uppercase tracking-wide text-gray-600 dark:text-gray-400 mb-0.5">
                  Next check (estimate)
                </p>
                <p className="text-sm font-semibold text-gray-900 dark:text-gray-100 leading-snug break-words">
                  {nextAt ? formatMetaInstant(nextAt) : "—"}
                </p>
                <p className="text-[11px] text-gray-600 dark:text-gray-400 mt-0.5">
                  Fast poll about every {fastMin} min (actual time depends on the server scheduler).
                </p>
              </div>
            </div>

            <p className="mt-3 pt-2 border-t border-amber-200/60 dark:border-amber-800/40 text-[11px] text-gray-600 dark:text-gray-400 flex flex-wrap items-center gap-x-2 gap-y-1">
              <Server className="w-3.5 h-3.5 shrink-0 inline text-gray-500" aria-hidden />
              <span>
                Outages in database:{" "}
                <strong className="text-gray-800 dark:text-gray-200">
                  {data.outage_counts.active} active
                </strong>
                ,{" "}
                <strong className="text-gray-800 dark:text-gray-200">
                  {data.outage_counts.upcoming} upcoming
                </strong>
                ,{" "}
                <strong className="text-gray-800 dark:text-gray-200">
                  {data.outage_counts.cleared} cleared
                </strong>{" "}
                (all time).
              </span>
            </p>

            {dataUpdatedAt > 0 && (
              <p className="text-[10px] text-gray-500 dark:text-gray-500 mt-2">
                This box updated {formatMetaInstant(new Date(dataUpdatedAt).toISOString())}
              </p>
            )}

            <details className="mt-2 rounded-lg bg-white/40 dark:bg-black/20 px-2 py-1.5 text-[11px] text-gray-600 dark:text-gray-400">
              <summary className="cursor-pointer font-medium text-amber-900 dark:text-amber-200">
                Raw API path
              </summary>
              <p className="mt-1 font-mono text-[10px] break-all opacity-90">
                GET {API_HINT.replace(/\/$/, "")}/meta
              </p>
            </details>
          </>
        )}
      </div>
    </section>
  );
}
