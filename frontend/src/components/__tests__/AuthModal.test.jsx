/**
 * Tests for AuthModal component
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { render } from '../../test/utils/test-utils'
import AuthModal from '../AuthModal'

// Mock react-hot-toast
vi.mock('react-hot-toast', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
    loading: vi.fn(),
    dismiss: vi.fn()
  }
}))

describe('AuthModal', () => {
  const mockOnClose = vi.fn()
  const mockOnSuccess = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  const defaultProps = {
    isOpen: true,
    onClose: mockOnClose,
    onSuccess: mockOnSuccess,
    initialMode: 'login'
  }

  it('renders login form by default', () => {
    render(<AuthModal {...defaultProps} />)

    expect(screen.getByText(/sign in/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument()
  })

  it('renders register form when initialMode is register', () => {
    render(<AuthModal {...defaultProps} initialMode="register" />)

    expect(screen.getByText(/create account/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/name/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /create account/i })).toBeInTheDocument()
  })

  it('switches between login and register modes', async () => {
    const user = userEvent.setup()
    render(<AuthModal {...defaultProps} />)

    // Start with login form
    expect(screen.getByText(/sign in/i)).toBeInTheDocument()

    // Switch to register
    const switchToRegister = screen.getByText(/create account/i)
    await user.click(switchToRegister)

    expect(screen.getByText(/create account/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/name/i)).toBeInTheDocument()

    // Switch back to login
    const switchToLogin = screen.getByText(/sign in/i)
    await user.click(switchToLogin)

    expect(screen.getByText(/sign in/i)).toBeInTheDocument()
    expect(screen.queryByLabelText(/name/i)).not.toBeInTheDocument()
  })

  it('handles successful login', async () => {
    const user = userEvent.setup()
    const mockAuthValue = {
      login: vi.fn().mockResolvedValue({ success: true }),
      loading: false
    }

    render(<AuthModal {...defaultProps} />, { authValue: mockAuthValue })

    // Fill login form
    await user.type(screen.getByLabelText(/email/i), 'test@example.com')
    await user.type(screen.getByLabelText(/password/i), 'password123')

    // Submit form
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(mockAuthValue.login).toHaveBeenCalledWith({
        email: 'test@example.com',
        password: 'password123'
      })
      expect(mockOnSuccess).toHaveBeenCalled()
    })
  })

  it('handles login validation errors', async () => {
    const user = userEvent.setup()
    render(<AuthModal {...defaultProps} />)

    // Try to submit without filling fields
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(screen.getByText(/email is required/i)).toBeInTheDocument()
      expect(screen.getByText(/password is required/i)).toBeInTheDocument()
    })
  })

  it('handles login API errors', async () => {
    const user = userEvent.setup()
    const mockAuthValue = {
      login: vi.fn().mockRejectedValue(new Error('Invalid credentials')),
      loading: false
    }

    render(<AuthModal {...defaultProps} />, { authValue: mockAuthValue })

    // Fill and submit form
    await user.type(screen.getByLabelText(/email/i), 'test@example.com')
    await user.type(screen.getByLabelText(/password/i), 'wrongpassword')
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(screen.getByText(/invalid credentials/i)).toBeInTheDocument()
    })
  })

  it('handles successful registration', async () => {
    const user = userEvent.setup()
    const mockAuthValue = {
      register: vi.fn().mockResolvedValue({ success: true }),
      loading: false
    }

    render(<AuthModal {...defaultProps} initialMode="register" />, { authValue: mockAuthValue })

    // Fill registration form
    await user.type(screen.getByLabelText(/email/i), 'newuser@example.com')
    await user.type(screen.getByLabelText(/password/i), 'password123')
    await user.type(screen.getByLabelText(/name/i), 'New User')

    // Submit form
    await user.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(() => {
      expect(mockAuthValue.register).toHaveBeenCalledWith({
        email: 'newuser@example.com',
        password: 'password123',
        name: 'New User',
        phone: ''
      })
      expect(mockOnSuccess).toHaveBeenCalled()
    })
  })

  it('handles registration validation errors', async () => {
    const user = userEvent.setup()
    render(<AuthModal {...defaultProps} initialMode="register" />)

    // Try to submit with invalid data
    await user.type(screen.getByLabelText(/email/i), 'invalid-email')
    await user.type(screen.getByLabelText(/password/i), '123') // Too short

    await user.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(() => {
      expect(screen.getByText(/invalid email format/i)).toBeInTheDocument()
      expect(screen.getByText(/password must be at least 8 characters/i)).toBeInTheDocument()
    })
  })

  it('shows loading state during authentication', () => {
    const mockAuthValue = {
      login: vi.fn(),
      loading: true
    }

    render(<AuthModal {...defaultProps} />, { authValue: mockAuthValue })

    expect(screen.getByRole('button', { name: /signing in/i })).toBeDisabled()
    expect(screen.getByRole('progressbar')).toBeInTheDocument()
  })

  it('closes modal when close button is clicked', async () => {
    const user = userEvent.setup()
    render(<AuthModal {...defaultProps} />)

    const closeButton = screen.getByLabelText(/close/i)
    await user.click(closeButton)

    expect(mockOnClose).toHaveBeenCalled()
  })

  it('closes modal when overlay is clicked', async () => {
    const user = userEvent.setup()
    render(<AuthModal {...defaultProps} />)

    const overlay = screen.getByTestId('modal-overlay')
    await user.click(overlay)

    expect(mockOnClose).toHaveBeenCalled()
  })

  it('does not render when isOpen is false', () => {
    render(<AuthModal {...defaultProps} isOpen={false} />)

    expect(screen.queryByText(/sign in/i)).not.toBeInTheDocument()
  })

  it('handles password visibility toggle', async () => {
    const user = userEvent.setup()
    render(<AuthModal {...defaultProps} />)

    const passwordInput = screen.getByLabelText(/password/i)
    const toggleButton = screen.getByLabelText(/toggle password visibility/i)

    // Initially password should be hidden
    expect(passwordInput).toHaveAttribute('type', 'password')

    // Click toggle to show password
    await user.click(toggleButton)
    expect(passwordInput).toHaveAttribute('type', 'text')

    // Click toggle to hide password again
    await user.click(toggleButton)
    expect(passwordInput).toHaveAttribute('type', 'password')
  })

  it('validates email format', async () => {
    const user = userEvent.setup()
    render(<AuthModal {...defaultProps} />)

    const emailInput = screen.getByLabelText(/email/i)
    await user.type(emailInput, 'invalid-email')
    await user.tab() // Trigger blur event

    await waitFor(() => {
      expect(screen.getByText(/invalid email format/i)).toBeInTheDocument()
    })
  })

  it('validates password strength in registration', async () => {
    const user = userEvent.setup()
    render(<AuthModal {...defaultProps} initialMode="register" />)

    const passwordInput = screen.getByLabelText(/password/i)
    
    // Test weak password
    await user.type(passwordInput, 'weak')
    await user.tab()

    await waitFor(() => {
      expect(screen.getByText(/password must be at least 8 characters/i)).toBeInTheDocument()
    })

    // Test stronger password
    await user.clear(passwordInput)
    await user.type(passwordInput, 'StrongPassword123!')

    await waitFor(() => {
      expect(screen.queryByText(/password must be at least 8 characters/i)).not.toBeInTheDocument()
    })
  })

  it('handles form submission with Enter key', async () => {
    const user = userEvent.setup()
    const mockAuthValue = {
      login: vi.fn().mockResolvedValue({ success: true }),
      loading: false
    }

    render(<AuthModal {...defaultProps} />, { authValue: mockAuthValue })

    // Fill form
    await user.type(screen.getByLabelText(/email/i), 'test@example.com')
    await user.type(screen.getByLabelText(/password/i), 'password123')

    // Press Enter
    await user.keyboard('{Enter}')

    await waitFor(() => {
      expect(mockAuthValue.login).toHaveBeenCalled()
    })
  })

  it('clears form when switching between modes', async () => {
    const user = userEvent.setup()
    render(<AuthModal {...defaultProps} />)

    // Fill login form
    await user.type(screen.getByLabelText(/email/i), 'test@example.com')
    await user.type(screen.getByLabelText(/password/i), 'password123')

    // Switch to register
    await user.click(screen.getByText(/create account/i))

    // Form should be cleared
    expect(screen.getByLabelText(/email/i)).toHaveValue('')
    expect(screen.getByLabelText(/password/i)).toHaveValue('')
  })
})