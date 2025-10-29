import React from 'react'
import { useAuth } from '../contexts/AuthContext'

const AuthStatus = () => {
  const { user, isAuthenticated, loading } = useAuth()

  if (loading) {
    return (
      <div style={{
        background: '#f8f9fa',
        padding: '8px 12px',
        borderRadius: '6px',
        fontSize: '12px',
        color: '#666'
      }}>
        Checking authentication...
      </div>
    )
  }

  if (!isAuthenticated) {
    return (
      <div style={{
        background: '#fff3cd',
        color: '#856404',
        padding: '8px 12px',
        borderRadius: '6px',
        fontSize: '12px'
      }}>
        Not signed in
      </div>
    )
  }

  return (
    <div style={{
      background: '#d4edda',
      color: '#155724',
      padding: '8px 12px',
      borderRadius: '6px',
      fontSize: '12px'
    }}>
      Signed in as {user?.name} ({user?.email})
    </div>
  )
}

export default AuthStatus