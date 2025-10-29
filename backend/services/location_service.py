"""
Location Service for GPS coordinate validation, geocoding, and reverse geocoding.
Handles location-related operations for the CivicEye platform.
"""

import os
import logging
from typing import Optional, Dict, Any, List, Tuple
from datetime import timedelta
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError
import requests
from pydantic import BaseModel, Field
from services.cache_service import cached, CacheKeys, cache_service

# Configure logging
logger = logging.getLogger(__name__)

# Geographic boundaries for validation (can be configured via environment variables)
DEFAULT_BOUNDARIES = {
    "min_latitude": float(os.getenv("MIN_LATITUDE", "-90.0")),
    "max_latitude": float(os.getenv("MAX_LATITUDE", "90.0")),
    "min_longitude": float(os.getenv("MIN_LONGITUDE", "-180.0")),
    "max_longitude": float(os.getenv("MAX_LONGITUDE", "180.0"))
}

# Service boundaries (example: restrict to a specific city/region)
SERVICE_BOUNDARIES = {
    "min_latitude": float(os.getenv("SERVICE_MIN_LATITUDE", DEFAULT_BOUNDARIES["min_latitude"])),
    "max_latitude": float(os.getenv("SERVICE_MAX_LATITUDE", DEFAULT_BOUNDARIES["max_latitude"])),
    "min_longitude": float(os.getenv("SERVICE_MIN_LONGITUDE", DEFAULT_BOUNDARIES["min_longitude"])),
    "max_longitude": float(os.getenv("SERVICE_MAX_LONGITUDE", DEFAULT_BOUNDARIES["max_longitude"]))
}


class LocationValidationError(Exception):
    """Custom exception for location validation errors."""
    pass


class GeocodingError(Exception):
    """Custom exception for geocoding errors."""
    pass


