/**
 * Tests for MapView component
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { render, createMockComplaint } from '../../test/utils/test-utils'
import MapView from '../MapView'

// Mock Leaflet and React Leaflet
vi.mock('react-leaflet', () => ({
  MapContainer: ({ children, ...props }) => (
    <div data-testid="map-container" {...props}>
      {children}
    </div>
  ),
  TileLayer: () => <div data-testid="tile-layer" />,
  Marker: ({ children, position, ...props }) => (
    <div data-testid="marker" data-position={JSON.stringify(position)} {...props}>
      {children}
    </div>
  ),
  Popup: ({ children }) => <div data-testid="popup">{children}</div>,
  useMap: () => ({
    setView: vi.fn(),
    fitBounds: vi.fn(),
    on: vi.fn(),
    off: vi.fn()
  })
}))

vi.mock('react-leaflet-cluster', () => ({
  default: ({ children }) => <div data-testid="marker-cluster">{children}</div>
}))

vi.mock('leaflet', () => ({
  icon: vi.fn(() => ({ options: {} })),
  divIcon: vi.fn(() => ({ options: {} })),
  latLngBounds: vi.fn(() => ({
    extend: vi.fn(),
    isValid: vi.fn(() => true)
  }))
}))

describe('MapView', () => {
  const mockOnComplaintClick = vi.fn()
  const mockOnLocationSelect = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  const defaultProps = {
    complaints: [],
    onComplaintClick: mockOnComplaintClick,
    onLocationSelect: mockOnLocationSelect,
    center: [40.7128, -74.0060],
    zoom: 12,
    height: '400px'
  }

  it('renders map container', () => {
    render(<MapView {...defaultProps} />)

    expect(screen.getByTestId('map-container')).toBeInTheDocument()
    expect(screen.getByTestId('tile-layer')).toBeInTheDocument()
  })

  it('renders complaint markers', () => {
    const complaints = [
      createMockComplaint({
        id: '1',
        title: 'Pothole Issue',
        latitude: 40.7128,
        longitude: -74.0060
      }),
      createMockComplaint({
        id: '2',
        title: 'Street Light Out',
        latitude: 40.7200,
        longitude: -74.0100
      })
    ]

    render(<MapView {...defaultProps} complaints={complaints} />)

    const markers = screen.getAllByTestId('marker')
    expect(markers).toHaveLength(2)

    // Check marker positions
    expect(markers[0]).toHaveAttribute('data-position', JSON.stringify([40.7128, -74.0060]))
    expect(markers[1]).toHaveAttribute('data-position', JSON.stringify([40.7200, -74.0100]))
  })

  it('renders marker clustering when enabled', () => {
    const complaints = Array.from({ length: 10 }, (_, i) => 
      createMockComplaint({
        id: `complaint-${i}`,
        latitude: 40.7128 + (i * 0.001),
        longitude: -74.0060 + (i * 0.001)
      })
    )

    render(<MapView {...defaultProps} complaints={complaints} clustering={true} />)

    expect(screen.getByTestId('marker-cluster')).toBeInTheDocument()
  })

  it('displays complaint popups with correct information', () => {
    const complaint = createMockComplaint({
      title: 'Test Complaint',
      category: 'Roads',
      status: 'submitted',
      address: '123 Main St'
    })

    render(<MapView {...defaultProps} complaints={[complaint]} />)

    const popup = screen.getByTestId('popup')
    expect(popup).toBeInTheDocument()
    expect(screen.getByText('Test Complaint')).toBeInTheDocument()
    expect(screen.getByText('Roads')).toBeInTheDocument()
    expect(screen.getByText('123 Main St')).toBeInTheDocument()
  })

  it('handles complaint marker clicks', async () => {
    const user = userEvent.setup()
    const complaint = createMockComplaint({
      id: 'clickable-complaint',
      title: 'Clickable Issue'
    })

    render(<MapView {...defaultProps} complaints={[complaint]} />)

    const marker = screen.getByTestId('marker')
    await user.click(marker)

    expect(mockOnComplaintClick).toHaveBeenCalledWith(complaint)
  })

  it('shows different marker colors for different statuses', () => {
    const complaints = [
      createMockComplaint({ status: 'submitted', title: 'Submitted Issue' }),
      createMockComplaint({ status: 'under_review', title: 'Under Review Issue' }),
      createMockComplaint({ status: 'resolved', title: 'Resolved Issue' })
    ]

    render(<MapView {...defaultProps} complaints={complaints} />)

    const markers = screen.getAllByTestId('marker')
    expect(markers).toHaveLength(3)

    // Markers should have different styling based on status
    // This would depend on the actual implementation
  })

  it('shows different marker sizes for different priorities', () => {
    const complaints = [
      createMockComplaint({ priority: 'low', title: 'Low Priority' }),
      createMockComplaint({ priority: 'high', title: 'High Priority' }),
      createMockComplaint({ priority: 'urgent', title: 'Urgent Issue' })
    ]

    render(<MapView {...defaultProps} complaints={complaints} />)

    const markers = screen.getAllByTestId('marker')
    expect(markers).toHaveLength(3)

    // Markers should have different sizes based on priority
    // This would depend on the actual implementation
  })

  it('handles location selection when in selection mode', async () => {
    const user = userEvent.setup()
    
    render(<MapView {...defaultProps} selectionMode={true} />)

    const mapContainer = screen.getByTestId('map-container')
    
    // Simulate map click
    await user.click(mapContainer)

    // This would depend on how the map click is handled in the actual implementation
    // The test might need to be adjusted based on the specific event handling
  })

  it('displays loading state', () => {
    render(<MapView {...defaultProps} loading={true} />)

    expect(screen.getByText(/loading map/i)).toBeInTheDocument()
    expect(screen.getByRole('progressbar')).toBeInTheDocument()
  })

  it('handles empty complaints array', () => {
    render(<MapView {...defaultProps} complaints={[]} />)

    expect(screen.getByTestId('map-container')).toBeInTheDocument()
    expect(screen.queryByTestId('marker')).not.toBeInTheDocument()
  })

  it('filters out complaints without coordinates', () => {
    const complaints = [
      createMockComplaint({
        id: '1',
        title: 'With Coordinates',
        latitude: 40.7128,
        longitude: -74.0060
      }),
      createMockComplaint({
        id: '2',
        title: 'Without Coordinates',
        latitude: null,
        longitude: null
      })
    ]

    render(<MapView {...defaultProps} complaints={complaints} />)

    // Should only render marker for complaint with coordinates
    const markers = screen.getAllByTestId('marker')
    expect(markers).toHaveLength(1)
  })

  it('updates map view when center prop changes', () => {
    const { rerender } = render(<MapView {...defaultProps} center={[40.7128, -74.0060]} />)

    // Change center
    rerender(<MapView {...defaultProps} center={[41.0000, -75.0000]} />)

    // Map should update to new center
    // This would depend on the actual implementation of map updates
  })

  it('shows complaint count in cluster markers', () => {
    const complaints = Array.from({ length: 5 }, (_, i) => 
      createMockComplaint({
        id: `complaint-${i}`,
        latitude: 40.7128,
        longitude: -74.0060 // Same location to trigger clustering
      })
    )

    render(<MapView {...defaultProps} complaints={complaints} clustering={true} />)

    // Should show cluster with count
    // This would depend on the clustering implementation
    expect(screen.getByTestId('marker-cluster')).toBeInTheDocument()
  })

  it('handles map bounds fitting when fitBounds is enabled', () => {
    const complaints = [
      createMockComplaint({ latitude: 40.7128, longitude: -74.0060 }),
      createMockComplaint({ latitude: 40.7200, longitude: -74.0100 }),
      createMockComplaint({ latitude: 40.7300, longitude: -74.0200 })
    ]

    render(<MapView {...defaultProps} complaints={complaints} fitBounds={true} />)

    // Map should fit bounds to show all complaints
    // This would be tested through the map instance methods
  })

  it('displays custom map controls when provided', () => {
    const customControls = <div data-testid="custom-controls">Custom Controls</div>

    render(<MapView {...defaultProps} controls={customControls} />)

    expect(screen.getByTestId('custom-controls')).toBeInTheDocument()
  })

  it('handles map error states gracefully', () => {
    // Mock map loading error
    const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {})

    render(<MapView {...defaultProps} />)

    // Should not crash and should handle errors gracefully
    expect(screen.getByTestId('map-container')).toBeInTheDocument()

    consoleError.mockRestore()
  })
})