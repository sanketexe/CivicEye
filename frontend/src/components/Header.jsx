import React, { useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import UserProfile from './UserProfile'
import NotificationCenter from './NotificationCenter'

const Header = ({ activeTab, setActiveTab, reports }) => {
  const { user, isAuthenticated } = useAuth()
  const [showProfile, setShowProfile] = useState(false)

  const handleProfileClick = () => {
    setShowProfile(true)
  }

  return (
    <>
      <header style={{ marginBottom: '24px' }}>
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between', 
          alignItems: 'center',
          marginBottom: '16px'
        }}>
          <h1 className="text-2xl font-bold">CivicEye - Civic Complaint Platform</h1>
          
          {/* Authentication Controls */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            {isAuthenticated ? (
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <span style={{ 
                  fontSize: '14px', 
                  color: '#666',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}>
                  👋 Welcome, <strong>{user?.name}</strong>
                </span>
                <NotificationCenter />
                <button
                  onClick={handleProfileClick}
                  style={{
                    background: '#f8f9fa',
                    border: '1px solid #dee2e6',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '14px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                >
                  👤 Profile
                </button>
              </div>
            ) : (
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={() => setActiveTab('login')}
                  style={{
                    background: '#007bff',
                    color: 'white',
                    border: 'none',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '14px'
                  }}
                >
                  Sign In
                </button>
                <button
                  onClick={() => setActiveTab('register')}
                  style={{
                    background: '#28a745',
                    color: 'white',
                    border: 'none',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '14px'
                  }}
                >
                  Sign Up
                </button>
              </div>
            )}
          </div>
        </div>
        
        {/* Navigation Tabs */}
        <div style={{ 
          display: 'flex', 
          gap: '8px', 
          borderBottom: '2px solid #e9ecef',
          marginBottom: '16px'
        }}>
          {[
            { id: 'map', label: '🗺️ Map View', count: reports.length },
            { id: 'form', label: '📝 Submit Complaint' },
            { id: 'list', label: '📋 All Complaints', count: reports.length },
            { id: 'auth', label: '🔐 Auth Demo' },
            ...(user?.role === 'admin' ? [{ id: 'admin', label: '👨‍💼 Admin Dashboard' }] : [])
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                padding: '12px 16px',
                border: 'none',
                background: activeTab === tab.id ? '#007bff' : 'transparent',
                color: activeTab === tab.id ? 'white' : '#495057',
                borderRadius: '8px 8px 0 0',
                cursor: 'pointer',
                fontSize: '14px',
                fontWeight: activeTab === tab.id ? 'bold' : 'normal',
                transition: 'all 0.2s ease'
              }}
            >
              {tab.label}
              {tab.count !== undefined && (
                <span style={{
                  marginLeft: '8px',
                  background: activeTab === tab.id ? 'rgba(255,255,255,0.2)' : '#e9ecef',
                  padding: '2px 6px',
                  borderRadius: '12px',
                  fontSize: '12px'
                }}>
                  {tab.count}
                </span>
              )}
            </button>
          ))}
        </div>
      </header>

      {/* User Profile Modal */}
      <UserProfile
        isOpen={showProfile}
        onClose={() => setShowProfile(false)}
      />
    </>
  )
}

export default Header