// Performance monitoring utilities

class PerformanceMonitor {
  constructor() {
    this.metrics = new Map()
    this.observers = new Map()
    this.isSupported = this.checkSupport()
    
    if (this.isSupported) {
      this.initializeObservers()
    }
  }

  checkSupport() {
    return (
      'performance' in window &&
      'PerformanceObserver' in window &&
      'getEntriesByType' in performance
    )
  }

  initializeObservers() {
    // Core Web Vitals monitoring
    this.observeLCP() // Largest Contentful Paint
    this.observeFID() // First Input Delay
    this.observeCLS() // Cumulative Layout Shift
    this.observeFCP() // First Contentful Paint
    this.observeTTFB() // Time to First Byte
    
    // Custom metrics
    this.observeResourceTiming()
    this.observeNavigationTiming()
  }

  // Largest Contentful Paint
  observeLCP() {
    if (!('PerformanceObserver' in window)) return

    const observer = new PerformanceObserver((list) => {
      const entries = list.getEntries()
      const lastEntry = entries[entries.length - 1]
      
      this.recordMetric('LCP', {
        value: lastEntry.startTime,
        timestamp: Date.now(),
        element: lastEntry.element?.tagName || 'unknown'
      })
      
      console.log('LCP:', lastEntry.startTime)
    })

    try {
      observer.observe({ entryTypes: ['largest-contentful-paint'] })
      this.observers.set('lcp', observer)
    } catch (e) {
      console.warn('LCP observer not supported:', e)
    }
  }

  // First Input Delay
  observeFID() {
    const observer = new PerformanceObserver((list) => {
      const entries = list.getEntries()
      entries.forEach((entry) => {
        this.recordMetric('FID', {
          value: entry.processingStart - entry.startTime,
          timestamp: Date.now(),
          eventType: entry.name
        })
        
        console.log('FID:', entry.processingStart - entry.startTime)
      })
    })

    try {
      observer.observe({ entryTypes: ['first-input'] })
      this.observers.set('fid', observer)
    } catch (e) {
      console.warn('FID observer not supported:', e)
    }
  }

  // Cumulative Layout Shift
  observeCLS() {
    let clsValue = 0
    let clsEntries = []

    const observer = new PerformanceObserver((list) => {
      const entries = list.getEntries()
      
      entries.forEach((entry) => {
        if (!entry.hadRecentInput) {
          clsValue += entry.value
          clsEntries.push(entry)
        }
      })

      this.recordMetric('CLS', {
        value: clsValue,
        timestamp: Date.now(),
        entries: clsEntries.length
      })
      
      console.log('CLS:', clsValue)
    })

    try {
      observer.observe({ entryTypes: ['layout-shift'] })
      this.observers.set('cls', observer)
    } catch (e) {
      console.warn('CLS observer not supported:', e)
    }
  }

  // First Contentful Paint
  observeFCP() {
    const observer = new PerformanceObserver((list) => {
      const entries = list.getEntries()
      entries.forEach((entry) => {
        if (entry.name === 'first-contentful-paint') {
          this.recordMetric('FCP', {
            value: entry.startTime,
            timestamp: Date.now()
          })
          
          console.log('FCP:', entry.startTime)
        }
      })
    })

    try {
      observer.observe({ entryTypes: ['paint'] })
      this.observers.set('fcp', observer)
    } catch (e) {
      console.warn('FCP observer not supported:', e)
    }
  }

  // Time to First Byte
  observeTTFB() {
    const navigationEntries = performance.getEntriesByType('navigation')
    if (navigationEntries.length > 0) {
      const entry = navigationEntries[0]
      const ttfb = entry.responseStart - entry.requestStart
      
      this.recordMetric('TTFB', {
        value: ttfb,
        timestamp: Date.now()
      })
      
      console.log('TTFB:', ttfb)
    }
  }

  // Resource timing
  observeResourceTiming() {
    const observer = new PerformanceObserver((list) => {
      const entries = list.getEntries()
      
      entries.forEach((entry) => {
        // Monitor slow resources
        if (entry.duration > 1000) { // Resources taking more than 1 second
          this.recordMetric('SLOW_RESOURCE', {
            name: entry.name,
            duration: entry.duration,
            size: entry.transferSize || 0,
            timestamp: Date.now()
          })
          
          console.warn('Slow resource:', entry.name, entry.duration + 'ms')
        }
      })
    })

    try {
      observer.observe({ entryTypes: ['resource'] })
      this.observers.set('resource', observer)
    } catch (e) {
      console.warn('Resource timing observer not supported:', e)
    }
  }

  // Navigation timing
  observeNavigationTiming() {
    window.addEventListener('load', () => {
      const navigation = performance.getEntriesByType('navigation')[0]
      
      if (navigation) {
        const metrics = {
          domContentLoaded: navigation.domContentLoadedEventEnd - navigation.domContentLoadedEventStart,
          loadComplete: navigation.loadEventEnd - navigation.loadEventStart,
          domInteractive: navigation.domInteractive - navigation.navigationStart,
          timestamp: Date.now()
        }
        
        this.recordMetric('NAVIGATION', metrics)
        console.log('Navigation metrics:', metrics)
      }
    })
  }

