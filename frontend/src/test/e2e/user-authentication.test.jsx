/**
 * End-to-end tests for user authentication flow
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { render } from '../utils/test-utils'
import App from '../../App'

describe('User Authentication E2E', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    // Clear localStorage
    localStorage.clear()
    // Reset window location
    window.history.pushState({}, 'Test page', '/')
  })

  it('completes full registration and login flow', async () => {
    const user = userEvent.setup()

    render(<App />, { route: '/' })

    // Click login/register button
    const loginButton = screen.getByText(/sign in/i)
    await user.click(loginButton)

    // Should open auth modal
    expect(screen.getByText(/sign in to your account/i)).toBeInTheDocument()

    // Switch to registration
    const switchToRegister = screen.getByText(/create account/i)
    await user.click(switchToRegister)

    // Fill registration form
    await user.type(screen.getByLabelText(/email/i), 'newuser@example.com')
    await user.type(screen.getByLabelText(/password/i), 'SecurePassword123!')
    await user.type(screen.getByLabelText(/name/i), 'New User')
    await user.type(screen.getByLabelText(/phone/i), '+1-555-123-4567')

    // Submit registration
    await user.click(screen.getByRole('button', { name: /create account/i }))

    // Should show success message and close modal
    await waitFor(() => {
      expect(screen.getByText(/account created successfully/i)).toBeInTheDocument()
    })

    // Should be logged in and show user info
    await waitFor(() => {
      expect(screen.getByText(/welcome, new user/i)).toBeInTheDocument()
      expect(screen.getByText(/logout/i)).toBeInTheDocument()
    })

    // Logout
    await user.click(screen.getByText(/logout/i))

    // Should be logged out
    await waitFor(() => {
      expect(screen.getByText(/sign in/i)).toBeInTheDocument()
      expect(screen.queryByText(/logout/i)).not.toBeInTheDocument()
    })

    // Login with created account
    await user.click(screen.getByText(/sign in/i))
    
    // Fill login form
    await user.type(screen.getByLabelText(/email/i), 'newuser@example.com')
    await user.type(screen.getByLabelText(/password/i), 'SecurePassword123!')

    // Submit login
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    // Should be logged in again
    await waitFor(() => {
      expect(screen.getByText(/welcome back, new user/i)).toBeInTheDocument()
    })
  })

  it('handles login with invalid credentials', async () => {
    const user = userEvent.setup()

    render(<App />, { route: '/' })

    // Open login modal
    await user.click(screen.getByText(/sign in/i))

    // Fill with invalid credentials
    await user.type(screen.getByLabelText(/email/i), 'invalid@example.com')
    await user.type(screen.getByLabelText(/password/i), 'wrongpassword')

    // Submit login
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    // Should show error message
    await waitFor(() => {
      expect(screen.getByText(/invalid credentials/i)).toBeInTheDocument()
    })

    // Should remain on login form
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()
  })

  it('handles registration with existing email', async () => {
    const user = userEvent.setup()

    render(<App />, { route: '/' })

    // Open auth modal and switch to registration
    await user.click(screen.getByText(/sign in/i))
    await user.click(screen.getByText(/create account/i))

    // Fill with existing email
    await user.type(screen.getByLabelText(/email/i), 'existing@example.com')
    await user.type(screen.getByLabelText(/password/i), 'SecurePassword123!')
    await user.type(screen.getByLabelText(/name/i), 'Test User')

    // Submit registration
    await user.click(screen.getByRole('button', { name: /create account/i }))

    // Should show error message
    await waitFor(() => {
      expect(screen.getByText(/email already exists/i)).toBeInTheDocument()
    })
  })

  it('validates registration form inputs', async () => {
    const user = userEvent.setup()

    render(<App />, { route: '/' })

    // Open registration form
    await user.click(screen.getByText(/sign in/i))
    await user.click(screen.getByText(/create account/i))

    // Try to submit with invalid data
    await user.type(screen.getByLabelText(/email/i), 'invalid-email')
    await user.type(screen.getByLabelText(/password/i), '123') // Too short
    await user.type(screen.getByLabelText(/name/i), '') // Empty name

    await user.click(screen.getByRole('button', { name: /create account/i }))

    // Should show validation errors
    await waitFor(() => {
      expect(screen.getByText(/invalid email format/i)).toBeInTheDocument()
      expect(screen.getByText(/password must be at least 8 characters/i)).toBeInTheDocument()
      expect(screen.getByText(/name is required/i)).toBeInTheDocument()
    })
  })

  it('persists authentication state across page reloads', async () => {
    const user = userEvent.setup()

    // Mock localStorage with existing token
    localStorage.setItem('auth_token', 'mock-token')
    localStorage.setItem('user_data', JSON.stringify({
      id: 'user-123',
      email: 'test@example.com',
      name: 'Test User'
    }))

    render(<App />, { route: '/' })

    // Should be automatically logged in
    await waitFor(() => {
      expect(screen.getByText(/welcome back, test user/i)).toBeInTheDocument()
      expect(screen.getByText(/logout/i)).toBeInTheDocument()
    })

    // Should have access to protected features
    expect(screen.getByText(/my complaints/i)).toBeInTheDocument()
  })

  it('handles token expiration gracefully', async () => {
    const user = userEvent.setup()

    // Start with authenticated state
    const authValue = {
      user: { id: 'user-123', name: 'Test User' },
      token: 'expired-token',
      logout: vi.fn(),
      loading: false
    }

    render(<App />, { authValue, route: '/' })

    // Try to access protected resource (should trigger token validation)
    await user.click(screen.getByText(/my complaints/i))

    // Should detect expired token and logout
    await waitFor(() => {
      expect(authValue.logout).toHaveBeenCalled()
      expect(screen.getByText(/session expired/i)).toBeInTheDocument()
    })

    // Should redirect to login
    expect(screen.getByText(/sign in/i)).toBeInTheDocument()
  })

  it('protects admin routes from regular users', async () => {
    const user = userEvent.setup()

    // Login as regular user
    const authValue = {
      user: { id: 'user-123', name: 'Regular User', role: 'citizen' },
      token: 'valid-token',
      loading: false
    }

    render(<App />, { authValue, route: '/admin' })

    // Should be redirected or show access denied
    await waitFor(() => {
      expect(screen.getByText(/access denied/i)).toBeInTheDocument()
    })

    // Should not show admin features
    expect(screen.queryByText(/admin dashboard/i)).not.toBeInTheDocument()
  })

  it('allows admin access to admin routes', async () => {
    const user = userEvent.setup()

    // Login as admin user
    const authValue = {
      user: { id: 'admin-123', name: 'Admin User', role: 'admin' },
      token: 'admin-token',
      loading: false
    }

    render(<App />, { authValue, route: '/admin' })

    // Should show admin dashboard
    await waitFor(() => {
      expect(screen.getByText(/admin dashboard/i)).toBeInTheDocument()
    })

    // Should show admin features
    expect(screen.getByText(/manage complaints/i)).toBeInTheDocument()
    expect(screen.getByText(/user management/i)).toBeInTheDocument()
  })

  it('handles password reset flow', async () => {
    const user = userEvent.setup()

    render(<App />, { route: '/' })

    // Open login modal
    await user.click(screen.getByText(/sign in/i))

    // Click forgot password
    await user.click(screen.getByText(/forgot password/i))

    // Should show password reset form
    expect(screen.getByText(/reset password/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()

    // Enter email
    await user.type(screen.getByLabelText(/email/i), 'user@example.com')
    await user.click(screen.getByRole('button', { name: /send reset link/i }))

    // Should show success message
    await waitFor(() => {
      expect(screen.getByText(/reset link sent/i)).toBeInTheDocument()
    })
  })

  it('handles social login integration', async () => {
    const user = userEvent.setup()

    render(<App />, { route: '/' })

    // Open login modal
    await user.click(screen.getByText(/sign in/i))

    // Should show social login options
    expect(screen.getByText(/continue with google/i)).toBeInTheDocument()
    expect(screen.getByText(/continue with facebook/i)).toBeInTheDocument()

    // Click Google login
    await user.click(screen.getByText(/continue with google/i))

    // Should initiate OAuth flow (mocked)
    await waitFor(() => {
      expect(screen.getByText(/redirecting to google/i)).toBeInTheDocument()
    })
  })

  it('handles profile updates', async () => {
    const user = userEvent.setup()

    // Start with authenticated user
    const authValue = {
      user: { id: 'user-123', name: 'Test User', email: 'test@example.com' },
      token: 'valid-token',
      updateProfile: vi.fn().mockResolvedValue({ success: true }),
      loading: false
    }

    render(<App />, { authValue, route: '/profile' })

    // Should show profile form
    expect(screen.getByDisplayValue('Test User')).toBeInTheDocument()
    expect(screen.getByDisplayValue('test@example.com')).toBeInTheDocument()

    // Update profile
    const nameInput = screen.getByLabelText(/name/i)
    await user.clear(nameInput)
    await user.type(nameInput, 'Updated Name')

    await user.click(screen.getByText(/save changes/i))

    // Should update profile
    await waitFor(() => {
      expect(authValue.updateProfile).toHaveBeenCalledWith({
        name: 'Updated Name',
        email: 'test@example.com'
      })
      expect(screen.getByText(/profile updated successfully/i)).toBeInTheDocument()
    })
  })

  it('handles account deletion', async () => {
    const user = userEvent.setup()

    // Start with authenticated user
    const authValue = {
      user: { id: 'user-123', name: 'Test User' },
      token: 'valid-token',
      deleteAccount: vi.fn().mockResolvedValue({ success: true }),
      logout: vi.fn(),
      loading: false
    }

    render(<App />, { authValue, route: '/profile' })

    // Click delete account
    await user.click(screen.getByText(/delete account/i))

    // Should show confirmation dialog
    expect(screen.getByText(/are you sure/i)).toBeInTheDocument()
    expect(screen.getByText(/this action cannot be undone/i)).toBeInTheDocument()

    // Confirm deletion
    await user.type(screen.getByLabelText(/type "delete" to confirm/i), 'delete')
    await user.click(screen.getByRole('button', { name: /delete my account/i }))

    // Should delete account and logout
    await waitFor(() => {
      expect(authValue.deleteAccount).toHaveBeenCalled()
      expect(authValue.logout).toHaveBeenCalled()
      expect(screen.getByText(/account deleted successfully/i)).toBeInTheDocument()
    })
  })
})