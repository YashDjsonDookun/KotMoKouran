# ADR-001: PWA instead of a native app

## Status

Accepted

## Date

2026-03 (project baseline)

## Context

Mauritius users need quick access to outage lists and address checks on phones. Native iOS and Android apps imply two stores, separate release trains, and higher maintenance for a small team. A mobile website alone is easy to ship but is weaker for repeat use and home-screen presence.

## Decision

Ship the primary UI as a **Next.js PWA** (`ui-pwa/`): responsive layout, installable from the browser, single codebase, and direct consumption of the same FastAPI backend used by automation and admin tools. Use `manifest.json`, standalone display, and a service worker for shell caching.

## Alternatives considered

- **Native apps**: Best OS integration; rejected for cost and duplication.
- **Hybrid (Capacitor/React Native)**: Still two store pipelines; deferred until traffic justifies it.

## Consequences

- **Positive**: Faster iteration, no app store gatekeeping, shared TypeScript/React skills with the web ecosystem, offline-friendly surface via a service worker.
- **Negative**: iOS PWA capabilities depend on Safari behavior; push notifications are more constrained than on native unless extended later.
- **Mitigation**: Keep the API stable and documented so a future native shell could reuse it without rewriting ingestion.

## Review

Revisit if push notifications or background sync become mandatory product requirements.
