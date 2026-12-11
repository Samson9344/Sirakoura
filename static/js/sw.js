/* Service worker Sirakoura.
 * Les pages (et donc les dates) ne sont JAMAIS servies depuis le cache : réseau d'abord,
 * puis une page « hors ligne » qui le dit clairement. Seuls les fichiers statiques sont cachés,
 * pour qu'aucune échéance ancienne ne passe pour une information actuelle. */
const VERSION = "__VERSION__";
const PRECACHE = [__PRECACHE__];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET" || new URL(request.url).origin !== self.location.origin) return;
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).catch(() => caches.match("/hors-ligne/")));
    return;
  }
  if (new URL(request.url).pathname.startsWith("/static/")) {
    event.respondWith(caches.match(request).then((hit) => hit || fetch(request)));
  }
});
