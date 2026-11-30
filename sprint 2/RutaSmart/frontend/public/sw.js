self.addEventListener('push', (event) => {
  const payload = event.data?.json?.() ?? { title: 'RutaSmart', body: 'Tienes una actualización de ruta.' }
  event.waitUntil(
    self.registration.showNotification(payload.title ?? 'RutaSmart', {
      body: payload.body ?? 'Tienes una actualización de ruta.',
      icon: '/rutasmart-icon.svg',
      badge: '/rutasmart-icon.svg',
      data: { url: payload.url ?? '/mis-rutas' },
    }),
  )
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const destination = new URL(event.notification.data?.url ?? '/mis-rutas', self.location.origin).href
  event.waitUntil(self.clients.openWindow(destination))
})
