import React, { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import 'leaflet.markercluster/dist/MarkerCluster.css'
import 'leaflet.markercluster/dist/MarkerCluster.Default.css'
import 'leaflet.markercluster'

// Fix for default markers in Leaflet
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
})

// Custom icons for different complaint categories
const categoryIcons = {
  'Roads': L.divIcon({
    className: 'custom-div-icon',
    html: '<div style="background-color: #e74c3c; color: white; border-radius: 50%; width: 25px; height: 25px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: bold;">🛣️</div>',
    iconSize: [25, 25],
    iconAnchor: [12, 12]
  }),
  'Garbage': L.divIcon({
    className: 'custom-div-icon',
    html: '<div style="background-color: #f39c12; color: white; border-radius: 50%; width: 25px; height: 25px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: bold;">🗑️</div>',
    iconSize: [25, 25],
    iconAnchor: [12, 12]
  }),
  'Traffic Signals': L.divIcon({
    className: 'custom-div-icon',
    html: '<div style="background-color: #9b59b6; color: white; border-radius: 50%; width: 25px; height: 25px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: bold;">🚦</div>',
    iconSize: [25, 25],
    iconAnchor: [12, 12]
  }),
  'Street Lights': L.divIcon({
    className: 'custom-div-icon',
    html: '<div style="background-color: #f1c40f; color: black; border-radius: 50%; width: 25px; height: 25px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: bold;">💡</div>',
    iconSize: [25, 25],
    iconAnchor: [12, 12]
  }),
  'Water Issues': L.divIcon({
    className: 'custom-div-icon',
    html: '<div style="background-color: #3498db; color: white; border-radius: 50%; width: 25px; height: 25px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: bold;">💧</div>',
    iconSize: [25, 25],
    iconAnchor: [12, 12]
  }),
  'Other': L.divIcon({
    className: 'custom-div-icon',
    html: '<div style="background-color: #95a5a6; color: white; border-radius: 50%; width: 25px; height: 25px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: bold;">❓</div>',
    iconSize: [25, 25],
    iconAnchor: [12, 12]
  })
}

