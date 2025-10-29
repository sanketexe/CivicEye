/**
 * Custom render utilities for testing React components
 */

import React from 'react'
import { render } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { AuthProvider } from '../contexts/AuthContext'

// Mock AuthContext for testing
const MockAuthProvider = ({ children, value = {} }) => {
  const defaultValue = {
    user: null,
    token: null,
    login: vi.fn(),
    logout: vi.fn(),
    register: vi.fn(),
    loading: false,
    ...value
  }

  return (
    <AuthProvider value={defaultValue}>
      {children}
    </AuthProvider>
  )
}

// Custom render function that includes providers
const customRender = (ui, options = {}) => {
  const {
    authValue = {},
    route = '/',
    ...renderOptions
  } = options

  // Set initial route
  window.history.pushState({}, 'Test page', route)

  const Wrapper = ({ children }) => (
    <BrowserRouter>
      <MockAuthProvider value={authValue}>
        {children}
      </MockAuthProvider>
    </BrowserRouter>
  )

  return render(ui, { wrapper: Wrapper, ...renderOptions })
}

// Helper function to create authenticated user context
export const createAuthenticatedUser = (overrides = {}) => ({
  user: {
    id: 'test-user-id',
    email: 'test@example.com',
    name: 'Test User',
    role: 'citizen',
    ...overrides
  },
  token: 'mock-token',
  loading: false
})

// Helper function to create admin user context
export const createAdminUser = (overrides = {}) => ({
  user: {
    id: 'admin-user-id',
    email: 'admin@example.com',
    name: 'Admin User',
    role: 'admin',
    ...overrides
  },
  token: 'mock-admin-token',
  loading: false
})

// Helper function to create mock complaint data
export const createMockComplaint = (overrides = {}) => ({
  id: 'mock-complaint-id',
  category: 'Roads',
  title: 'Test Complaint',
  description: 'Test description',
  status: 'submitted',
  priority: 'medium',
  latitude: 40.7128,
  longitude: -74.0060,
  address: '123 Test St',
  landmark: 'Near park',
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  resolved_at: null,
  files: [],
  user: null,
  ...overrides
})

// Helper function to create mock file data
export const createMockFile = (overrides = {}) => ({
  id: 'mock-file-id',
  complaint_id: 'mock-complaint-id',
  filename: 'test-image.jpg',
  original_filename: 'IMG_001.jpg',
  file_type: 'image/jpeg',
  file_size: 1024000,
  storage_url: '/uploads/test-image.jpg',
  thumbnail_url: '/uploads/thumbnails/test-image_thumb.jpg',
  created_at: new Date().toISOString(),
  ...overrides
})

// Helper function to wait for async operations
export const waitForLoadingToFinish = () => 
  new Promise(resolve => setTimeout(resolve, 0))

// Helper to create mock geolocation
export const mockGeolocation = (coords = { latitude: 40.7128, longitude: -74.0060 }) => {
  const mockGetCurrentPosition = vi.fn((success) => {
    success({
      coords: {
        latitude: coords.latitude,
        longitude: coords.longitude,
        accuracy: 10
      }
    })
  })

  Object.defineProperty(global.navigator, 'geolocation', {
    value: {
      getCurrentPosition: mockGetCurrentPosition,
      watchPosition: vi.fn(),
      clearWatch: vi.fn()
    },
    writable: true
  })

  return mockGetCurrentPosition
}

// Helper to create mock file for file upload testing
export const createMockFileForUpload = (name = 'test.jpg', type = 'image/jpeg', size = 1024) => {
  const file = new File(['fake content'], name, { type, size })
  return file
}

// Re-export everything from React Testing Library
export * from '@testing-library/react'

// Override render method
export { customRender as render }