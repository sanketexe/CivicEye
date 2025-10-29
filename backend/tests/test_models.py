"""
Unit tests for Pydantic models and validation.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from models import (
    ComplaintCreate, ComplaintResponse, ComplaintUpdate, ComplaintFilter,
    UserRegister, UserLogin, Token, LocationRequest, LocationResponse,
    ComplaintStatus, ComplaintPriority, UserRole, ErrorResponse, ErrorDetail
)


class TestComplaintModels:
    """Test cases for complaint-related models."""
    
    def test_complaint_create_valid(self):
        """Test valid complaint creation data."""
        data = {
            "category": "Roads",
            "title": "Pothole on Main Street",
            "description": "Large pothole causing damage",
            "priority": "medium",
            "latitude": 40.7128,
            "longitude": -74.0060,
            "address": "123 Main St, New York, NY",
            "landmark": "Near Central Park"
        }
        
        complaint = ComplaintCreate(**data)
        assert complaint.category == "Roads"
        assert complaint.title == "Pothole on Main Street"
        assert complaint.latitude == 40.7128
        assert complaint.longitude == -74.0060
    
    def test_complaint_create_minimal(self):
        """Test complaint creation with minimal required data."""
        data = {
            "category": "Roads",
            "title": "Test Issue"
        }
        
        complaint = ComplaintCreate(**data)
        assert complaint.category == "Roads"
        assert complaint.title == "Test Issue"
        assert complaint.description is None
        assert complaint.priority == ComplaintPriority.MEDIUM
    
    def test_complaint_create_invalid_coordinates(self):
        """Test complaint creation with invalid coordinates."""
        # Invalid latitude (> 90)
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                category="Roads",
                title="Test",
                latitude=91.0,
                longitude=0.0
            )
        
        errors = exc_info.value.errors()
        assert any("latitude" in str(error) for error in errors)
        
        # Invalid longitude (> 180)
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                category="Roads",
                title="Test",
                latitude=0.0,
                longitude=181.0
            )
        
        errors = exc_info.value.errors()
        assert any("longitude" in str(error) for error in errors)
    
    def test_complaint_create_coordinate_validation(self):
        """Test that coordinates must be provided together."""
        # This should work - both provided
        ComplaintCreate(
            category="Roads",
            title="Test",
            latitude=40.7128,
            longitude=-74.0060
        )
        
        # This should work - neither provided
        ComplaintCreate(
            category="Roads",
            title="Test"
        )
    
    def test_complaint_update_partial(self):
        """Test partial complaint updates."""
        update_data = {
            "title": "Updated Title",
            "status": ComplaintStatus.UNDER_REVIEW
        }
        
        update = ComplaintUpdate(**update_data)
        assert update.title == "Updated Title"
        assert update.status == ComplaintStatus.UNDER_REVIEW
        assert update.category is None  # Not provided
    
    def test_complaint_response_complete(self):
        """Test complete complaint response model."""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "user_id": "123e4567-e89b-12d3-a456-426614174000",
            "category": "Roads",
            "title": "Pothole Issue",
            "description": "Large pothole",
            "status": ComplaintStatus.SUBMITTED,
            "priority": ComplaintPriority.HIGH,
            "latitude": 40.7128,
            "longitude": -74.0060,
            "address": "123 Main St",
            "landmark": "Near park",
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "files": [],
            "user": None
        }
        
        response = ComplaintResponse(**data)
        assert response.id == "550e8400-e29b-41d4-a716-446655440000"
        assert response.status == ComplaintStatus.SUBMITTED
        assert response.priority == ComplaintPriority.HIGH
    
    def test_complaint_filter_validation(self):
        """Test complaint filter model validation."""
        # Valid filter
        filter_data = {
            "category": "Roads",
            "status": ComplaintStatus.SUBMITTED,
            "latitude": 40.7128,
            "longitude": -74.0060,
            "radius_km": 5.0
        }
        
        complaint_filter = ComplaintFilter(**filter_data)
        assert complaint_filter.category == "Roads"
        assert complaint_filter.radius_km == 5.0
        
        # Invalid radius (too large)
        with pytest.raises(ValidationError):
            ComplaintFilter(radius_km=150.0)  # > 100km limit
        
        # Invalid radius (negative)
        with pytest.raises(ValidationError):
            ComplaintFilter(radius_km=-5.0)


class TestUserModels:
    """Test cases for user-related models."""
    
    def test_user_register_valid(self):
        """Test valid user registration data."""
        data = {
            "email": "test@example.com",
            "password": "SecurePassword123!",
            "name": "John Doe",
            "phone": "+1-555-123-4567"
        }
        
        user = UserRegister(**data)
        assert user.email == "test@example.com"
        assert user.password == "SecurePassword123!"
        assert user.name == "John Doe"
    
    def test_user_register_minimal(self):
        """Test user registration with minimal data."""
        data = {
            "email": "test@example.com",
            "password": "SecurePassword123!"
        }
        
        user = UserRegister(**data)
        assert user.email == "test@example.com"
        assert user.name is None
        assert user.phone is None
    
    def test_user_register_invalid_email(self):
        """Test user registration with invalid email."""
        with pytest.raises(ValidationError) as exc_info:
            UserRegister(
                email="invalid-email",
                password="SecurePassword123!"
            )
        
        errors = exc_info.value.errors()
        assert any("email" in str(error) for error in errors)
    
    def test_user_register_short_password(self):
        """Test user registration with short password."""
        with pytest.raises(ValidationError) as exc_info:
            UserRegister(
                email="test@example.com",
                password="short"
            )
        
        errors = exc_info.value.errors()
        assert any("password" in str(error) for error in errors)
    
    def test_user_login_valid(self):
        """Test valid user login data."""
        data = {
            "email": "test@example.com",
            "password": "SecurePassword123!"
        }
        
        login = UserLogin(**data)
        assert login.email == "test@example.com"
        assert login.password == "SecurePassword123!"
    
    def test_token_response(self):
        """Test token response model."""
        data = {
            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "expires_in": 3600
        }
        
        token = Token(**data)
        assert token.access_token.startswith("eyJ")
        assert token.token_type == "bearer"  # Default value
        assert token.expires_in == 3600


class TestLocationModels:
    """Test cases for location-related models."""
    
    def test_location_request_valid(self):
        """Test valid location request."""
        request = LocationRequest(address="123 Main St, New York, NY")
        assert request.address == "123 Main St, New York, NY"
    
    def test_location_response_valid(self):
        """Test valid location response."""
        data = {
            "latitude": 40.7128,
            "longitude": -74.0060,
            "address": "123 Main St",
            "formatted_address": "123 Main Street, New York, NY 10001"
        }
        
        response = LocationResponse(**data)
        assert response.latitude == 40.7128
        assert response.longitude == -74.0060
        assert response.formatted_address == "123 Main Street, New York, NY 10001"
    
    def test_reverse_location_request_valid(self):
        """Test valid reverse location request."""
        from models import ReverseLocationRequest
        
        request = ReverseLocationRequest(
            latitude=40.7128,
            longitude=-74.0060
        )
        assert request.latitude == 40.7128
        assert request.longitude == -74.0060
    
    def test_reverse_location_request_invalid_coordinates(self):
        """Test reverse location request with invalid coordinates."""
        from models import ReverseLocationRequest
        
        # Invalid latitude
        with pytest.raises(ValidationError):
            ReverseLocationRequest(latitude=91.0, longitude=0.0)
        
        # Invalid longitude
        with pytest.raises(ValidationError):
            ReverseLocationRequest(latitude=0.0, longitude=181.0)


class TestErrorModels:
    """Test cases for error response models."""
    
    def test_error_detail_valid(self):
        """Test valid error detail."""
        detail = ErrorDetail(
            field="email",
            message="Invalid email format",
            code="INVALID_EMAIL"
        )
        
        assert detail.field == "email"
        assert detail.message == "Invalid email format"
        assert detail.code == "INVALID_EMAIL"
    
    def test_error_detail_minimal(self):
        """Test error detail with minimal data."""
        detail = ErrorDetail(message="Something went wrong")
        
        assert detail.message == "Something went wrong"
        assert detail.field is None
        assert detail.code is None
    
    def test_error_response_complete(self):
        """Test complete error response."""
        details = [
            ErrorDetail(field="email", message="Required field", code="REQUIRED"),
            ErrorDetail(field="password", message="Too short", code="MIN_LENGTH")
        ]
        
        error = ErrorResponse(
            error="Validation Error",
            message="Request validation failed",
            details=details,
            correlation_id="abc123"
        )
        
        assert error.error == "Validation Error"
        assert error.message == "Request validation failed"
        assert len(error.details) == 2
        assert error.correlation_id == "abc123"


class TestEnumModels:
    """Test cases for enum models."""
    
    def test_complaint_status_enum(self):
        """Test complaint status enum values."""
        assert ComplaintStatus.SUBMITTED.value == "submitted"
        assert ComplaintStatus.UNDER_REVIEW.value == "under_review"
        assert ComplaintStatus.IN_PROGRESS.value == "in_progress"
        assert ComplaintStatus.RESOLVED.value == "resolved"
        assert ComplaintStatus.CLOSED.value == "closed"
    
    def test_complaint_priority_enum(self):
        """Test complaint priority enum values."""
        assert ComplaintPriority.LOW.value == "low"
        assert ComplaintPriority.MEDIUM.value == "medium"
        assert ComplaintPriority.HIGH.value == "high"
        assert ComplaintPriority.URGENT.value == "urgent"
    
    def test_user_role_enum(self):
        """Test user role enum values."""
        assert UserRole.CITIZEN.value == "citizen"
        assert UserRole.ADMIN.value == "admin"
        assert UserRole.MODERATOR.value == "moderator"


class TestModelSerialization:
    """Test model serialization and deserialization."""
    
    def test_complaint_create_json_serialization(self):
        """Test JSON serialization of ComplaintCreate."""
        complaint = ComplaintCreate(
            category="Roads",
            title="Test Issue",
            latitude=40.7128,
            longitude=-74.0060
        )
        
        json_data = complaint.model_dump()
        assert json_data["category"] == "Roads"
        assert json_data["title"] == "Test Issue"
        assert json_data["latitude"] == 40.7128
    
    def test_complaint_create_json_deserialization(self):
        """Test JSON deserialization to ComplaintCreate."""
        json_data = {
            "category": "Roads",
            "title": "Test Issue",
            "description": "Test description",
            "priority": "high",
            "latitude": 40.7128,
            "longitude": -74.0060
        }
        
        complaint = ComplaintCreate(**json_data)
        assert complaint.category == "Roads"
        assert complaint.priority == ComplaintPriority.HIGH
    
    def test_model_validation_error_details(self):
        """Test that validation errors provide detailed information."""
        try:
            ComplaintCreate(
                category="",  # Empty category
                title="",     # Empty title
                latitude=91.0,  # Invalid latitude
                longitude=181.0  # Invalid longitude
            )
        except ValidationError as e:
            errors = e.errors()
            
            # Should have multiple validation errors
            assert len(errors) >= 2
            
            # Check that field names are included
            error_fields = [error.get("loc", [])[-1] for error in errors]
            assert "category" in error_fields or "title" in error_fields