export default function MapView({ 
  reports, 
  onLocationSelect, 
  selectedLocation, 
  filters = {},
  showLocationPicker = false,
  onComplaintClick = null,
  highlightedComplaintId = null
}) {
  const mapRef = useRef(null)
  const markersRef = useRef(null)
  const locationMarkerRef = useRef(null)
  const [filteredReports, setFilteredReports] = useState([])
  const [mapBounds, setMapBounds] = useState(null)

  // Filter reports based on provided filters
  useEffect(() => {
    let filtered = reports || []
    
    if (filters.category && filters.category !== 'all') {
      filtered = filtered.filter(r => r.category === filters.category)
    }
    
    if (filters.status && filters.status !== 'all') {
      filtered = filtered.filter(r => r.status === filters.status)
    }
    
    if (filters.priority && filters.priority !== 'all') {
      filtered = filtered.filter(r => r.priority === filters.priority)
    }
    
    if (filters.dateFrom) {
      const fromDate = new Date(filters.dateFrom)
      filtered = filtered.filter(r => new Date(r.created_at) >= fromDate)
    }
    
    if (filters.dateTo) {
      const toDate = new Date(filters.dateTo)
      filtered = filtered.filter(r => new Date(r.created_at) <= toDate)
    }
    
    setFilteredReports(filtered)
  }, [reports, filters])

  useEffect(() => {
    // Initialize map only once
    if (!mapRef.current) {
      mapRef.current = L.map('map', { 
        preferCanvas: true,
        zoomControl: true,
        scrollWheelZoom: true
      }).setView([40.7128, -74.0060], 10) // Default to NYC
      
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19
      }).addTo(mapRef.current)

      // Request user's location on map load
      if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
          (position) => {
            const { latitude, longitude } = position.coords
            console.log('User location detected:', latitude, longitude)
            
            // Center map on user's location
            mapRef.current.setView([latitude, longitude], 13)
            
            // Add a marker for user's current location
            const userLocationIcon = L.divIcon({
              className: 'user-location-icon',
              html: '<div style="background-color: #4285F4; border: 3px solid white; border-radius: 50%; width: 20px; height: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.3);"></div>',
              iconSize: [20, 20],
              iconAnchor: [10, 10]
            })
            
            L.marker([latitude, longitude], { 
              icon: userLocationIcon,
              title: 'Your Location'
            })
            .bindPopup('📍 You are here')
            .addTo(mapRef.current)
          },
          (error) => {
            console.warn('Geolocation error:', error.message)
            // User denied or error - stay with default location
          },
          {
            enableHighAccuracy: true,
            timeout: 5000,
            maximumAge: 0
          }
        )
      }

      // Initialize marker cluster group with enhanced clustering
      markersRef.current = L.markerClusterGroup({
        chunkedLoading: true,
        spiderfyOnMaxZoom: true,
        showCoverageOnHover: true,
        zoomToBoundsOnClick: true,
        maxClusterRadius: 60,
        disableClusteringAtZoom: 16, // Disable clustering at high zoom levels
        spiderfyDistanceMultiplier: 1.5,
        iconCreateFunction: function(cluster) {
          const count = cluster.getChildCount()
          const markers = cluster.getAllChildMarkers()
          
          // Determine cluster color based on priority of complaints
          let hasUrgent = false
          let hasHigh = false
          let hasMedium = false
          
          markers.forEach(marker => {
            const priority = marker.options.complaintData?.priority
            if (priority === 'urgent') hasUrgent = true
            else if (priority === 'high') hasHigh = true
            else if (priority === 'medium') hasMedium = true
          })
          
          let className = 'marker-cluster-small'
          let color = '#2196F3' // Default blue
          
          if (hasUrgent) {
            color = '#F44336' // Red for urgent
            className = 'marker-cluster-urgent'
          } else if (hasHigh) {
            color = '#FF9800' // Orange for high
            className = 'marker-cluster-high'
          } else if (hasMedium) {
            color = '#FFC107' // Yellow for medium
            className = 'marker-cluster-medium'
          }
          
          if (count < 10) {
            className += ' marker-cluster-small'
          } else if (count < 100) {
            className += ' marker-cluster-medium'
          } else {
            className += ' marker-cluster-large'
          }
          
          return L.divIcon({
            html: `<div style="background-color: ${color}; border: 2px solid white; border-radius: 50%; width: 40px; height: 40px; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; box-shadow: 0 2px 4px rgba(0,0,0,0.3);"><span>${count}</span></div>`,
            className: `marker-cluster ${className}`,
            iconSize: L.point(40, 40)
          })
        }
      })
      
      mapRef.current.addLayer(markersRef.current)

      // Add click handler for location selection
      if (showLocationPicker && onLocationSelect) {
        mapRef.current.on('click', function(e) {
          const { lat, lng } = e.latlng
          onLocationSelect({ latitude: lat, longitude: lng })
        })
      }

      // Add map bounds change handler for performance optimization
      mapRef.current.on('moveend zoomend', function() {
        const bounds = mapRef.current.getBounds()
        setMapBounds(bounds)
      })
    }

    return () => {
      // Cleanup on unmount
      if (mapRef.current) {
        mapRef.current.remove()
        mapRef.current = null
        markersRef.current = null
        locationMarkerRef.current = null
      }
    }
  }, [showLocationPicker, onLocationSelect])

  // Update markers when filtered reports change
  useEffect(() => {
    if (!mapRef.current || !markersRef.current) return
    
    // Clear existing markers
    markersRef.current.clearLayers()

    // Add markers for filtered reports
    filteredReports.forEach(report => {
      if (report.latitude && report.longitude) {
        // Get appropriate icon for category with priority highlighting
        let icon = categoryIcons[report.category] || categoryIcons['Other']
        
        // Enhance icon for highlighted complaint
        if (highlightedComplaintId && report.id === highlightedComplaintId) {
          const originalHtml = icon.options.html
          const highlightedHtml = originalHtml.replace(
            'border-radius: 50%',
            'border-radius: 50%; border: 3px solid #ff4444; animation: pulse 2s infinite;'
          )
          icon = L.divIcon({
            ...icon.options,
            html: highlightedHtml
          })
        }
        
        const marker = L.marker([report.latitude, report.longitude], { 
          icon,
          complaintData: report // Store complaint data for clustering
        })
        
        // Add click handler for complaint selection
        if (onComplaintClick) {
          marker.on('click', function() {
            onComplaintClick(report)
          })
        }
        
        // Create popup content with enhanced information
        const statusBadge = getStatusBadge(report.status)
        const priorityBadge = getPriorityBadge(report.priority)
        
        let imagesHtml = ''
        if (report.files && report.files.length > 0) {
          const imageFiles = report.files.filter(f => f.file_type && f.file_type.startsWith('image/'))
          if (imageFiles.length > 0) {
            imagesHtml = `
              <div style="margin-top: 10px;">
                ${imageFiles.slice(0, 3).map(file => 
                  `<img src="${file.storage_url}" style="width: 60px; height: 60px; object-fit: cover; margin-right: 5px; border-radius: 4px; cursor: pointer;" onclick="window.open('${file.storage_url}', '_blank')" />`
                ).join('')}
                ${imageFiles.length > 3 ? `<span style="font-size: 12px; color: #666;">+${imageFiles.length - 3} more</span>` : ''}
              </div>
            `
          }
        } else if (report.image_url) {
          // Legacy support
          imagesHtml = `<div style="margin-top: 10px;"><img src="${report.image_url}" style="width: 100px; height: 80px; object-fit: cover; border-radius: 4px; cursor: pointer;" onclick="window.open('${report.image_url}', '_blank')" /></div>`
        }
        
        const popupContent = `
          <div style="min-width: 200px; max-width: 300px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
              <strong style="font-size: 14px;">${report.title || report.category}</strong>
              ${statusBadge}
            </div>
            <div style="margin-bottom: 8px;">
              <span style="background: #f8f9fa; padding: 2px 6px; border-radius: 3px; font-size: 12px; color: #495057;">
                ${report.category}
              </span>
              ${priorityBadge}
            </div>
            ${report.description ? `<p style="margin: 8px 0; font-size: 13px; color: #666;">${report.description}</p>` : ''}
            ${report.address ? `<p style="margin: 4px 0; font-size: 12px; color: #888;"><strong>📍</strong> ${report.address}</p>` : ''}
            ${report.landmark ? `<p style="margin: 4px 0; font-size: 12px; color: #888;"><strong>🏛️</strong> ${report.landmark}</p>` : ''}
            <p style="margin: 4px 0; font-size: 11px; color: #aaa;">
              ID: ${report.id} | Created: ${new Date(report.created_at).toLocaleDateString()}
            </p>
            ${imagesHtml}
            ${onComplaintClick ? `
              <div style="margin-top: 8px; text-align: center;">
                <button onclick="event.stopPropagation(); window.complaintClickHandler && window.complaintClickHandler('${report.id}')" 
                        style="background: #007bff; color: white; border: none; padding: 4px 8px; border-radius: 4px; font-size: 12px; cursor: pointer;">
                  View Details
                </button>
              </div>
            ` : ''}
          </div>
        `
        
        marker.bindPopup(popupContent, {
          maxWidth: 300,
          className: 'custom-popup'
        })
        
        markersRef.current.addLayer(marker)
      }
    })

    // Set up global click handler for popup buttons
    if (onComplaintClick) {
      window.complaintClickHandler = (complaintId) => {
        const complaint = filteredReports.find(r => r.id === complaintId)
        if (complaint) {
          onComplaintClick(complaint)
        }
      }
    }

    // Fit bounds if there are markers
    if (filteredReports.length > 0) {
      const markersWithLocation = filteredReports.filter(r => r.latitude && r.longitude)
      if (markersWithLocation.length > 0) {
        const group = L.featureGroup(markersRef.current.getLayers())
        if (group.getLayers().length > 0) {
          mapRef.current.fitBounds(group.getBounds().pad(0.1))
        }
      }
    }
  }, [filteredReports])

  // Update selected location marker
  useEffect(() => {
    if (!mapRef.current) return
    
    // Remove existing location marker
    if (locationMarkerRef.current) {
      mapRef.current.removeLayer(locationMarkerRef.current)
      locationMarkerRef.current = null
    }
    
    // Add new location marker if selected
    if (selectedLocation && selectedLocation.latitude && selectedLocation.longitude) {
      const locationIcon = L.divIcon({
        className: 'selected-location-icon',
        html: '<div style="background-color: #ff4444; border: 3px solid white; border-radius: 50%; width: 20px; height: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.3);"></div>',
        iconSize: [20, 20],
        iconAnchor: [10, 10]
      })
      
      locationMarkerRef.current = L.marker(
        [selectedLocation.latitude, selectedLocation.longitude], 
        { icon: locationIcon }
      ).addTo(mapRef.current)
      
      locationMarkerRef.current.bindPopup('Selected Location', {
        className: 'selected-location-popup'
      })
    }
  }, [selectedLocation])

  // Helper functions for status and priority badges
  function getStatusBadge(status) {
    const statusColors = {
      'submitted': '#6c757d',
      'under_review': '#ffc107',
      'in_progress': '#007bff',
      'resolved': '#28a745',
      'closed': '#dc3545'
    }
    
    const color = statusColors[status] || '#6c757d'
    const displayStatus = status.replace('_', ' ').toUpperCase()
    
    return `<span style="background: ${color}; color: white; padding: 2px 6px; border-radius: 3px; font-size: 10px;">${displayStatus}</span>`
  }
  
  function getPriorityBadge(priority) {
    const priorityColors = {
      'low': '#28a745',
      'medium': '#ffc107',
      'high': '#fd7e14',
      'urgent': '#dc3545'
    }
    
    const color = priorityColors[priority] || '#6c757d'
    
    return `<span style="background: ${color}; color: white; padding: 2px 6px; border-radius: 3px; font-size: 10px; margin-left: 4px;">${priority.toUpperCase()}</span>`
  }

  return (
    <div style={{ position: 'relative', width: '100%', height: '100%' }}>
      {/* Add CSS animations */}
      <style>{`
        @keyframes pulse {
          0% { transform: scale(1); }
          50% { transform: scale(1.1); }
          100% { transform: scale(1); }
        }
        
        .custom-popup .leaflet-popup-content-wrapper {
          border-radius: 8px;
          box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }
        
        .custom-popup .leaflet-popup-tip {
          background: white;
        }
        
        .marker-cluster {
          transition: all 0.2s ease;
        }
        
        .marker-cluster:hover {
          transform: scale(1.1);
        }
        
        .selected-location-icon {
          animation: pulse 2s infinite;
        }
        
        .leaflet-marker-icon:hover {
          transform: scale(1.1);
          transition: transform 0.2s ease;
        }
      `}</style>
      
      <div id="map" style={{ width: '100%', height: '100%' }}></div>
      
      {/* Enhanced Map Legend */}
      <div style={{
        position: 'absolute',
        top: '10px',
        right: '10px',
        background: 'white',
        padding: '12px',
        borderRadius: '8px',
        boxShadow: '0 4px 8px rgba(0,0,0,0.15)',
        fontSize: '12px',
        zIndex: 1000,
        maxWidth: '220px',
        border: '1px solid #e9ecef'
      }}>
        <div style={{ fontWeight: 'bold', marginBottom: '12px', fontSize: '14px', color: '#495057' }}>
          Map Legend
        </div>
        
        {/* Category Icons */}
        <div style={{ marginBottom: '12px' }}>
          <div style={{ fontWeight: 'bold', marginBottom: '6px', fontSize: '11px', color: '#6c757d' }}>
            CATEGORIES
          </div>
          {Object.entries(categoryIcons).map(([category, icon]) => (
            <div key={category} style={{ display: 'flex', alignItems: 'center', marginBottom: '4px' }}>
              <div style={{ marginRight: '8px' }} dangerouslySetInnerHTML={{ __html: icon.options.html }} />
              <span style={{ fontSize: '11px' }}>{category}</span>
            </div>
          ))}
        </div>

        {/* Cluster Colors */}
        <div style={{ marginBottom: '12px' }}>
          <div style={{ fontWeight: 'bold', marginBottom: '6px', fontSize: '11px', color: '#6c757d' }}>
            CLUSTER PRIORITY
          </div>
          <div style={{ display: 'flex', alignItems: 'center', marginBottom: '3px' }}>
            <div style={{ 
              width: '16px', 
              height: '16px', 
              borderRadius: '50%', 
              backgroundColor: '#F44336', 
              marginRight: '8px',
              border: '1px solid white'
            }} />
            <span style={{ fontSize: '11px' }}>Urgent</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', marginBottom: '3px' }}>
            <div style={{ 
              width: '16px', 
              height: '16px', 
              borderRadius: '50%', 
              backgroundColor: '#FF9800', 
              marginRight: '8px',
              border: '1px solid white'
            }} />
            <span style={{ fontSize: '11px' }}>High</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', marginBottom: '3px' }}>
            <div style={{ 
              width: '16px', 
              height: '16px', 
              borderRadius: '50%', 
              backgroundColor: '#FFC107', 
              marginRight: '8px',
              border: '1px solid white'
            }} />
            <span style={{ fontSize: '11px' }}>Medium</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', marginBottom: '3px' }}>
            <div style={{ 
              width: '16px', 
              height: '16px', 
              borderRadius: '50%', 
              backgroundColor: '#2196F3', 
              marginRight: '8px',
              border: '1px solid white'
            }} />
            <span style={{ fontSize: '11px' }}>Low/Normal</span>
          </div>
        </div>

        {showLocationPicker && (
          <div style={{ 
            marginTop: '8px', 
            padding: '6px', 
            background: '#e3f2fd', 
            borderRadius: '4px',
            border: '1px solid #bbdefb'
          }}>
            <small style={{ color: '#1976d2', fontWeight: 'bold' }}>
              💡 Click on map to select location
            </small>
          </div>
        )}
      </div>
      
      {/* Filter Summary */}
      {(filters.category || filters.status || filters.priority) && (
        <div style={{
          position: 'absolute',
          bottom: '10px',
          left: '10px',
          background: 'white',
          padding: '8px',
          borderRadius: '5px',
          boxShadow: '0 2px 4px rgba(0,0,0,0.2)',
          fontSize: '12px',
          zIndex: 1000
        }}>
          <div style={{ fontWeight: 'bold', marginBottom: '4px' }}>Active Filters:</div>
          {filters.category && filters.category !== 'all' && (
            <div>Category: {filters.category}</div>
          )}
          {filters.status && filters.status !== 'all' && (
            <div>Status: {filters.status.replace('_', ' ')}</div>
          )}
          {filters.priority && filters.priority !== 'all' && (
            <div>Priority: {filters.priority}</div>
          )}
          <div style={{ marginTop: '4px', color: '#666' }}>
            Showing {filteredReports.length} of {reports?.length || 0} complaints
          </div>
        </div>
      )}
    </div>
  )
}
