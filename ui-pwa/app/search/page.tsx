"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { AddressSearch } from "@/components/AddressSearch";
import { OutageCard } from "@/components/OutageCard";
import { matchAddress } from "@/lib/api";
import type { OutageEvent, AddressMatch } from "@/lib/api";

export default function SearchPage() {
  const [results, setResults] = useState<{
    matches: AddressMatch[];
    outages: OutageEvent[];
  } | null>(null);

  const mutation = useMutation({
    mutationFn: (query: string) =>
      matchAddress({ full_address_raw: query }),
    onSuccess: (data) => setResults(data),
  });

  return (
    <div className="space-y-6">
      <header className="py-2">
        <h1 className="text-xl font-bold">Search</h1>
        <p className="text-sm text-gray-500">
          Check if there is a power outage near your address (works as a guest—no sign-in required).
        </p>
      </header>

      <AddressSearch
        onSearch={(q) => mutation.mutate(q)}
        isLoading={mutation.isPending}
        placeholder="Street name, locality, or full address (accents optional)…"
      />

      {mutation.isPending && (
        <p className="text-center text-sm text-gray-400">Searching...</p>
      )}

      {mutation.isError && (
        <p className="text-center text-sm text-red-500">
          Search failed. Please try again.
        </p>
      )}

      {results && (
        <div className="space-y-4">
          {results.outages.length === 0 ? (
            <div className="text-center py-8">
              <p className="text-lg font-medium text-green-600">All Clear</p>
              <p className="text-sm text-gray-500">
                No outages found matching your address
              </p>
            </div>
          ) : (
            <>
              <p className="text-sm text-gray-500">
                Found {results.outages.length} matching outage
                {results.outages.length !== 1 ? "s" : ""}
              </p>
              {results.outages.map((outage) => {
                const match = results.matches.find(
                  (m) => m.event_id === outage.event_id
                );
                return (
                  <OutageCard
                    key={outage.event_id}
                    outage={outage}
                    showConfidence={match?.match_confidence}
                  />
                );
              })}
            </>
          )}
        </div>
      )}
    </div>
  );
}
