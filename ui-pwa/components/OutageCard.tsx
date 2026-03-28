"use client";

import { useEffect, useId, useState, type ReactNode } from "react";
import Link from "next/link";
import {
  MapPin,
  CalendarClock,
  Hourglass,
  Zap,
  ChevronRight,
  ChevronDown,
  ChevronUp,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { OutageEvent } from "@/lib/api";
import {
  formatElapsedSinceStart,
  formatMauritiusDateTime,
  formatTimeAgo,
  formatTimeRemainingUntil,
} from "@/lib/outageTimes";

interface OutageCardProps {
  outage: OutageEvent;
  showConfidence?: number;
  /** When true (default), the card links to the outage detail page. */
  linkToDetail?: boolean;
}

export function OutageCard({
  outage,
  showConfidence,
  linkToDetail = true,
}: OutageCardProps) {
  const detailsId = useId();
  const isActive = outage.status === "active";
  const isUpcoming = outage.status === "upcoming";
  const isCleared = outage.status === "cleared";

  const [expanded, setExpanded] = useState(!linkToDetail);

  const startLabel = formatMauritiusDateTime(outage.start_time);
  const endLabel = formatMauritiusDateTime(outage.end_time_expected);

  const [elapsed, setElapsed] = useState<string | null>(null);
  const [nowMs, setNowMs] = useState<number | null>(null);

  useEffect(() => {
    const tick = () => {
      const n = Date.now();
      setNowMs(n);
      if (isActive && outage.start_time) {
        setElapsed(formatElapsedSinceStart(outage.start_time, n));
      } else {
        setElapsed(null);
      }
    };
    tick();
    const id = setInterval(tick, 60_000);
    return () => clearInterval(id);
  }, [isActive, outage.start_time]);

  const now = nowMs ?? 0;
  const untilStart =
    nowMs != null && isUpcoming
      ? formatTimeRemainingUntil(outage.start_time, now)
      : null;
  const untilEnd =
    nowMs != null && (isActive || isUpcoming)
      ? formatTimeRemainingUntil(outage.end_time_expected, now)
      : null;
  const lastSeenAgo =
    nowMs != null ? formatTimeAgo(outage.last_seen_at, now) : null;
  const firstSeenAgo =
    nowMs != null ? formatTimeAgo(outage.first_seen_at, now) : null;

  const startHeading = isUpcoming ? "Scheduled start" : "Power cut started";
  const endHeading = isUpcoming ? "Scheduled end (expected)" : "Expected power back";

  const cutAtAGlance =
    startLabel ||
    (outage.display_time && String(outage.display_time).trim()) ||
    null;
  const backAtAGlance = endLabel;

  const shellClass = cn(
    "rounded-xl border p-3 sm:p-4 transition-shadow",
    isCleared &&
      "border-gray-200 bg-gray-50 dark:border-gray-700 dark:bg-gray-900/40",
    isActive &&
      "border-red-200 bg-red-50 dark:border-red-900 dark:bg-red-950",
    isUpcoming &&
      "border-amber-200 bg-amber-50 dark:border-amber-900 dark:bg-amber-950"
  );

  const cutBackBoxClass = cn(
    "rounded-lg border px-3 py-2.5 space-y-1.5",
    isCleared && "border-gray-200/90 bg-white/80 dark:border-gray-600 dark:bg-gray-800/40",
    isActive && "border-red-200/90 bg-white/90 dark:border-red-900/50 dark:bg-red-950/30",
    isUpcoming && "border-amber-200/90 bg-white/90 dark:border-amber-900/50 dark:bg-amber-950/30"
  );

  const showDetails = expanded || !linkToDetail;

  const oneLineContext: ReactNode = (() => {
    if (showDetails) return null;
    if (isActive && elapsed) {
      return (
        <p className="text-xs font-medium text-red-700 dark:text-red-300 flex items-center gap-1">
          <Zap className="w-3.5 h-3.5 shrink-0" aria-hidden />
          Ongoing · ~{elapsed}
        </p>
      );
    }
    if (untilStart) {
      return (
        <p className="text-xs font-medium text-amber-800 dark:text-amber-200">
          Starts in {untilStart}
        </p>
      );
    }
    if (untilEnd) {
      return (
        <p className="text-xs text-gray-600 dark:text-gray-400">
          Restoration in ~{untilEnd}
        </p>
      );
    }
    return null;
  })();

  return (
    <article className={shellClass} aria-labelledby={`${detailsId}-title`}>
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className="min-w-0 flex-1" id={`${detailsId}-title`}>
          <span
            className={cn(
              "inline-block px-2 py-0.5 rounded-full text-xs font-medium capitalize",
              isCleared &&
                "bg-gray-200 text-gray-700 dark:bg-gray-700 dark:text-gray-200",
              isActive &&
                "bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300",
              isUpcoming &&
                "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200"
            )}
          >
            {outage.status}
          </span>
          <span className="ml-2 text-xs text-gray-500">{outage.district}</span>
          {outage.outage_type && (
            <span className="ml-2 text-xs text-gray-400 capitalize">
              · {outage.outage_type.replace(/_/g, " ")}
            </span>
          )}
        </div>
        <div className="flex items-center gap-1 shrink-0">
          {showConfidence !== undefined && (
            <span className="text-xs font-mono text-gray-500 tabular-nums">
              {Math.round(showConfidence * 100)}%
            </span>
          )}
          {linkToDetail && (
            <Link
              href={`/outage/${encodeURIComponent(outage.event_id)}`}
              className={cn(
                "inline-flex items-center justify-center min-h-[44px] min-w-[44px] -mr-1 rounded-lg",
                "text-brand-600 dark:text-brand-400 hover:bg-black/5 dark:hover:bg-white/10",
                "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 dark:focus-visible:ring-offset-gray-900"
              )}
              aria-label={`Open full outage page: ${outage.locality}, ${outage.district}`}
              onClick={(e) => e.stopPropagation()}
            >
              <ChevronRight className="w-5 h-5" aria-hidden />
            </Link>
          )}
        </div>
      </div>

      <div className="flex items-center gap-1.5 text-sm font-medium mb-2">
        <MapPin className="w-4 h-4 text-gray-400 shrink-0" aria-hidden />
        <span className="min-w-0">{outage.locality || "—"}</span>
      </div>

      <div className={cutBackBoxClass}>
        <p className="text-[10px] font-bold uppercase tracking-wide text-gray-500 dark:text-gray-400">
          Power cut & restoration (Mauritius time)
        </p>
        <div className="space-y-1">
          <p className="text-sm sm:text-[15px] font-semibold text-gray-900 dark:text-gray-100 leading-snug">
            <span className="text-gray-500 dark:text-gray-400 font-medium text-xs uppercase tracking-wide mr-1.5">
              Cut
            </span>
            {cutAtAGlance ?? "Not specified by CEB"}
          </p>
          <p className="text-sm sm:text-[15px] font-semibold text-gray-900 dark:text-gray-100 leading-snug">
            <span className="text-gray-500 dark:text-gray-400 font-medium text-xs uppercase tracking-wide mr-1.5">
              Back
            </span>
            {backAtAGlance ?? "Not specified"}
          </p>
        </div>
        {oneLineContext && (
          <div className="pt-1.5 mt-1 border-t border-black/5 dark:border-white/10">
            {oneLineContext}
          </div>
        )}
      </div>

      {linkToDetail && (
        <button
          type="button"
          className={cn(
            "w-full flex items-center justify-center gap-2 mt-3 py-3 px-2 -mx-0.5 rounded-xl text-sm font-semibold touch-manipulation",
            "text-gray-800 dark:text-gray-100 bg-black/[0.04] dark:bg-white/[0.06]",
            "active:scale-[0.99] border border-gray-200/80 dark:border-gray-600/60",
            "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 dark:focus-visible:ring-offset-gray-900"
          )}
          aria-expanded={expanded}
          aria-controls={detailsId}
          onClick={() => setExpanded((v) => !v)}
        >
          {expanded ? (
            <>
              Fewer details
              <ChevronUp className="w-4 h-4 shrink-0" aria-hidden />
            </>
          ) : (
            <>
              More details
              <ChevronDown className="w-4 h-4 shrink-0" aria-hidden />
            </>
          )}
        </button>
      )}

      {showDetails && (
        <div
          id={detailsId}
          className="space-y-3 mt-3 pt-1 border-t border-gray-200/70 dark:border-gray-700/80"
          role="region"
          aria-label="Extended outage information"
        >
          <div
            className={cn(
              "rounded-lg p-3 space-y-2 text-sm",
              isCleared && "bg-white/70 dark:bg-gray-800/50",
              isActive && "bg-white/70 dark:bg-red-950/40",
              isUpcoming && "bg-white/70 dark:bg-amber-950/40"
            )}
          >
            <p className="text-xs font-semibold uppercase tracking-wide text-gray-500 flex items-center gap-1.5">
              <CalendarClock className="w-3.5 h-3.5 shrink-0" aria-hidden />
              Schedule (Mauritius time)
            </p>
            <dl className="grid grid-cols-[minmax(0,auto)_minmax(0,1fr)] gap-x-2 gap-y-1.5 text-xs sm:text-sm">
              <dt className="text-gray-500 shrink-0">{startHeading}</dt>
              <dd className="text-right font-medium text-gray-900 dark:text-gray-100 min-w-0">
                {startLabel ?? (outage.display_time ? "See CEB note below" : "Not specified")}
              </dd>
              <dt className="text-gray-500 shrink-0 flex items-center gap-1 min-w-0">
                <Hourglass className="w-3 h-3 opacity-70 shrink-0" aria-hidden />
                {endHeading}
              </dt>
              <dd className="text-right font-medium text-gray-900 dark:text-gray-100 min-w-0">
                {endLabel ?? "Not specified by CEB"}
              </dd>
              {isActive && elapsed && (
                <>
                  <dt className="text-gray-500 flex items-center gap-1 pt-1 border-t border-gray-200/80 dark:border-gray-600/50 col-span-1">
                    <Zap className="w-3 h-3 text-red-500 shrink-0" aria-hidden />
                    Ongoing
                  </dt>
                  <dd className="text-right font-medium text-red-700 dark:text-red-300 pt-1 border-t border-gray-200/80 dark:border-gray-600/50 min-w-0">
                    ~{elapsed} so far
                  </dd>
                </>
              )}
              {untilStart && (
                <>
                  <dt className="text-gray-500 pt-1 border-t border-gray-200/80 dark:border-gray-600/50">
                    Power cut starts
                  </dt>
                  <dd className="text-right font-medium text-amber-800 dark:text-amber-200 pt-1 border-t border-gray-200/80 dark:border-gray-600/50">
                    {untilStart}
                  </dd>
                </>
              )}
              {untilEnd && (
                <>
                  <dt className="text-gray-500 pt-1 border-t border-dashed border-gray-200/80 dark:border-gray-600/50">
                    Expected restoration
                  </dt>
                  <dd className="text-right font-medium text-gray-900 dark:text-gray-100 pt-1 border-t border-dashed border-gray-200/80 dark:border-gray-600/50">
                    {untilEnd}
                  </dd>
                </>
              )}
            </dl>
          </div>

          {outage.display_time && (
            <p className="text-xs text-gray-500 dark:text-gray-400 pl-0.5">
              <span className="font-medium text-gray-600 dark:text-gray-300">CEB wording: </span>
              {outage.display_time}
            </p>
          )}

          {outage.street_normalized && (
            <p className="text-xs text-gray-600 dark:text-gray-400 border-t border-gray-200/60 dark:border-gray-700 pt-2">
              <span className="font-medium text-gray-700 dark:text-gray-300">Streets / area: </span>
              {outage.street_normalized}
            </p>
          )}

          {(outage.last_seen_at ||
            outage.first_seen_at ||
            (isCleared && outage.cleared_at)) && (
            <div className="pt-2 border-t border-gray-200/50 dark:border-gray-700/80 space-y-1 text-[11px] text-gray-600 dark:text-gray-500">
              <p className="text-[10px] font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
                Listing in this app
              </p>
              {outage.last_seen_at && (
                <p>
                  <span className="font-medium text-gray-700 dark:text-gray-300">
                    Last matched to CEB data:{" "}
                  </span>
                  {formatMauritiusDateTime(outage.last_seen_at) ?? outage.last_seen_at}
                  {lastSeenAgo ? (
                    <span className="text-gray-500 dark:text-gray-500"> ({lastSeenAgo})</span>
                  ) : null}
                </p>
              )}
              {outage.first_seen_at && (
                <p>
                  <span className="font-medium text-gray-700 dark:text-gray-300">
                    First seen here:{" "}
                  </span>
                  {formatMauritiusDateTime(outage.first_seen_at) ?? outage.first_seen_at}
                  {firstSeenAgo ? (
                    <span className="text-gray-500 dark:text-gray-500"> ({firstSeenAgo})</span>
                  ) : null}
                </p>
              )}
              {isCleared && outage.cleared_at && (
                <p>
                  <span className="font-medium text-gray-700 dark:text-gray-300">
                    Cleared (Mauritius time):{" "}
                  </span>
                  {formatMauritiusDateTime(outage.cleared_at) ?? outage.cleared_at}
                </p>
              )}
            </div>
          )}
        </div>
      )}
    </article>
  );
}
