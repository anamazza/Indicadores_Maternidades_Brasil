/* Perfil dos Estabelecimentos: rede primeiro, com cópia para uso sem conexão (a página e os estados já consultados). */
const VERSAO = "estab-__VERSAO__";
const BASE = ["./", "index.html", "manifest.webmanifest", "icons/maos-192.png"];
self.addEventListener("install", e => { e.waitUntil(caches.open(VERSAO).then(c => c.addAll(BASE)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSAO).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  e.respondWith(fetch(req).then(resp => { if (resp.ok){ const copia = resp.clone(); caches.open(VERSAO).then(c => c.put(req, copia)); } return resp; })
    .catch(() => caches.match(req, {ignoreSearch: true}).then(r => r || caches.match("index.html"))));
});
