"use client";

import Link from "next/link";
import { LogIn, LogOut, UserPlus } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";

export function AuthSessionStrip() {
  const { session, logout } = useAuth();

  return (
    <div className="mb-3 space-y-2">
      {!session && (
        <p className="text-[11px] sm:text-xs text-gray-500 dark:text-gray-400 leading-relaxed">
          <span className="font-semibold text-gray-600 dark:text-gray-300">Guests</span> can browse
          outages on <strong className="font-medium text-gray-700 dark:text-gray-200">Home</strong>,{" "}
          <strong className="font-medium text-gray-700 dark:text-gray-200">Search</strong>, and{" "}
          <strong className="font-medium text-gray-700 dark:text-gray-200">Explorer</strong>—no account
          needed. Sign in for saved locations and alerts.
        </p>
      )}
      <div className="flex flex-wrap items-center justify-end gap-2 text-xs">
        {session ? (
          <>
            <span className="text-gray-600 dark:text-gray-400 truncate max-w-[200px]">
              {session.email}
            </span>
            <button
              type="button"
              onClick={() => {
                logout();
                window.location.href = "/";
              }}
              className="inline-flex items-center gap-1 rounded-lg border border-gray-200 dark:border-gray-700 px-2 py-1 text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-800"
            >
              <LogOut className="w-3.5 h-3.5" />
              Log out
            </button>
          </>
        ) : (
          <>
            <Link
              href="/login"
              className="inline-flex items-center gap-1 rounded-lg border border-gray-200 dark:border-gray-700 px-2 py-1 text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-800"
            >
              <LogIn className="w-3.5 h-3.5" />
              Log in
            </Link>
            <Link
              href="/register"
              className="inline-flex items-center gap-1 rounded-lg bg-brand-500 px-2 py-1 text-white hover:bg-brand-600"
            >
              <UserPlus className="w-3.5 h-3.5" />
              Sign up
            </Link>
          </>
        )}
      </div>
    </div>
  );
}
