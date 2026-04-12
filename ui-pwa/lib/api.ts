import { getAccessToken } from "@/lib/session";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init?.headers as Record<string, string>),
  };
  const token = getAccessToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });
  const text = await res.text();
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const err = JSON.parse(text) as { detail?: string | unknown };
      if (typeof err.detail === "string") detail = err.detail;
      else if (err.detail != null) detail = JSON.stringify(err.detail);
    } catch {
      /* keep detail */
    }
    throw new Error(detail);
  }
  return text ? JSON.parse(text) : (undefined as T);
}

export type AuthTokenResponse = {
  access_token: string;
  token_type: string;
  user_id: string;
  email: string;
};

export async function registerAccount(
  email: string,
  password: string
): Promise<AuthTokenResponse> {
  return apiFetch("/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function loginAccount(
  email: string,
  password: string
): Promise<AuthTokenResponse> {
  return apiFetch("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export interface OutageEvent {
  event_id: string;
  district: string;
  locality: string;
  street_text_raw: string;
  street_normalized: string;
  outage_type: string;
  status: "active" | "upcoming" | "cleared";
  start_time: string | null;
  end_time_expected: string | null;
  display_time?: string;
  first_seen_at: string | null;
  last_seen_at: string | null;
  cleared_at?: string | null;
  title?: string;
  description_raw?: string;
}

export interface EventVersion {
  version_id: string;
  event_id: string;
  seen_at: string;
  raw_hash?: string;
  normalized_hash?: string;
  changed_fields?: string;
  raw_reference_path?: string;
}

export interface SavedAddress {
  address_id: string;
  label: string;
  full_address_raw: string;
  district: string;
  locality: string;
  street: string;
  active: boolean;
}

export interface AddressMatch {
  match_id: string;
  address_id: string;
  event_id: string;
  match_confidence: number;
  match_reason: string;
  is_currently_relevant: boolean;
}

export interface AlertSubscription {
  subscription_id: string;
  address_id: string;
  channel: string;
  recipient: string;
  enabled: boolean;
  address_label?: string | null;
  quiet_hours_start?: string | null;
  quiet_hours_end?: string | null;
  created_at?: string | null;
}

export interface AlertDelivery {
  alert_id: string;
  alert_type: string;
  sent_at: string | null;
  delivery_status: string;
}

export const fetchActiveOutages = (signal?: AbortSignal): Promise<OutageEvent[]> =>
  apiFetch("/outages/active", { signal });

export const fetchUpcomingOutages = (signal?: AbortSignal): Promise<OutageEvent[]> =>
  apiFetch("/outages/upcoming", { signal });

export const fetchRecentClearedOutages = (
  hours = 48,
  signal?: AbortSignal
): Promise<OutageEvent[]> =>
  apiFetch(`/outages/cleared/recent?hours=${hours}`, { signal });

export const fetchOutageDetail = (
  eventId: string,
  signal?: AbortSignal
): Promise<{ event: OutageEvent; versions: EventVersion[] }> =>
  apiFetch(`/outages/${encodeURIComponent(eventId)}`, { signal });

export const searchOutages = (params: {
  district?: string;
  locality?: string;
  type?: string;
  status?: string;
}): Promise<OutageEvent[]> => {
  const qs = new URLSearchParams();
  if (params.district) qs.set("district", params.district);
  if (params.locality) qs.set("locality", params.locality);
  if (params.type) qs.set("type", params.type);
  if (params.status) qs.set("status", params.status);
  return apiFetch(`/outages/search?${qs}`);
};

export const matchAddress = (address: {
  full_address_raw: string;
  district?: string;
  locality?: string;
  street?: string;
}): Promise<{ matches: AddressMatch[]; outages: OutageEvent[] }> =>
  apiFetch("/addresses/match", {
    method: "POST",
    body: JSON.stringify(address),
  });

export const fetchSavedAddresses = (): Promise<SavedAddress[]> =>
  apiFetch("/addresses");

export type CreateAddressPayload = {
  full_address_raw: string;
  label?: string;
  district?: string;
  locality?: string;
  street?: string;
};

export type CreateSubscriptionPayload = {
  address_id: string;
  channel: "email" | "telegram" | "webhook";
  recipient: string;
  quiet_hours_start?: string;
  quiet_hours_end?: string;
};

export const createAddress = (address: CreateAddressPayload): Promise<SavedAddress> =>
  apiFetch("/addresses", { method: "POST", body: JSON.stringify(address) });

export const deleteAddress = (id: string): Promise<void> =>
  apiFetch(`/addresses/${id}`, { method: "DELETE" });

export const fetchSubscriptions = (): Promise<AlertSubscription[]> =>
  apiFetch("/subscriptions");

export const createSubscription = (sub: CreateSubscriptionPayload): Promise<AlertSubscription> =>
  apiFetch("/subscriptions", { method: "POST", body: JSON.stringify(sub) });

export const updateSubscriptionEnabled = (
  subscriptionId: string,
  enabled: boolean
): Promise<AlertSubscription> =>
  apiFetch(`/subscriptions/${encodeURIComponent(subscriptionId)}`, {
    method: "PATCH",
    body: JSON.stringify({ enabled }),
  });

export const fetchAlertHistory = (): Promise<AlertDelivery[]> =>
  apiFetch("/alerts/history");

export interface UserProfile {
  user_id: string;
  email: string;
  preferred_districts: string[];
}

export const fetchMe = (): Promise<UserProfile> => apiFetch("/users/me");

export const patchMe = (body: { preferred_districts: string[] }): Promise<UserProfile> =>
  apiFetch("/users/me", { method: "PATCH", body: JSON.stringify(body) });

export interface WatchedOutageRow {
  watch_id: string;
  event_id: string;
  created_at: string;
  event: OutageEvent | null;
}

export const fetchWatches = (): Promise<WatchedOutageRow[]> => apiFetch("/watches");

export const addWatch = (eventId: string): Promise<WatchedOutageRow> =>
  apiFetch("/watches", { method: "POST", body: JSON.stringify({ event_id: eventId }) });

export const removeWatch = (eventId: string): Promise<void> =>
  apiFetch(`/watches/${encodeURIComponent(eventId)}`, { method: "DELETE" });

export interface AddressHistoryEntry {
  event_id: string;
  last_matched_at: string | null;
  is_currently_relevant: boolean;
  district: string;
  locality: string;
  status: string;
  outage_type: string;
  start_time: string | null;
  end_time_expected: string | null;
  cleared_at: string | null;
}

export const fetchAddressHistory = (
  addressId: string
): Promise<{ address: SavedAddress & { active?: number }; entries: AddressHistoryEntry[] }> =>
  apiFetch(`/addresses/${encodeURIComponent(addressId)}/history`);

export const fetchHealth = (): Promise<{ status: string; timestamp: string }> =>
  apiFetch("/health");

export interface SourceFetchMeta {
  fetched_at: string;
  http_status: number;
  duration_ms: number;
  error_text: string;
  url: string;
  content_hash: string;
}

export interface PipelineRunMeta {
  run_id: string;
  job_id: string;
  started_at: string;
  finished_at: string;
  status: string;
  records_processed: number;
  errors: number;
  notes: string;
}

export interface AppMeta {
  server_time_utc: string;
  app: { name: string; version: string; timezone: string };
  scheduler: { fast_poll_minutes: number; medium_poll_minutes: number };
  last_source_fetch: SourceFetchMeta | null;
  last_pipeline_run: PipelineRunMeta | null;
  next_data_check_estimate_utc: string | null;
  outage_counts: { active: number; upcoming: number; cleared: number };
}

export const fetchAppMeta = (signal?: AbortSignal): Promise<AppMeta> =>
  apiFetch("/meta", { signal });
