/**
 * End-to-end tests for complaint submission flow
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { render, createAuthenticatedUser, createMockFileForUpload, mockGeolocation } from '../utils/test-utils'
import App from '../../App'

describe('Complaint Submission E2E', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    // Reset window location
    window.history.pushState({}, 'Test page', '/')
  })

  it('completes full complaint submission flow', async () => {
    const user = userEvent.setup()
    const authValue = createAuthenticatedUser()

    render(<App />, { authValue, route: '/' })

    // Navigate to complaint form
    const submitButton = screen.getByText(/submit complaint/i)
    await user.click(submitButton)

    // Fill out complaint form
    await user.selectOptions(screen.getByLabelText(/category/i), 'Roads')
    await user.type(screen.getByLabelText(/title/i), 'Large pothole on Main Street')
    await user.type(
      screen.getByLabelText(/description/i), 
      'There is a large pothole on Main Street that is causing damage to vehicles'
    )
    await user.selectOptions(screen.getByLabelText(/priority/i), 'high')

    // Add location
    await user.type(screen.getByLabelText(/address/i), '123 Main Street, New York, NY')
    await user.type(screen.getByLabelText(/landmark/i), 'Near Central Park entrance')

    // Upload files
    const fileInput = screen.getByLabelText(/upload photos/i)
    const file1 = createMockFileForUpload('pothole1.jpg', 'image/jpeg')
    const file2 = createMockFileForUpload('pothole2.jpg', 'image/jpeg')
    await user.upload(fileInput, [file1, file2])

    // Verify files are displayed
    expect(screen.getByText('pothole1.jpg')).toBeInTheDocument()
    expect(screen.getByText('pothole2.jpg')).toBeInTheDocument()

    // Submit complaint
    const submitComplaintButton = screen.getByText(/submit report/i)
    await user.click(submitComplaintButton)

    // Wait for success message
    await waitFor(() => {
      expect(screen.getByText(/complaint submitted successfully/i)).toBeInTheDocument()
    })

    // Should redirect to complaint list or show success page
    await waitFor(() => {
      expect(screen.getByText(/your complaint has been received/i)).toBeInTheDocument()
    })
  })

  it('handles complaint submission with GPS location', async () => {
    const user = userEvent.setup()
    const authValue = createAuthenticatedUser()
    const mockGetCurrentPosition = mockGeolocation()

    render(<App />, { authValue, route: '/' })

    // Navigate to complaint form
    await user.click(screen.getByText(/submit complaint/i))

    // Fill required fields
    await user.selectOptions(screen.getByLabelText(/category/i), 'Street Lights')
    await user.type(screen.getByLabelText(/title/i), 'Broken street light')

    // Use GPS location
    const gpsButton = screen.getByText(/use current location/i)
    await user.click(gpsButton)

    // Wait for location to be captured
    await waitFor(() => {
      expect(mockGetCurrentPosition).toHaveBeenCalled()
      expect(screen.getByDisplayValue('40.7128')).toBeInTheDocument()
      expect(screen.getByDisplayValue('-74.006')).toBeInTheDocument()
    })

    // Submit complaint
    await user.click(screen.getByText(/submit report/i))

    await waitFor(() => {
      expect(screen.getByText(/complaint submitted successfully/i)).toBeInTheDocument()
    })
  })

  it('handles validation errors during submission', async () => {
    const user = userEvent.setup()
    const authValue = createAuthenticatedUser()

    render(<App />, { authValue, route: '/' })

    // Navigate to complaint form
    await user.click(screen.getByText(/submit complaint/i))

    // Try to submit without required fields
    await user.click(screen.getByText(/submit report/i))

    // Should show validation errors
    await waitFor(() => {
      expect(screen.getByText(/category is required/i)).toBeInTheDocument()
      expect(screen.getByText(/title is required/i)).toBeInTheDocument()
    })

    // Fill some fields but leave others invalid
    await user.selectOptions(screen.getByLabelText(/category/i), 'Roads')
    await user.type(screen.getByLabelText(/title/i), 'Test')
    
    // Add invalid coordinates
    await user.type(screen.getByLabelText(/latitude/i), '91') // Invalid latitude
    await user.type(screen.getByLabelText(/longitude/i), '181') // Invalid longitude

    // Try to submit again
    await user.click(screen.getByText(/submit report/i))

    await waitFor(() => {
      expect(screen.getByText(/latitude must be between -90 and 90/i)).toBeInTheDocument()
      expect(screen.getByText(/longitude must be between -180 and 180/i)).toBeInTheDocument()
    })
  })

  it('handles file upload errors gracefully', async () => {
    const user = userEvent.setup()
    const authValue = createAuthenticatedUser()

    render(<App />, { authValue, route: '/' })

    // Navigate to complaint form
    await user.click(screen.getByText(/submit complaint/i))

    // Fill required fields
    await user.selectOptions(screen.getByLabelText(/category/i), 'Roads')
    await user.type(screen.getByLabelText(/title/i), 'Test Issue')

    // Try to upload invalid file type
    const fileInput = screen.getByLabelText(/upload photos/i)
    const invalidFile = createMockFileForUpload('document.pdf', 'application/pdf')
    await user.upload(fileInput, [invalidFile])

    // Should show error message
    await waitFor(() => {
      expect(screen.getByText(/invalid file type/i)).toBeInTheDocument()
    })

    // Try to upload too many files
    const files = Array.from({ length: 6 }, (_, i) => 
      createMockFileForUpload(`test${i}.jpg`, 'image/jpeg')
    )
    await user.upload(fileInput, files)

    await waitFor(() => {
      expect(screen.getByText(/maximum 5 files allowed/i)).toBeInTheDocument()
    })
  })

  it('allows anonymous complaint submission', async () => {
    const user = userEvent.setup()
    // No authenticated user

    render(<App />, { route: '/' })

    // Should still be able to access complaint form
    await user.click(screen.getByText(/submit complaint/i))

    // Fill and submit complaint
    await user.selectOptions(screen.getByLabelText(/category/i), 'Garbage')
    await user.type(screen.getByLabelText(/title/i), 'Missed garbage collection')
    await user.type(screen.getByLabelText(/description/i), 'Garbage was not collected this week')

    await user.click(screen.getByText(/submit report/i))

    await waitFor(() => {
      expect(screen.getByText(/complaint submitted successfully/i)).toBeInTheDocument()
    })
  })

  it('saves draft and allows resuming', async () => {
    const user = userEvent.setup()
    const authValue = createAuthenticatedUser()

    render(<App />, { authValue, route: '/' })

    // Navigate to complaint form
    await user.click(screen.getByText(/submit complaint/i))

    // Fill partial form
    await user.selectOptions(screen.getByLabelText(/category/i), 'Water Issues')
    await user.type(screen.getByLabelText(/title/i), 'Water leak on Oak Street')
    await user.type(screen.getByLabelText(/description/i), 'Large water leak causing flooding')

    // Navigate away (should save draft)
    await user.click(screen.getByText(/home/i))

    // Navigate back to form
    await user.click(screen.getByText(/submit complaint/i))

    // Form should be restored from draft
    await waitFor(() => {
      expect(screen.getByDisplayValue('Water Issues')).toBeInTheDocument()
      expect(screen.getByDisplayValue('Water leak on Oak Street')).toBeInTheDocument()
      expect(screen.getByDisplayValue('Large water leak causing flooding')).toBeInTheDocument()
    })
  })

  it('handles network errors during submission', async () => {
    const user = userEvent.setup()
    const authValue = createAuthenticatedUser()

    // Mock network error
    vi.spyOn(global, 'fetch').mockRejectedValueOnce(new Error('Network error'))

    render(<App />, { authValue, route: '/' })

    // Navigate to complaint form and fill it
    await user.click(screen.getByText(/submit complaint/i))
    await user.selectOptions(screen.getByLabelText(/category/i), 'Roads')
    await user.type(screen.getByLabelText(/title/i), 'Test Issue')

    // Try to submit
    await user.click(screen.getByText(/submit report/i))

    // Should show error message
    await waitFor(() => {
      expect(screen.getByText(/network error/i)).toBeInTheDocument()
    })

    // Should allow retry
    expect(screen.getByText(/try again/i)).toBeInTheDocument()
  })

  it('shows progress during file upload', async () => {
    const user = userEvent.setup()
    const authValue = createAuthenticatedUser()

    render(<App />, { authValue, route: '/' })

    // Navigate to complaint form
    await user.click(screen.getByText(/submit complaint/i))

    // Fill form
    await user.selectOptions(screen.getByLabelText(/category/i), 'Roads')
    await user.type(screen.getByLabelText(/title/i), 'Test Issue')

    // Upload large file
    const fileInput = screen.getByLabelText(/upload photos/i)
    const largeFile = createMockFileForUpload('large-image.jpg', 'image/jpeg', 5 * 1024 * 1024)
    await user.upload(fileInput, [largeFile])

    // Submit form
    await user.click(screen.getByText(/submit report/i))

    // Should show upload progress
    await waitFor(() => {
      expect(screen.getByText(/uploading/i)).toBeInTheDocument()
      expect(screen.getByRole('progressbar')).toBeInTheDocument()
    })
  })

  it('handles geolocation permission denied', async () => {
    const user = userEvent.setup()
    const authValue = createAuthenticatedUser()

    // Mock geolocation permission denied
    const mockGetCurrentPosition = vi.fn((success, error) => {
      error({ code: 1, message: 'Permission denied' })
    })

    Object.defineProperty(global.navigator, 'geolocation', {
      value: { getCurrentPosition: mockGetCurrentPosition },
      writable: true
    })

    render(<App />, { authValue, route: '/' })

    // Navigate to complaint form
    await user.click(screen.getByText(/submit complaint/i))

    // Try to use GPS
    await user.click(screen.getByText(/use current location/i))

    // Should show error message and fallback options
    await waitFor(() => {
      expect(screen.getByText(/location access denied/i)).toBeInTheDocument()
      expect(screen.getByText(/enter address manually/i)).toBeInTheDocument()
    })
  })

  it('validates and formats user input', async () => {
    const user = userEvent.setup()
    const authValue = createAuthenticatedUser()

    render(<App />, { authValue, route: '/' })

    // Navigate to complaint form
    await user.click(screen.getByText(/submit complaint/i))

    // Test input sanitization
    await user.selectOptions(screen.getByLabelText(/category/i), 'Roads')
    await user.type(screen.getByLabelText(/title/i), '<script>alert("xss")</script>Pothole Issue')
    await user.type(screen.getByLabelText(/description/i), 'Description with <b>HTML</b> tags')

    // Submit form
    await user.click(screen.getByText(/submit report/i))

    // Should sanitize input and submit successfully
    await waitFor(() => {
      expect(screen.getByText(/complaint submitted successfully/i)).toBeInTheDocument()
    })

    // Script tags should be removed/escaped
    expect(screen.queryByText(/alert\("xss"\)/)).not.toBeInTheDocument()
  })
})