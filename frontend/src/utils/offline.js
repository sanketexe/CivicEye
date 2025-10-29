// Offline utility functions
export class OfflineManager {
  constructor() {
    this.isOnline = navigator.onLine
    this.listeners = []
    this.setupEventListeners()
    this.initServiceWorker()
  }

  setupEventListeners() {
    window.addEventListener('online', () => {
      this.isOnline = true
      this.notifyListeners('online')
    })

    window.addEventListener('offline', () => {
      this.isOnline = false
      this.notifyListeners('offline')
    })
  }

  async initServiceWorker() {
    if ('serviceWorker' in navigator) {
      try {
        const registration = await navigator.serviceWorker.register('/sw.js')
        console.log('Service Worker registered:', registration)
        
        // Register for background sync
        if ('sync' in window.ServiceWorkerRegistration.prototype) {
          console.log('Background sync is supported')
        }
      } catch (error) {
        console.error('Service Worker registration failed:', error)
      }
    }
  }

  onStatusChange(callback) {
    this.listeners.push(callback)
    return () => {
      this.listeners = this.listeners.filter(listener => listener !== callback)
    }
  }

  notifyListeners(status) {
    this.listeners.forEach(callback => callback(status, this.isOnline))
  }

  async saveForLater(data, type = 'complaint') {
    if (!('indexedDB' in window)) {
      throw new Error('IndexedDB not supported')
    }

    return new Promise((resolve, reject) => {
      const request = indexedDB.open('CivicEyeDB', 1)
      
      request.onerror = () => reject(request.error)
      
      request.onsuccess = () => {
        const db = request.result
        const transaction = db.transaction(['pendingSubmissions'], 'readwrite')
        const store = transaction.objectStore('pendingSubmissions')
        
        const submission = {
          id: Date.now() + Math.random(),
          type,
          data,
          timestamp: new Date().toISOString()
        }
        
        const addRequest = store.add(submission)
        addRequest.onsuccess = () => resolve(submission.id)
        addRequest.onerror = () => reject(addRequest.error)
      }
      
      request.onupgradeneeded = () => {
        const db = request.result
        if (!db.objectStoreNames.contains('pendingSubmissions')) {
          db.createObjectStore('pendingSubmissions', { keyPath: 'id' })
        }
      }
    })
  }

  async getPendingSubmissions() {
    if (!('indexedDB' in window)) {
      return []
    }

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
    })
  }

  async syncPendingSubmissions() {
    if (!this.isOnline) {
      return { success: false, message: 'Device is offline' }
    }

    try {
      const pendingSubmissions = await this.getPendingSubmissions()
      const results = []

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
            await this.removePendingSubmission(submission.id)
            results.push({ id: submission.id, success: true })
          } else {
            results.push({ id: submission.id, success: false, error: 'Server error' })
          }
        } catch (error) {
          results.push({ id: submission.id, success: false, error: error.message })
        }
      }

      return { success: true, results }
    } catch (error) {
      return { success: false, message: error.message }
    }
  }

  async removePendingSubmission(id) {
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
}

// Create singleton instance
export const offlineManager = new OfflineManager()