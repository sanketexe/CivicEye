"""
Pydantic models for API request/response handling.
These models define the structure for data validation and serialization.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class UserRole(str, Enum):
    """User roles enum."""
    CITIZEN = "citizen"
    ADMIN = "admin"
    MODERATOR = "moderator"


class ComplaintStatus(str, Enum):
    """Complaint status enum."""
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class ComplaintPriority(str, Enum):
    """Complaint priority enum."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


# Authentication Models
class UserRegister(BaseModel):
    """
    User registration model.
    
    Register a new user account with email and password.
    Name and phone are optional but recommended for better user experience.
    """
    email: str = Field(
        ..., 
        max_length=255,
        description="User's email address (must be unique)",
        example="john.doe@example.com"
    )
    password: str = Field(
        ..., 
        min_length=8, 
        max_length=128,
        description="User's password (minimum 8 characters)",
        example="SecurePassword123!"
    )
    name: Optional[str] = Field(
        None, 
        max_length=255,
        description="User's full name",
        example="John Doe"
    )
    phone: Optional[str] = Field(
        None, 
        max_length=20,
        description="User's phone number",
        example="+1-555-123-4567"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "email": "john.doe@example.com",
                "password": "SecurePassword123!",
                "name": "John Doe",
                "phone": "+1-555-123-4567"
            }
        }


class UserLogin(BaseModel):
    """
    User login model.
    
    Authenticate user with email and password to receive JWT tokens.
    """
    email: str = Field(
        ..., 
        max_length=255,
        description="User's registered email address",
        example="john.doe@example.com"
    )
    password: str = Field(
        ..., 
        min_length=1, 
        max_length=128,
        description="User's password",
        example="SecurePassword123!"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "email": "john.doe@example.com",
                "password": "SecurePassword123!"
            }
        }


class Token(BaseModel):
    """
    JWT token response model.
    
    Contains access token for API authentication and refresh token for token renewal.
    """
    access_token: str = Field(
        ...,
        description="JWT access token for API authentication",
        example="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    )
    refresh_token: str = Field(
        ...,
        description="JWT refresh token for obtaining new access tokens",
        example="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    )
    token_type: str = Field(
        default="bearer",
        description="Token type (always 'bearer')",
        example="bearer"
    )
    expires_in: int = Field(
        ...,
        description="Access token expiration time in seconds",
        example=3600
    )
    
    class Config:
        schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 3600
            }
        }


class TokenRefresh(BaseModel):
    """Token refresh request model."""
    refresh_token: str


class PasswordChange(BaseModel):
    """Password change model."""
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


# User Models
class UserBase(BaseModel):
    """Base user model."""
    email: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=20)
    name: Optional[str] = Field(None, max_length=255)
    role: UserRole = UserRole.CITIZEN


class UserCreate(UserBase):
    """User creation model."""
    password: str = Field(..., min_length=8, max_length=128)


class UserUpdate(BaseModel):
    """User update model."""
    email: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=20)
    name: Optional[str] = Field(None, max_length=255)


class UserResponse(UserBase):
    """User response model."""
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Complaint Category Models
class ComplaintCategoryBase(BaseModel):
    """Base complaint category model."""
    name: str = Field(..., max_length=100)
    description: Optional[str] = None
    icon: Optional[str] = Field(None, max_length=50)
    color: Optional[str] = Field(None, max_length=7)
    is_active: bool = True
    sort_order: int = 0


class ComplaintCategoryCreate(ComplaintCategoryBase):
    """Complaint category creation model."""
    pass


class ComplaintCategoryResponse(ComplaintCategoryBase):
    """Complaint category response model."""
    id: str

    class Config:
        from_attributes = True


# File Models
class FileBase(BaseModel):
    """Base file model."""
    filename: str = Field(..., max_length=255)
    original_filename: Optional[str] = Field(None, max_length=255)
    file_type: Optional[str] = Field(None, max_length=50)
    file_size: Optional[int] = None
    storage_url: str
    thumbnail_url: Optional[str] = None


class FileResponse(FileBase):
    """File response model."""
    id: str
    complaint_id: str
    created_at: datetime

    class Config:
        from_attributes = True


