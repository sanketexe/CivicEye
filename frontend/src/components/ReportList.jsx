import React, { useState, useMemo } from 'react'
import ComplaintDetailModal from './ComplaintDetailModal'

export default function ReportList({ reports, onComplaintClick }) {
  const [sortBy, setSortBy] = useState('created_at')
  const [sortOrder, setSortOrder] = useState('desc')
  const [filterStatus, setFilterStatus] = useState('all')
  const [filterCategory, setFilterCategory] = useState('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [currentPage, setCurrentPage] = useState(1)
  const [itemsPerPage, setItemsPerPage] = useState(12)
  const [selectedComplaint, setSelectedComplaint] = useState(null)

  if (!reports || reports.length === 0) {
    return (
      <div style={{
        textAlign: 'center',
        padding: '40px',
        color: '#666',
        fontSize: '16px'
      }}>
        <div style={{ fontSize: '48px', marginBottom: '16px' }}>📋</div>
        <div>No complaints found</div>
        <div style={{ fontSize: '14px', marginTop: '8px' }}>
          Submit your first complaint to get started!
        </div>
      </div>
    )
  }

  // Filter, search, sort and paginate reports
  const { filteredReports, paginatedReports, totalPages, totalResults } = useMemo(() => {
    let filtered = reports.filter(report => {
      // Status filter
      if (filterStatus !== 'all' && report.status !== filterStatus) return false
      
      // Category filter
      if (filterCategory !== 'all' && report.category !== filterCategory) return false
      
      // Search query filter
      if (searchQuery.trim()) {
        const query = searchQuery.toLowerCase()
        const searchableText = [
          report.title,
          report.description,
          report.category,
          report.address,
          report.landmark,
          report.id
        ].filter(Boolean).join(' ').toLowerCase()
        
        if (!searchableText.includes(query)) return false
      }
      
      return true
    })

    // Sort reports
    filtered.sort((a, b) => {
      let aVal = a[sortBy]
      let bVal = b[sortBy]
      
      if (sortBy === 'created_at' || sortBy === 'updated_at') {
        aVal = new Date(aVal)
        bVal = new Date(bVal)
      }
      
      if (sortOrder === 'asc') {
        return aVal > bVal ? 1 : -1
      } else {
        return aVal < bVal ? 1 : -1
      }
    })

    // Pagination
    const totalPages = Math.ceil(filtered.length / itemsPerPage)
    const startIndex = (currentPage - 1) * itemsPerPage
    const paginated = filtered.slice(startIndex, startIndex + itemsPerPage)

    return {
      filteredReports: filtered,
      paginatedReports: paginated,
      totalPages,
      totalResults: filtered.length
    }
  }, [reports, filterStatus, filterCategory, searchQuery, sortBy, sortOrder, currentPage, itemsPerPage])

  // Reset to first page when filters change
  React.useEffect(() => {
    setCurrentPage(1)
  }, [filterStatus, filterCategory, searchQuery, sortBy, sortOrder])

  const getStatusBadge = (status) => {
    const colors = {
      'submitted': '#6c757d',
      'under_review': '#ffc107',
      'in_progress': '#007bff',
      'resolved': '#28a745',
      'closed': '#dc3545'
    }
    
    return (
      <span style={{
        background: colors[status] || '#6c757d',
        color: 'white',
        padding: '2px 8px',
        borderRadius: '12px',
        fontSize: '11px',
        fontWeight: 'bold'
      }}>
        {status?.replace('_', ' ').toUpperCase()}
      </span>
    )
  }

  const getPriorityBadge = (priority) => {
    const colors = {
      'low': '#28a745',
      'medium': '#ffc107',
      'high': '#fd7e14',
      'urgent': '#dc3545'
    }
    
    return (
      <span style={{
        background: colors[priority] || '#6c757d',
        color: 'white',
        padding: '2px 8px',
        borderRadius: '12px',
        fontSize: '11px',
        fontWeight: 'bold',
        marginLeft: '4px'
      }}>
        {priority?.toUpperCase()}
      </span>
    )
  }

  const categories = ['all', ...new Set(reports.map(r => r.category))]
  const statuses = ['all', ...new Set(reports.map(r => r.status))]

  const handleComplaintDetail = (complaint) => {
    setSelectedComplaint(complaint)
  }

  const closeDetailModal = () => {
    setSelectedComplaint(null)
  }

  return (
    <div>
      {/* Search and Filters */}
      <div style={{
        background: 'white',
        padding: '20px',
        borderRadius: '8px',
        boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
        marginBottom: '20px'
      }}>
        {/* Search Bar */}
        <div style={{ marginBottom: '16px' }}>
          <label style={{ display: 'block', fontSize: '14px', fontWeight: 'bold', marginBottom: '8px' }}>
            🔍 Search Complaints
          </label>
          <input
            type="text"
            placeholder="Search by title, description, category, address, or ID..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{
              width: '100%',
              padding: '12px',
              border: '2px solid #e9ecef',
              borderRadius: '6px',
              fontSize: '14px',
              outline: 'none',
              transition: 'border-color 0.2s ease'
            }}
            onFocus={(e) => e.target.style.borderColor = '#007bff'}
            onBlur={(e) => e.target.style.borderColor = '#e9ecef'}
          />
        </div>

        {/* Filters Grid */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: '16px',
          marginBottom: '16px'
        }}>
          <div>
            <label style={{ display: 'block', fontSize: '12px', fontWeight: 'bold', marginBottom: '6px' }}>
              Category
            </label>
            <select
              value={filterCategory}
              onChange={(e) => setFilterCategory(e.target.value)}
              style={{
                width: '100%',
                padding: '8px',
                border: '1px solid #ced4da',
                borderRadius: '4px',
                fontSize: '14px'
              }}
            >
              {categories.map(cat => (
                <option key={cat} value={cat}>
                  {cat === 'all' ? 'All Categories' : cat}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '12px', fontWeight: 'bold', marginBottom: '6px' }}>
              Status
            </label>
            <select
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
              style={{
                width: '100%',
                padding: '8px',
                border: '1px solid #ced4da',
                borderRadius: '4px',
                fontSize: '14px'
              }}
            >
              {statuses.map(status => (
                <option key={status} value={status}>
                  {status === 'all' ? 'All Statuses' : status.replace('_', ' ').toUpperCase()}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '12px', fontWeight: 'bold', marginBottom: '6px' }}>
              Sort By
            </label>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              style={{
                width: '100%',
                padding: '8px',
                border: '1px solid #ced4da',
                borderRadius: '4px',
                fontSize: '14px'
              }}
            >
              <option value="created_at">Date Created</option>
              <option value="updated_at">Date Updated</option>
              <option value="category">Category</option>
              <option value="status">Status</option>
              <option value="priority">Priority</option>
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '12px', fontWeight: 'bold', marginBottom: '6px' }}>
              Order
            </label>
            <select
              value={sortOrder}
              onChange={(e) => setSortOrder(e.target.value)}
              style={{
                width: '100%',
                padding: '8px',
                border: '1px solid #ced4da',
                borderRadius: '4px',
                fontSize: '14px'
              }}
            >
              <option value="desc">Newest First</option>
              <option value="asc">Oldest First</option>
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '12px', fontWeight: 'bold', marginBottom: '6px' }}>
              Per Page
            </label>
            <select
              value={itemsPerPage}
              onChange={(e) => setItemsPerPage(Number(e.target.value))}
              style={{
                width: '100%',
                padding: '8px',
                border: '1px solid #ced4da',
                borderRadius: '4px',
                fontSize: '14px'
              }}
            >
              <option value={6}>6 per page</option>
              <option value={12}>12 per page</option>
              <option value={24}>24 per page</option>
              <option value={48}>48 per page</option>
            </select>
          </div>
        </div>

        {/* Clear Filters */}
        {(searchQuery || filterStatus !== 'all' || filterCategory !== 'all') && (
          <button
            onClick={() => {
              setSearchQuery('')
              setFilterStatus('all')
              setFilterCategory('all')
              setCurrentPage(1)
            }}
            style={{
              background: '#6c757d',
              color: 'white',
              border: 'none',
              padding: '6px 12px',
              borderRadius: '4px',
              fontSize: '12px',
              cursor: 'pointer'
            }}
          >
            Clear All Filters
          </button>
        )}
      </div>

      {/* Results Summary and Pagination Info */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '20px',
        padding: '12px 16px',
        background: '#f8f9fa',
        borderRadius: '6px',
        fontSize: '14px'
      }}>
        <div style={{ color: '#495057' }}>
          Showing {((currentPage - 1) * itemsPerPage) + 1}-{Math.min(currentPage * itemsPerPage, totalResults)} of {totalResults} complaints
          {totalResults !== reports.length && (
            <span style={{ color: '#6c757d' }}> (filtered from {reports.length} total)</span>
          )}
        </div>
        {totalPages > 1 && (
          <div style={{ color: '#6c757d' }}>
            Page {currentPage} of {totalPages}
          </div>
        )}
      </div>

      {/* Complaints Grid */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(min(380px, 100%), 1fr))',
        gap: '20px',
        marginBottom: '24px'
      }}>
        {paginatedReports.map((report, idx) => (
          <div
            key={report.id || idx}
            style={{
              background: 'white',
              border: '1px solid #e9ecef',
              borderRadius: '8px',
              padding: '16px',
              boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
              cursor: onComplaintClick ? 'pointer' : 'default',
              transition: 'all 0.2s ease',
              ':hover': {
                boxShadow: '0 4px 8px rgba(0,0,0,0.15)',
                transform: 'translateY(-2px)'
              }
            }}
            onClick={() => onComplaintClick && onComplaintClick(report)}
            onMouseEnter={(e) => {
              if (onComplaintClick) {
                e.target.style.boxShadow = '0 4px 8px rgba(0,0,0,0.15)'
                e.target.style.transform = 'translateY(-2px)'
              }
            }}
            onMouseLeave={(e) => {
              if (onComplaintClick) {
                e.target.style.boxShadow = '0 2px 4px rgba(0,0,0,0.1)'
                e.target.style.transform = 'translateY(0)'
              }
            }}
          >
            {/* Header */}
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'flex-start',
              marginBottom: '12px'
            }}>
              <h3 style={{
                margin: 0,
                fontSize: '16px',
                fontWeight: 'bold',
                color: '#495057',
                flex: 1,
                cursor: 'pointer'
              }}
              onClick={() => handleComplaintDetail(report)}
              >
                {report.title || report.category}
              </h3>
              <div style={{ display: 'flex', gap: '4px' }}>
                <button
                  style={{
                    background: '#17a2b8',
                    color: 'white',
                    border: 'none',
                    padding: '4px 8px',
                    borderRadius: '4px',
                    fontSize: '11px',
                    cursor: 'pointer'
                  }}
                  onClick={(e) => {
                    e.stopPropagation()
                    handleComplaintDetail(report)
                  }}
                >
                  👁️ Details
                </button>
                {onComplaintClick && (
                  <button
                    style={{
                      background: '#007bff',
                      color: 'white',
                      border: 'none',
                      padding: '4px 8px',
                      borderRadius: '4px',
                      fontSize: '11px',
                      cursor: 'pointer'
                    }}
                    onClick={(e) => {
                      e.stopPropagation()
                      onComplaintClick(report)
                    }}
                  >
                    📍 Map
                  </button>
                )}
              </div>
            </div>

            {/* Badges */}
            <div style={{ marginBottom: '12px' }}>
              <span style={{
                background: '#f8f9fa',
                padding: '4px 8px',
                borderRadius: '4px',
                fontSize: '12px',
                color: '#495057',
                marginRight: '8px'
              }}>
                {report.category}
              </span>
              {getStatusBadge(report.status)}
              {report.priority && getPriorityBadge(report.priority)}
            </div>

            {/* Description */}
            {report.description && (
              <p style={{
                margin: '0 0 12px 0',
                fontSize: '14px',
                color: '#666',
                lineHeight: '1.4'
              }}>
                {report.description.length > 150 
                  ? `${report.description.substring(0, 150)}...` 
                  : report.description
                }
              </p>
            )}

            {/* Location */}
            {report.address && (
              <div style={{
                fontSize: '12px',
                color: '#888',
                marginBottom: '8px'
              }}>
                📍 {report.address}
              </div>
            )}

            {/* Images */}
            {((report.files && report.files.length > 0) || report.image_url) && (
              <div style={{ marginBottom: '12px' }}>
                {report.files && report.files.length > 0 ? (
                  <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                    {report.files
                      .filter(f => f.file_type && f.file_type.startsWith('image/'))
                      .slice(0, 3)
                      .map((file, fileIdx) => (
                        <img
                          key={fileIdx}
                          src={file.storage_url}
                          alt="Complaint"
                          style={{
                            width: '60px',
                            height: '60px',
                            objectFit: 'cover',
                            borderRadius: '4px',
                            border: '1px solid #e9ecef'
                          }}
                        />
                      ))
                    }
                    {report.files.filter(f => f.file_type && f.file_type.startsWith('image/')).length > 3 && (
                      <div style={{
                        width: '60px',
                        height: '60px',
                        background: '#f8f9fa',
                        borderRadius: '4px',
                        border: '1px solid #e9ecef',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontSize: '12px',
                        color: '#666'
                      }}>
                        +{report.files.filter(f => f.file_type && f.file_type.startsWith('image/')).length - 3}
                      </div>
                    )}
                  </div>
                ) : report.image_url && (
                  <img
                    src={report.image_url}
                    alt="Complaint"
                    style={{
                      maxWidth: '100px',
                      height: '80px',
                      objectFit: 'cover',
                      borderRadius: '4px',
                      border: '1px solid #e9ecef'
                    }}
                  />
                )}
              </div>
            )}

            {/* Footer */}
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              fontSize: '11px',
              color: '#aaa',
              borderTop: '1px solid #f8f9fa',
              paddingTop: '8px'
            }}>
              <span>ID: {report.id}</span>
              <span>{new Date(report.created_at).toLocaleDateString()}</span>
            </div>
          </div>
        ))}
      </div>

      {paginatedReports.length === 0 && totalResults === 0 && (
        <div style={{
          textAlign: 'center',
          padding: '40px',
          color: '#666',
          fontSize: '16px',
          gridColumn: '1 / -1'
        }}>
          <div style={{ fontSize: '48px', marginBottom: '16px' }}>🔍</div>
          <div>No complaints match your filters</div>
          <div style={{ fontSize: '14px', marginTop: '8px' }}>
            Try adjusting your search criteria
          </div>
        </div>
      )}

      {/* Pagination Controls */}
      {totalPages > 1 && (
        <div style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          gap: '8px',
          marginTop: '32px',
          padding: '20px',
          background: 'white',
          borderRadius: '8px',
          boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
        }}>
          <button
            onClick={() => setCurrentPage(1)}
            disabled={currentPage === 1}
            style={{
              padding: '8px 12px',
              border: '1px solid #dee2e6',
              background: currentPage === 1 ? '#f8f9fa' : 'white',
              color: currentPage === 1 ? '#6c757d' : '#495057',
              borderRadius: '4px',
              cursor: currentPage === 1 ? 'not-allowed' : 'pointer',
              fontSize: '14px'
            }}
          >
            First
          </button>
          
          <button
            onClick={() => setCurrentPage(currentPage - 1)}
            disabled={currentPage === 1}
            style={{
              padding: '8px 12px',
              border: '1px solid #dee2e6',
              background: currentPage === 1 ? '#f8f9fa' : 'white',
              color: currentPage === 1 ? '#6c757d' : '#495057',
              borderRadius: '4px',
              cursor: currentPage === 1 ? 'not-allowed' : 'pointer',
              fontSize: '14px'
            }}
          >
            Previous
          </button>

          {/* Page Numbers */}
          {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
            let pageNum
            if (totalPages <= 5) {
              pageNum = i + 1
            } else if (currentPage <= 3) {
              pageNum = i + 1
            } else if (currentPage >= totalPages - 2) {
              pageNum = totalPages - 4 + i
            } else {
              pageNum = currentPage - 2 + i
            }

            return (
              <button
                key={pageNum}
                onClick={() => setCurrentPage(pageNum)}
                style={{
                  padding: '8px 12px',
                  border: '1px solid #dee2e6',
                  background: currentPage === pageNum ? '#007bff' : 'white',
                  color: currentPage === pageNum ? 'white' : '#495057',
                  borderRadius: '4px',
                  cursor: 'pointer',
                  fontSize: '14px',
                  fontWeight: currentPage === pageNum ? 'bold' : 'normal'
                }}
              >
                {pageNum}
              </button>
            )
          })}

          <button
            onClick={() => setCurrentPage(currentPage + 1)}
            disabled={currentPage === totalPages}
            style={{
              padding: '8px 12px',
              border: '1px solid #dee2e6',
              background: currentPage === totalPages ? '#f8f9fa' : 'white',
              color: currentPage === totalPages ? '#6c757d' : '#495057',
              borderRadius: '4px',
              cursor: currentPage === totalPages ? 'not-allowed' : 'pointer',
              fontSize: '14px'
            }}
          >
            Next
          </button>

          <button
            onClick={() => setCurrentPage(totalPages)}
            disabled={currentPage === totalPages}
            style={{
              padding: '8px 12px',
              border: '1px solid #dee2e6',
              background: currentPage === totalPages ? '#f8f9fa' : 'white',
              color: currentPage === totalPages ? '#6c757d' : '#495057',
              borderRadius: '4px',
              cursor: currentPage === totalPages ? 'not-allowed' : 'pointer',
              fontSize: '14px'
            }}
          >
            Last
          </button>
        </div>
      )}

      {/* Detailed Complaint Modal */}
      {selectedComplaint && (
        <ComplaintDetailModal 
          complaint={selectedComplaint} 
          onClose={closeDetailModal}
          onViewOnMap={onComplaintClick}
        />
      )}
    </div>
  )
}


