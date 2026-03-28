# Installing the PWA

The UI lives in `ui-pwa/` (Next.js 14). In development, open http://localhost:3000 after `launch.sh dev` or `npm run dev`.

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
