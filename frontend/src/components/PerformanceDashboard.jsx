import React, { useState, useEffect } from 'react'
import { performanceMonitor } from '../utils/performance'

const PerformanceDashboard = ({ isVisible, onClose }) => {
  const [metrics, setMetrics] = useState({})
  const [isExpanded, setIsExpanded] = useState(false)

  useEffect(() => {
    if (!isVisible) return

    const updateMetrics = () => {
      setMetrics(performanceMonitor.getPerformanceSummary())
    }

    updateMetrics()
    const interval = setInterval(updateMetrics, 2000)

    return () => clearInterval(interval)
  }, [isVisible])

  if (!isVisible) return null

  const getScoreColor = (metric, value) => {
    const thresholds = {
      LCP: { good: 2500, poor: 4000 },
      FID: { good: 100, poor: 300 },
      CLS: { good: 0.1, poor: 0.25 },
      FCP: { good: 1800, poor: 3000 },
      TTFB: { good: 800, poor: 1800 }
    }

    const threshold = thresholds[metric]
    if (!threshold || value === undefined) return '#666'

    if (value <= threshold.good) return '#28a745'
    if (value <= threshold.poor) return '#ffc107'
    return '#dc3545'
  }

  const formatValue = (metric, value) => {
    if (value === undefined) return 'N/A'
    
    if (metric === 'CLS') {
      return value.toFixed(3)
    }
    
    if (typeof value === 'number') {
      return Math.round(value) + 'ms'
    }
    
    return value
  }

  const coreMetrics = ['LCP', 'FID', 'CLS', 'FCP', 'TTFB']
  const otherMetrics = Object.keys(metrics).filter(key => !coreMetrics.includes(key))

  return (
    <div style={{
      position: 'fixed',
      top: isExpanded ? '20px' : 'auto',
      bottom: isExpanded ? '20px' : '20px',
      right: '20px',
      width: isExpanded ? '400px' : '200px',
      maxHeight: isExpanded ? '80vh' : '60px',
      background: 'white',
      border: '1px solid #ddd',
      borderRadius: '8px',
      boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
      zIndex: 10000,
      overflow: 'hidden',
      transition: 'all 0.3s ease'
    }}>
      {/* Header */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: '12px 16px',
        background: '#f8f9fa',
        borderBottom: '1px solid #ddd',
        cursor: 'pointer'
      }} onClick={() => setIsExpanded(!isExpanded)}>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <div style={{
            width: '8px',
            height: '8px',
            borderRadius: '50%',
            background: '#28a745'
          }} />
          <span style={{ fontSize: '14px', fontWeight: 'bold' }}>
            Performance
          </span>
        </div>
        
        <div style={{ display: 'flex', gap: '8px' }}>
          <button
            onClick={(e) => {
              e.stopPropagation()
              setIsExpanded(!isExpanded)
            }}
            style={{
              background: 'none',
              border: 'none',
              cursor: 'pointer',
              fontSize: '12px',
              padding: '2px'
            }}
          >
            {isExpanded ? '−' : '+'}
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation()
              onClose()
            }}
            style={{
              background: 'none',
              border: 'none',
              cursor: 'pointer',
              fontSize: '12px',
              padding: '2px'
            }}
          >
            ✕
          </button>
        </div>
      </div>

      {/* Content */}
      {isExpanded && (
        <div style={{
          padding: '16px',
          maxHeight: 'calc(80vh - 60px)',
          overflowY: 'auto'
        }}>
          {/* Core Web Vitals */}
          <div style={{ marginBottom: '20px' }}>
            <h4 style={{ 
              margin: '0 0 12px 0', 
              fontSize: '14px', 
              fontWeight: 'bold',
              color: '#333'
            }}>
              Core Web Vitals
            </h4>
            
            <div style={{ display: 'grid', gap: '8px' }}>
              {coreMetrics.map(metric => {
                const data = metrics[metric]
                const value = data?.current
                const color = getScoreColor(metric, value)
                
                return (
                  <div key={metric} style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    padding: '8px',
                    background: '#f8f9fa',
                    borderRadius: '4px',
                    fontSize: '12px'
                  }}>
                    <span style={{ fontWeight: '500' }}>{metric}</span>
                    <span style={{ 
                      color: color,
                      fontWeight: 'bold'
                    }}>
                      {formatValue(metric, value)}
                    </span>
                  </div>
                )
              })}
            </div>
          </div>

          {/* Other Metrics */}
          {otherMetrics.length > 0 && (
            <div style={{ marginBottom: '20px' }}>
              <h4 style={{ 
                margin: '0 0 12px 0', 
                fontSize: '14px', 
                fontWeight: 'bold',
                color: '#333'
              }}>
                Other Metrics
              </h4>
              
              <div style={{ display: 'grid', gap: '8px' }}>
                {otherMetrics.slice(0, 5).map(metric => {
                  const data = metrics[metric]
                  const value = data?.current
                  
                  return (
                    <div key={metric} style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '8px',
                      background: '#f8f9fa',
                      borderRadius: '4px',
                      fontSize: '12px'
                    }}>
                      <span style={{ fontWeight: '500' }}>
                        {metric.replace(/_/g, ' ')}
                      </span>
                      <span style={{ color: '#666' }}>
                        {typeof value === 'number' ? Math.round(value) : value || 'N/A'}
                      </span>
                    </div>
                  )
                })}
              </div>
            </div>
          )}

          {/* Actions */}
          <div style={{
            display: 'flex',
            gap: '8px',
            paddingTop: '12px',
            borderTop: '1px solid #eee'
          }}>
            <button
              onClick={() => {
                setMetrics({})
                setTimeout(() => {
                  setMetrics(performanceMonitor.getPerformanceSummary())
                }, 100)
              }}
              style={{
                flex: 1,
                padding: '6px 12px',
                background: '#007bff',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                fontSize: '12px',
                cursor: 'pointer'
              }}
            >
              Refresh
            </button>
            
            <button
              onClick={() => performanceMonitor.exportMetrics()}
              style={{
                flex: 1,
                padding: '6px 12px',
                background: '#28a745',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                fontSize: '12px',
                cursor: 'pointer'
              }}
            >
              Export
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

// Performance toggle button for development
export const PerformanceToggle = () => {
  const [showDashboard, setShowDashboard] = useState(false)

  // Only show in development
  if (process.env.NODE_ENV !== 'development') {
    return null
  }

  return (
    <>
      <button
        onClick={() => setShowDashboard(!showDashboard)}
        style={{
          position: 'fixed',
          bottom: '20px',
          left: '20px',
          width: '50px',
          height: '50px',
          borderRadius: '50%',
          background: '#007bff',
          color: 'white',
          border: 'none',
          cursor: 'pointer',
          fontSize: '20px',
          zIndex: 9999,
          boxShadow: '0 2px 8px rgba(0, 0, 0, 0.2)'
        }}
        title="Performance Monitor"
      >
        ⚡
      </button>
      
      <PerformanceDashboard
        isVisible={showDashboard}
        onClose={() => setShowDashboard(false)}
      />
    </>
  )
}

export default PerformanceDashboard