/* Service worker do painel das Maternidades do Brasil (07/12/2026), igual ao do Indicadores Brasil.
   Permite instalar o painel como aplicativo e guarda uma cópia do que já foi aberto, para usar sem internet.
   Estratégia: rede primeiro (o painel é atualizado com frequência); se a rede falhar, usa a cópia guardada.
   O passo 06 grava o sw.js a partir deste arquivo, com a versão do dia, para a cópia ser renovada a cada publicação. */
const VERSAO = "2026-12-08-4059933";
const CACHE = "maternidades-brasil-" + VERSAO;
const BASE = "/Indicadores_Maternidades_Brasil/";
const PRECACHE = [BASE, BASE + "manifest.webmanifest", BASE + "icons/maos-192.png", BASE + "icons/maos-512.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k.startsWith("maternidades-brasil-") && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  /* ao abrir a página, o navegador confere com o servidor se ela mudou ("no-cache" = revalidar); assim o aplicativo
     instalado mostra a versão nova logo depois de uma publicação */
  const pagina = req.mode === "navigate";
  e.respondWith(
    fetch(req, pagina ? {cache: "no-cache"} : undefined)
      .then((resp) => {
        if (resp && resp.ok) {
          const copia = resp.clone();
          caches.open(CACHE).then((c) => c.put(req, copia));
        }
        return resp;
      })
      .catch(() => caches.match(req).then((r) => r || (req.mode === "navigate" ? caches.match(BASE) : undefined)))
  );
});
