const TOKEN_KEY = "kotmokouran_access_token";
const EMAIL_KEY = "kotmokouran_user_email";

export type SessionInfo = {
  accessToken: string;
  email: string;
};

export function loadSession(): SessionInfo | null {
  if (typeof window === "undefined") return null;
  const accessToken = localStorage.getItem(TOKEN_KEY);
  const email = localStorage.getItem(EMAIL_KEY);
  if (!accessToken || !email) return null;
  return { accessToken, email };
}

export function persistSession(accessToken: string, email: string): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(TOKEN_KEY, accessToken);
  localStorage.setItem(EMAIL_KEY, email);
}

export function clearSession(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(EMAIL_KEY);
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}