# Complaint Models
class ComplaintBase(BaseModel):
    """
    Base complaint model with common fields.
    
    Contains all the essential information for a civic complaint including
    location data, categorization, and priority level.
    """
    category: str = Field(
        ..., 
        max_length=100,
        description="Complaint category (e.g., 'Roads', 'Garbage', 'Traffic Signals')",
        example="Roads"
    )
    title: str = Field(
        ..., 
        max_length=255,
        description="Brief title describing the issue",
        example="Pothole on Main Street"
    )
    description: Optional[str] = Field(
        None,
        description="Detailed description of the issue",
        example="Large pothole causing damage to vehicles near the intersection of Main St and Oak Ave"
    )
    priority: ComplaintPriority = Field(
        default=ComplaintPriority.MEDIUM,
        description="Priority level of the complaint",
        example="medium"
    )
    latitude: Optional[float] = Field(
        None, 
        ge=-90, 
        le=90,
        description="GPS latitude coordinate (-90 to 90)",
        example=40.7128
    )
    longitude: Optional[float] = Field(
        None, 
        ge=-180, 
        le=180,
        description="GPS longitude coordinate (-180 to 180)",
        example=-74.0060
    )
    address: Optional[str] = Field(
        None,
        description="Human-readable address of the issue location",
        example="123 Main Street, New York, NY 10001"
    )
    landmark: Optional[str] = Field(
        None, 
        max_length=255,
        description="Nearby landmark for easier location identification",
        example="Near Central Park entrance"
    )

    @validator('latitude', 'longitude')
    def validate_coordinates(cls, v, values):
        """Validate that both latitude and longitude are provided together."""
        if 'latitude' in values and 'longitude' in values:
            lat = values.get('latitude')
            lon = v if 'longitude' not in values else values.get('longitude')
            if (lat is not None and lon is None) or (lat is None and lon is not None):
                raise ValueError('Both latitude and longitude must be provided together')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "category": "Roads",
                "title": "Pothole on Main Street",
                "description": "Large pothole causing damage to vehicles near the intersection of Main St and Oak Ave",
                "priority": "medium",
                "latitude": 40.7128,
                "longitude": -74.0060,
                "address": "123 Main Street, New York, NY 10001",
                "landmark": "Near Central Park entrance"
            }
        }


class ComplaintCreate(ComplaintBase):
    """Complaint creation model."""
    user_id: Optional[str] = None


class ComplaintUpdate(BaseModel):
    """Complaint update model."""
    category: Optional[str] = Field(None, max_length=100)
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    status: Optional[ComplaintStatus] = None
    priority: Optional[ComplaintPriority] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    address: Optional[str] = None
    landmark: Optional[str] = Field(None, max_length=255)


class ComplaintResponse(ComplaintBase):
    """
    Complete complaint response model.
    
    Includes all complaint data plus metadata, associated files, and user information.
    """
    id: str = Field(
        ...,
        description="Unique complaint identifier",
        example="550e8400-e29b-41d4-a716-446655440000"
    )
    user_id: Optional[str] = Field(
        None,
        description="ID of the user who submitted the complaint",
        example="123e4567-e89b-12d3-a456-426614174000"
    )
    status: ComplaintStatus = Field(
        ...,
        description="Current status of the complaint",
        example="submitted"
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when complaint was created",
        example="2024-01-01T12:00:00Z"
    )
    updated_at: datetime = Field(
        ...,
        description="Timestamp when complaint was last updated",
        example="2024-01-01T12:30:00Z"
    )
    resolved_at: Optional[datetime] = Field(
        None,
        description="Timestamp when complaint was resolved (if applicable)",
        example="2024-01-05T15:45:00Z"
    )
    files: List[FileResponse] = Field(
        default=[],
        description="List of attached files (images, videos)"
    )
    user: Optional[UserResponse] = Field(
        None,
        description="Information about the user who submitted the complaint"
    )

    class Config:
        from_attributes = True
        schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "123e4567-e89b-12d3-a456-426614174000",
                "category": "Roads",
                "title": "Pothole on Main Street",
                "description": "Large pothole causing damage to vehicles",
                "status": "submitted",
                "priority": "medium",
                "latitude": 40.7128,
                "longitude": -74.0060,
                "address": "123 Main Street, New York, NY 10001",
                "landmark": "Near Central Park entrance",
                "created_at": "2024-01-01T12:00:00Z",
                "updated_at": "2024-01-01T12:00:00Z",
                "resolved_at": None,
                "files": [
                    {
                        "id": "file123",
                        "complaint_id": "550e8400-e29b-41d4-a716-446655440000",
                        "filename": "pothole_image.jpg",
                        "original_filename": "IMG_001.jpg",
                        "file_type": "image/jpeg",
                        "file_size": 1024000,
                        "storage_url": "/uploads/pothole_image.jpg",
                        "thumbnail_url": "/uploads/thumbnails/pothole_image_thumb.jpg",
                        "created_at": "2024-01-01T12:00:00Z"
                    }
                ],
                "user": {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "email": "john.doe@example.com",
                    "name": "John Doe",
                    "phone": "+1-555-123-4567",
                    "role": "citizen",
                    "created_at": "2024-01-01T10:00:00Z",
                    "updated_at": "2024-01-01T10:00:00Z"
                }
            }
        }


