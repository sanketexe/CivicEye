"""
Integration tests for API endpoints.
"""

import pytest
import json
from io import BytesIO
from fastapi import status
from unittest.mock import patch, Mock

from models import ComplaintStatus, ComplaintPriority


class TestComplaintEndpoints:
    """Test cases for complaint API endpoints."""
    
    def test_create_complaint_success(self, client, temp_upload_dir, mock_location_service, mock_file_service):
        """Test successful complaint creation."""
        # Prepare form data
        complaint_data = {
            "category": "Roads",
            "title": "Pothole on Main Street",
            "description": "Large pothole causing damage",
            "priority": "medium",
            "latitude": 40.7128,
            "longitude": -74.0060,
            "address": "123 Main St, New York, NY",
            "landmark": "Near Central Park"
        }
        
        # Create a test image file
        image_content = b"fake image content"
        files = {
            "files": ("test.jpg", BytesIO(image_content), "image/jpeg")
        }
        
        response = client.post("/api/v1/reports/", data=complaint_data, files=files)
        
        assert response.status_code == status.HTTP_201_CREATED
        
        data = response.json()
        assert data["category"] == "Roads"
        assert data["title"] == "Pothole on Main Street"
        assert data["status"] == ComplaintStatus.SUBMITTED.value
        assert data["latitude"] == 40.7128
        assert data["longitude"] == -74.0060
        assert "id" in data
    
    def test_create_complaint_minimal_data(self, client, temp_upload_dir):
        """Test complaint creation with minimal required data."""
        complaint_data = {
            "category": "Roads",
            "title": "Test Issue"
        }
        
        response = client.post("/api/v1/reports/", data=complaint_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        
        data = response.json()
        assert data["category"] == "Roads"
        assert data["title"] == "Test Issue"
        assert data["priority"] == ComplaintPriority.MEDIUM.value
        assert data["status"] == ComplaintStatus.SUBMITTED.value
    
    def test_create_complaint_invalid_data(self, client):
        """Test complaint creation with invalid data."""
        # Missing required fields
        complaint_data = {
            "description": "Missing category and title"
        }
        
        response = client.post("/api/v1/reports/", data=complaint_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        
        error_data = response.json()
        assert "error" in error_data
        assert "details" in error_data
    
    def test_create_complaint_invalid_coordinates(self, client):
        """Test complaint creation with invalid coordinates."""
        complaint_data = {
            "category": "Roads",
            "title": "Test Issue",
            "latitude": 91.0,  # Invalid latitude
            "longitude": 0.0
        }
        
        response = client.post("/api/v1/reports/", data=complaint_data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        error_data = response.json()
        assert "Location Validation Error" in error_data.get("error", "")
    
    def test_create_complaint_too_many_files(self, client):
        """Test complaint creation with too many files."""
        complaint_data = {
            "category": "Roads",
            "title": "Test Issue"
        }
        
        # Create 6 files (exceeds MAX_FILES_PER_COMPLAINT = 5)
        files = []
        for i in range(6):
            files.append(("files", (f"test{i}.jpg", BytesIO(b"fake content"), "image/jpeg")))
        
        response = client.post("/api/v1/reports/", data=complaint_data, files=files)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        error_data = response.json()
        assert "TOO_MANY_FILES" in str(error_data)
    
    def test_list_complaints_default(self, client, create_test_complaint):
        """Test listing complaints with default parameters."""
        # Create some test complaints
        complaint1 = create_test_complaint({"category": "Roads", "title": "Issue 1"})
        complaint2 = create_test_complaint({"category": "Garbage", "title": "Issue 2"})
        
        response = client.get("/api/v1/reports/")
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert "complaints" in data
        assert "pagination" in data
        assert len(data["complaints"]) == 2
        
        # Check pagination metadata
        pagination = data["pagination"]
        assert pagination["page"] == 1
        assert pagination["per_page"] == 20
        assert pagination["total"] == 2
    
    def test_list_complaints_with_filters(self, client, create_test_complaint):
        """Test listing complaints with filters."""
        # Create complaints with different categories
        complaint1 = create_test_complaint({"category": "Roads", "title": "Road Issue"})
        complaint2 = create_test_complaint({"category": "Garbage", "title": "Garbage Issue"})
        
        # Filter by category
        response = client.get("/api/v1/reports/?category=Roads")
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert len(data["complaints"]) == 1
        assert data["complaints"][0]["category"] == "Roads"
        
        # Check that filters are reflected in response
        filters = data["filters_applied"]
        assert filters["category"] == "Roads"
    
    def test_list_complaints_with_pagination(self, client, create_test_complaint):
        """Test complaint listing with pagination."""
        # Create multiple complaints
        for i in range(25):
            create_test_complaint({"title": f"Issue {i}"})
        
        # Get first page
        response = client.get("/api/v1/reports/?page=1&per_page=10")
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert len(data["complaints"]) == 10
        
        pagination = data["pagination"]
        assert pagination["page"] == 1
        assert pagination["per_page"] == 10
        assert pagination["total"] == 25
        assert pagination["pages"] == 3
        assert pagination["has_next"] is True
        assert pagination["has_prev"] is False
        
        # Get second page
        response = client.get("/api/v1/reports/?page=2&per_page=10")
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        pagination = data["pagination"]
        assert pagination["page"] == 2
        assert pagination["has_next"] is True
        assert pagination["has_prev"] is True
    
    def test_list_complaints_with_search(self, client, create_test_complaint):
        """Test complaint listing with text search."""
        # Create complaints with different titles
        complaint1 = create_test_complaint({"title": "Pothole on Main Street", "description": "Road damage"})
        complaint2 = create_test_complaint({"title": "Garbage Collection Issue", "description": "Missed pickup"})
        
        # Search for "pothole"
        response = client.get("/api/v1/reports/?search=pothole")
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert len(data["complaints"]) == 1
        assert "Pothole" in data["complaints"][0]["title"]
    
    def test_list_complaints_with_location_filter(self, client, create_test_complaint, mock_location_service):
        """Test complaint listing with location-based filtering."""
        # Create complaints with different locations
        complaint1 = create_test_complaint({
            "title": "Nearby Issue",
            "latitude": 40.7128,
            "longitude": -74.0060
        })
        complaint2 = create_test_complaint({
            "title": "Far Issue",
            "latitude": 41.0000,
            "longitude": -75.0000
        })
        
        # Search within radius
        response = client.get("/api/v1/reports/?latitude=40.7128&longitude=-74.0060&radius_km=10")
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        # Should return complaints within the mocked bounding box
        assert len(data["complaints"]) >= 1
    
    def test_list_complaints_invalid_parameters(self, client):
        """Test complaint listing with invalid parameters."""
        # Invalid page number
        response = client.get("/api/v1/reports/?page=0")
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        
        # Invalid per_page
        response = client.get("/api/v1/reports/?per_page=101")
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        
        # Invalid sort field
        response = client.get("/api/v1/reports/?sort_by=invalid_field")
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        
        # Invalid status
        response = client.get("/api/v1/reports/?status=invalid_status")
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_legacy_create_report_endpoint(self, client, temp_upload_dir):
        """Test legacy report creation endpoint for backward compatibility."""
        complaint_data = {
            "category": "Roads",
            "description": "Test issue",
            "latitude": 40.7128,
            "longitude": -74.0060
        }
        
        # Create a test image file
        image_content = b"fake image content"
        files = {
            "image": ("test.jpg", BytesIO(image_content), "image/jpeg")
        }
        
        response = client.post("/api/v1/reports/legacy", data=complaint_data, files=files)
        
        assert response.status_code == status.HTTP_201_CREATED
        
        data = response.json()
        assert data["category"] == "Roads"
        assert "image_url" in data
        assert "id" in data


class TestAuthenticationEndpoints:
    """Test cases for authentication endpoints."""
    
    def test_user_registration_success(self, client):
        """Test successful user registration."""
        user_data = {
            "email": "newuser@example.com",
            "password": "SecurePassword123!",
            "name": "New User",
            "phone": "+1-555-123-4567"
        }
        
        response = client.post("/api/v1/auth/register", json=user_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["name"] == "New User"
        assert "id" in data
        assert "password" not in data  # Password should not be returned
    
    def test_user_registration_duplicate_email(self, client, create_test_user):
        """Test user registration with duplicate email."""
        # Create a user first
        existing_user = create_test_user()
        
        # Try to register with same email
        user_data = {
            "email": existing_user.email,
            "password": "AnotherPassword123!",
            "name": "Another User"
        }
        
        response = client.post("/api/v1/auth/register", json=user_data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        error_data = response.json()
        assert "already exists" in error_data.get("message", "").lower()
    
    def test_user_registration_invalid_data(self, client):
        """Test user registration with invalid data."""
        # Invalid email format
        user_data = {
            "email": "invalid-email",
            "password": "SecurePassword123!"
        }
        
        response = client.post("/api/v1/auth/register", json=user_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        
        # Short password
        user_data = {
            "email": "test@example.com",
            "password": "short"
        }
        
        response = client.post("/api/v1/auth/register", json=user_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_user_login_success(self, client, create_test_user, sample_user_data):
        """Test successful user login."""
        # Create a user
        user = create_test_user()
        
        # Login
        login_data = {
            "email": sample_user_data["email"],
            "password": sample_user_data["password"]
        }
        
        response = client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
    
    def test_user_login_invalid_credentials(self, client, create_test_user):
        """Test user login with invalid credentials."""
        # Create a user
        user = create_test_user()
        
        # Try login with wrong password
        login_data = {
            "email": user.email,
            "password": "WrongPassword123!"
        }
        
        response = client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # Try login with non-existent email
        login_data = {
            "email": "nonexistent@example.com",
            "password": "SomePassword123!"
        }
        
        response = client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_protected_endpoint_without_token(self, client):
        """Test accessing protected endpoint without authentication token."""
        response = client.get("/api/v1/auth/profile")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_protected_endpoint_with_valid_token(self, client, auth_headers):
        """Test accessing protected endpoint with valid token."""
        headers = auth_headers()
        
        response = client.get("/api/v1/auth/profile", headers=headers)
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert "email" in data
        assert "name" in data
        assert "id" in data
    
    def test_protected_endpoint_with_invalid_token(self, client):
        """Test accessing protected endpoint with invalid token."""
        headers = {
            "Authorization": "Bearer invalid_token_here"
        }
        
        response = client.get("/api/v1/auth/profile", headers=headers)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestLocationEndpoints:
    """Test cases for location service endpoints."""
    
    @patch('services.location_service.location_service')
    def test_geocode_address_success(self, mock_location_service, client):
        """Test successful address geocoding."""
        # Mock location service response
        mock_location_service.geocode_address.return_value = Mock(
            latitude=40.7128,
            longitude=-74.0060,
            formatted_address="123 Main Street, New York, NY 10001"
        )
        
        request_data = {
            "address": "123 Main Street, New York, NY"
        }
        
        response = client.post("/api/v1/locations/geocode", json=request_data)
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert data["latitude"] == 40.7128
        assert data["longitude"] == -74.0060
        assert "formatted_address" in data
    
    @patch('services.location_service.location_service')
    def test_reverse_geocode_success(self, mock_location_service, client):
        """Test successful reverse geocoding."""
        # Mock location service response
        mock_location_service.reverse_geocode.return_value = Mock(
            formatted_address="123 Main Street, New York, NY 10001"
        )
        
        request_data = {
            "latitude": 40.7128,
            "longitude": -74.0060
        }
        
        response = client.post("/api/v1/locations/reverse", json=request_data)
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert data["latitude"] == 40.7128
        assert data["longitude"] == -74.0060
        assert "formatted_address" in data
    
    def test_reverse_geocode_invalid_coordinates(self, client):
        """Test reverse geocoding with invalid coordinates."""
        request_data = {
            "latitude": 91.0,  # Invalid latitude
            "longitude": -74.0060
        }
        
        response = client.post("/api/v1/locations/reverse", json=request_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestFileEndpoints:
    """Test cases for file handling endpoints."""
    
    def test_file_upload_validation(self, client, temp_upload_dir):
        """Test file upload validation."""
        # Test with valid image file
        image_content = b"fake image content"
        files = {
            "files": ("test.jpg", BytesIO(image_content), "image/jpeg")
        }
        
        complaint_data = {
            "category": "Roads",
            "title": "Test Issue"
        }
        
        response = client.post("/api/v1/reports/", data=complaint_data, files=files)
        
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_file_upload_invalid_type(self, client):
        """Test file upload with invalid file type."""
        # Test with invalid file type
        file_content = b"fake pdf content"
        files = {
            "files": ("test.pdf", BytesIO(file_content), "application/pdf")
        }
        
        complaint_data = {
            "category": "Roads",
            "title": "Test Issue"
        }
        
        response = client.post("/api/v1/reports/", data=complaint_data, files=files)
        
        # Should fail validation
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        error_data = response.json()
        assert "INVALID_FILE_TYPE" in str(error_data) or "unsupported type" in str(error_data).lower()


class TestAdminEndpoints:
    """Test cases for admin-only endpoints."""
    
    def test_admin_stats_with_admin_user(self, client, admin_headers, create_test_complaint):
        """Test accessing admin stats with admin user."""
        # Create some test data
        create_test_complaint({"category": "Roads"})
        create_test_complaint({"category": "Garbage"})
        
        headers = admin_headers()
        
        response = client.get("/api/v1/admin/stats", headers=headers)
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert "total_complaints" in data
        assert "status_counts" in data
        assert "category_counts" in data
    
    def test_admin_stats_with_regular_user(self, client, auth_headers):
        """Test accessing admin stats with regular user (should be forbidden)."""
        headers = auth_headers()
        
        response = client.get("/api/v1/admin/stats", headers=headers)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_admin_stats_without_auth(self, client):
        """Test accessing admin stats without authentication."""
        response = client.get("/api/v1/admin/stats")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED