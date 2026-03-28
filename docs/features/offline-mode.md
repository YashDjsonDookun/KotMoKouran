# Offline mode (PWA)

The PWA registers a **service worker** (`ui-pwa/public/sw.js`) from `app/layout.tsx`. Next.js rewrites `/sw.js` so the file is served at the root scope.

## Caching strategies

- **Static shell**: On install, precaches `/` and `/manifest.json` into `kotmokouran-v1`.  
- **Navigation and assets**: `fetch` handler uses **cache-first** for most requests.  
- **API**: Paths starting with `/api/` use **network-first** with cache fallback so stale JSON is only used when offline.

## User feedback

`OfflineBanner` and related tests listen for `online` / `offline` events to show connectivity state.

## Limitations

Offline support depends on what was previously cached; live outage data still originates from FastAPI. For true offline freshness, future work could sync snapshots into Cache Storage on each visit.

## Tests

Playwright specs under `ui-pwa/e2e/pwa-offline.spec.ts` validate that `sw.js` is reachable and basic offline behavior is wired.

## Cache bumps

When shipping breaking static asset changes, increment `CACHE_NAME` in `sw.js` so clients drop old entries during `activate`.

## API base URL

The service worker’s `/api/` handling assumes the Next app proxies or rewrites API routes to the backend. If you change `next.config.js` rewrites, re-test offline flows so cached responses still match production paths.

## Development

`next dev` may behave differently from `next start` regarding service worker scope; validate production builds before declaring offline support complete.
