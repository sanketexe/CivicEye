"""
Test configuration and fixtures for the CivicEye backend.
"""

import pytest
import tempfile
import os
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch

# Import application modules
import db
from main import app
from models import UserRole, ComplaintStatus, ComplaintPriority


@pytest.fixture(scope="session")
def test_db_engine():
    """Create a test database engine."""
    # Use in-memory SQLite for tests
    engine = create_engine("sqlite:///:memory:", echo=False)
    db.Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture
def test_db_session(test_db_engine):
    """Create a test database session."""
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    session = TestingSessionLocal()
    
    # Override the get_db dependency
    def override_get_db():
        try:
            yield session
        finally:
            pass
    
    app.dependency_overrides[db.get_db] = override_get_db
    
    yield session
    
    # Cleanup
    session.rollback()
    session.close()
    app.dependency_overrides.clear()


@pytest.fixture
def client(test_db_session):
    """Create a test client."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def temp_upload_dir():
    """Create a temporary directory for file uploads."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Mock the upload directory
        with patch('storage.UPLOAD_DIR', temp_dir):
            yield temp_dir


@pytest.fixture
def sample_user_data():
    """Sample user data for testing."""
    return {
        "email": "test@example.com",
        "password": "TestPassword123!",
        "name": "Test User",
        "phone": "+1-555-123-4567",
        "role": UserRole.CITIZEN.value
    }


@pytest.fixture
def sample_admin_data():
    """Sample admin user data for testing."""
    return {
        "email": "admin@example.com",
        "password": "AdminPassword123!",
        "name": "Admin User",
        "phone": "+1-555-987-6543",
        "role": UserRole.ADMIN.value
    }


@pytest.fixture
def sample_complaint_data():
    """Sample complaint data for testing."""
    return {
        "category": "Roads",
        "title": "Pothole on Main Street",
        "description": "Large pothole causing damage to vehicles",
        "priority": ComplaintPriority.MEDIUM.value,
        "latitude": 40.7128,
        "longitude": -74.0060,
        "address": "123 Main Street, New York, NY 10001",
        "landmark": "Near Central Park entrance"
    }


@pytest.fixture
def create_test_user(test_db_session, sample_user_data):
    """Create a test user in the database."""
    def _create_user(user_data=None):
        if user_data is None:
            user_data = sample_user_data
        
        from auth import get_password_hash
        import uuid
        
        user = db.User(
            id=str(uuid.uuid4()),
            email=user_data["email"],
            password_hash=get_password_hash(user_data["password"]),
            name=user_data["name"],
            phone=user_data.get("phone"),
            role=user_data.get("role", UserRole.CITIZEN.value)
        )
        
        test_db_session.add(user)
        test_db_session.commit()
        test_db_session.refresh(user)
        return user
    
    return _create_user


@pytest.fixture
def create_test_complaint(test_db_session, sample_complaint_data):
    """Create a test complaint in the database."""
    def _create_complaint(complaint_data=None, user_id=None):
        if complaint_data is None:
            complaint_data = sample_complaint_data
        
        import uuid
        
        complaint = db.Report(
            id=str(uuid.uuid4()),
            user_id=user_id,
            category=complaint_data["category"],
            title=complaint_data["title"],
            description=complaint_data["description"],
            status=ComplaintStatus.SUBMITTED.value,
            priority=complaint_data.get("priority", ComplaintPriority.MEDIUM.value),
            latitude=complaint_data.get("latitude"),
            longitude=complaint_data.get("longitude"),
            address=complaint_data.get("address"),
            landmark=complaint_data.get("landmark")
        )
        
        test_db_session.add(complaint)
        test_db_session.commit()
        test_db_session.refresh(complaint)
        return complaint
    
    return _create_complaint


@pytest.fixture
def auth_headers(client, create_test_user, sample_user_data):
    """Get authentication headers for API requests."""
    def _get_auth_headers(user_data=None):
        if user_data is None:
            user_data = sample_user_data
        
        # Create user
        user = create_test_user(user_data)
        
        # Login to get token
        login_response = client.post("/api/v1/auth/login", json={
            "email": user_data["email"],
            "password": user_data["password"]
        })
        
        if login_response.status_code == 200:
            token_data = login_response.json()
            return {
                "Authorization": f"Bearer {token_data['access_token']}"
            }
        else:
            raise Exception(f"Failed to authenticate: {login_response.text}")
    
    return _get_auth_headers


