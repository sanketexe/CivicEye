import React from 'react'
import LoadingSpinner from './LoadingSpinner'

const AdminStats = ({ stats, onRefresh }) => {
  if (!stats) {
    return (
      <div style={{ textAlign: 'center', padding: '24px' }}>
        <LoadingSpinner message="Loading statistics..." />
      </div>
    )
  }

  const statCards = [
    {
      title: 'Total Complaints',
      value: stats.total_complaints,
      icon: '📋',
      color: '#007bff'
    },
    {
      title: 'Recent (30 days)',
      value: stats.recent_complaints_30_days,
      icon: '📅',
      color: '#28a745'
    },
    {
      title: 'Avg Resolution Time',
      value: stats.average_resolution_hours 
        ? `${Math.round(stats.average_resolution_hours)}h`
        : 'N/A',
      icon: '⏱️',
      color: '#ffc107'
    },
    {
      title: 'Open Complaints',
      value: (stats.status_counts?.submitted || 0) + 
             (stats.status_counts?.under_review || 0) + 
             (stats.status_counts?.in_progress || 0),
      icon: '🔓',
      color: '#fd7e14'
    }
  ]

  return (
    <div>
      {/* Quick Stats Cards */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
        gap: '20px',
        marginBottom: '32px'
      }}>
        {statCards.map((card, index) => (
          <div
            key={index}
            style={{
              background: 'white',
              padding: '24px',
              borderRadius: '8px',
              boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
              borderLeft: `4px solid ${card.color}`
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', marginBottom: '12px' }}>
              <span style={{ fontSize: '24px', marginRight: '12px' }}>{card.icon}</span>
              <h3 style={{ 
                fontSize: '16px', 
                fontWeight: 'bold', 
                margin: 0,
                color: '#333'
              }}>
                {card.title}
              </h3>
            </div>
            <div style={{ 
              fontSize: '32px', 
              fontWeight: 'bold', 
              color: card.color 
            }}>
              {card.value}
            </div>
          </div>
        ))}
      </div>

      {/* Status Distribution */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))',
        gap: '24px'
      }}>
        {/* Status Breakdown */}
        <div style={{
          background: 'white',
          padding: '24px',
          borderRadius: '8px',
          boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
        }}>
          <div style={{ 
            display: 'flex', 
            justifyContent: 'space-between', 
            alignItems: 'center',
            marginBottom: '20px'
          }}>
            <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0 }}>
              Status Distribution
            </h3>
            <button
              onClick={onRefresh}
              style={{
                background: '#007bff',
                color: 'white',
                border: 'none',
                padding: '6px 12px',
                borderRadius: '4px',
                cursor: 'pointer',
                fontSize: '12px'
              }}
            >
              🔄 Refresh
            </button>
          </div>
          
          {stats.status_counts && Object.keys(stats.status_counts).length > 0 ? (
            <div style={{ space: '12px' }}>
              {Object.entries(stats.status_counts).map(([status, count]) => (
                <div key={status} style={{ marginBottom: '12px' }}>
                  <div style={{ 
                    display: 'flex', 
                    justifyContent: 'space-between',
                    marginBottom: '4px'
                  }}>
                    <span style={{ 
                      fontSize: '14px',
                      textTransform: 'capitalize'
                    }}>
                      {status.replace('_', ' ')}
                    </span>
                    <span style={{ 
                      fontSize: '14px', 
                      fontWeight: 'bold',
                      color: getStatusColor(status)
                    }}>
                      {count}
                    </span>
                  </div>
                  <div style={{
                    background: '#f8f9fa',
                    height: '8px',
                    borderRadius: '4px',
                    overflow: 'hidden'
                  }}>
                    <div style={{
                      background: getStatusColor(status),
                      height: '100%',
                      width: `${(count / stats.total_complaints) * 100}%`,
                      transition: 'width 0.3s ease'
                    }} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: '#666', textAlign: 'center' }}>No status data available</p>
          )}
        </div>

        {/* Category Breakdown */}
        <div style={{
          background: 'white',
          padding: '24px',
          borderRadius: '8px',
          boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
        }}>
          <h3 style={{ 
            fontSize: '18px', 
            fontWeight: 'bold', 
            margin: '0 0 20px 0' 
          }}>
            Category Distribution
          </h3>
          
          {stats.category_counts && Object.keys(stats.category_counts).length > 0 ? (
            <div style={{ space: '12px' }}>
              {Object.entries(stats.category_counts)
                .sort(([,a], [,b]) => b - a)
                .slice(0, 8) // Show top 8 categories
                .map(([category, count]) => (
                <div key={category} style={{ marginBottom: '12px' }}>
                  <div style={{ 
                    display: 'flex', 
                    justifyContent: 'space-between',
                    marginBottom: '4px'
                  }}>
                    <span style={{ fontSize: '14px' }}>{category}</span>
                    <span style={{ 
                      fontSize: '14px', 
                      fontWeight: 'bold',
                      color: '#007bff'
                    }}>
                      {count}
                    </span>
                  </div>
                  <div style={{
                    background: '#f8f9fa',
                    height: '8px',
                    borderRadius: '4px',
                    overflow: 'hidden'
                  }}>
                    <div style={{
                      background: '#007bff',
                      height: '100%',
                      width: `${(count / stats.total_complaints) * 100}%`,
                      transition: 'width 0.3s ease'
                    }} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: '#666', textAlign: 'center' }}>No category data available</p>
          )}
        </div>

        {/* Priority Distribution */}
        <div style={{
          background: 'white',
          padding: '24px',
          borderRadius: '8px',
          boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
        }}>
          <h3 style={{ 
            fontSize: '18px', 
            fontWeight: 'bold', 
            margin: '0 0 20px 0' 
          }}>
            Priority Distribution
          </h3>
          
          {stats.priority_counts && Object.keys(stats.priority_counts).length > 0 ? (
            <div style={{ space: '12px' }}>
              {Object.entries(stats.priority_counts).map(([priority, count]) => (
                <div key={priority} style={{ marginBottom: '12px' }}>
                  <div style={{ 
                    display: 'flex', 
                    justifyContent: 'space-between',
                    marginBottom: '4px'
                  }}>
                    <span style={{ 
                      fontSize: '14px',
                      textTransform: 'capitalize'
                    }}>
                      {priority}
                    </span>
                    <span style={{ 
                      fontSize: '14px', 
                      fontWeight: 'bold',
                      color: getPriorityColor(priority)
                    }}>
                      {count}
                    </span>
                  </div>
                  <div style={{
                    background: '#f8f9fa',
                    height: '8px',
                    borderRadius: '4px',
                    overflow: 'hidden'
                  }}>
                    <div style={{
                      background: getPriorityColor(priority),
                      height: '100%',
                      width: `${(count / stats.total_complaints) * 100}%`,
                      transition: 'width 0.3s ease'
                    }} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: '#666', textAlign: 'center' }}>No priority data available</p>
          )}
        </div>
      </div>
    </div>
  )
}

// Helper functions for colors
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

export default AdminStats