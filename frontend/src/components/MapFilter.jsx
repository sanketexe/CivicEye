import React, { useState, useEffect } from 'react'

export default function MapFilter({ onFiltersChange, initialFilters = {} }) {
  const [filters, setFilters] = useState({
    category: 'all',
    status: 'all',
    priority: 'all',
    dateFrom: '',
    dateTo: '',
    ...initialFilters
  })

  const categories = [
    'all',
    'Roads',
    'Garbage',
    'Traffic Signals',
    'Street Lights',
    'Water Issues',
    'Other'
  ]

  const statuses = [
    'all',
    'submitted',
    'under_review',
    'in_progress',
    'resolved',
    'closed'
  ]

  const priorities = [
    'all',
    'low',
    'medium',
    'high',
    'urgent'
  ]

  useEffect(() => {
    onFiltersChange(filters)
  }, [filters, onFiltersChange])

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({
      ...prev,
      [key]: value
    }))
  }

  const clearFilters = () => {
    const clearedFilters = {
      category: 'all',
      status: 'all',
      priority: 'all',
      dateFrom: '',
      dateTo: ''
    }
    setFilters(clearedFilters)
  }

  const hasActiveFilters = () => {
    return filters.category !== 'all' || 
           filters.status !== 'all' || 
           filters.priority !== 'all' || 
           filters.dateFrom || 
           filters.dateTo
  }

  return (
    <div style={{
      background: 'white',
      padding: '16px',
      borderRadius: '8px',
      boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
      marginBottom: '16px'
    }}>
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '16px'
      }}>
        <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 'bold' }}>
          Filter Complaints
        </h3>
        {hasActiveFilters() && (
          <button
            onClick={clearFilters}
            style={{
              background: '#dc3545',
              color: 'white',
              border: 'none',
              padding: '4px 8px',
              borderRadius: '4px',
              fontSize: '12px',
              cursor: 'pointer'
            }}
          >
            Clear All
          </button>
        )}
      </div>

      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
        gap: '12px',
        marginBottom: '12px'
      }}>
        {/* Category Filter */}
        <div>
          <label style={{
            display: 'block',
            fontSize: '12px',
            fontWeight: 'bold',
            marginBottom: '4px',
            color: '#495057'
          }}>
            Category
          </label>
          <select
            value={filters.category}
            onChange={(e) => handleFilterChange('category', e.target.value)}
            style={{
              width: '100%',
              padding: '6px',
              border: '1px solid #ced4da',
              borderRadius: '4px',
              fontSize: '14px'
            }}
          >
            {categories.map(category => (
              <option key={category} value={category}>
                {category === 'all' ? 'All Categories' : category}
              </option>
            ))}
          </select>
        </div>

        {/* Status Filter */}
        <div>
          <label style={{
            display: 'block',
            fontSize: '12px',
            fontWeight: 'bold',
            marginBottom: '4px',
            color: '#495057'
          }}>
            Status
          </label>
          <select
            value={filters.status}
            onChange={(e) => handleFilterChange('status', e.target.value)}
            style={{
              width: '100%',
              padding: '6px',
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

        {/* Priority Filter */}
        <div>
          <label style={{
            display: 'block',
            fontSize: '12px',
            fontWeight: 'bold',
            marginBottom: '4px',
            color: '#495057'
          }}>
            Priority
          </label>
          <select
            value={filters.priority}
            onChange={(e) => handleFilterChange('priority', e.target.value)}
            style={{
              width: '100%',
              padding: '6px',
              border: '1px solid #ced4da',
              borderRadius: '4px',
              fontSize: '14px'
            }}
          >
            {priorities.map(priority => (
              <option key={priority} value={priority}>
                {priority === 'all' ? 'All Priorities' : priority.toUpperCase()}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Date Range Filters */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: '1fr 1fr',
        gap: '12px'
      }}>
        <div>
          <label style={{
            display: 'block',
            fontSize: '12px',
            fontWeight: 'bold',
            marginBottom: '4px',
            color: '#495057'
          }}>
            From Date
          </label>
          <input
            type="date"
            value={filters.dateFrom}
            onChange={(e) => handleFilterChange('dateFrom', e.target.value)}
            style={{
              width: '100%',
              padding: '6px',
              border: '1px solid #ced4da',
              borderRadius: '4px',
              fontSize: '14px'
            }}
          />
        </div>

        <div>
          <label style={{
            display: 'block',
            fontSize: '12px',
            fontWeight: 'bold',
            marginBottom: '4px',
            color: '#495057'
          }}>
            To Date
          </label>
          <input
            type="date"
            value={filters.dateTo}
            onChange={(e) => handleFilterChange('dateTo', e.target.value)}
            style={{
              width: '100%',
              padding: '6px',
              border: '1px solid #ced4da',
              borderRadius: '4px',
              fontSize: '14px'
            }}
          />
        </div>
      </div>

      {/* Filter Summary */}
      {hasActiveFilters() && (
        <div style={{
          marginTop: '12px',
          padding: '8px',
          background: '#f8f9fa',
          borderRadius: '4px',
          fontSize: '12px',
          color: '#495057'
        }}>
          <strong>Active Filters:</strong>
          {filters.category !== 'all' && ` Category: ${filters.category}`}
          {filters.status !== 'all' && ` Status: ${filters.status.replace('_', ' ')}`}
          {filters.priority !== 'all' && ` Priority: ${filters.priority}`}
          {filters.dateFrom && ` From: ${filters.dateFrom}`}
          {filters.dateTo && ` To: ${filters.dateTo}`}
        </div>
      )}
    </div>
  )
}