@pytest.fixture
def admin_headers(client, create_test_user, sample_admin_data):
    """Get admin authentication headers for API requests."""
    def _get_admin_headers():
        # Create admin user
        admin = create_test_user(sample_admin_data)
        
        # Login to get token
        login_response = client.post("/api/v1/auth/login", json={
            "email": sample_admin_data["email"],
            "password": sample_admin_data["password"]
        })
        
        if login_response.status_code == 200:
            token_data = login_response.json()
            return {
                "Authorization": f"Bearer {token_data['access_token']}"
            }
        else:
            raise Exception(f"Failed to authenticate admin: {login_response.text}")
    
    return _get_admin_headers


@pytest.fixture
def mock_location_service():
    """Mock location service for testing."""
    with patch('services.location_service.location_service') as mock_service:
        mock_service.validate_coordinates.return_value = True
        mock_service.reverse_geocode.return_value = Mock(
            formatted_address="123 Test Street, Test City, TC 12345"
        )
        mock_service.find_nearby_complaints.return_value = {
            "min_lat": 40.0,
            "max_lat": 41.0,
            "min_lon": -75.0,
            "max_lon": -73.0
        }
        yield mock_service


@pytest.fixture
def mock_file_service():
    """Mock file service for testing."""
    with patch('services.file_service.FileService') as mock_service:
        mock_instance = Mock()
        mock_instance.upload_multiple_files.return_value = []
        mock_service.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def mock_notification_service():
    """Mock notification service for testing."""
    with patch('services.notification_service.get_notification_service') as mock_service:
        mock_instance = Mock()
        mock_instance.notify_status_change.return_value = None
        mock_instance.notify_urgent_complaint.return_value = None
        mock_service.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def sample_file_upload():
    """Create a sample file upload for testing."""
    from io import BytesIO
    from fastapi import UploadFile
    
    def _create_file(filename="test.jpg", content=b"fake image content", content_type="image/jpeg"):
        file_obj = BytesIO(content)
        return UploadFile(
            filename=filename,
            file=file_obj,
            content_type=content_type
        )
    
    return _create_file


# Test data factories using factory_boy
try:
    import factory
    from factory import fuzzy
    
    class UserFactory(factory.Factory):
        class Meta:
            model = db.User
        
        id = factory.LazyFunction(lambda: str(factory.Faker('uuid4')))
        email = factory.Faker('email')
        name = factory.Faker('name')
        phone = factory.Faker('phone_number')
        role = UserRole.CITIZEN.value
        password_hash = factory.LazyFunction(lambda: "hashed_password")
    
    class ComplaintFactory(factory.Factory):
        class Meta:
            model = db.Report
        
        id = factory.LazyFunction(lambda: str(factory.Faker('uuid4')))
        category = fuzzy.FuzzyChoice(['Roads', 'Garbage', 'Traffic Signals', 'Street Lights'])
        title = factory.Faker('sentence', nb_words=4)
        description = factory.Faker('text', max_nb_chars=200)
        status = ComplaintStatus.SUBMITTED.value
        priority = ComplaintPriority.MEDIUM.value
        latitude = factory.Faker('latitude')
        longitude = factory.Faker('longitude')
        address = factory.Faker('address')
        landmark = factory.Faker('sentence', nb_words=3)
    
except ImportError:
    # factory_boy not available, skip factories
    pass


# Utility functions for tests
def assert_valid_uuid(uuid_string):
    """Assert that a string is a valid UUID."""
    import uuid
    try:
        uuid.UUID(uuid_string)
        return True
    except ValueError:
        return False


def assert_valid_datetime(datetime_string):
    """Assert that a string is a valid ISO datetime."""
    try:
        datetime.fromisoformat(datetime_string.replace('Z', '+00:00'))
        return True
    except ValueError:
        return False