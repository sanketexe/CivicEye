const CACHE_NAME = 'civiceye-v2'
const STATIC_CACHE = 'civiceye-static-v2'
const DYNAMIC_CACHE = 'civiceye-dynamic-v2'
const IMAGE_CACHE = 'civiceye-images-v2'

// Static resources to cache immediately
const STATIC_ASSETS = [
  '/',
  '/manifest.json',
  '/offline.html',
  '/icon-192x192.png',
  '/icon-512x512.png'
]

// API endpoints to cache with network-first strategy
const API_CACHE_PATTERNS = [
  /\/api\/v1\/complaints\//,
  /\/api\/v1\/categories\//
]

// Image patterns for caching
const IMAGE_PATTERNS = [
  /\.(jpg|jpeg|png|gif|webp|svg)$/i
]

// Install event - cache static resources
self.addEventListener('install', (event) => {
  console.log('Service Worker installing...')
  event.waitUntil(
    caches.open(STATIC_CACHE)
      .then((cache) => {
        console.log('Caching static assets')
        return cache.addAll(STATIC_ASSETS)
      })
      .then(() => {
        console.log('Static assets cached successfully')
        return self.skipWaiting()
      })
      .catch((error) => {
        console.error('Failed to cache static resources:', error)
      })
  )
})

// Fetch event - implement caching strategies
self.addEventListener('fetch', (event) => {
  const { request } = event
  const url = new URL(request.url)

  // Handle different types of requests with appropriate strategies
  if (request.method === 'GET') {
    // Static assets - cache first
    if (STATIC_ASSETS.some(asset => url.pathname === asset)) {
      event.respondWith(cacheFirst(request, STATIC_CACHE))
    }
    // Images - cache first with fallback
    else if (IMAGE_PATTERNS.some(pattern => pattern.test(url.pathname))) {
      event.respondWith(cacheFirst(request, IMAGE_CACHE))
    }
    // API requests - network first
    else if (API_CACHE_PATTERNS.some(pattern => pattern.test(url.pathname))) {
      event.respondWith(networkFirst(request, DYNAMIC_CACHE))
    }
    // Navigation requests - network first with offline fallback
    else if (request.destination === 'document') {
      event.respondWith(networkFirstWithOffline(request))
    }
    // Other resources - stale while revalidate
    else {
      event.respondWith(staleWhileRevalidate(request, DYNAMIC_CACHE))
    }
  }
})

// Cache first strategy
async function cacheFirst(request, cacheName) {
  try {
    const cache = await caches.open(cacheName)
    const cachedResponse = await cache.match(request)
    
    if (cachedResponse) {
      return cachedResponse
    }
    
    const networkResponse = await fetch(request)
    if (networkResponse.ok) {
      cache.put(request, networkResponse.clone())
    }
    return networkResponse
  } catch (error) {
    console.error('Cache first strategy failed:', error)
    return new Response('Network error', { status: 408 })
  }
}

// Network first strategy
async function networkFirst(request, cacheName) {
  try {
    const networkResponse = await fetch(request)
    if (networkResponse.ok) {
      const cache = await caches.open(cacheName)
      cache.put(request, networkResponse.clone())
    }
    return networkResponse
  } catch (error) {
    console.log('Network failed, trying cache:', error)
    const cache = await caches.open(cacheName)
    const cachedResponse = await cache.match(request)
    return cachedResponse || new Response('Offline', { status: 503 })
  }
}

// Network first with offline page fallback
async function networkFirstWithOffline(request) {
  try {
    return await fetch(request)
  } catch (error) {
    console.log('Network failed for navigation, serving offline page')
    const cache = await caches.open(STATIC_CACHE)
    return cache.match('/offline.html') || new Response('Offline', { status: 503 })
  }
}

// Stale while revalidate strategy
async function staleWhileRevalidate(request, cacheName) {
  const cache = await caches.open(cacheName)
  const cachedResponse = await cache.match(request)
  
  const fetchPromise = fetch(request).then(networkResponse => {
    if (networkResponse.ok) {
      cache.put(request, networkResponse.clone())
    }
    return networkResponse
  }).catch(error => {
    console.log('Network request failed:', error)
    return cachedResponse
  })
  
  return cachedResponse || fetchPromise
}

// Activate event - clean up old caches and claim clients
self.addEventListener('activate', (event) => {
  console.log('Service Worker activating...')
  event.waitUntil(
    Promise.all([
      // Clean up old caches
      caches.keys().then((cacheNames) => {
        return Promise.all(
          cacheNames.map((cacheName) => {
            if (![STATIC_CACHE, DYNAMIC_CACHE, IMAGE_CACHE].includes(cacheName)) {
              console.log('Deleting old cache:', cacheName)
              return caches.delete(cacheName)
            }
          })
        )
      }),
      // Claim all clients
      self.clients.claim()
    ])
  )
})

