import React from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import './index.css'
import { performanceMonitor } from './utils/performance'

// Start performance monitoring
performanceMonitor.start()

// Register service worker for offline support
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js')
      .then((registration) => {
        console.log('SW registered: ', registration)
        
        // Listen for service worker updates
        registration.addEventListener('updatefound', () => {
          const newWorker = registration.installing
          newWorker.addEventListener('statechange', () => {
            if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
              // New service worker is available
              if (confirm('A new version is available. Reload to update?')) {
                newWorker.postMessage({ type: 'SKIP_WAITING' })
                window.location.reload()
              }
            }
          })
        })
      })
      .catch((registrationError) => {
        console.log('SW registration failed: ', registrationError)
      })
  })
}

// Performance debugging in development
if (process.env.NODE_ENV === 'development') {
  // Add global performance utilities for debugging
  window.performanceMonitor = performanceMonitor
  window.exportPerformanceMetrics = () => performanceMonitor.exportMetrics()
  
  // Log performance summary every 10 seconds
  setInterval(() => {
    console.log('Performance Summary:', performanceMonitor.getPerformanceSummary())
  }, 10000)
}

// Hide initial loading spinner when React takes over
document.body.classList.add('app-loaded')

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)
