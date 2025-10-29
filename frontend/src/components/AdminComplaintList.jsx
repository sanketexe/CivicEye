import React, { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from './Toast'
import LoadingSpinner from './LoadingSpinner'
import ComplaintDetailModal from './ComplaintDetailModal'

const AdminComplaintList = ({ onStatsUpdate }) => {
  const { token } = useAuth()
  const { success, error: showError } = useToast()
  const [complaints, setComplaints] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedComplaints, setSelectedComplaints] = useState([])
  const [filters, setFilters] = useState({
    status: '',
    category: '',
    priority: '',
    search: ''
  })
  const [selectedComplaint, setSelectedComplaint] = useState(null)
  const [showDetailModal, setShowDetailModal] = useState(false)
  const [bulkAction, setBulkAction] = useState('')
  const [bulkLoading, setBulkLoading] = useState(false)

  useEffect(() => {
    fetchComplaints()
  }, [filters])

  const fetchComplaints = async () => {
    try {
      setLoading(true)
      const queryParams = new URLSearchParams({
        limit: '100',
        offset: '0',
        ...(filters.status && { status: filters.status }),
        ...(filters.category && { category: filters.category }),
        ...(filters.priority && { priority: filters.priority })
      })

      const response = await fetch(`http://localhost:8000/api/v1/admin/complaints?${queryParams}`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const data = await response.json()
      let filteredComplaints = Array.isArray(data) ? data : []

      // Apply client-side search filter
      if (filters.search) {
        const searchTerm = filters.search.toLowerCase()
        filteredComplaints = filteredComplaints.filter(complaint =>
          complaint.title?.toLowerCase().includes(searchTerm) ||
          complaint.description?.toLowerCase().includes(searchTerm) ||
          complaint.address?.toLowerCase().includes(searchTerm) ||
          complaint.category?.toLowerCase().includes(searchTerm)
        )
      }

      setComplaints(filteredComplaints)
    } catch (err) {
      console.error('Failed to fetch complaints:', err)
      showError('Failed to load complaints')
      setComplaints([])
    } finally {
      setLoading(false)
    }
  }

  const handleStatusUpdate = async (complaintId, newStatus, notes = '') => {
    try {
      const response = await fetch(`http://localhost:8000/api/v1/admin/complaints/${complaintId}/status`, {
        method: 'PUT',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          status: newStatus,
          notes: notes
        })
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      success(`Complaint status updated to ${newStatus.replace('_', ' ')}`)
      fetchComplaints()
      onStatsUpdate?.()
    } catch (err) {
      console.error('Failed to update status:', err)
      showError('Failed to update complaint status')
    }
  }

  const handleBulkStatusUpdate = async () => {
    if (!bulkAction || selectedComplaints.length === 0) {
      showError('Please select complaints and an action')
      return
    }

    try {
      setBulkLoading(true)
      const response = await fetch('http://localhost:8000/api/v1/admin/complaints/bulk-status-update', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          complaint_ids: selectedComplaints,
          status: bulkAction,
          notes: `Bulk update to ${bulkAction.replace('_', ' ')}`
        })
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const result = await response.json()
      success(`Bulk update completed: ${result.data?.successful_updates || 0} successful`)
      setSelectedComplaints([])
      setBulkAction('')
      fetchComplaints()
      onStatsUpdate?.()
    } catch (err) {
      console.error('Failed to perform bulk update:', err)
      showError('Failed to perform bulk update')
    } finally {
      setBulkLoading(false)
    }
  }

  const handleComplaintSelect = (complaintId) => {
    setSelectedComplaints(prev => 
      prev.includes(complaintId)
        ? prev.filter(id => id !== complaintId)
        : [...prev, complaintId]
    )
  }

  const handleSelectAll = () => {
    if (selectedComplaints.length === complaints.length) {
      setSelectedComplaints([])
    } else {
      setSelectedComplaints(complaints.map(c => c.id))
    }
  }

  const handleComplaintClick = (complaint) => {
    setSelectedComplaint(complaint)
    setShowDetailModal(true)
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '24px' }}>
        <LoadingSpinner message="Loading complaints..." />
      </div>
    )
  }

  return (
    <div>
      {/* Filters and Search */}
      <div style={{
        background: 'white',
        padding: '20px',
        borderRadius: '8px',
        boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
        marginBottom: '20px'
      }}>
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '16px',
          marginBottom: '16px'
        }}>
          <input
            type="text"
            placeholder="Search complaints..."
            value={filters.search}
            onChange={(e) => setFilters(prev => ({ ...prev, search: e.target.value }))}
            style={{
              padding: '8px 12px',
              border: '1px solid #ddd',
              borderRadius: '4px',
              fontSize: '14px'
            }}
          />
          
          <select
            value={filters.status}
            onChange={(e) => setFilters(prev => ({ ...prev, status: e.target.value }))}
            style={{
              padding: '8px 12px',
              border: '1px solid #ddd',
              borderRadius: '4px',
              fontSize: '14px'
            }}
          >
            <option value="">All Statuses</option>
            <option value="submitted">Submitted</option>
            <option value="under_review">Under Review</option>
            <option value="in_progress">In Progress</option>
            <option value="resolved">Resolved</option>
            <option value="closed">Closed</option>
          </select>

          <select
            value={filters.category}
            onChange={(e) => setFilters(prev => ({ ...prev, category: e.target.value }))}
            style={{
              padding: '8px 12px',
              border: '1px solid #ddd',
              borderRadius: '4px',
              fontSize: '14px'
            }}
          >
            <option value="">All Categories</option>
            <option value="Roads">Roads</option>
            <option value="Garbage">Garbage</option>
            <option value="Traffic Signals">Traffic Signals</option>
            <option value="Street Lights">Street Lights</option>
            <option value="Water Issues">Water Issues</option>
            <option value="Parks">Parks</option>
            <option value="Noise">Noise</option>
            <option value="Other">Other</option>
          </select>

          <select
            value={filters.priority}
            onChange={(e) => setFilters(prev => ({ ...prev, priority: e.target.value }))}
            style={{
              padding: '8px 12px',
              border: '1px solid #ddd',
              borderRadius: '4px',
              fontSize: '14px'
            }}
          >
            <option value="">All Priorities</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </select>
        </div>

        {/* Bulk Actions */}
        {selectedComplaints.length > 0 && (
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            padding: '12px',
            background: '#f8f9fa',
            borderRadius: '4px',
            border: '1px solid #dee2e6'
          }}>
            <span style={{ fontSize: '14px', fontWeight: 'bold' }}>
              {selectedComplaints.length} selected
            </span>
            
            <select
              value={bulkAction}
              onChange={(e) => setBulkAction(e.target.value)}
              style={{
                padding: '6px 10px',
                border: '1px solid #ddd',
                borderRadius: '4px',
                fontSize: '14px'
              }}
            >
              <option value="">Select Action</option>
              <option value="under_review">Mark Under Review</option>
              <option value="in_progress">Mark In Progress</option>
              <option value="resolved">Mark Resolved</option>
              <option value="closed">Mark Closed</option>
            </select>

            <button
              onClick={handleBulkStatusUpdate}
              disabled={!bulkAction || bulkLoading}
              style={{
                background: bulkAction ? '#007bff' : '#6c757d',
                color: 'white',
                border: 'none',
                padding: '6px 12px',
                borderRadius: '4px',
                cursor: bulkAction && !bulkLoading ? 'pointer' : 'not-allowed',
                fontSize: '14px'
              }}
            >
              {bulkLoading ? 'Updating...' : 'Apply'}
            </button>

            <button
              onClick={() => setSelectedComplaints([])}
              style={{
                background: '#6c757d',
                color: 'white',
                border: 'none',
                padding: '6px 12px',
                borderRadius: '4px',
                cursor: 'pointer',
                fontSize: '14px'
              }}
            >
              Clear Selection
            </button>
          </div>
        )}
      </div>

      {/* Complaints Table */}
      <div style={{
        background: 'white',
        borderRadius: '8px',
        boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
        overflow: 'hidden'
      }}>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '16px 20px',
          borderBottom: '1px solid #e9ecef'
        }}>
          <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 'bold' }}>
            Complaints ({complaints.length})
          </h3>
          
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <label style={{ display: 'flex', alignItems: 'center', fontSize: '14px' }}>
              <input
                type="checkbox"
                checked={selectedComplaints.length === complaints.length && complaints.length > 0}
                onChange={handleSelectAll}
                style={{ marginRight: '8px' }}
              />
              Select All
            </label>
            
            <button
              onClick={fetchComplaints}
              style={{
                background: '#28a745',
                color: 'white',
                border: 'none',
                padding: '6px 12px',
                borderRadius: '4px',
                cursor: 'pointer',
                fontSize: '14px'
              }}
            >
              🔄 Refresh
            </button>
          </div>
        </div>

        {complaints.length === 0 ? (
          <div style={{ padding: '40px', textAlign: 'center', color: '#666' }}>
            No complaints found matching your filters.
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ background: '#f8f9fa' }}>
                  <th style={{ padding: '12px', textAlign: 'left', width: '40px' }}>
                    <input
                      type="checkbox"
                      checked={selectedComplaints.length === complaints.length && complaints.length > 0}
                      onChange={handleSelectAll}
                    />
                  </th>
                  <th style={{ padding: '12px', textAlign: 'left', fontSize: '14px', fontWeight: 'bold' }}>
                    Title
                  </th>
                  <th style={{ padding: '12px', textAlign: 'left', fontSize: '14px', fontWeight: 'bold' }}>
                    Category
                  </th>
                  <th style={{ padding: '12px', textAlign: 'left', fontSize: '14px', fontWeight: 'bold' }}>
                    Status
                  </th>
                  <th style={{ padding: '12px', textAlign: 'left', fontSize: '14px', fontWeight: 'bold' }}>
                    Priority
                  </th>
                  <th style={{ padding: '12px', textAlign: 'left', fontSize: '14px', fontWeight: 'bold' }}>
                    Created
                  </th>
                  <th style={{ padding: '12px', textAlign: 'left', fontSize: '14px', fontWeight: 'bold' }}>
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {complaints.map((complaint) => (
                  <tr
                    key={complaint.id}
                    style={{
                      borderBottom: '1px solid #e9ecef',
                      background: selectedComplaints.includes(complaint.id) ? '#f8f9fa' : 'white'
                    }}
                  >
                    <td style={{ padding: '12px' }}>
                      <input
                        type="checkbox"
                        checked={selectedComplaints.includes(complaint.id)}
                        onChange={() => handleComplaintSelect(complaint.id)}
                      />
                    </td>
                    <td 
                      style={{ 
                        padding: '12px', 
                        fontSize: '14px',
                        cursor: 'pointer',
                        color: '#007bff'
                      }}
                      onClick={() => handleComplaintClick(complaint)}
                    >
                      <div style={{ fontWeight: 'bold', marginBottom: '4px' }}>
                        {complaint.title || 'Untitled'}
                      </div>
                      {complaint.description && (
                        <div style={{ 
                          color: '#666', 
                          fontSize: '12px',
                          maxWidth: '200px',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                          whiteSpace: 'nowrap'
                        }}>
                          {complaint.description}
                        </div>
                      )}
                    </td>
                    <td style={{ padding: '12px', fontSize: '14px' }}>
                      <span style={{
                        background: '#f8f9fa',
                        padding: '2px 6px',
                        borderRadius: '3px',
                        fontSize: '12px'
                      }}>
                        {complaint.category}
                      </span>
                    </td>
                    <td style={{ padding: '12px', fontSize: '14px' }}>
                      <select
                        value={complaint.status}
                        onChange={(e) => handleStatusUpdate(complaint.id, e.target.value)}
                        style={{
                          background: getStatusColor(complaint.status),
                          color: 'white',
                          border: 'none',
                          padding: '4px 8px',
                          borderRadius: '3px',
                          fontSize: '12px',
                          cursor: 'pointer'
                        }}
                      >
                        <option value="submitted">Submitted</option>
                        <option value="under_review">Under Review</option>
                        <option value="in_progress">In Progress</option>
                        <option value="resolved">Resolved</option>
                        <option value="closed">Closed</option>
                      </select>
                    </td>
                    <td style={{ padding: '12px', fontSize: '14px' }}>
                      <span style={{
                        background: getPriorityColor(complaint.priority),
                        color: 'white',
                        padding: '2px 6px',
                        borderRadius: '3px',
                        fontSize: '12px'
                      }}>
                        {complaint.priority?.toUpperCase()}
                      </span>
                    </td>
                    <td style={{ padding: '12px', fontSize: '14px', color: '#666' }}>
                      {new Date(complaint.created_at).toLocaleDateString()}
                    </td>
                    <td style={{ padding: '12px' }}>
                      <button
                        onClick={() => handleComplaintClick(complaint)}
                        style={{
                          background: '#007bff',
                          color: 'white',
                          border: 'none',
                          padding: '4px 8px',
                          borderRadius: '3px',
                          cursor: 'pointer',
                          fontSize: '12px'
                        }}
                      >
                        View Details
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Complaint Detail Modal */}
      {showDetailModal && selectedComplaint && (
        <ComplaintDetailModal
          complaint={selectedComplaint}
          onClose={() => {
            setShowDetailModal(false)
            setSelectedComplaint(null)
          }}
          onStatusUpdate={(newStatus) => {
            handleStatusUpdate(selectedComplaint.id, newStatus)
            setShowDetailModal(false)
            setSelectedComplaint(null)
          }}
        />
      )}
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

export default AdminComplaintList