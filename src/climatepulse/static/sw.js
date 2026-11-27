/* ClimatePulse service worker: cache the app shell and the last-known state of read-only pages.
   Network first for pages; if offline, serve the saved copy with data-offline="1" so the page shows the "last updated" banner.
   Never caches POSTs, /ops, /account, /login, /alerts/manage or /api. */
const SHELL = "cp-shell-v1", PAGES = "cp-pages-v1";
const ASSETS = ["/static/css/tokens.css", "/static/css/styles.css", "/static/css/app.css", "/static/js/app.js", "/static/img/logo.svg", "/offline"];
const PRIVATE = /^\/(ops|account|login|register|logout|alerts\/manage|api|media|__test__)/;
self.addEventListener("install", e => { e.waitUntil(caches.open(SHELL).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => ![SHELL, PAGES].includes(k)).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin || PRIVATE.test(url.pathname)) return;
  if (url.pathname.startsWith("/static/")) {
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => { const c = r.clone(); caches.open(SHELL).then(ca => ca.put(req, c)); return r; })));
    return;
  }
  if (req.mode === "navigate") {
    e.respondWith(fetch(req).then(r => {
      if (r.ok && r.headers.get("content-type")?.includes("text/html")) { const c = r.clone(); caches.open(PAGES).then(ca => ca.put(req, c)); }
      return r;
    }).catch(async () => {
      const hit = await caches.match(req, { ignoreSearch: false }) || await caches.match(url.pathname === "/" ? "/map" : req);
      if (hit) { const html = (await hit.text()).replace('data-offline="0"', 'data-offline="1"'); return new Response(html, { headers: { "content-type": "text/html; charset=utf-8" } }); }
      return (await caches.match("/offline")) || new Response("Offline", { status: 503 });
    }));
  }
});
