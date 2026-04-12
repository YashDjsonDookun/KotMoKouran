# Installing the PWA

The UI lives in `ui-pwa/` (Next.js 14). In development, open http://localhost:3000 after `launch.sh dev` or `npm run dev`.

## Guests and accounts

**Guests** can use **Home**, **Search**, **Explorer**, and outage **detail** pages without signing in. **Saved** and **Alerts** require **Log in** or **Sign up** so locations and subscriptions stay private to each user.

When signed in, **Saved** includes **My districts** (up to five) used to sort **Home** and to expand relevant districts first in **Explorer**; each saved address links to an **outage history** timeline. On an outage **detail** page, **Watch updates** adds a per-outage watch (email alerts require SMTP to be enabled on the server—see [Alerts](../features/alerts.md)).

For how the PWA stores the JWT and attaches it to API calls—and how that maps to FastAPI and Swagger—see **[Authentication: backend, PWA, and Swagger](../features/authentication.md)**.

For how passwords, tokens, and saved addresses are protected—and what **operators** must configure for HTTPS and database safety—see **[Privacy, security, and trust](../security/privacy-and-trust.md)**.

## Production / LAN

Build and serve:

```bash
cd ui-pwa
npm run build
npm start
```

Set `NEXT_PUBLIC_API_URL` to your reachable API base (including scheme and port) so the browser can call FastAPI from phones on the same network or via HTTPS in production.

## Add to home screen

### Android (Chrome)

Open the site, open the browser menu, choose **Install app** or **Add to Home screen**, and confirm.

### iOS (Safari)

Tap **Share**, then **Add to Home Screen**. Launch from the icon for standalone display (see `public/manifest.json`: `display: standalone`).

## Manifest and icons

`public/manifest.json` defines name, theme colors, `start_url`, and icons (`/icons/icon-192.png`, `icon-512.png`). Service worker registration should point at `public/sw.js` for offline shell behavior.

## Troubleshooting

- Mixed content: the PWA must be served over HTTPS (or localhost) if the API is HTTPS.
- CORS: add your PWA origin to `api.cors_origins` in `configs/app.yaml`.
