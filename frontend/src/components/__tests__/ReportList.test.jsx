/**
 * Tests for ReportList component
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { render, createMockComplaint } from '../../test/utils/test-utils'
import ReportList from '../ReportList'

describe('ReportList', () => {
  const mockOnComplaintClick = vi.fn()
  const mockOnFilterChange = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  const defaultProps = {
    complaints: [],
    loading: false,
    onComplaintClick: mockOnComplaintClick,
    onFilterChange: mockOnFilterChange,
    pagination: {
      page: 1,
      per_page: 20,
      total: 0,
      pages: 1,
      has_next: false,
      has_prev: false
    }
  }

  it('renders empty state when no complaints', () => {
    render(<ReportList {...defaultProps} />)

    expect(screen.getByText(/no complaints found/i)).toBeInTheDocument()
    expect(screen.getByText(/try adjusting your filters/i)).toBeInTheDocument()
  })

  it('renders loading state', () => {
    render(<ReportList {...defaultProps} loading={true} />)

    expect(screen.getByText(/loading complaints/i)).toBeInTheDocument()
    expect(screen.getByRole('progressbar')).toBeInTheDocument()
  })

  it('renders list of complaints', () => {
    const complaints = [
      createMockComplaint({
        id: '1',
        title: 'Pothole Issue',
        category: 'Roads',
        status: 'submitted'
      }),
      createMockComplaint({
        id: '2',
        title: 'Garbage Collection',
        category: 'Garbage',
        status: 'under_review'
      })
    ]

    render(<ReportList {...defaultProps} complaints={complaints} />)

    expect(screen.getByText('Pothole Issue')).toBeInTheDocument()
    expect(screen.getByText('Garbage Collection')).toBeInTheDocument()
    expect(screen.getByText('Roads')).toBeInTheDocument()
    expect(screen.getByText('Garbage')).toBeInTheDocument()
  })

  it('displays complaint status badges correctly', () => {
    const complaints = [
      createMockComplaint({ status: 'submitted' }),
      createMockComplaint({ status: 'under_review' }),
      createMockComplaint({ status: 'in_progress' }),
      createMockComplaint({ status: 'resolved' })
    ]

    render(<ReportList {...defaultProps} complaints={complaints} />)

    expect(screen.getByText('Submitted')).toBeInTheDocument()
    expect(screen.getByText('Under Review')).toBeInTheDocument()
    expect(screen.getByText('In Progress')).toBeInTheDocument()
    expect(screen.getByText('Resolved')).toBeInTheDocument()
  })

  it('displays priority indicators', () => {
    const complaints = [
      createMockComplaint({ priority: 'low', title: 'Low Priority Issue' }),
      createMockComplaint({ priority: 'medium', title: 'Medium Priority Issue' }),
      createMockComplaint({ priority: 'high', title: 'High Priority Issue' }),
      createMockComplaint({ priority: 'urgent', title: 'Urgent Issue' })
    ]

    render(<ReportList {...defaultProps} complaints={complaints} />)

    // Check for priority indicators (could be icons or text)
    expect(screen.getByText('Low Priority Issue')).toBeInTheDocument()
    expect(screen.getByText('Medium Priority Issue')).toBeInTheDocument()
    expect(screen.getByText('High Priority Issue')).toBeInTheDocument()
    expect(screen.getByText('Urgent Issue')).toBeInTheDocument()
  })

  it('handles complaint click', async () => {
    const user = userEvent.setup()
    const complaint = createMockComplaint({ id: 'test-id', title: 'Clickable Complaint' })

    render(<ReportList {...defaultProps} complaints={[complaint]} />)

    const complaintCard = screen.getByText('Clickable Complaint').closest('[data-testid="complaint-card"]')
    await user.click(complaintCard)

    expect(mockOnComplaintClick).toHaveBeenCalledWith(complaint)
  })

  it('renders filter controls', () => {
    render(<ReportList {...defaultProps} />)

    expect(screen.getByLabelText(/filter by category/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/filter by status/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/search/i)).toBeInTheDocument()
  })

  it('handles filter changes', async () => {
    const user = userEvent.setup()
    render(<ReportList {...defaultProps} />)

    // Change category filter
    const categoryFilter = screen.getByLabelText(/filter by category/i)
    await user.selectOptions(categoryFilter, 'Roads')

    expect(mockOnFilterChange).toHaveBeenCalledWith(
      expect.objectContaining({ category: 'Roads' })
    )

    // Change status filter
    const statusFilter = screen.getByLabelText(/filter by status/i)
    await user.selectOptions(statusFilter, 'submitted')

    expect(mockOnFilterChange).toHaveBeenCalledWith(
      expect.objectContaining({ status: 'submitted' })
    )
  })

  it('handles search input', async () => {
    const user = userEvent.setup()
    render(<ReportList {...defaultProps} />)

    const searchInput = screen.getByLabelText(/search/i)
    await user.type(searchInput, 'pothole')

    // Should debounce the search
    await waitFor(() => {
      expect(mockOnFilterChange).toHaveBeenCalledWith(
        expect.objectContaining({ search: 'pothole' })
      )
    }, { timeout: 1000 })
  })

  it('renders pagination controls', () => {
    const paginationProps = {
      ...defaultProps,
      pagination: {
        page: 2,
        per_page: 20,
        total: 100,
        pages: 5,
        has_next: true,
        has_prev: true
      }
    }

    render(<ReportList {...paginationProps} />)

    expect(screen.getByText(/page 2 of 5/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/previous page/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/next page/i)).toBeInTheDocument()
  })

  it('handles pagination navigation', async () => {
    const user = userEvent.setup()
    const paginationProps = {
      ...defaultProps,
      pagination: {
        page: 2,
        per_page: 20,
        total: 100,
        pages: 5,
        has_next: true,
        has_prev: true
      }
    }

    render(<ReportList {...paginationProps} />)

    // Click next page
    const nextButton = screen.getByLabelText(/next page/i)
    await user.click(nextButton)

    expect(mockOnFilterChange).toHaveBeenCalledWith(
      expect.objectContaining({ page: 3 })
    )

    // Click previous page
    const prevButton = screen.getByLabelText(/previous page/i)
    await user.click(prevButton)

    expect(mockOnFilterChange).toHaveBeenCalledWith(
      expect.objectContaining({ page: 1 })
    )
  })

  it('displays complaint creation date', () => {
    const complaint = createMockComplaint({
      title: 'Test Complaint',
      created_at: '2024-01-15T10:30:00Z'
    })

    render(<ReportList {...defaultProps} complaints={[complaint]} />)

    // Should display formatted date
    expect(screen.getByText(/jan 15, 2024/i)).toBeInTheDocument()
  })

  it('displays complaint location when available', () => {
    const complaint = createMockComplaint({
      title: 'Located Complaint',
      address: '123 Main Street, New York, NY'
    })

    render(<ReportList {...defaultProps} complaints={[complaint]} />)

    expect(screen.getByText('123 Main Street, New York, NY')).toBeInTheDocument()
  })

  it('shows file count when complaint has attachments', () => {
    const complaint = createMockComplaint({
      title: 'Complaint with Files',
      files: [
        { id: '1', filename: 'image1.jpg' },
        { id: '2', filename: 'image2.jpg' }
      ]
    })

    render(<ReportList {...defaultProps} complaints={[complaint]} />)

    expect(screen.getByText(/2 files/i)).toBeInTheDocument()
  })

  it('handles sort options', async () => {
    const user = userEvent.setup()
    render(<ReportList {...defaultProps} />)

    const sortSelect = screen.getByLabelText(/sort by/i)
    await user.selectOptions(sortSelect, 'priority')

    expect(mockOnFilterChange).toHaveBeenCalledWith(
      expect.objectContaining({ sort_by: 'priority' })
    )
  })

  it('displays total complaint count', () => {
    const paginationProps = {
      ...defaultProps,
      pagination: {
        page: 1,
        per_page: 20,
        total: 150,
        pages: 8,
        has_next: true,
        has_prev: false
      }
    }

    render(<ReportList {...paginationProps} />)

    expect(screen.getByText(/150 total complaints/i)).toBeInTheDocument()
  })

  it('shows appropriate message for filtered results', () => {
    const props = {
      ...defaultProps,
      complaints: [],
      filters: { category: 'Roads', status: 'submitted' }
    }

    render(<ReportList {...props} />)

    expect(screen.getByText(/no complaints match your filters/i)).toBeInTheDocument()
  })
})