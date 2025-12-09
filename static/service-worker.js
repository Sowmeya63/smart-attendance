const CACHE_NAME = 'smart-attendance-v1';
const ASSETS_TO_CACHE = [
  '/',
  '/dashboard',
  '/static/styles.css',
  '/static/manifest.json',
  '/static/icon-192.png',
  '/static/icon-512.png'
];

// Install: cache shell
self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(ASSETS_TO_CACHE))
  );
});

// Activate: clean old caches
self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(
      keys.map(k => { if (k !== CACHE_NAME) return caches.delete(k); })
    ))
  );
});

// Fetch: network-first for API calls, cache-first for others
self.addEventListener('fetch', event => {
  const req = event.request;
  const url = new URL(req.url);

  // API/post requests should go to network
  if (req.method === 'POST') {
    return event.respondWith(fetch(req));
  }

  // Try network first, fallback to cache
  event.respondWith(
    fetch(req).then(res => {
      // update cache for navigation/GET
      if (req.method === 'GET') {
        const copy = res.clone();
        caches.open(CACHE_NAME).then(cache => cache.put(req, copy));
      }
      return res;
    }).catch(() => caches.match(req))
  );
});
