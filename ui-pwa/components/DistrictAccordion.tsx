"use client";

import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";
import type { OutageEvent } from "@/lib/api";
import { OutageCard } from "./OutageCard";

interface DistrictAccordionProps {
  district: string;
  outages: OutageEvent[];
  defaultOpen?: boolean;
}

export function DistrictAccordion({
  district,
  outages,
  defaultOpen = false,
}: DistrictAccordionProps) {
  const [open, setOpen] = useState(defaultOpen);
  const activeCount = outages.filter((o) => o.status === "active").length;

  return (
    <div className="border border-gray-200 dark:border-gray-800 rounded-xl overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between min-h-[48px] px-4 py-3 hover:bg-gray-50 dark:hover:bg-gray-900 transition-colors touch-manipulation text-left"
      >
        <div className="flex items-center gap-3">
          {open ? (
            <ChevronDown className="w-4 h-4 text-gray-400" />
          ) : (
            <ChevronRight className="w-4 h-4 text-gray-400" />
          )}
          <span className="font-medium">{district}</span>
        </div>
        <div className="flex items-center gap-2">
          {activeCount > 0 && (
            <span className="text-xs bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300 px-2 py-0.5 rounded-full">
              {activeCount} active
            </span>
          )}
          <span className="text-xs text-gray-400">{outages.length} total</span>
        </div>
      </button>
      {open && (
        <div className="px-4 pb-4 space-y-3">
          {outages.length === 0 ? (
            <p className="text-sm text-gray-400 text-center py-3">
              No outages in this district
            </p>
          ) : (
            outages.map((outage) => (
              <OutageCard key={outage.event_id} outage={outage} />
            ))
          )}
        </div>
      )}
    </div>
  );
}
