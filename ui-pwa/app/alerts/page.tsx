"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { Bell, Mail, Send, Globe, Plus, Power, PowerOff } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import {
  fetchSubscriptions,
  fetchAlertHistory,
  fetchSavedAddresses,
  createSubscription,
  updateSubscriptionEnabled,
} from "@/lib/api";
import { formatMauritiusDateTime } from "@/lib/outageTimes";
import type { CreateSubscriptionPayload } from "@/lib/api";
import { useState } from "react";

const channelIcons: Record<string, typeof Mail> = {
  email: Mail,
  telegram: Send,
  webhook: Globe,
};

export default function AlertsPage() {
  const { session } = useAuth();
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<{
    address_id: string;
    channel: CreateSubscriptionPayload["channel"];
    recipient: string;
  }>({ address_id: "", channel: "email", recipient: "" });

  const { data: subs, isLoading: loadingSubs } = useQuery({
    queryKey: ["subscriptions"],
    queryFn: fetchSubscriptions,
    enabled: !!session,
  });

  const { data: addresses, isLoading: loadingAddr } = useQuery({
    queryKey: ["addresses"],
    queryFn: fetchSavedAddresses,
    enabled: !!session,
  });

  const { data: history, isLoading: loadingHistory } = useQuery({
    queryKey: ["alert-history"],
    queryFn: fetchAlertHistory,
  });

  const createMut = useMutation({
    mutationFn: createSubscription,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
      setShowForm(false);
      setForm({ address_id: "", channel: "email", recipient: "" });
    },
  });

  const toggleMut = useMutation({
    mutationFn: ({ id, enabled }: { id: string; enabled: boolean }) =>
      updateSubscriptionEnabled(id, enabled),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["subscriptions"] }),
  });

  const activeAddresses =
    addresses?.filter((a) => a.active !== false) ?? [];

  if (!session) {
    return (
      <div className="space-y-4 py-6 text-center">
        <h1 className="text-xl font-bold">Alerts</h1>
        <p className="text-sm text-gray-500 max-w-sm mx-auto leading-relaxed">
          Subscriptions use your saved addresses and require an account. Anyone can browse outages without
          signing in—use <strong className="text-gray-600 dark:text-gray-300">Home</strong>,{" "}
          <strong className="text-gray-600 dark:text-gray-300">Search</strong>, or{" "}
          <strong className="text-gray-600 dark:text-gray-300">Explorer</strong>. (Telegram support is planned.)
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
      <header className="py-2">
        <h1 className="text-xl font-bold">Alerts</h1>
        <p className="text-sm text-gray-500">
          Subscribe to outage alerts for a saved address (email or webhook; Telegram later).
        </p>
      </header>

      <section>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Bell className="w-5 h-5 text-brand-500" />
            Subscriptions
          </h2>
          <button
            type="button"
            onClick={() => setShowForm((s) => !s)}
            className="flex items-center gap-1 text-sm font-medium text-brand-600 hover:text-brand-700"
          >
            <Plus className="w-4 h-4" />
            {showForm ? "Cancel" : "Add"}
          </button>
        </div>

        {showForm && (
          <form
            className="mb-4 p-4 rounded-xl border border-gray-200 dark:border-gray-800 space-y-3 bg-gray-50/80 dark:bg-gray-900/40"
            onSubmit={(e) => {
              e.preventDefault();
              if (!form.address_id || !form.recipient.trim()) return;
              createMut.mutate({
                address_id: form.address_id,
                channel: form.channel,
                recipient: form.recipient.trim(),
              });
            }}
          >
            <p className="text-xs text-gray-500">
              Pick a saved address, then choose how we should notify you.
            </p>
            {loadingAddr ? (
              <p className="text-sm text-gray-400">Loading addresses…</p>
            ) : activeAddresses.length === 0 ? (
              <p className="text-sm text-amber-700 dark:text-amber-300">
                Save an address first on the{" "}
                <Link href="/saved" className="underline font-medium">
                  Saved
                </Link>{" "}
                tab.
              </p>
            ) : (
              <>
                <label className="block text-xs font-medium text-gray-600 dark:text-gray-400">
                  Address
                  <select
                    required
                    className="mt-1 w-full px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-sm"
                    value={form.address_id}
                    onChange={(e) =>
                      setForm((f) => ({ ...f, address_id: e.target.value }))
                    }
                  >
                    <option value="">Select…</option>
                    {activeAddresses.map((a) => (
                      <option key={a.address_id} value={a.address_id}>
                        {a.label || "Unnamed"} — {a.full_address_raw}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="block text-xs font-medium text-gray-600 dark:text-gray-400">
                  Channel
                  <select
                    className="mt-1 w-full px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-sm"
                    value={form.channel}
                    onChange={(e) =>
                      setForm((f) => ({
                        ...f,
                        channel: e.target.value as CreateSubscriptionPayload["channel"],
                      }))
                    }
                  >
                    <option value="email">Email</option>
                    <option value="telegram">Telegram (optional / advanced)</option>
                    <option value="webhook">Webhook URL</option>
                  </select>
                </label>
                <label className="block text-xs font-medium text-gray-600 dark:text-gray-400">
                  {form.channel === "email" && "Email address"}
                  {form.channel === "telegram" && "Telegram chat ID"}
                  {form.channel === "webhook" && "Webhook URL"}
                  <input
                    required
                    type={form.channel === "email" ? "email" : "text"}
                    className="mt-1 w-full px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-sm"
                    value={form.recipient}
                    onChange={(e) =>
                      setForm((f) => ({ ...f, recipient: e.target.value }))
                    }
                    placeholder={
                      form.channel === "webhook"
                        ? "https://…"
                        : form.channel === "telegram"
                          ? "Numeric chat id"
                          : "you@example.com"
                    }
                  />
                </label>
                {createMut.isError && (
                  <p className="text-xs text-red-600">
                    Could not create subscription. Check the address exists and try again.
                  </p>
                )}
                <button
                  type="submit"
                  disabled={createMut.isPending}
                  className="w-full py-2 rounded-lg bg-brand-500 text-white text-sm font-medium hover:bg-brand-600 disabled:opacity-50"
                >
                  {createMut.isPending ? "Saving…" : "Create subscription"}
                </button>
              </>
            )}
          </form>
        )}

        {loadingSubs ? (
          <p className="text-sm text-gray-400">Loading…</p>
        ) : subs && subs.length > 0 ? (
          <div className="space-y-2">
            {subs.map((sub) => {
              const Icon = channelIcons[sub.channel] || Bell;
              const on = Boolean(sub.enabled);
              return (
                <div
                  key={sub.subscription_id}
                  className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 p-3 rounded-xl border border-gray-200 dark:border-gray-800"
                >
                  <div className="flex items-start gap-3 min-w-0">
                    <Icon className="w-4 h-4 text-gray-400 mt-0.5 shrink-0" />
                    <div className="min-w-0">
                      <p className="text-sm font-medium capitalize">{sub.channel}</p>
                      <p className="text-xs text-gray-500 truncate">{sub.recipient}</p>
                      {sub.address_label && (
                        <p className="text-xs text-gray-400 mt-0.5">
                          Address: {sub.address_label}
                        </p>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full ${
                        on
                          ? "bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300"
                          : "bg-gray-100 text-gray-500 dark:bg-gray-700 dark:text-gray-400"
                      }`}
                    >
                      {on ? "On" : "Paused"}
                    </span>
                    <button
                      type="button"
                      disabled={toggleMut.isPending}
                      onClick={() =>
                        toggleMut.mutate({
                          id: sub.subscription_id,
                          enabled: !on,
                        })
                      }
                      className="flex items-center gap-1 text-xs px-2 py-1.5 rounded-lg border border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800"
                    >
                      {on ? (
                        <>
                          <PowerOff className="w-3.5 h-3.5" /> Pause
                        </>
                      ) : (
                        <>
                          <Power className="w-3.5 h-3.5" /> Resume
                        </>
                      )}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <p className="text-sm text-gray-400 text-center py-4">
            No subscriptions yet. Tap Add to create one.
          </p>
        )}
      </section>

      <section>
        <h2 className="text-lg font-semibold mb-3">Recent alerts sent</h2>
        {loadingHistory ? (
          <p className="text-sm text-gray-400">Loading…</p>
        ) : history && history.length > 0 ? (
          <div className="space-y-2">
            {history.slice(0, 20).map((alert) => (
              <div
                key={alert.alert_id}
                className="p-3 rounded-xl border border-gray-200 dark:border-gray-800"
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">
                    {alert.alert_type.replace(/_/g, " ")}
                  </span>
                  <span
                    className={`text-xs px-2 py-0.5 rounded-full ${
                      alert.delivery_status === "sent"
                        ? "bg-green-100 text-green-700"
                        : "bg-yellow-100 text-yellow-700"
                    }`}
                  >
                    {alert.delivery_status}
                  </span>
                </div>
                {alert.sent_at && (
                  <p className="text-xs text-gray-500 mt-1">
                    {formatMauritiusDateTime(alert.sent_at) ?? alert.sent_at}
                  </p>
                )}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-gray-400 text-center py-4">No alerts sent yet</p>
        )}
      </section>
    </div>
  );
}
