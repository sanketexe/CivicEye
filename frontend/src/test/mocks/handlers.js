/**
 * Mock API handlers for testing
 */

import { http, HttpResponse } from 'msw'

const API_BASE = '/api/v1'

export const handlers = [
  // Auth endpoints
  http.post(`${API_BASE}/auth/login`, () => {
    return HttpResponse.json({
      access_token: 'mock-access-token',
      refresh_token: 'mock-refresh-token',
      token_type: 'bearer',
      expires_in: 3600
    })
  }),

  http.post(`${API_BASE}/auth/register`, () => {
    return HttpResponse.json({
      id: 'mock-user-id',
      email: 'test@example.com',
      name: 'Test User',
      role: 'citizen',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    }, { status: 201 })
  }),

  http.get(`${API_BASE}/auth/profile`, () => {
    return HttpResponse.json({
      id: 'mock-user-id',
      email: 'test@example.com',
      name: 'Test User',
      role: 'citizen',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    })
  }),

  // Complaint endpoints
  http.post(`${API_BASE}/reports/`, () => {
    return HttpResponse.json({
      id: 'mock-complaint-id',
      category: 'Roads',
      title: 'Test Complaint',
      description: 'Test description',
      status: 'submitted',
      priority: 'medium',
      latitude: 40.7128,
      longitude: -74.0060,
      address: '123 Test St',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      files: []
    }, { status: 201 })
  }),

  http.get(`${API_BASE}/reports/`, () => {
    return HttpResponse.json({
      complaints: [
        {
          id: 'complaint-1',
          category: 'Roads',
          title: 'Pothole Issue',
          description: 'Large pothole on Main St',
          status: 'submitted',
          priority: 'medium',
          latitude: 40.7128,
          longitude: -74.0060,
          address: '123 Main St',
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          files: []
        },
        {
          id: 'complaint-2',
          category: 'Garbage',
          title: 'Missed Collection',
          description: 'Garbage not collected',
          status: 'under_review',
          priority: 'low',
          latitude: 40.7200,
          longitude: -74.0100,
          address: '456 Oak Ave',
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          files: []
        }
      ],
      pagination: {
        page: 1,
        per_page: 20,
        total: 2,
        pages: 1,
        has_next: false,
        has_prev: false
      },
      filters_applied: {}
    })
  }),

  // Categories endpoint
  http.get(`${API_BASE}/categories/`, () => {
    return HttpResponse.json([
      { id: '1', name: 'Roads', description: 'Road-related issues', is_active: true },
      { id: '2', name: 'Garbage', description: 'Waste management issues', is_active: true },
      { id: '3', name: 'Traffic Signals', description: 'Traffic light issues', is_active: true },
      { id: '4', name: 'Street Lights', description: 'Street lighting issues', is_active: true },
      { id: '5', name: 'Water Issues', description: 'Water-related problems', is_active: true },
      { id: '6', name: 'Other', description: 'Other civic issues', is_active: true }
    ])
  }),

  // Location endpoints
  http.post(`${API_BASE}/locations/geocode`, () => {
    return HttpResponse.json({
      latitude: 40.7128,
      longitude: -74.0060,
      address: '123 Test Street',
      formatted_address: '123 Test Street, New York, NY 10001'
    })
  }),

  http.post(`${API_BASE}/locations/reverse`, () => {
    return HttpResponse.json({
      latitude: 40.7128,
      longitude: -74.0060,
      address: '123 Test Street, New York, NY 10001',
      formatted_address: '123 Test Street, New York, NY 10001'
    })
  }),

  // Admin endpoints
  http.get(`${API_BASE}/admin/stats`, () => {
    return HttpResponse.json({
      total_complaints: 150,
      status_counts: {
        submitted: 45,
        under_review: 30,
        in_progress: 25,
        resolved: 40,
        closed: 10
      },
      category_counts: {
        'Roads': 60,
        'Garbage': 35,
        'Traffic Signals': 25,
        'Street Lights': 20,
        'Water Issues': 10
      },
      priority_counts: {
        low: 50,
        medium: 70,
        high: 25,
        urgent: 5
      },
      recent_complaints_30_days: 75,
      average_resolution_hours: 48.5
    })
  }),

  // Error handlers for testing error states
  http.post(`${API_BASE}/auth/login-error`, () => {
    return HttpResponse.json({
      error: 'Authentication Error',
      message: 'Invalid credentials',
      details: []
    }, { status: 401 })
  }),

  http.post(`${API_BASE}/reports/error`, () => {
    return HttpResponse.json({
      error: 'Validation Error',
      message: 'Invalid complaint data',
      details: [
        { field: 'title', message: 'Title is required', code: 'REQUIRED' }
      ]
    }, { status: 422 })
  })
]