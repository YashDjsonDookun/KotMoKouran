"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/AuthProvider";
import { loginAccount } from "@/lib/api";
import { persistSession } from "@/lib/session";

export default function LoginPage() {
  const router = useRouter();
  const { refreshSession } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");

  return (
    <div className="max-w-sm mx-auto space-y-6 py-4">
      <div>
        <h1 className="text-xl font-bold">Log in</h1>
        <p className="text-sm text-gray-500 mt-1">
          For saved addresses and alerts. You can browse outages as a guest without logging in.
        </p>
        <p className="text-[11px] text-gray-400 mt-2 leading-relaxed">
          Your session uses a signed token; use the real site URL and HTTPS in production.
        </p>
      </div>

      <form
        className="space-y-3"
        onSubmit={async (e) => {
          e.preventDefault();
          setErr("");
          try {
            const res = await loginAccount(email.trim(), password);
            persistSession(res.access_token, res.email);
            refreshSession();
            router.push("/saved");
          } catch (ex: unknown) {
            setErr(ex instanceof Error ? ex.message : "Could not log in");
          }
        }}
      >
        <label className="block text-xs font-medium text-gray-600 dark:text-gray-400">
          Email
          <input
            type="email"
            required
            autoComplete="email"
            className="mt-1 w-full px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-sm"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label className="block text-xs font-medium text-gray-600 dark:text-gray-400">
          Password
          <input
            type="password"
            required
            autoComplete="current-password"
            className="mt-1 w-full px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-sm"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        {err && <p className="text-xs text-red-600">{err}</p>}
        <button
          type="submit"
          className="w-full py-2.5 rounded-lg bg-brand-500 text-white text-sm font-medium hover:bg-brand-600"
        >
          Log in
        </button>
      </form>

      <p className="text-xs text-gray-500 text-center">
        No account?{" "}
        <Link href="/register" className="text-brand-600 font-medium">
          Sign up
        </Link>
      </p>
    </div>
  );
}
