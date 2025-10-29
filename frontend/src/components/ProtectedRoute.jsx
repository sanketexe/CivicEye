import React from 'react'
import { useAuth } from '../contexts/AuthContext'

const ProtectedRoute = ({ children, fallback = null, requireAuth = true }) => {
  const { isAuthenticated, loading } = useAuth()

  if (loading) {
    return (
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        height: '200px',
        fontSize: '16px',
        color: '#666'
      }}>
        Loading...
      </div>
    )
  }

  if (requireAuth && !isAuthenticated) {
    return fallback || (
      <div style={{
        background: '#fff3cd',
        color: '#856404',
        padding: '16px',
        borderRadius: '6px',
        textAlign: 'center',
        margin: '20px 0'
      }}>
        <h3 style={{ margin: '0 0 8px 0' }}>Authentication Required</h3>
        <p style={{ margin: 0 }}>
          Please sign in to access this feature.
        </p>
      </div>
    )
  }

  if (!requireAuth && isAuthenticated) {
    return fallback || null
  }

  return children
}

export default ProtectedRoute