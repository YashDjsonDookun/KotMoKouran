# Test strategy

## Pyramid

1. **Unit** — Pure functions: CEB parser/normalizer/fetcher, dedup, versioning, status, matching confidence, alert dispatcher (quiet hours, cooldown, **watch email** branch), preferred-district normalization (`tests/unit/`).  
2. **Integration** — FastAPI routes against a temporary DB (including **auth**, **users/me**, **watches**, **address history**), full pipeline with mocks (`tests/integration/`).  
3. **Frontend** — Jest + Testing Library for components and `lib` (`ui-pwa/__tests__/`).  
4. **E2E** — Playwright for flows and PWA assets (`ui-pwa/e2e/`).

## Coverage

`pyproject.toml` sets `pytest` with `--cov=app --cov-fail-under=85` and HTML/term reports. `coverage.run` omits `app/__main__.py`.

## Markers

- `slow` — opt out with `-m "not slow"`  
- `integration` — API and pipeline suites  
- `cross_platform` — paths, encoding, config resolution on Windows vs POSIX  

## Design goals

- Keep adapter tests **deterministic** with checked-in HTML snippets.  
- Avoid live network in CI; mock `httpx` or use `respx`.  
- Align Jest with Next 16 and React 18 testing patterns already in the repo.

## Failure triage

- **Red pytest, green Jest**: backend regression; read `event_versions` and pipeline logs.  
- **Green pytest, red Playwright**: UI route, env URL, or timing; re-run with headed browser.  
- **Coverage under 85%**: add tests near changed branches before relaxing thresholds.
