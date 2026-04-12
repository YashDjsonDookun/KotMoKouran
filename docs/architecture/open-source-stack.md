# Open-source and zero-subscription-cost stack

KotMoKouran is built to run on **free and open-source** components so you can operate it without paying for SaaS auth, proprietary databases, or paid APIs while the project has no revenue.

## Principles

1. **Prefer FOSS licenses** (MIT, BSD, Apache-2.0, etc.) for libraries and services you deploy.
2. **Self-host** the API, SQLite file, and PWA static assets (or your own VPS / k3s) instead of managed paid tiers where possible.
3. **Email and notifications:** use your own SMTP (e.g. mailbox from your domain, or a free-tier provider’s SMTP if their terms allow) — see [Notifications plan](../planning/notifications-subscriptions.md) for email-first delivery without mandatory paid vendors.
4. **Avoid hard dependency** on paid-only APIs for core features; the CEB page is the public data source.

## Core dependencies (indicative)

Application code lives in Python (FastAPI, Typer, APScheduler, Pydantic, httpx, …) and TypeScript (Next.js, React, TanStack Query, …), all under permissive OSS licenses. Cryptography for users uses **Argon2** and **PyJWT** as documented in [Auth & users](../features/auth-users.md).

## When you might pay later (optional)

- Domain name and TLS certificate (often free via Let’s Encrypt).
- VPS or cloud egress (can stay small for low traffic).
- Transactional email at scale (many providers have free tiers; stay within terms).

Nothing in the default codebase **requires** those paid services to function in development.
