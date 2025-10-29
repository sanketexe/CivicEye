import React, { useState } from 'react'
import { useAuth } from '../contexts/AuthContext'

export default function ComplaintDetailModal({ complaint, onClose, onViewOnMap, onStatusUpdate }) {
  const { user } = useAuth()
  const [selectedImageIndex, setSelectedImageIndex] = useState(0)

  if (!complaint) return null

  const images = complaint.files
    ? complaint.files.filter(f => f.file_type && f.file_type.startsWith('image/'))
    : complaint.image_url ? [{ storage_url: complaint.image_url, filename: 'Image' }] : []

  const videos = complaint.files
    ? complaint.files.filter(f => f.file_type && f.file_type.startsWith('video/'))
    : []

  const getStatusColor = (status) => {
    const colors = {
      'submitted': '#6c757d',
      'under_review': '#ffc107',
      'in_progress': '#007bff',
      'resolved': '#28a745',
      'closed': '#dc3545'
    }
    return colors[status] || '#6c757d'
  }

  const getPriorityColor = (priority) => {
    const colors = {
      'low': '#28a745',
      'medium': '#ffc107',
      'high': '#fd7e14',
      'urgent': '#dc3545'
    }
    return colors[priority] || '#6c757d'
  }

  const getStatusIcon = (status) => {
    const icons = {
      'submitted': '📝',
      'under_review': '👀',
      'in_progress': '🔧',
      'resolved': '✅',
      'closed': '🔒'
    }
    return icons[status] || '📝'
  }

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A'
    return new Date(dateString).toLocaleString()
  }

  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget) {
      onClose()
    }
  }

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        background: 'rgba(0,0,0,0.7)',
        zIndex: 1000,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px'
      }}
      onClick={handleBackdropClick}
    >
      <div style={{
        background: 'white',
        borderRadius: '12px',
        maxWidth: '900px',
        width: '100%',
        maxHeight: '90vh',
        overflow: 'auto',
        position: 'relative',
        margin: '0 auto'
      }}>
        {/* Header */}
        <div style={{
          padding: '24px',
          borderBottom: '1px solid #e9ecef',
          position: 'sticky',
          top: 0,
          background: 'white',
          borderRadius: '12px 12px 0 0',
          zIndex: 1001
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div style={{ flex: 1 }}>
              <h2 style={{ margin: '0 0 12px 0', fontSize: '24px', fontWeight: 'bold', color: '#212529' }}>
                {complaint.title || complaint.category}
              </h2>
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <span style={{
                  background: '#f8f9fa',
                  padding: '4px 12px',
                  borderRadius: '6px',
                  fontSize: '14px',
                  color: '#495057',
                  fontWeight: '500'
                }}>
                  {complaint.category}
                </span>
                <span style={{
                  background: getStatusColor(complaint.status),
                  color: 'white',
                  padding: '4px 12px',
                  borderRadius: '6px',
                  fontSize: '14px',
                  fontWeight: '500'
                }}>
                  {getStatusIcon(complaint.status)} {complaint.status?.replace('_', ' ').toUpperCase()}
                </span>
                {complaint.priority && (
                  <span style={{
                    background: getPriorityColor(complaint.priority),
                    color: 'white',
                    padding: '4px 12px',
                    borderRadius: '6px',
                    fontSize: '14px',
                    fontWeight: '500'
                  }}>
                    {complaint.priority.toUpperCase()} PRIORITY
                  </span>
                )}
              </div>
            </div>
            <button
              onClick={onClose}
              style={{
                background: '#dc3545',
                color: 'white',
                border: 'none',
                padding: '8px 12px',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '16px',
                marginLeft: '16px'
              }}
            >
              ✕
            </button>
          </div>
        </div>

        {/* Content */}
        <div style={{ padding: '24px' }}>
          {/* Description */}
          {complaint.description && (
            <div style={{ marginBottom: '24px' }}>
              <h3 style={{ margin: '0 0 12px 0', fontSize: '18px', fontWeight: 'bold', color: '#495057' }}>
                Description
              </h3>
              <p style={{ margin: 0, fontSize: '16px', lineHeight: '1.6', color: '#666' }}>
                {complaint.description}
              </p>
            </div>
          )}

          {/* Location Information */}
          <div style={{ marginBottom: '24px' }}>
            <h3 style={{ margin: '0 0 12px 0', fontSize: '18px', fontWeight: 'bold', color: '#495057' }}>
              📍 Location
            </h3>
            <div style={{ fontSize: '16px', color: '#666' }}>
              {complaint.address && (
                <div style={{ marginBottom: '8px' }}>
                  <strong>Address:</strong> {complaint.address}
                </div>
              )}
              {complaint.landmark && (
                <div style={{ marginBottom: '8px' }}>
                  <strong>Landmark:</strong> {complaint.landmark}
                </div>
              )}
              {complaint.latitude && complaint.longitude && (
                <div style={{ marginBottom: '8px' }}>
                  <strong>Coordinates:</strong> {complaint.latitude.toFixed(6)}, {complaint.longitude.toFixed(6)}
                </div>
              )}
              {onViewOnMap && (complaint.latitude && complaint.longitude) && (
                <button
                  onClick={() => {
                    onViewOnMap(complaint)
                    onClose()
                  }}
                  style={{
                    background: '#007bff',
                    color: 'white',
                    border: 'none',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '14px',
                    marginTop: '8px'
                  }}
                >
                  🗺️ View on Map
                </button>
              )}
            </div>
          </div>

          {/* Images Gallery */}
          {images.length > 0 && (
            <div style={{ marginBottom: '24px' }}>
              <h3 style={{ margin: '0 0 12px 0', fontSize: '18px', fontWeight: 'bold', color: '#495057' }}>
                📸 Images ({images.length})
              </h3>

              {/* Main Image */}
              <div style={{ marginBottom: '12px' }}>
                <img
                  src={images[selectedImageIndex].storage_url}
                  alt={`Complaint image ${selectedImageIndex + 1}`}
                  style={{
                    width: '100%',
                    maxHeight: '400px',
                    objectFit: 'contain',
                    borderRadius: '8px',
                    border: '1px solid #e9ecef',
                    background: '#f8f9fa'
                  }}
                />
              </div>

              {/* Image Thumbnails */}
              {images.length > 1 && (
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  {images.map((image, index) => (
                    <img
                      key={index}
                      src={image.thumbnail_url || image.storage_url}
                      alt={`Thumbnail ${index + 1}`}
                      onClick={() => setSelectedImageIndex(index)}
                      style={{
                        width: '80px',
                        height: '80px',
                        objectFit: 'cover',
                        borderRadius: '6px',
                        border: selectedImageIndex === index ? '3px solid #007bff' : '1px solid #e9ecef',
                        cursor: 'pointer',
                        transition: 'border-color 0.2s ease'
                      }}
                    />
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Videos */}
          {videos.length > 0 && (
            <div style={{ marginBottom: '24px' }}>
              <h3 style={{ margin: '0 0 12px 0', fontSize: '18px', fontWeight: 'bold', color: '#495057' }}>
                🎥 Videos ({videos.length})
              </h3>
              <div style={{ display: 'grid', gap: '12px' }}>
                {videos.map((video, index) => (
                  <video
                    key={index}
                    controls
                    style={{
                      width: '100%',
                      maxHeight: '300px',
                      borderRadius: '8px',
                      border: '1px solid #e9ecef'
                    }}
                  >
                    <source src={video.storage_url} type={video.file_type} />
                    Your browser does not support the video tag.
                  </video>
                ))}
              </div>
            </div>
          )}

          {/* Admin Status Update */}
          {user?.role === 'admin' && onStatusUpdate && (
            <div style={{ marginBottom: '24px' }}>
              <h3 style={{ margin: '0 0 12px 0', fontSize: '18px', fontWeight: 'bold', color: '#495057' }}>
                👨‍💼 Admin Actions
              </h3>
              <div style={{
                background: '#fff3cd',
                padding: '16px',
                borderRadius: '8px',
                border: '1px solid #ffeaa7'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '12px' }}>
                  <label style={{ fontSize: '14px', fontWeight: 'bold' }}>Update Status:</label>
                  <select
                    defaultValue={complaint.status}
                    onChange={(e) => {
                      if (e.target.value !== complaint.status) {
                        const confirmed = confirm(`Are you sure you want to change status from "${complaint.status?.replace('_', ' ')}" to "${e.target.value.replace('_', ' ')}"?`)
                        if (confirmed) {
                          onStatusUpdate(e.target.value)
                        } else {
                          e.target.value = complaint.status
                        }
                      }
                    }}
                    style={{
                      padding: '6px 10px',
                      border: '1px solid #ddd',
                      borderRadius: '4px',
                      fontSize: '14px',
                      background: getStatusColor(complaint.status),
                      color: 'white'
                    }}
                  >
                    <option value="submitted">Submitted</option>
                    <option value="under_review">Under Review</option>
                    <option value="in_progress">In Progress</option>
                    <option value="resolved">Resolved</option>
                    <option value="closed">Closed</option>
                  </select>
                </div>
                <p style={{ margin: 0, fontSize: '12px', color: '#856404' }}>
                  ⚠️ Status changes will be logged and may trigger notifications to the user.
                </p>
              </div>
            </div>
          )}

          {/* Status Timeline */}
          <div style={{ marginBottom: '24px' }}>
            <h3 style={{ margin: '0 0 12px 0', fontSize: '18px', fontWeight: 'bold', color: '#495057' }}>
              📊 Status Timeline
            </h3>
            <div style={{
              background: '#f8f9fa',
              padding: '16px',
              borderRadius: '8px',
              border: '1px solid #e9ecef'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: '8px' }}>
                <div style={{
                  width: '12px',
                  height: '12px',
                  borderRadius: '50%',
                  background: getStatusColor(complaint.status),
                  marginRight: '12px'
                }}></div>
                <span style={{ fontWeight: 'bold', color: '#495057' }}>
                  Current Status: {complaint.status?.replace('_', ' ').toUpperCase()}
                </span>
              </div>

              {/* Status progression */}
              <div style={{ marginTop: '16px' }}>
                {['submitted', 'under_review', 'in_progress', 'resolved'].map((status, index) => {
                  const isActive = complaint.status === status
                  const isPassed = ['submitted', 'under_review', 'in_progress', 'resolved'].indexOf(complaint.status) > index

                  return (
                    <div key={status} style={{ display: 'flex', alignItems: 'center', marginBottom: '8px' }}>
                      <div style={{
                        width: '8px',
                        height: '8px',
                        borderRadius: '50%',
                        background: isActive ? getStatusColor(status) : isPassed ? '#28a745' : '#dee2e6',
                        marginRight: '12px'
                      }}></div>
                      <span style={{
                        color: isActive ? getStatusColor(status) : isPassed ? '#28a745' : '#6c757d',
                        fontWeight: isActive ? 'bold' : 'normal',
                        fontSize: '14px'
                      }}>
                        {status.replace('_', ' ').toUpperCase()}
                      </span>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>

          {/* Metadata */}
          <div style={{
            background: '#f8f9fa',
            padding: '16px',
            borderRadius: '8px',
            border: '1px solid #e9ecef'
          }}>
            <h3 style={{ margin: '0 0 12px 0', fontSize: '16px', fontWeight: 'bold', color: '#495057' }}>
              ℹ️ Details
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '12px', fontSize: '14px' }}>
              <div>
                <strong>Complaint ID:</strong><br />
                <span style={{ fontFamily: 'monospace', color: '#6c757d' }}>{complaint.id}</span>
              </div>
              <div>
                <strong>Created:</strong><br />
                {formatDate(complaint.created_at)}
              </div>
              {complaint.updated_at && complaint.updated_at !== complaint.created_at && (
                <div>
                  <strong>Last Updated:</strong><br />
                  {formatDate(complaint.updated_at)}
                </div>
              )}
              {complaint.resolved_at && (
                <div>
                  <strong>Resolved:</strong><br />
                  {formatDate(complaint.resolved_at)}
                </div>
              )}
              {complaint.user && (
                <div>
                  <strong>Submitted by:</strong><br />
                  {complaint.user.name || complaint.user.email || 'Anonymous'}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}