class ComplaintListResponse(BaseModel):
    """Complaint list response with pagination."""
    complaints: List[ComplaintResponse]
    total: int
    page: int
    per_page: int
    pages: int


# Status History Models
class StatusHistoryBase(BaseModel):
    """Base status history model."""
    old_status: Optional[ComplaintStatus] = None
    new_status: ComplaintStatus
    notes: Optional[str] = None


class StatusHistoryCreate(StatusHistoryBase):
    """Status history creation model."""
    complaint_id: str
    changed_by: Optional[str] = None


class StatusHistoryResponse(StatusHistoryBase):
    """Status history response model."""
    id: str
    complaint_id: str
    changed_by: Optional[str]
    created_at: datetime
    changed_by_user: Optional[UserResponse] = None

    class Config:
        from_attributes = True


# Location Models
class LocationRequest(BaseModel):
    """Location geocoding request model."""
    address: str


class LocationResponse(BaseModel):
    """Location response model."""
    latitude: float
    longitude: float
    address: str
    formatted_address: Optional[str] = None


class ReverseLocationRequest(BaseModel):
    """Reverse geocoding request model."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


# Search and Filter Models
class ComplaintFilter(BaseModel):
    """Complaint filtering model."""
    category: Optional[str] = None
    status: Optional[ComplaintStatus] = None
    priority: Optional[ComplaintPriority] = None
    user_id: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    radius_km: Optional[float] = Field(None, gt=0, le=100)  # Search radius in kilometers


class ComplaintSearch(BaseModel):
    """Complaint search model."""
    query: Optional[str] = None
    filters: Optional[ComplaintFilter] = None
    page: int = Field(1, ge=1)
    per_page: int = Field(20, ge=1, le=100)
    sort_by: str = Field("created_at", pattern="^(created_at|updated_at|status|priority|category)$")
    sort_order: str = Field("desc", pattern="^(asc|desc)$")


# Error Models
class ErrorDetail(BaseModel):
    """Error detail model."""
    field: Optional[str] = None
    message: str
    code: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standard error response model."""
    error: str
    message: str
    details: Optional[List[ErrorDetail]] = None
    correlation_id: Optional[str] = None


# Notification Models
class NotificationPreferenceBase(BaseModel):
    """Base notification preference model."""
    email_enabled: bool = True
    push_enabled: bool = True
    sms_enabled: bool = False
    status_updates: bool = True
    urgent_alerts: bool = True
    weekly_digest: bool = True


class NotificationPreferenceUpdate(NotificationPreferenceBase):
    """Notification preference update model."""
    pass


class NotificationPreferenceResponse(NotificationPreferenceBase):
    """Notification preference response model."""
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class NotificationBase(BaseModel):
    """Base notification model."""
    type: str = Field(..., max_length=50)
    title: str = Field(..., max_length=255)
    message: str
    priority: str = Field(default="normal", pattern="^(low|normal|high|urgent)$")


class NotificationCreate(NotificationBase):
    """Notification creation model."""
    user_id: str
    complaint_id: Optional[str] = None
    metadata: Optional[dict] = None


class NotificationResponse(NotificationBase):
    """Notification response model."""
    id: str
    user_id: str
    complaint_id: Optional[str]
    is_read: bool
    is_sent_email: bool
    is_sent_push: bool
    is_sent_sms: bool
    metadata: Optional[dict]
    created_at: datetime
    sent_at: Optional[datetime]
    read_at: Optional[datetime]

    class Config:
        from_attributes = True


class NotificationListResponse(BaseModel):
    """Notification list response with pagination."""
    notifications: List[NotificationResponse]
    total: int
    unread_count: int
    page: int
    per_page: int
    pages: int


class NotificationMarkReadRequest(BaseModel):
    """Request to mark notifications as read."""
    notification_ids: List[str]


class WebSocketMessage(BaseModel):
    """WebSocket message model."""
    type: str = Field(..., description="Message type (notification, status_update, etc.)")
    data: dict = Field(..., description="Message payload")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    user_id: Optional[str] = None
    complaint_id: Optional[str] = None


# API Response Models
class SuccessResponse(BaseModel):
    """Standard success response model."""
    success: bool = True
    message: str
    data: Optional[dict] = None


class PaginationMeta(BaseModel):
    """Pagination metadata model."""
    page: int
    per_page: int
    total: int
    pages: int
    has_next: bool
    has_prev: bool