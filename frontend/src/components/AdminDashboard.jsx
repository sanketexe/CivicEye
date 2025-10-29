import React, { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from './Toast'
import LoadingSpinner from './LoadingSpinner'
import AdminStats from './AdminStats'
import AdminComplaintList from './AdminComplaintList'
import AdminCategoryManager from './AdminCategoryManager'

const AdminDashboard = () => {
  const { user, token } = useAuth()
  const { success, error: showError } = useToast()
  const [activeTab, setActiveTab] = useState('overview')
  const [loading, setLoading] = useState(true)
  const [stats, setStats] = useState(null)

  useEffect(() => {
    if (user?.role === 'admin') {
      fetchAdminStats()
    }
  }, [user])

  const fetchAdminStats = async () => {
    try {
      setLoading(true)
      const response = await fetch('http://localhost:8000/api/v1/admin/statistics', {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const data = await response.json()
      setStats(data)
    } catch (err) {
      console.error('Failed to fetch admin stats:', err)
      showError('Failed to load admin statistics')
    } finally {
      setLoading(false)
    }
  }

  // Check if user has admin access
  if (!user || user.role !== 'admin') {
    return (
      <div style={{
        background: 'white',
        padding: '24px',
        borderRadius: '8px',
        boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
        textAlign: 'center'
      }}>
        <h2 style={{ color: '#dc3545', marginBottom: '16px' }}>Access Denied</h2>
        <p style={{ color: '#666' }}>
          You need administrator privileges to access this dashboard.
        </p>
      </div>
    )
  }

  if (loading) {
    return (
      <div style={{ padding: '24px', textAlign: 'center' }}>
        <LoadingSpinner size="large" message="Loading admin dashboard..." />
      </div>
    )
  }

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto' }}>
      {/* Header */}
      <div style={{
        background: 'white',
        padding: '24px',
        borderRadius: '8px',
        boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
        marginBottom: '24px'
      }}>
        <h1 style={{ 
          fontSize: '28px', 
          fontWeight: 'bold', 
          margin: '0 0 8px 0',
          color: '#333'
        }}>
          Admin Dashboard
        </h1>
        <p style={{ color: '#666', margin: 0 }}>
          Manage complaints, categories, and system analytics
        </p>
      </div>

      {/* Navigation Tabs */}
      <div style={{
        background: 'white',
        borderRadius: '8px',
        boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
        marginBottom: '24px',
        overflow: 'hidden'
      }}>
        <div style={{ display: 'flex', borderBottom: '1px solid #e9ecef' }}>
          {[
            { id: 'overview', label: 'Overview', icon: '📊' },
            { id: 'complaints', label: 'Complaints', icon: '📋' },
            { id: 'categories', label: 'Categories', icon: '📂' },
            { id: 'analytics', label: 'Analytics', icon: '📈' }
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                flex: 1,
                padding: '16px 24px',
                border: 'none',
                background: activeTab === tab.id ? '#007bff' : 'transparent',
                color: activeTab === tab.id ? 'white' : '#666',
                cursor: 'pointer',
                fontSize: '16px',
                fontWeight: activeTab === tab.id ? 'bold' : 'normal',
                transition: 'all 0.2s ease'
              }}
            >
              <span style={{ marginRight: '8px' }}>{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Tab Content */}
      <div>
        {activeTab === 'overview' && (
          <AdminStats 
            stats={stats} 
            onRefresh={fetchAdminStats}
          />
        )}
        
        {activeTab === 'complaints' && (
          <AdminComplaintList 
            onStatsUpdate={fetchAdminStats}
          />
        )}
        
        {activeTab === 'categories' && (
          <AdminCategoryManager 
            onStatsUpdate={fetchAdminStats}
          />
        )}
        
        {activeTab === 'analytics' && (
          <div style={{
            background: 'white',
            padding: '24px',
            borderRadius: '8px',
            boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
            textAlign: 'center'
          }}>
            <h3 style={{ marginBottom: '16px' }}>Advanced Analytics</h3>
            <p style={{ color: '#666' }}>
              Detailed analytics and reporting features coming soon...
            </p>
          </div>
        )}
      </div>
    </div>
  )
}

export default AdminDashboard