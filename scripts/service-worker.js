const shell = __ATLAS_CACHE__
const files = __ATLAS_FILES__
const filePaths = new Set(files)

self.addEventListener('install', event => {
  event.waitUntil(caches.open(shell).then(cache => cache.addAll(files)))
})

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const keys = await caches.keys()
    await Promise.all(keys.filter(key => key.startsWith('broken-atlas-shell-') && key !== shell).map(key => caches.delete(key)))
    await self.clients.claim()
  })())
})

self.addEventListener('fetch', event => {
  const { request } = event
  const url = new URL(request.url)
  if (request.method !== 'GET' || url.origin !== self.location.origin) return

  if (request.mode === 'navigate' && ['/', '/index.html'].includes(url.pathname)) {
    event.respondWith(fetch(request).catch(async () => (await caches.open(shell)).match('/index.html')))
    return
  }

  if (filePaths.has(url.pathname) || url.pathname.startsWith('/runtime/')) {
    event.respondWith((async () => {
      const cache = await caches.open(shell)
      const cached = await cache.match(request)
      if (cached) return cached
      const response = await fetch(request)
      if (response.ok) await cache.put(request, response.clone()).catch(() => {})
      return response
    })())
  }
})
