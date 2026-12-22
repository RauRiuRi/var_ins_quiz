/* 변액보험 학습 PWA — Service Worker
   앱 셸·데이터를 캐시해 오프라인에서도 열린다.
   데이터를 고칠 때는 아래 CACHE 이름의 버전을 올려야 폰에서 새 파일을 받는다.
   pdfs/ 아래 PDF 자료는 용량이 커서 precache(ASSETS)에 넣지 않고 요청 때마다 네트워크에서 받는다. */
const CACHE = 'var-ins-quiz-v12';
const ASSETS = [
  './',
  './index.html',
  './style.css',
  './app.js',
  './manifest.json',
  './data/assistants.js',
  './data/pickle.js',
  './data/pickle_summary.js',
  './data/momo.js',
  './data/click.js',
  './data/bird.js',
  './data/hack.js',
  './data/cue.js',
  './data/muse.js',
  './icon-192.png',
  './icon-512.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => cache.addAll(ASSETS).catch(() => null))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('message', (event) => {
  if (event.data === 'SKIP_WAITING') self.skipWaiting();
});

/* 앱 셸·데이터: 캐시 우선 + 백그라운드 갱신 */
self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;      // Gemini 등 외부 요청은 그대로 통과
  if (url.pathname.endsWith('/sw.js')) return;

  /* PDF 자료는 precache·온디맨드 캐시 없이 네트워크 우선으로 바로 받는다(용량 큰 파일 보관 최소화). */
  if (url.pathname.indexOf('/pdfs/') !== -1) {
    event.respondWith(fetch(req).catch(() => caches.match(req)));
    return;
  }

  event.respondWith(
    caches.match(req, { ignoreSearch: true }).then((cached) => {
      const network = fetch(req).then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((cache) => cache.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => cached || (req.mode === 'navigate' ? caches.match('./index.html') : Response.error()));

      return cached || network;
    })
  );
});
