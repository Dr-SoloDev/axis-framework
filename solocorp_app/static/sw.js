/* SOLOCORP-MOBILE-A B2-SW — Service Worker (D1 §5.4 + §7 cache policy)
 *
 * Policy (the point of this file — do not weaken without re-reading D1 §7):
 *  - GET navigations: NETWORK-FIRST, never cached. On network failure serve
 *    the precached offline page, which says plainly that the server did not
 *    answer. Stale HTML is never presented as live data.
 *  - Same-origin GET /static/* only: network-first, then cache the fresh
 *    response (200/basic only). So an edited CSS/JS file is seen on the next
 *    load even while this worker is active; the cache is only an offline
 *    fallback for assets, never the primary source.
 *  - Everything else passes through untouched: non-GET (POST forms/CSRF),
 *    /api/*, SSE (/live/events), and cross-origin requests (web fonts).
 *    No respondWith() call means the browser's normal network path applies.
 *  - Precached at install: ONLY files that exist today and need no server
 *    data — the offline page + its CSS, the manifest, the PWA icons, and
 *    sw-register.js. No page HTML is precached.
 *
 * Versioning: bump CACHE_VERSION whenever the precache list or the offline
 * page changes. activate() deletes every cache that is not CACHE_NAME.
 *
 * skipWaiting() + clients.claim() — deliberate, and safe ONLY because of the
 * policy above: this worker never serves cached HTML/API, and static assets
 * are network-first, so taking control immediately cannot resurrect stale
 * data or a stale page; it only lets activate() purge old-version caches and
 * lets the very first visit be controlled (offline navigation fallback in
 * the same session). Rollback: serve a fixed /sw.js (the route sends
 * Cache-Control: no-cache, so browsers re-check it) with CACHE_VERSION
 * bumped; the new worker replaces this one the same way.
 */
const CACHE_VERSION = 'v1';
const CACHE_NAME = 'solocorp-static-' + CACHE_VERSION;
const OFFLINE_URL = '/static/offline.html';
const PRECACHE_URLS = [
  '/static/offline.html',
  '/static/offline.css',
  '/static/manifest.webmanifest',
  '/static/icons/icon-192.png',
  '/static/icons/icon-512.png',
  '/static/icons/icon-maskable-512.png',
  '/static/icons/apple-touch-icon.png',
  '/static/sw-register.js',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(CACHE_NAME);
      await cache.addAll(PRECACHE_URLS);
      await self.skipWaiting();
    })(),
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const names = await caches.keys();
      await Promise.all(
        names.filter((name) => name !== CACHE_NAME).map((name) => caches.delete(name)),
      );
      await self.clients.claim();
    })(),
  );
});

self.addEventListener('fetch', (event) => {
  const request = event.request;

  // Mutations (POST forms, toggles, provider save) go straight to the
  // network; a service worker must never replay or cache them.
  if (request.method !== 'GET') return;

  let url;
  try {
    url = new URL(request.url);
  } catch {
    return;
  }

  // Cross-origin (Google Fonts etc.): not ours to cache — network as usual.
  if (url.origin !== self.location.origin) return;

  // Page navigations: network-first, HTML is never cached. Only a network
  // failure (server down / offline) falls back to the honest offline page;
  // a real server error response (404/500) is shown as-is, not masked.
  if (request.mode === 'navigate') {
    event.respondWith(
      (async () => {
        try {
          return await fetch(request);
        } catch {
          const cache = await caches.open(CACHE_NAME);
          const offline = await cache.match(OFFLINE_URL, { ignoreSearch: true });
          if (offline) return offline;
          return new Response(
            'AXIS: เซิร์ฟเวอร์ไม่ตอบสนอง — ยังไม่ได้เชื่อมต่อ ข้อมูลที่เห็นจึงไม่ใช่ข้อมูลปัจจุบัน',
            {
              status: 503,
              headers: { 'Content-Type': 'text/plain; charset=utf-8' },
            },
          );
        }
      })(),
    );
    return;
  }

  // Only same-origin static assets are cache-managed. Everything else
  // (API JSON, SSE streams, downloads) is left to the normal network path.
  if (!url.pathname.startsWith('/static/')) return;

  // Static assets: network-first so edits appear on the next load; the
  // cache entry is refreshed from the network while online and used only
  // when the network fails. Non-200/opaque responses are never stored.
  event.respondWith(
    (async () => {
      const cache = await caches.open(CACHE_NAME);
      try {
        const response = await fetch(request);
        if (response.ok && response.type === 'basic') {
          await cache.put(request, response.clone());
        }
        return response;
      } catch (error) {
        const cached = await cache.match(request);
        if (cached) return cached;
        throw error;
      }
    })(),
  );
});
