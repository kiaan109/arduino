// Keeps a copy of the game so the app opens with no internet. With internet, the newest version from GitHub always comes first.
const BOX = 'rivals-game', FILES = ['./', 'manifest.webmanifest', 'icon.png', 'ipad-icon.png'];
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(BOX).then(c => Promise.all(FILES.map(f => c.add(new Request(f, { cache: 'no-cache' })).catch(() => {}))))); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url), root = new URL('./', self.registration.scope); if (e.request.method !== 'GET' || u.origin !== root.origin || !u.pathname.startsWith(root.pathname)) return;
  const page = e.request.mode === 'navigate', key = page ? root.href : u.origin + u.pathname;
  e.respondWith((async () => {
    const box = await caches.open(BOX), old = await box.match(key), slow = new AbortController(), t = old && setTimeout(() => slow.abort(), 6000);
    try { const r = await fetch(page ? root.href : e.request.url, { cache: 'no-cache', signal: slow.signal }); if (r.ok) { const copy = r.clone(); e.waitUntil(box.put(key, copy).catch(() => {})); return r; } return old || r; } catch (x) { return old || Response.error(); } finally { clearTimeout(t); }
  })());
});