class LocationData(BaseModel):
    """Location data model."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    address: Optional[str] = None
    formatted_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    accuracy: Optional[str] = None


class AddressSearchResult(BaseModel):
    """Address search result model."""
    display_name: str
    latitude: float
    longitude: float
    importance: Optional[float] = None
    place_id: Optional[str] = None
    osm_type: Optional[str] = None
    osm_id: Optional[str] = None
    
    @classmethod
    def from_geocoder_result(cls, location):
        """Create from geocoder result, handling type conversions."""
        return cls(
            display_name=location.address,
            latitude=float(location.latitude),
            longitude=float(location.longitude),
            importance=location.raw.get('importance'),
            place_id=str(location.raw.get('place_id')) if location.raw.get('place_id') else None,
            osm_type=location.raw.get('osm_type'),
            osm_id=str(location.raw.get('osm_id')) if location.raw.get('osm_id') else None
        )


class LocationService:
    """Service for handling location-related operations."""
    
    def __init__(self, user_agent: str = "CivicEye/1.0"):
        """
        Initialize the LocationService.
        
        Args:
            user_agent: User agent string for geocoding requests
        """
        self.user_agent = user_agent
        self.geocoder = Nominatim(user_agent=user_agent)
        self.boundaries = SERVICE_BOUNDARIES
        
    def validate_coordinates(self, latitude: float, longitude: float) -> bool:
        """
        Validate GPS coordinates for basic range and service boundary checks.
        
        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            
        Returns:
            bool: True if coordinates are valid
            
        Raises:
            LocationValidationError: If coordinates are invalid
        """
        # Basic range validation
        if not (-90 <= latitude <= 90):
            raise LocationValidationError(f"Invalid latitude: {latitude}. Must be between -90 and 90.")
        
        if not (-180 <= longitude <= 180):
            raise LocationValidationError(f"Invalid longitude: {longitude}. Must be between -180 and 180.")
        
        # Service boundary validation
        if not (self.boundaries["min_latitude"] <= latitude <= self.boundaries["max_latitude"]):
            raise LocationValidationError(
                f"Latitude {latitude} is outside service boundaries "
                f"({self.boundaries['min_latitude']} to {self.boundaries['max_latitude']})"
            )
        
        if not (self.boundaries["min_longitude"] <= longitude <= self.boundaries["max_longitude"]):
            raise LocationValidationError(
                f"Longitude {longitude} is outside service boundaries "
                f"({self.boundaries['min_longitude']} to {self.boundaries['max_longitude']})"
            )
        
        return True
    
    def is_within_service_area(self, latitude: float, longitude: float) -> bool:
        """
        Check if coordinates are within the service area without raising exceptions.
        
        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            
        Returns:
            bool: True if within service area
        """
        try:
            return self.validate_coordinates(latitude, longitude)
        except LocationValidationError:
            return False
    
    @cached(ttl=timedelta(hours=24), key_prefix="reverse_geocode")
    def reverse_geocode(self, latitude: float, longitude: float) -> Dict[str, Any]:
        """
        Convert GPS coordinates to human-readable address with caching.
        
        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            
        Returns:
            Dict: Location information with address (serializable for caching)
            
        Raises:
            LocationValidationError: If coordinates are invalid
            GeocodingError: If geocoding fails
        """
        # Validate coordinates first
        self.validate_coordinates(latitude, longitude)
        
        try:
            # Perform reverse geocoding
            location = self.geocoder.reverse(f"{latitude}, {longitude}", timeout=10)
            
            if not location:
                raise GeocodingError(f"No address found for coordinates ({latitude}, {longitude})")
            
            # Parse address components
            address_components = location.raw.get('address', {})
            
            # Return as dict for caching
            return {
                "latitude": latitude,
                "longitude": longitude,
                "address": location.address,
                "formatted_address": location.address,
                "city": address_components.get('city') or address_components.get('town') or address_components.get('village'),
                "state": address_components.get('state'),
                "country": address_components.get('country'),
                "postal_code": address_components.get('postcode'),
                "accuracy": "reverse_geocoded"
            }
            
        except GeocoderTimedOut:
            raise GeocodingError("Geocoding service timed out")
        except GeocoderServiceError as e:
            raise GeocodingError(f"Geocoding service error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in reverse geocoding: {str(e)}")
            raise GeocodingError(f"Failed to reverse geocode coordinates: {str(e)}")
    
    @cached(ttl=timedelta(hours=24), key_prefix="geocode")
    def geocode_address(self, address: str) -> Dict[str, Any]:
        """
        Convert address to GPS coordinates with caching.
        
        Args:
            address: Human-readable address
            
        Returns:
            Dict: Location information with coordinates (serializable for caching)
            
        Raises:
            GeocodingError: If geocoding fails
            LocationValidationError: If resulting coordinates are outside service area
        """
        if not address or not address.strip():
            raise GeocodingError("Address cannot be empty")
        
        try:
            # Perform geocoding
            location = self.geocoder.geocode(address, timeout=10)
            
            if not location:
                raise GeocodingError(f"No coordinates found for address: {address}")
            
            latitude = float(location.latitude)
            longitude = float(location.longitude)
            
            # Validate that the result is within service boundaries
            self.validate_coordinates(latitude, longitude)
            
            # Parse address components
            address_components = location.raw.get('address', {})
            
            # Return as dict for caching
            return {
                "latitude": latitude,
                "longitude": longitude,
                "address": location.address,
                "formatted_address": location.address,
                "city": address_components.get('city') or address_components.get('town') or address_components.get('village'),
                "state": address_components.get('state'),
                "country": address_components.get('country'),
                "postal_code": address_components.get('postcode'),
                "accuracy": "geocoded"
            }
            
        except LocationValidationError:
            raise  # Re-raise validation errors
        except GeocoderTimedOut:
            raise GeocodingError("Geocoding service timed out")
        except GeocoderServiceError as e:
            raise GeocodingError(f"Geocoding service error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in geocoding: {str(e)}")
            raise GeocodingError(f"Failed to geocode address: {str(e)}")
    
    def search_addresses(self, query: str, limit: int = 5) -> List[AddressSearchResult]:
        """
        Search for addresses matching a query string.
        
        Args:
            query: Search query string
            limit: Maximum number of results to return
            
        Returns:
            List[AddressSearchResult]: List of matching addresses
            
        Raises:
            GeocodingError: If search fails
        """
        if not query or not query.strip():
            raise GeocodingError("Search query cannot be empty")
        
        try:
            # Use Nominatim's search functionality
            locations = self.geocoder.geocode(query, exactly_one=False, limit=limit, timeout=10)
            
            if not locations:
                return []
            
            results = []
            for location in locations:
                # Only include results within service boundaries
                if self.is_within_service_area(location.latitude, location.longitude):
                    result = AddressSearchResult.from_geocoder_result(location)
                    results.append(result)
            
            return results
            
        except GeocoderTimedOut:
            raise GeocodingError("Address search timed out")
        except GeocoderServiceError as e:
            raise GeocodingError(f"Address search service error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in address search: {str(e)}")
            raise GeocodingError(f"Failed to search addresses: {str(e)}")
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate the distance between two points using the Haversine formula.
        
        Args:
            lat1, lon1: First point coordinates
            lat2, lon2: Second point coordinates
            
        Returns:
            float: Distance in kilometers
        """
        from math import radians, cos, sin, asin, sqrt
        
        # Convert decimal degrees to radians
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        
        # Radius of earth in kilometers
        r = 6371
        
        return c * r
    
    def find_nearby_complaints(self, latitude: float, longitude: float, 
                             radius_km: float = 1.0) -> Dict[str, Any]:
        """
        Find complaints within a specified radius of given coordinates.
        This method provides the logic for spatial queries.
        
        Args:
            latitude: Center point latitude
            longitude: Center point longitude
            radius_km: Search radius in kilometers
            
        Returns:
            Dict containing search parameters for database queries
        """
        self.validate_coordinates(latitude, longitude)
        
        if radius_km <= 0 or radius_km > 100:
            raise LocationValidationError("Radius must be between 0 and 100 kilometers")
        
        from math import cos, radians
        
        # Calculate approximate bounding box for efficient database queries
        # 1 degree of latitude ≈ 111 km
        # 1 degree of longitude ≈ 111 km * cos(latitude)
        lat_delta = radius_km / 111.0
        lon_delta = radius_km / (111.0 * cos(radians(latitude)))
        
        return {
            "center_lat": latitude,
            "center_lon": longitude,
            "radius_km": radius_km,
            "min_lat": latitude - lat_delta,
            "max_lat": latitude + lat_delta,
            "min_lon": longitude - lon_delta,
            "max_lon": longitude + lon_delta
        }
    
    def get_service_boundaries(self) -> Dict[str, float]:
        """
        Get the current service boundaries.
        
        Returns:
            Dict containing boundary coordinates
        """
        return self.boundaries.copy()
    
    def update_service_boundaries(self, min_lat: float, max_lat: float, 
                                min_lon: float, max_lon: float) -> None:
        """
        Update service boundaries (for admin use).
        
        Args:
            min_lat: Minimum latitude
            max_lat: Maximum latitude
            min_lon: Minimum longitude
            max_lon: Maximum longitude
            
        Raises:
            LocationValidationError: If boundaries are invalid
        """
        if not (-90 <= min_lat <= max_lat <= 90):
            raise LocationValidationError("Invalid latitude boundaries")
        
        if not (-180 <= min_lon <= max_lon <= 180):
            raise LocationValidationError("Invalid longitude boundaries")
        
        self.boundaries = {
            "min_latitude": min_lat,
            "max_latitude": max_lat,
            "min_longitude": min_lon,
            "max_longitude": max_lon
        }


# Global instance
location_service = LocationService()