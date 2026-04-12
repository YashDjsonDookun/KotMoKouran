"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ChevronRight, History, Plus, Trash2, MapPin } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import {
  fetchSavedAddresses,
  createAddress,
  deleteAddress,
  patchMe,
} from "@/lib/api";
import { DISTRICTS } from "@/lib/districts";

export default function SavedPage() {
  const { session, profile, refreshProfile } = useAuth();
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({ label: "", full_address_raw: "", district: "", locality: "", street: "" });
  const [districtDraft, setDistrictDraft] = useState<string[]>([]);

  useEffect(() => {
    if (profile?.preferred_districts) {
      setDistrictDraft(profile.preferred_districts);
    }
  }, [profile?.preferred_districts]);

  const { data: addresses, isLoading } = useQuery({
    queryKey: ["addresses"],
    queryFn: fetchSavedAddresses,
    enabled: !!session,
  });

  const addMutation = useMutation({
    mutationFn: createAddress,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["addresses"] });
      setShowForm(false);
      setFormData({ label: "", full_address_raw: "", district: "", locality: "", street: "" });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteAddress,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["addresses"] }),
  });

  const saveDistrictsMutation = useMutation({
    mutationFn: () => patchMe({ preferred_districts: districtDraft }),
    onSuccess: () => {
      void refreshProfile();
    },
  });

  const toggleDistrict = (d: string) => {
    setDistrictDraft((prev) => {
      if (prev.includes(d)) return prev.filter((x) => x !== d);
      if (prev.length >= 5) return prev;
      return [...prev, d];
    });
  };

  const districtsDirty =
    JSON.stringify([...(profile?.preferred_districts ?? [])].sort()) !==
    JSON.stringify([...districtDraft].sort());

  if (!session) {
    return (
      <div className="space-y-4 py-6 text-center">
        <h1 className="text-xl font-bold">Saved Addresses</h1>
        <p className="text-sm text-gray-500 max-w-sm mx-auto leading-relaxed">
          Saved locations are tied to your account. Guests can still view all outages from{" "}
          <strong className="text-gray-600 dark:text-gray-300">Home</strong>,{" "}
          <strong className="text-gray-600 dark:text-gray-300">Search</strong>, or{" "}
          <strong className="text-gray-600 dark:text-gray-300">Explorer</strong>.
        </p>
        <div className="flex flex-wrap justify-center gap-2">
          <Link
            href="/login"
            className="inline-block rounded-lg border border-gray-300 dark:border-gray-600 px-4 py-2 text-sm font-medium"
          >
            Log in
          </Link>
          <Link
            href="/register"
            className="inline-block rounded-lg bg-brand-500 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600"
          >
            Sign up
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-gray-200 dark:border-gray-800 p-4 space-y-3">
        <div>
          <h2 className="text-sm font-semibold text-gray-800 dark:text-gray-200">My districts</h2>
          <p className="text-xs text-gray-500 mt-0.5">
            Pick up to five — Home and Explorer prioritize them when you are signed in.
          </p>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {DISTRICTS.map((d) => {
            const on = districtDraft.includes(d);
            return (
              <button
                key={d}
                type="button"
                onClick={() => toggleDistrict(d)}
                className={`px-2.5 py-1 rounded-full text-xs font-medium transition-colors ${
                  on
                    ? "bg-brand-500 text-white"
                    : "bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-700"
                }`}
              >
                {d}
              </button>
            );
          })}
        </div>
        <button
          type="button"
          disabled={!districtsDirty || saveDistrictsMutation.isPending}
          onClick={() => saveDistrictsMutation.mutate()}
          className="text-xs font-medium px-3 py-1.5 rounded-lg bg-gray-900 text-white dark:bg-gray-100 dark:text-gray-900 disabled:opacity-40"
        >
          {saveDistrictsMutation.isPending ? "Saving…" : "Save districts"}
        </button>
        {saveDistrictsMutation.isError && (
          <p className="text-xs text-red-600">Could not save preferences.</p>
        )}
      </section>

      <header className="flex items-center justify-between py-2">
        <div>
          <h1 className="text-xl font-bold">Saved Addresses</h1>
          <p className="text-sm text-gray-500">Manage your monitored locations</p>
          <p className="text-[11px] text-gray-400 dark:text-gray-500 mt-1 max-w-md leading-relaxed">
            Only your account can see or edit these addresses over the API. Use a strong password and
            HTTPS in production so your home or other sensitive places stay private.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowForm(!showForm)}
          className="p-2 rounded-lg bg-brand-500 text-white hover:bg-brand-600 transition-colors"
        >
          <Plus className="w-5 h-5" />
        </button>
      </header>

      {showForm && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addMutation.mutate(formData);
          }}
          className="space-y-3 p-4 rounded-xl border border-gray-200 dark:border-gray-800"
        >
          <input type="text" placeholder="Label (e.g. Home, Office)" value={formData.label} onChange={(e) => setFormData({ ...formData, label: e.target.value })} className="w-full px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-sm" />
          <input type="text" placeholder="Full address" value={formData.full_address_raw} onChange={(e) => setFormData({ ...formData, full_address_raw: e.target.value })} className="w-full px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-sm" required />
          <div className="grid grid-cols-2 gap-3">
            <input type="text" placeholder="District" value={formData.district} onChange={(e) => setFormData({ ...formData, district: e.target.value })} className="w-full px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-sm" />
            <input type="text" placeholder="Locality" value={formData.locality} onChange={(e) => setFormData({ ...formData, locality: e.target.value })} className="w-full px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-sm" />
          </div>
          <button type="submit" disabled={addMutation.isPending} className="w-full py-2 rounded-lg bg-brand-500 text-white text-sm font-medium hover:bg-brand-600 disabled:opacity-50">
            {addMutation.isPending ? "Saving..." : "Save Address"}
          </button>
        </form>
      )}

      {isLoading ? (
        <p className="text-sm text-gray-400 text-center py-6">Loading...</p>
      ) : addresses && addresses.length > 0 ? (
        <div className="space-y-3">
          {addresses.map((addr) => (
            <div
              key={addr.address_id}
              className="flex items-stretch gap-1 p-4 rounded-xl border border-gray-200 dark:border-gray-800"
            >
              <Link
                href={`/saved/${encodeURIComponent(addr.address_id)}`}
                className="flex flex-1 items-center gap-3 min-w-0 text-left group"
              >
                <MapPin className="w-5 h-5 text-brand-500 flex-shrink-0" />
                <div className="min-w-0 flex-1">
                  <p className="font-medium text-sm group-hover:text-brand-600 transition-colors">
                    {addr.label || "Unnamed"}
                  </p>
                  <p className="text-xs text-gray-500 truncate">{addr.full_address_raw}</p>
                  <p className="text-[11px] text-brand-500 mt-1 flex items-center gap-0.5">
                    <History className="w-3 h-3" />
                    Outage history
                    <ChevronRight className="w-3 h-3 opacity-60" />
                  </p>
                </div>
              </Link>
              <button
                type="button"
                aria-label="Delete address"
                onClick={() => deleteMutation.mutate(addr.address_id)}
                className="p-2 self-center text-gray-400 hover:text-red-500 transition-colors"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      ) : (
        <p className="text-sm text-gray-400 text-center py-8">
          No saved addresses yet. Tap + to add one.
        </p>
      )}
    </div>
  );
}
