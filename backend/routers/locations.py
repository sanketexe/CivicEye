"""
Location API endpoints for geocoding, reverse geocoding, and address search.
Provides location services for the CivicEye platform.
"""

from fastapi import APIRouter, HTTPException, status, Query
from typing import List, Optional
import logging

from models import (
    LocationRequest, LocationResponse, ReverseLocationRequest,
    ErrorResponse, ErrorDetail
)
from services.location_service import (
    location_service, LocationValidationError, GeocodingError,
    LocationData, AddressSearchResult
)

# Configure logging
logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/geocode", response_model=LocationResponse, status_code=200)
async def geocode_address(request: LocationRequest):
    """
    Convert an address to GPS coordinates.
    
    - **address**: Human-readable address to geocode
    
    Returns GPS coordinates and formatted address information.
    """
    try:
        location_data = location_service.geocode_address(request.address)
        
        return LocationResponse(
            latitude=location_data.latitude,
            longitude=location_data.longitude,
            address=location_data.address,
            formatted_address=location_data.formatted_address
        )
        
    except LocationValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "Location Validation Error",
                "message": str(e),
                "details": [{"field": "coordinates", "message": str(e), "code": "OUTSIDE_SERVICE_AREA"}]
            }
        )
    except GeocodingError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Geocoding Error",
                "message": str(e),
                "details": [{"field": "address", "message": str(e), "code": "GEOCODING_FAILED"}]
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error in geocode_address: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": "Failed to geocode address",
                "details": [{"field": "general", "message": str(e), "code": "GEOCODING_ERROR"}]
            }
        )


@router.post("/reverse-geocode", response_model=LocationResponse, status_code=200)
async def reverse_geocode_coordinates(request: ReverseLocationRequest):
    """
    Convert GPS coordinates to a human-readable address.
    
    - **latitude**: Latitude coordinate (-90 to 90)
    - **longitude**: Longitude coordinate (-180 to 180)
    
    Returns address information for the given coordinates.
    """
    try:
        location_data = location_service.reverse_geocode(request.latitude, request.longitude)
        
        return LocationResponse(
            latitude=location_data.latitude,
            longitude=location_data.longitude,
            address=location_data.address,
            formatted_address=location_data.formatted_address
        )
        
    except LocationValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "Location Validation Error",
                "message": str(e),
                "details": [{"field": "coordinates", "message": str(e), "code": "INVALID_COORDINATES"}]
            }
        )
    except GeocodingError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Reverse Geocoding Error",
                "message": str(e),
                "details": [{"field": "coordinates", "message": str(e), "code": "REVERSE_GEOCODING_FAILED"}]
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error in reverse_geocode_coordinates: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": "Failed to reverse geocode coordinates",
                "details": [{"field": "general", "message": str(e), "code": "REVERSE_GEOCODING_ERROR"}]
            }
        )


@router.get("/search", response_model=List[dict], status_code=200)
async def search_addresses(
    q: str = Query(..., description="Search query for addresses", min_length=1),
    limit: int = Query(5, description="Maximum number of results", ge=1, le=20)
):
    """
    Search for addresses matching a query string.
    
    - **q**: Search query string
    - **limit**: Maximum number of results to return (1-20, default: 5)
    
    Returns a list of matching addresses with coordinates.
    """
    try:
        results = location_service.search_addresses(q, limit)
        
        # Convert to dict format for response
        return [
            {
                "display_name": result.display_name,
                "latitude": result.latitude,
                "longitude": result.longitude,
                "importance": result.importance,
                "place_id": result.place_id
            }
            for result in results
        ]
        
    except GeocodingError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Address Search Error",
                "message": str(e),
                "details": [{"field": "query", "message": str(e), "code": "SEARCH_FAILED"}]
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error in search_addresses: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": "Failed to search addresses",
                "details": [{"field": "general", "message": str(e), "code": "SEARCH_ERROR"}]
            }
        )


@router.post("/validate", response_model=dict, status_code=200)
async def validate_coordinates(request: ReverseLocationRequest):
    """
    Validate GPS coordinates and check if they're within the service area.
    
    - **latitude**: Latitude coordinate (-90 to 90)
    - **longitude**: Longitude coordinate (-180 to 180)
    
    Returns validation status and service area information.
    """
    try:
        # Validate coordinates
        is_valid = location_service.validate_coordinates(request.latitude, request.longitude)
        
        # Get service boundaries
        boundaries = location_service.get_service_boundaries()
        
        return {
            "valid": is_valid,
            "latitude": request.latitude,
            "longitude": request.longitude,
            "within_service_area": True,
            "service_boundaries": boundaries
        }
        
    except LocationValidationError as e:
        # Return validation failure with details
        boundaries = location_service.get_service_boundaries()
        
        return {
            "valid": False,
            "latitude": request.latitude,
            "longitude": request.longitude,
            "within_service_area": False,
            "error": str(e),
            "service_boundaries": boundaries
        }
    except Exception as e:
        logger.error(f"Unexpected error in validate_coordinates: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": "Failed to validate coordinates",
                "details": [{"field": "general", "message": str(e), "code": "VALIDATION_ERROR"}]
            }
        )


@router.get("/boundaries", response_model=dict, status_code=200)
async def get_service_boundaries():
    """
    Get the current service area boundaries.
    
    Returns the geographic boundaries where the service operates.
    """
    try:
        boundaries = location_service.get_service_boundaries()
        
        return {
            "service_boundaries": boundaries,
            "description": "Geographic boundaries where CivicEye operates"
        }
        
    except Exception as e:
        logger.error(f"Unexpected error in get_service_boundaries: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": "Failed to get service boundaries",
                "details": [{"field": "general", "message": str(e), "code": "BOUNDARIES_ERROR"}]
            }
        )


@router.get("/distance", response_model=dict, status_code=200)
async def calculate_distance(
    lat1: float = Query(..., description="First point latitude", ge=-90, le=90),
    lon1: float = Query(..., description="First point longitude", ge=-180, le=180),
    lat2: float = Query(..., description="Second point latitude", ge=-90, le=90),
    lon2: float = Query(..., description="Second point longitude", ge=-180, le=180)
):
    """
    Calculate the distance between two geographic points.
    
    - **lat1, lon1**: First point coordinates
    - **lat2, lon2**: Second point coordinates
    
    Returns the distance in kilometers.
    """
    try:
        # Validate both sets of coordinates
        location_service.validate_coordinates(lat1, lon1)
        location_service.validate_coordinates(lat2, lon2)
        
        # Calculate distance
        distance_km = location_service.calculate_distance(lat1, lon1, lat2, lon2)
        
        return {
            "point1": {"latitude": lat1, "longitude": lon1},
            "point2": {"latitude": lat2, "longitude": lon2},
            "distance_km": round(distance_km, 3),
            "distance_miles": round(distance_km * 0.621371, 3)
        }
        
    except LocationValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "Location Validation Error",
                "message": str(e),
                "details": [{"field": "coordinates", "message": str(e), "code": "INVALID_COORDINATES"}]
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error in calculate_distance: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": "Failed to calculate distance",
                "details": [{"field": "general", "message": str(e), "code": "DISTANCE_ERROR"}]
            }
        )