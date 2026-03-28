"use client";

import { useState, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { searchOutages } from "@/lib/api";
import { DistrictAccordion } from "@/components/DistrictAccordion";
import type { OutageEvent } from "@/lib/api";

const DISTRICTS = [
  "Black River", "Flacq", "Grand Port", "Moka",
  "Pamplemousses", "Plaines Wilhems", "Port Louis",
  "Riviere du Rempart", "Savanne", "Rodrigues",
];

export default function ExplorerPage() {
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const { data: outages, isLoading } = useQuery({
    queryKey: ["outages", "all"],
    queryFn: () => searchOutages({}),
    refetchInterval: 60_000,
  });

  const filtered = useMemo(() => {
    if (!outages) return [];
    if (statusFilter === "all") return outages;
    return outages.filter((o: OutageEvent) => o.status === statusFilter);
  }, [outages, statusFilter]);

  const grouped = useMemo(() => {
    const map: Record<string, OutageEvent[]> = {};
    for (const d of DISTRICTS) map[d] = [];
    for (const o of filtered) {
      const key = o.district || "Unknown";
      if (!map[key]) map[key] = [];
      map[key].push(o);
    }
    return map;
  }, [filtered]);

  return (
    <div className="space-y-6">
      <header className="py-2">
        <h1 className="text-xl font-bold">Outage Explorer</h1>
        <p className="text-sm text-gray-500">Browse outages by district</p>
        <p className="text-xs text-gray-400 mt-1">
          Each card shows cut/back times at a glance; use <strong className="font-medium text-gray-500">More details</strong> for the full schedule, CEB wording, and streets. The arrow opens the full page.
        </p>
      </header>

      <div className="flex gap-2">
        {["all", "active", "upcoming", "cleared"].map((s) => (
          <button
            key={s}
            onClick={() => setStatusFilter(s)}
            className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors ${
              statusFilter === s
                ? "bg-brand-500 text-white"
                : "bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400 hover:bg-gray-200"
            }`}
          >
            {s.charAt(0).toUpperCase() + s.slice(1)}
          </button>
        ))}
      </div>

      {isLoading ? (
        <p className="text-sm text-gray-400 text-center py-8">Loading outages...</p>
      ) : (
        <div className="space-y-3">
          {DISTRICTS.map((district) => (
            <DistrictAccordion
              key={district}
              district={district}
              outages={grouped[district] || []}
              defaultOpen={(grouped[district] || []).some(
                (o) => o.status === "active"
              )}
            />
          ))}
        </div>
      )}
    </div>
  );
}
