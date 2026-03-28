"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2, MapPin } from "lucide-react";
import { fetchSavedAddresses, createAddress, deleteAddress } from "@/lib/api";

export default function SavedPage() {
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({ label: "", full_address_raw: "", district: "", locality: "", street: "" });

  const { data: addresses, isLoading } = useQuery({
    queryKey: ["addresses"],
    queryFn: fetchSavedAddresses,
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

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between py-2">
        <div>
          <h1 className="text-xl font-bold">Saved Addresses</h1>
          <p className="text-sm text-gray-500">Manage your monitored locations</p>
        </div>
        <button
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
            <div key={addr.address_id} className="flex items-center justify-between p-4 rounded-xl border border-gray-200 dark:border-gray-800">
              <div className="flex items-center gap-3">
                <MapPin className="w-5 h-5 text-brand-500 flex-shrink-0" />
                <div>
                  <p className="font-medium text-sm">{addr.label || "Unnamed"}</p>
                  <p className="text-xs text-gray-500">{addr.full_address_raw}</p>
                </div>
              </div>
              <button onClick={() => deleteMutation.mutate(addr.address_id)} className="p-2 text-gray-400 hover:text-red-500 transition-colors">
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