  // Record custom metrics
  recordMetric(name, data) {
    if (!this.metrics.has(name)) {
      this.metrics.set(name, [])
    }
    
    this.metrics.get(name).push({
      ...data,
      timestamp: data.timestamp || Date.now()
    })

    // Send to analytics if configured
    this.sendToAnalytics(name, data)
  }

  // Get metrics
  getMetrics(name = null) {
    if (name) {
      return this.metrics.get(name) || []
    }
    
    const allMetrics = {}
    this.metrics.forEach((value, key) => {
      allMetrics[key] = value
    })
    
    return allMetrics
  }

  // Get performance summary
  getPerformanceSummary() {
    const summary = {}
    
    this.metrics.forEach((values, key) => {
      if (values.length > 0) {
        const latestValue = values[values.length - 1]
        summary[key] = {
          current: latestValue.value,
          count: values.length,
          average: values.reduce((sum, item) => sum + (item.value || 0), 0) / values.length
        }
      }
    })
    
    return summary
  }

  // Send metrics to analytics service
  sendToAnalytics(name, data) {
    // In production, send to your analytics service
    // Example: Google Analytics, DataDog, etc.
    
    if (window.gtag) {
      window.gtag('event', 'performance_metric', {
        metric_name: name,
        metric_value: data.value,
        custom_parameter: JSON.stringify(data)
      })
    }
    
    // Or send to your own analytics endpoint
    if (process.env.NODE_ENV === 'production') {
      fetch('/api/v1/analytics/performance', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          metric: name,
          data: data,
          userAgent: navigator.userAgent,
          url: window.location.href
        })
      }).catch(error => {
        console.warn('Failed to send performance metric:', error)
      })
    }
  }

  // Memory usage monitoring
  monitorMemoryUsage() {
    if ('memory' in performance) {
      const memory = performance.memory
      
      this.recordMetric('MEMORY', {
        used: memory.usedJSHeapSize,
        total: memory.totalJSHeapSize,
        limit: memory.jsHeapSizeLimit,
        timestamp: Date.now()
      })
    }
  }

  // Bundle size analysis
  analyzeBundleSize() {
    const resources = performance.getEntriesByType('resource')
    const jsResources = resources.filter(r => r.name.includes('.js'))
    const cssResources = resources.filter(r => r.name.includes('.css'))
    
    const totalJSSize = jsResources.reduce((sum, r) => sum + (r.transferSize || 0), 0)
    const totalCSSSize = cssResources.reduce((sum, r) => sum + (r.transferSize || 0), 0)
    
    this.recordMetric('BUNDLE_SIZE', {
      js: totalJSSize,
      css: totalCSSSize,
      total: totalJSSize + totalCSSSize,
      timestamp: Date.now()
    })
  }

  // Start monitoring
  start() {
    console.log('Performance monitoring started')
    
    // Monitor memory usage every 30 seconds
    setInterval(() => {
      this.monitorMemoryUsage()
    }, 30000)
    
    // Analyze bundle size after load
    window.addEventListener('load', () => {
      setTimeout(() => {
        this.analyzeBundleSize()
      }, 1000)
    })
  }

  // Stop monitoring
  stop() {
    this.observers.forEach((observer) => {
      observer.disconnect()
    })
    this.observers.clear()
    console.log('Performance monitoring stopped')
  }

  // Export metrics for debugging
  exportMetrics() {
    const data = {
      metrics: this.getMetrics(),
      summary: this.getPerformanceSummary(),
      timestamp: Date.now(),
      userAgent: navigator.userAgent,
      url: window.location.href
    }
    
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    
    const a = document.createElement('a')
    a.href = url
    a.download = `performance-metrics-${Date.now()}.json`
    a.click()
    
    URL.revokeObjectURL(url)
  }
}

// Create global instance
export const performanceMonitor = new PerformanceMonitor()

// Utility functions
export const measureFunction = (fn, name) => {
  return (...args) => {
    const start = performance.now()
    const result = fn(...args)
    const end = performance.now()
    
    performanceMonitor.recordMetric(`FUNCTION_${name}`, {
      value: end - start,
      timestamp: Date.now()
    })
    
    return result
  }
}

export const measureAsyncFunction = (fn, name) => {
  return async (...args) => {
    const start = performance.now()
    const result = await fn(...args)
    const end = performance.now()
    
    performanceMonitor.recordMetric(`ASYNC_FUNCTION_${name}`, {
      value: end - start,
      timestamp: Date.now()
    })
    
    return result
  }
}

// React hook for performance monitoring
export const usePerformanceMonitor = () => {
  const [metrics, setMetrics] = React.useState({})
  
  React.useEffect(() => {
    const updateMetrics = () => {
      setMetrics(performanceMonitor.getPerformanceSummary())
    }
    
    updateMetrics()
    const interval = setInterval(updateMetrics, 5000) // Update every 5 seconds
    
    return () => clearInterval(interval)
  }, [])
  
  return metrics
}

export default performanceMonitor