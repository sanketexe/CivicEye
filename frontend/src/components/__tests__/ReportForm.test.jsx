/**
 * Tests for ReportForm component
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { render, createMockFileForUpload, mockGeolocation } from '../../test/utils/test-utils'
import ReportForm from '../ReportForm'

// Mock the toast notifications
vi.mock('react-hot-toast', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
    loading: vi.fn(),
    dismiss: vi.fn()
  }
}))

describe('ReportForm', () => {
  const mockOnSubmit = vi.fn()
  const mockOnCancel = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  const defaultProps = {
    onSubmit: mockOnSubmit,
    onCancel: mockOnCancel,
    loading: false
  }

  it('renders form with all required fields', () => {
    render(<ReportForm {...defaultProps} />)

    expect(screen.getByLabelText(/category/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/title/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/description/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/priority/i)).toBeInTheDocument()
    expect(screen.getByText(/submit report/i)).toBeInTheDocument()
    expect(screen.getByText(/cancel/i)).toBeInTheDocument()
  })

  it('shows validation errors for required fields', async () => {
    const user = userEvent.setup()
    render(<ReportForm {...defaultProps} />)

    // Try to submit without filling required fields
    const submitButton = screen.getByText(/submit report/i)
    await user.click(submitButton)

    await waitFor(() => {
      expect(screen.getByText(/category is required/i)).toBeInTheDocument()
      expect(screen.getByText(/title is required/i)).toBeInTheDocument()
    })

    expect(mockOnSubmit).not.toHaveBeenCalled()
  })

  it('submits form with valid data', async () => {
    const user = userEvent.setup()
    render(<ReportForm {...defaultProps} />)

    // Fill in required fields
    await user.selectOptions(screen.getByLabelText(/category/i), 'Roads')
    await user.type(screen.getByLabelText(/title/i), 'Pothole on Main Street')
    await user.type(screen.getByLabelText(/description/i), 'Large pothole causing damage')
    await user.selectOptions(screen.getByLabelText(/priority/i), 'high')

    // Submit form
    await user.click(screen.getByText(/submit report/i))

    await waitFor(() => {
      expect(mockOnSubmit).toHaveBeenCalledWith({
        category: 'Roads',
        title: 'Pothole on Main Street',
        description: 'Large pothole causing damage',
        priority: 'high',
        latitude: null,
        longitude: null,
        address: '',
        landmark: '',
        files: []
      })
    })
  })

  it('handles file uploads correctly', async () => {
    const user = userEvent.setup()
    render(<ReportForm {...defaultProps} />)

    // Fill required fields
    await user.selectOptions(screen.getByLabelText(/category/i), 'Roads')
    await user.type(screen.getByLabelText(/title/i), 'Test Issue')

    // Upload files
    const fileInput = screen.getByLabelText(/upload photos/i)
    const file1 = createMockFileForUpload('test1.jpg', 'image/jpeg')
    const file2 = createMockFileForUpload('test2.png', 'image/png')

    await user.upload(fileInput, [file1, file2])

    // Verify files are displayed
    expect(screen.getByText('test1.jpg')).toBeInTheDocument()
    expect(screen.getByText('test2.png')).toBeInTheDocument()

    // Submit form
    await user.click(screen.getByText(/submit report/i))

    await waitFor(() => {
      expect(mockOnSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          files: expect.arrayContaining([file1, file2])
        })
      )
    })
  })

  it('validates file upload limits', async () => {
    const user = userEvent.setup()
    render(<ReportForm {...defaultProps} />)

    // Try to upload more than 5 files
    const fileInput = screen.getByLabelText(/upload photos/i)
    const files = Array.from({ length: 6 }, (_, i) => 
      createMockFileForUpload(`test${i}.jpg`, 'image/jpeg')
    )

    await user.upload(fileInput, files)

    await waitFor(() => {
      expect(screen.getByText(/maximum 5 files allowed/i)).toBeInTheDocument()
    })
  })

  it('validates file types', async () => {
    const user = userEvent.setup()
    render(<ReportForm {...defaultProps} />)

    // Try to upload invalid file type
    const fileInput = screen.getByLabelText(/upload photos/i)
    const invalidFile = createMockFileForUpload('document.pdf', 'application/pdf')

    await user.upload(fileInput, [invalidFile])

    await waitFor(() => {
      expect(screen.getByText(/invalid file type/i)).toBeInTheDocument()
    })
  })

  it('handles GPS location capture', async () => {
    const user = userEvent.setup()
    const mockGetCurrentPosition = mockGeolocation()
    
    render(<ReportForm {...defaultProps} />)

    // Click GPS button
    const gpsButton = screen.getByText(/use current location/i)
    await user.click(gpsButton)

    await waitFor(() => {
      expect(mockGetCurrentPosition).toHaveBeenCalled()
      expect(screen.getByDisplayValue('40.7128')).toBeInTheDocument()
      expect(screen.getByDisplayValue('-74.006')).toBeInTheDocument()
    })
  })

  it('handles manual address entry', async () => {
    const user = userEvent.setup()
    render(<ReportForm {...defaultProps} />)

    // Enter manual address
    const addressInput = screen.getByLabelText(/address/i)
    await user.type(addressInput, '123 Main Street, New York, NY')

    expect(addressInput).toHaveValue('123 Main Street, New York, NY')
  })

  it('shows loading state during submission', () => {
    render(<ReportForm {...defaultProps} loading={true} />)

    const submitButton = screen.getByText(/submitting/i)
    expect(submitButton).toBeDisabled()
    expect(screen.getByRole('progressbar')).toBeInTheDocument()
  })

  it('calls onCancel when cancel button is clicked', async () => {
    const user = userEvent.setup()
    render(<ReportForm {...defaultProps} />)

    await user.click(screen.getByText(/cancel/i))

    expect(mockOnCancel).toHaveBeenCalled()
  })

  it('removes uploaded files when delete button is clicked', async () => {
    const user = userEvent.setup()
    render(<ReportForm {...defaultProps} />)

    // Upload a file
    const fileInput = screen.getByLabelText(/upload photos/i)
    const file = createMockFileForUpload('test.jpg', 'image/jpeg')
    await user.upload(fileInput, [file])

    // Verify file is displayed
    expect(screen.getByText('test.jpg')).toBeInTheDocument()

    // Remove file
    const removeButton = screen.getByLabelText(/remove test.jpg/i)
    await user.click(removeButton)

    // Verify file is removed
    expect(screen.queryByText('test.jpg')).not.toBeInTheDocument()
  })

  it('validates coordinate ranges', async () => {
    const user = userEvent.setup()
    render(<ReportForm {...defaultProps} />)

    // Enter invalid latitude
    const latInput = screen.getByLabelText(/latitude/i)
    await user.type(latInput, '91')

    // Enter invalid longitude
    const lonInput = screen.getByLabelText(/longitude/i)
    await user.type(lonInput, '181')

    // Try to submit
    await user.selectOptions(screen.getByLabelText(/category/i), 'Roads')
    await user.type(screen.getByLabelText(/title/i), 'Test')
    await user.click(screen.getByText(/submit report/i))

    await waitFor(() => {
      expect(screen.getByText(/latitude must be between -90 and 90/i)).toBeInTheDocument()
      expect(screen.getByText(/longitude must be between -180 and 180/i)).toBeInTheDocument()
    })
  })

  it('displays file size validation', async () => {
    const user = userEvent.setup()
    render(<ReportForm {...defaultProps} />)

    // Try to upload large file (> 10MB)
    const fileInput = screen.getByLabelText(/upload photos/i)
    const largeFile = createMockFileForUpload('large.jpg', 'image/jpeg', 11 * 1024 * 1024)

    await user.upload(fileInput, [largeFile])

    await waitFor(() => {
      expect(screen.getByText(/file size must be less than 10MB/i)).toBeInTheDocument()
    })
  })

  it('handles geolocation errors gracefully', async () => {
    const user = userEvent.setup()
    
    // Mock geolocation error
    const mockGetCurrentPosition = vi.fn((success, error) => {
      error({ code: 1, message: 'Permission denied' })
    })

    Object.defineProperty(global.navigator, 'geolocation', {
      value: { getCurrentPosition: mockGetCurrentPosition },
      writable: true
    })

    render(<ReportForm {...defaultProps} />)

    // Click GPS button
    const gpsButton = screen.getByText(/use current location/i)
    await user.click(gpsButton)

    await waitFor(() => {
      expect(screen.getByText(/location access denied/i)).toBeInTheDocument()
    })
  })
})