# Running tests

## Makefile (from repository root)

After `make install` (or manual venv + `cd ui-pwa && npm install`):

| Target | Scope |
|--------|--------|
| `make test` | Pytest, then Jest and Playwright under `ui-pwa/` |
| `make test-python` | `pytest tests/ -v` only |
| `make test-frontend` | `npm test` in `ui-pwa/` |
| `make test-e2e` | `npx playwright test` in `ui-pwa/` |

Pytest uses coverage with an **85%** floor (`pyproject.toml` `addopts`). For a faster loop while editing, run `pytest path/to/test_file.py --no-cov`. Playwright may need dev servers running; see below.

## Verification script (`scripts/verify-tests.sh`)

From repository root, with `.venv` and optional `ui-pwa/node_modules`:

```bash
chmod +x scripts/verify-tests.sh   # once
./scripts/verify-tests.sh
```

This runs **pytest** and **Jest** only (no Playwright). For E2E, use `make test-e2e` or `npm run test:e2e` with servers up.

## Python (pytest)

From repository root with dev extras installed (activate `.venv` or use `.venv/bin/python`):

```bash
python -m pytest tests/ -v --tb=short
```

For a quicker loop (optional markers / paths):

```bash
python -m pytest tests/unit -q
python -m pytest tests/integration -m integration
```

## Frontend (Jest)

```bash
cd ui-pwa
npm test
npm run test:watch
```

## E2E (Playwright)

Install browsers once:

```bash
cd ui-pwa
npx playwright install
```

Start the API and PWA (e.g. `./launch.sh dev` in another terminal), then:

```bash
cd ui-pwa
npm run test:e2e
```

`./launch.sh test` runs pytest, then Jest and Playwright if `node_modules` exists; Playwright may warn or skip if servers are not reachable.

## Coverage reports

After pytest, open `htmlcov/index.html` in a browser for line coverage detail.
