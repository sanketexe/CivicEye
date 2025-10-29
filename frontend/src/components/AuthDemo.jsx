import React, { useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import AuthModal from './AuthModal'
import UserProfile from './UserProfile'

const AuthDemo = () => {
  const { user, isAuthenticated, logout } = useAuth()
  const [showAuthModal, setShowAuthModal] = useState(false)
  const [showProfile, setShowProfile] = useState(false)
  const [authMode, setAuthMode] = useState('login')

  const handleAuthClick = (mode) => {
    setAuthMode(mode)
    setShowAuthModal(true)
  }

  return (
    <div style={{
      background: 'white',
      padding: '24px',
      borderRadius: '8px',
      boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
      maxWidth: '600px',
      margin: '0 auto'
    }}>
      <h2 style={{ margin: '0 0 16px 0', fontSize: '20px', fontWeight: 'bold' }}>
        Authentication Demo
      </h2>

      {isAuthenticated ? (
        <div>
          <div style={{
            background: '#d4edda',
            color: '#155724',
            padding: '16px',
            borderRadius: '6px',
            marginBottom: '16px'
          }}>
            <h3 style={{ margin: '0 0 8px 0' }}>Welcome back!</h3>
            <p style={{ margin: '0 0 8px 0' }}>
              <strong>Name:</strong> {user?.name}
            </p>
            <p style={{ margin: '0 0 8px 0' }}>
              <strong>Email:</strong> {user?.email}
            </p>
            <p style={{ margin: '0 0 8px 0' }}>
              <strong>Role:</strong> {user?.role || 'Citizen'}
            </p>
            {user?.phone && (
              <p style={{ margin: '0 0 8px 0' }}>
                <strong>Phone:</strong> {user.phone}
              </p>
            )}
            <p style={{ margin: 0, fontSize: '12px', color: '#666' }}>
              Member since: {new Date(user?.created_at).toLocaleDateString()}
            </p>
          </div>

          <div style={{ display: 'flex', gap: '12px' }}>
            <button
              onClick={() => setShowProfile(true)}
              style={{
                background: '#007bff',
                color: 'white',
                border: 'none',
                padding: '10px 16px',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px'
              }}
            >
              Edit Profile
            </button>
            <button
              onClick={logout}
              style={{
                background: '#dc3545',
                color: 'white',
                border: 'none',
                padding: '10px 16px',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px'
              }}
            >
              Sign Out
            </button>
          </div>
        </div>
      ) : (
        <div>
          <div style={{
            background: '#fff3cd',
            color: '#856404',
            padding: '16px',
            borderRadius: '6px',
            marginBottom: '16px'
          }}>
            <h3 style={{ margin: '0 0 8px 0' }}>Not Signed In</h3>
            <p style={{ margin: 0 }}>
              Please sign in or create an account to access all features.
            </p>
          </div>

          <div style={{ display: 'flex', gap: '12px' }}>
            <button
              onClick={() => handleAuthClick('login')}
              style={{
                background: '#007bff',
                color: 'white',
                border: 'none',
                padding: '10px 16px',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px'
              }}
            >
              Sign In
            </button>
            <button
              onClick={() => handleAuthClick('register')}
              style={{
                background: '#28a745',
                color: 'white',
                border: 'none',
                padding: '10px 16px',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px'
              }}
            >
              Sign Up
            </button>
          </div>
        </div>
      )}

      {/* Authentication Modal */}
      <AuthModal
        isOpen={showAuthModal}
        onClose={() => setShowAuthModal(false)}
        initialMode={authMode}
      />

      {/* User Profile Modal */}
      <UserProfile
        isOpen={showProfile}
        onClose={() => setShowProfile(false)}
      />
    </div>
  )
}

export default AuthDemo