// Background sync for offline form submissions
self.addEventListener('sync', (event) => {
  if (event.tag === 'complaint-submission') {
    event.waitUntil(syncComplaintSubmissions())
  }
})

async function syncComplaintSubmissions() {
  try {
    // Get pending submissions from IndexedDB
    const pendingSubmissions = await getPendingSubmissions()
    
    for (const submission of pendingSubmissions) {
      try {
        const response = await fetch('/api/v1/complaints/', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(submission.data)
        })
        
        if (response.ok) {
          // Remove from pending submissions
          await removePendingSubmission(submission.id)
          
          // Notify user of successful sync
          self.registration.showNotification('Complaint Submitted', {
            body: 'Your complaint has been successfully submitted.',
            icon: '/icon-192x192.png',
            badge: '/badge-72x72.png'
          })
        }
      } catch (error) {
        console.error('Failed to sync submission:', error)
      }
    }
  } catch (error) {
    console.error('Background sync failed:', error)
  }
}

// Helper functions for IndexedDB operations
async function getPendingSubmissions() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('CivicEyeDB', 1)
    
    request.onerror = () => reject(request.error)
    
    request.onsuccess = () => {
      const db = request.result
      const transaction = db.transaction(['pendingSubmissions'], 'readonly')
      const store = transaction.objectStore('pendingSubmissions')
      const getAllRequest = store.getAll()
      
      getAllRequest.onsuccess = () => resolve(getAllRequest.result)
      getAllRequest.onerror = () => reject(getAllRequest.error)
    }
    
    request.onupgradeneeded = () => {
      const db = request.result
      if (!db.objectStoreNames.contains('pendingSubmissions')) {
        db.createObjectStore('pendingSubmissions', { keyPath: 'id' })
      }
    }
  })
}

async function removePendingSubmission(id) {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('CivicEyeDB', 1)
    
    request.onsuccess = () => {
      const db = request.result
      const transaction = db.transaction(['pendingSubmissions'], 'readwrite')
      const store = transaction.objectStore('pendingSubmissions')
      const deleteRequest = store.delete(id)
      
      deleteRequest.onsuccess = () => resolve()
      deleteRequest.onerror = () => reject(deleteRequest.error)
    }
  })
}
// 
Push notification handling
self.addEventListener('push', (event) => {
  console.log('Push notification received')
  
  const options = {
    body: 'You have a new update on your complaint',
    icon: '/icon-192x192.png',
    badge: '/badge-72x72.png',
    vibrate: [200, 100, 200],
    data: {
      dateOfArrival: Date.now(),
      primaryKey: 1
    },
    actions: [
      {
        action: 'explore',
        title: 'View Details',
        icon: '/icon-view.png'
      },
      {
        action: 'close',
        title: 'Close',
        icon: '/icon-close.png'
      }
    ]
  }

  if (event.data) {
    try {
      const payload = event.data.json()
      options.body = payload.body || options.body
      options.data = { ...options.data, ...payload.data }
    } catch (error) {
      console.error('Error parsing push payload:', error)
    }
  }

  event.waitUntil(
    self.registration.showNotification('CivicEye Update', options)
  )
})

// Notification click handling
self.addEventListener('notificationclick', (event) => {
  console.log('Notification clicked:', event.notification.tag)
  event.notification.close()

  if (event.action === 'explore') {
    // Open the app to the relevant page
    event.waitUntil(
      clients.openWindow('/')
    )
  } else if (event.action === 'close') {
    // Just close the notification
    return
  } else {
    // Default action - open the app
    event.waitUntil(
      clients.openWindow('/')
    )
  }
})

// App update handling
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting()
  }
})

// Periodic background sync for complaint updates
self.addEventListener('periodicsync', (event) => {
  if (event.tag === 'complaint-updates') {
    event.waitUntil(checkForComplaintUpdates())
  }
})

async function checkForComplaintUpdates() {
  try {
    // Check for updates to user's complaints
    const response = await fetch('/api/v1/complaints/updates')
    if (response.ok) {
      const updates = await response.json()
      
      if (updates.length > 0) {
        // Show notification for updates
        self.registration.showNotification('Complaint Updates', {
          body: `You have ${updates.length} complaint update(s)`,
          icon: '/icon-192x192.png',
          badge: '/badge-72x72.png',
          tag: 'complaint-updates'
        })
      }
    }
  } catch (error) {
    console.error('Failed to check for complaint updates:', error)
  }
}

// Cache management - limit cache size
async function limitCacheSize(cacheName, maxItems) {
  const cache = await caches.open(cacheName)
  const keys = await cache.keys()
  
  if (keys.length > maxItems) {
    // Remove oldest entries
    const keysToDelete = keys.slice(0, keys.length - maxItems)
    await Promise.all(keysToDelete.map(key => cache.delete(key)))
  }
}

// Periodic cache cleanup
setInterval(() => {
  limitCacheSize(DYNAMIC_CACHE, 50)
  limitCacheSize(IMAGE_CACHE, 100)
}, 60000) // Run every minute