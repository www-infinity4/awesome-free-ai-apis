self.addEventListener('push',e=>{
  e.waitUntil(self.registration.showNotification('Bubbles',{
    body:'A task finished. Open Bubbles for details.'
  }))
})
self.addEventListener('notificationclick',e=>{
  e.notification.close()
  e.waitUntil(self.clients.openWindow(self.registration.scope))
})
