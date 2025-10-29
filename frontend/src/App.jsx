import React, { useEffect, useState } from 'react'
import { AuthProvider } from './contexts/AuthContext'
import { NotificationProvider } from './contexts/NotificationContext'
import { ToastProvider, useToast } from './components/Toast'
import ErrorBoundary from './components/ErrorBoundary'
import LoadingSpinner from './components/LoadingSpinner'
import OfflineIndicator from './components/OfflineIndicator'
import Header from './components/Header'
import ReportForm from './components/ReportForm'
import ReportList from './components/ReportList'
import MapView from './components/MapView'
import MapFilter from './components/MapFilter'
import AuthDemo from './components/AuthDemo'
import AdminDashboard from './components/AdminDashboard'
import LoginForm from './components/LoginForm'
import RegisterForm from './components/RegisterForm'
import ResponsiveLayout from './components/ResponsiveLayout'
import PWAInstallPrompt from './components/PWAInstallPrompt'
import { PerformanceToggle } from './components/PerformanceDashboard'

function AppContent() {
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [mapFilters, setMapFilters] = useState({})
  const [activeTab, setActiveTab] = useState('map') // 'map', 'form', 'list'
  const [selectedComplaint, setSelectedComplaint] = useState(null)
  const [highlightedComplaintId, setHighlightedComplaintId] = useState(null)
  const { success, error: showError } = useToast()

  useEffect(() => {
    fetchReports()
  }, [])

  const fetchReports = async (params = {}) => {
    try {
      setLoading(true)
      setError('')
      
      // Build query parameters for the new API
      const queryParams = new URLSearchParams({
        per_page: '100', // Get more results for client-side filtering
        sort_by: 'created_at',
        sort_order: 'desc',
        ...params
      })
      
      // Use the new complaints endpoint with proper error handling
      const response = await fetch(`http://localhost:8000/api/v1/complaints/?${queryParams}`)
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }
      
      const data = await response.json()
      
      // Handle the new API format
      if (data.complaints && Array.isArray(data.complaints)) {
        setReports(data.complaints)
        success('Complaints loaded successfully')
      } else if (Array.isArray(data)) {
        // Fallback for legacy format
        setReports(data)
        success('Complaints loaded successfully')
      } else {
        setReports([])
      }
    } catch (err) {
      console.error('Failed to fetch reports:', err)
      const errorMessage = 'Failed to load complaints. Please try again.'
      setError(errorMessage)
      showError(errorMessage)
      setReports([])
    } finally {
      setLoading(false)
    }
  }

  const handleFiltersChange = (filters) => {
    setMapFilters(filters)
  }

  const handleReportSubmitted = () => {
    // Refresh reports when a new one is submitted
    fetchReports()
    success('Complaint submitted successfully!')
  }

  const handleComplaintClick = (complaint) => {
    setSelectedComplaint(complaint)
    setHighlightedComplaintId(complaint.id)
    
    // Auto-highlight for 3 seconds
    setTimeout(() => {
      setHighlightedComplaintId(null)
    }, 3000)
  }

  const handleComplaintFromList = (complaint) => {
    setActiveTab('map')
    setSelectedComplaint(complaint)
    setHighlightedComplaintId(complaint.id)
    
    // Auto-highlight for 5 seconds when coming from list
    setTimeout(() => {
      setHighlightedComplaintId(null)
    }, 5000)
  }

  if (loading) {
    return (
      <div className="p-6">
        <LoadingSpinner 
          size="large" 
          message="Loading complaints..." 
          fullScreen={false}
        />
      </div>
    )
  }

  return (
    <div>
      <ResponsiveLayout
        header={
          <Header 
            activeTab={activeTab}
            setActiveTab={setActiveTab}
            reports={reports}
          />
        }
        sidebar={
          activeTab === 'map' ? (
            <div>
              <MapFilter onFiltersChange={handleFiltersChange} />
              
              {/* Quick Stats */}
              <div style={{
                background: 'white',
                padding: '16px',
                borderRadius: '8px',
                boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
                marginTop: '16px'
              }}>
                <h3 style={{ margin: '0 0 12px 0', fontSize: '16px', fontWeight: 'bold' }}>
                  Quick Stats
                </h3>
                <div style={{ fontSize: '14px', color: '#666' }}>
                  <div style={{ marginBottom: '8px' }}>
                    Total Complaints: <strong>{reports.length}</strong>
                  </div>
                  <div style={{ marginBottom: '8px' }}>
                    With Location: <strong>{reports.filter(r => r.latitude && r.longitude).length}</strong>
                  </div>
                  <div style={{ marginBottom: '8px' }}>
                    Open: <strong>{reports.filter(r => !['resolved', 'closed'].includes(r.status)).length}</strong>
                  </div>
                  <div>
                    Resolved: <strong>{reports.filter(r => ['resolved', 'closed'].includes(r.status)).length}</strong>
                  </div>
                </div>
              </div>
            </div>
          ) : null
        }
      >
        {/* Error Message */}
        {error && (
          <div style={{
            background: '#f8d7da',
            color: '#721c24',
            padding: '12px',
            borderRadius: '6px',
            marginBottom: '16px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}>
            <span>{error}</span>
            <button
              onClick={fetchReports}
              style={{
                background: '#721c24',
                color: 'white',
                border: 'none',
                padding: '4px 8px',
                borderRadius: '4px',
                cursor: 'pointer',
                fontSize: '12px'
              }}
            >
              Retry
            </button>
          </div>
        )}

        {/* Tab Content */}
        {activeTab === 'map' && (
          <div>
            {/* Map */}
            <div style={{ 
              height: 'calc(100vh - 200px)', 
              borderRadius: '8px', 
              overflow: 'hidden', 
              boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
              minHeight: '400px'
            }}>
              <MapView 
                reports={reports} 
                filters={mapFilters}
                onComplaintClick={handleComplaintClick}
                highlightedComplaintId={highlightedComplaintId}
              />
            </div>

            {/* Selected Complaint Details Panel */}
            {selectedComplaint && (
              <div style={{
                position: 'fixed',
                bottom: '20px',
                left: '20px',
                right: '20px',
                background: 'white',
                padding: '16px',
                borderRadius: '8px',
                boxShadow: '0 4px 12px rgba(0,0,0,0.2)',
                zIndex: 1001,
                maxHeight: '200px',
                overflow: 'auto'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div style={{ flex: 1 }}>
                    <h4 style={{ margin: '0 0 8px 0', fontSize: '16px', fontWeight: 'bold' }}>
                      {selectedComplaint.title || selectedComplaint.category}
                    </h4>
                    <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                      <span style={{
                        background: '#f8f9fa',
                        padding: '2px 6px',
                        borderRadius: '3px',
                        fontSize: '12px',
                        color: '#495057'
                      }}>
                        {selectedComplaint.category}
                      </span>
                      <span style={{
                        background: getStatusColor(selectedComplaint.status),
                        color: 'white',
                        padding: '2px 6px',
                        borderRadius: '3px',
                        fontSize: '12px'
                      }}>
                        {selectedComplaint.status?.replace('_', ' ').toUpperCase()}
                      </span>
                      <span style={{
                        background: getPriorityColor(selectedComplaint.priority),
                        color: 'white',
                        padding: '2px 6px',
                        borderRadius: '3px',
                        fontSize: '12px'
                      }}>
                        {selectedComplaint.priority?.toUpperCase()}
                      </span>
                    </div>
                    {selectedComplaint.description && (
                      <p style={{ margin: '0 0 8px 0', fontSize: '14px', color: '#666' }}>
                        {selectedComplaint.description}
                      </p>
                    )}
                    <div style={{ fontSize: '12px', color: '#888' }}>
                      {selectedComplaint.address && (
                        <div>📍 {selectedComplaint.address}</div>
                      )}
                      <div>🕒 Created: {new Date(selectedComplaint.created_at).toLocaleString()}</div>
                    </div>
                  </div>
                  <button
                    onClick={() => setSelectedComplaint(null)}
                    style={{
                      background: '#dc3545',
                      color: 'white',
                      border: 'none',
                      padding: '4px 8px',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      fontSize: '12px',
                      marginLeft: '12px'
                    }}
                  >
                    ✕
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'form' && (
          <div style={{ maxWidth: '800px', margin: '0 auto' }}>
            <div style={{
              background: 'white',
              padding: '24px',
              borderRadius: '8px',
              boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
            }}>
              <h2 className="font-bold mb-4" style={{ fontSize: '20px' }}>Submit a New Complaint</h2>
              <ReportForm onReportSubmitted={handleReportSubmitted} />
            </div>
          </div>
        )}

        {activeTab === 'list' && (
          <div>
            <div style={{ 
              display: 'flex', 
              justifyContent: 'space-between', 
              alignItems: 'center',
              marginBottom: '16px'
            }}>
              <h2 className="font-bold" style={{ fontSize: '20px' }}>All Complaints</h2>
              <button
                onClick={fetchReports}
                style={{
                  background: '#28a745',
                  color: 'white',
                  border: 'none',
                  padding: '8px 16px',
                  borderRadius: '4px',
                  cursor: 'pointer',
                  fontSize: '14px'
                }}
              >
                🔄 Refresh
              </button>
            </div>
            <ReportList 
              reports={reports} 
              onComplaintClick={handleComplaintFromList}
            />
          </div>
        )}

        {activeTab === 'auth' && (
          <div style={{ maxWidth: '800px', margin: '0 auto' }}>
            <AuthDemo />
          </div>
        )}

        {activeTab === 'admin' && (
          <AdminDashboard />
        )}

        {activeTab === 'login' && (
          <div style={{ 
            display: 'flex', 
            justifyContent: 'center', 
            alignItems: 'center',
            minHeight: 'calc(100vh - 300px)',
            padding: '20px'
          }}>
            <div>
              <LoginForm 
                onSwitchToRegister={() => setActiveTab('register')}
                onClose={() => setActiveTab('map')}
              />
            </div>
          </div>
        )}

        {activeTab === 'register' && (
          <div style={{ 
            display: 'flex', 
            justifyContent: 'center', 
            alignItems: 'center',
            minHeight: 'calc(100vh - 300px)',
            padding: '20px'
          }}>
            <div>
              <RegisterForm 
                onSwitchToLogin={() => setActiveTab('login')}
                onClose={() => setActiveTab('map')}
              />
            </div>
          </div>
        )}
      </ResponsiveLayout>

      <OfflineIndicator />
      <PWAInstallPrompt />
      <PerformanceToggle />
    </div>
  )
}

export default function App() {
  return (
    <ErrorBoundary>
      <ToastProvider>
        <AuthProvider>
          <NotificationProvider>
            <AppContent />
          </NotificationProvider>
        </AuthProvider>
      </ToastProvider>
    </ErrorBoundary>
  )
}

// Helper functions for status and priority colors
function getStatusColor(status) {
  const colors = {
    'submitted': '#6c757d',
    'under_review': '#ffc107',
    'in_progress': '#007bff',
    'resolved': '#28a745',
    'closed': '#dc3545'
  }
  return colors[status] || '#6c757d'
}

function getPriorityColor(priority) {
  const colors = {
    'low': '#28a745',
    'medium': '#ffc107',
    'high': '#fd7e14',
    'urgent': '#dc3545'
  }
  return colors[priority] || '#6c757d'
}