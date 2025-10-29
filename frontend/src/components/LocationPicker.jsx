import React, { useState, useEffect } from 'react'
import MapView from './MapView'

export default function LocationPicker({ 
  onLocationSelect, 
  initialLocation = null,
  showAddressSearch = true,
  height = '400px' 
}) {
  const [selectedLocation, setSelectedLocation] = useState(initialLocation)
  const [address, setAddress] = useState('')
  const [isGeocoding, setIsGeocoding] = useState(false)
  const [error, setError] = useState('')
  const [useCurrentLocation, setUseCurrentLocation] = useState(false)

  useEffect(() => {
    if (selectedLocation) {
      onLocationSelect(selectedLocation)
    }
  }, [selectedLocation, onLocationSelect])

  const handleMapClick = (location) => {
    setSelectedLocation(location)
    setError('')
    
    // Reverse geocode to get address
    reverseGeocode(location.latitude, location.longitude)
  }

  const getCurrentLocation = () => {
    setUseCurrentLocation(true)
    setError('')
    
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by this browser')
      setUseCurrentLocation(false)
      return
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const location = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude
        }
        setSelectedLocation(location)
        setUseCurrentLocation(false)
        
        // Reverse geocode to get address
        reverseGeocode(location.latitude, location.longitude)
      },
      (error) => {
        setError(`Location error: ${error.message}`)
        setUseCurrentLocation(false)
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 60000
      }
    )
  }

  const geocodeAddress = async () => {
    if (!address.trim()) {
      setError('Please enter an address')
      return
    }

    setIsGeocoding(true)
    setError('')

    try {
      // Use a geocoding service (you can replace this with your backend endpoint)
      const response = await fetch(`https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(address)}&limit=1`)
      const data = await response.json()

      if (data && data.length > 0) {
        const location = {
          latitude: parseFloat(data[0].lat),
          longitude: parseFloat(data[0].lon)
        }
        setSelectedLocation(location)
        setAddress(data[0].display_name)
      } else {
        setError('Address not found. Please try a different address or use the map.')
      }
    } catch (err) {
      setError('Failed to geocode address. Please try again.')
    } finally {
      setIsGeocoding(false)
    }
  }

  const reverseGeocode = async (lat, lng) => {
    try {
      const response = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}`)
      const data = await response.json()
      
      if (data && data.display_name) {
        setAddress(data.display_name)
      }
    } catch (err) {
      console.warn('Failed to reverse geocode:', err)
    }
  }

  const clearLocation = () => {
    setSelectedLocation(null)
    setAddress('')
    setError('')
  }

  return (
    <div style={{ width: '100%' }}>
      {/* Location Controls */}
      <div style={{
        background: 'white',
        padding: '16px',
        borderRadius: '8px',
        boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
        marginBottom: '16px'
      }}>
        <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', fontWeight: 'bold' }}>
          Select Location
        </h3>

        {/* Current Location Button */}
        <div style={{ marginBottom: '16px' }}>
          <button
            onClick={getCurrentLocation}
            disabled={useCurrentLocation}
            style={{
              background: '#007bff',
              color: 'white',
              border: 'none',
              padding: '8px 16px',
              borderRadius: '4px',
              cursor: useCurrentLocation ? 'not-allowed' : 'pointer',
              fontSize: '14px',
              opacity: useCurrentLocation ? 0.6 : 1
            }}
          >
            {useCurrentLocation ? 'Getting Location...' : '📍 Use Current Location'}
          </button>
        </div>

        {/* Address Search */}
        {showAddressSearch && (
          <div style={{ marginBottom: '16px' }}>
            <label style={{
              display: 'block',
              fontSize: '12px',
              fontWeight: 'bold',
              marginBottom: '4px',
              color: '#495057'
            }}>
              Search by Address
            </label>
            <div style={{ display: 'flex', gap: '8px' }}>
              <input
                type="text"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && geocodeAddress()}
                placeholder="Enter address or landmark..."
                style={{
                  flex: 1,
                  padding: '8px',
                  border: '1px solid #ced4da',
                  borderRadius: '4px',
                  fontSize: '14px'
                }}
              />
              <button
                onClick={geocodeAddress}
                disabled={isGeocoding || !address.trim()}
                style={{
                  background: '#28a745',
                  color: 'white',
                  border: 'none',
                  padding: '8px 16px',
                  borderRadius: '4px',
                  cursor: (isGeocoding || !address.trim()) ? 'not-allowed' : 'pointer',
                  fontSize: '14px',
                  opacity: (isGeocoding || !address.trim()) ? 0.6 : 1
                }}
              >
                {isGeocoding ? 'Searching...' : 'Search'}
              </button>
            </div>
          </div>
        )}

        {/* Selected Location Info */}
        {selectedLocation && (
          <div style={{
            background: '#f8f9fa',
            padding: '12px',
            borderRadius: '4px',
            marginBottom: '16px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div>
                <div style={{ fontSize: '14px', fontWeight: 'bold', marginBottom: '4px' }}>
                  Selected Location
                </div>
                <div style={{ fontSize: '12px', color: '#666', marginBottom: '4px' }}>
                  Lat: {selectedLocation.latitude.toFixed(6)}, 
                  Lng: {selectedLocation.longitude.toFixed(6)}
                </div>
                {address && (
                  <div style={{ fontSize: '12px', color: '#666' }}>
                    {address}
                  </div>
                )}
              </div>
              <button
                onClick={clearLocation}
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
                Clear
              </button>
            </div>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div style={{
            background: '#f8d7da',
            color: '#721c24',
            padding: '8px 12px',
            borderRadius: '4px',
            fontSize: '14px',
            marginBottom: '16px'
          }}>
            {error}
          </div>
        )}

        {/* Instructions */}
        <div style={{
          fontSize: '12px',
          color: '#666',
          fontStyle: 'italic'
        }}>
          Click on the map below to select a location, use your current location, or search by address.
        </div>
      </div>

      {/* Map */}
      <div style={{ height, borderRadius: '8px', overflow: 'hidden', boxShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>
        <MapView
          reports={[]} // No reports shown in location picker
          onLocationSelect={handleMapClick}
          selectedLocation={selectedLocation}
          showLocationPicker={true}
        />
      </div>
    </div>
  )
}