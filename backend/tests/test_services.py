"""
Unit tests for backend services.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session

from services.complaint_service import ComplaintService
from services.location_service import LocationService, LocationValidationError, GeocodingError
from services.file_service import FileService
from services.cache_service import cache_service, CacheKeys
from models import ComplaintStatus, ComplaintPriority
import db


class TestComplaintService:
    """Test cases for ComplaintService."""
    
    def test_init(self, test_db_session):
        """Test service initialization."""
        service = ComplaintService(test_db_session)
        assert service.db_session == test_db_session
    
    def test_valid_status_transitions(self):
        """Test that status transitions are properly defined."""
        service = ComplaintService(Mock())
        
        # Test valid transitions from SUBMITTED
        valid_from_submitted = service.get_valid_status_transitions(ComplaintStatus.SUBMITTED)
        assert ComplaintStatus.UNDER_REVIEW.value in valid_from_submitted
        assert ComplaintStatus.CLOSED.value in valid_from_submitted
        
        # Test that CLOSED has no valid transitions (final state)
        valid_from_closed = service.get_valid_status_transitions(ComplaintStatus.CLOSED)
        assert len(valid_from_closed) == 0
    
    def test_update_complaint_status_success(self, test_db_session, create_test_complaint, mock_notification_service):
        """Test successful complaint status update."""
        # Create a test complaint
        complaint = create_test_complaint()
        service = ComplaintService(test_db_session)
        
        # Update status from SUBMITTED to UNDER_REVIEW
        result = service.update_complaint_status(
            complaint_id=complaint.id,
            new_status=ComplaintStatus.UNDER_REVIEW,
            changed_by="admin_user_id",
            notes="Starting review process"
        )
        
        # Verify result
        assert result["success"] is True
        assert result["complaint_id"] == complaint.id
        assert result["old_status"] == ComplaintStatus.SUBMITTED.value
        assert result["new_status"] == ComplaintStatus.UNDER_REVIEW.value
        
        # Verify database update
        test_db_session.refresh(complaint)
        assert complaint.status == ComplaintStatus.UNDER_REVIEW.value
        
        # Verify status history was created
        history = test_db_session.query(db.ComplaintStatusHistory).filter(
            db.ComplaintStatusHistory.complaint_id == complaint.id
        ).first()
        assert history is not None
        assert history.old_status == ComplaintStatus.SUBMITTED.value
        assert history.new_status == ComplaintStatus.UNDER_REVIEW.value
        assert history.notes == "Starting review process"
    
    def test_update_complaint_status_invalid_transition(self, test_db_session, create_test_complaint):
        """Test invalid status transition."""
        # Create a test complaint
        complaint = create_test_complaint()
        service = ComplaintService(test_db_session)
        
        # Try invalid transition from SUBMITTED to RESOLVED (should go through UNDER_REVIEW first)
        with pytest.raises(ValueError) as exc_info:
            service.update_complaint_status(
                complaint_id=complaint.id,
                new_status=ComplaintStatus.RESOLVED
            )
        
        assert "Invalid status transition" in str(exc_info.value)
    
    def test_update_complaint_status_not_found(self, test_db_session):
        """Test updating status of non-existent complaint."""
        service = ComplaintService(test_db_session)
        
        with pytest.raises(Exception) as exc_info:
            service.update_complaint_status(
                complaint_id="non-existent-id",
                new_status=ComplaintStatus.UNDER_REVIEW
            )
        
        assert "not found" in str(exc_info.value)
    
    def test_update_status_to_resolved_sets_timestamp(self, test_db_session, create_test_complaint, mock_notification_service):
        """Test that updating to RESOLVED status sets resolved_at timestamp."""
        # Create complaint and move it to IN_PROGRESS first
        complaint = create_test_complaint()
        complaint.status = ComplaintStatus.IN_PROGRESS.value
        test_db_session.commit()
        
        service = ComplaintService(test_db_session)
        
        # Update to RESOLVED
        service.update_complaint_status(
            complaint_id=complaint.id,
            new_status=ComplaintStatus.RESOLVED
        )
        
        # Verify resolved_at is set
        test_db_session.refresh(complaint)
        assert complaint.resolved_at is not None
        assert isinstance(complaint.resolved_at, datetime)
    
    def test_get_complaint_with_history(self, test_db_session, create_test_complaint, mock_notification_service):
        """Test getting complaint with status history."""
        # Create complaint and update its status a few times
        complaint = create_test_complaint()
        service = ComplaintService(test_db_session)
        
        # Make some status changes
        service.update_complaint_status(complaint.id, ComplaintStatus.UNDER_REVIEW)
        service.update_complaint_status(complaint.id, ComplaintStatus.IN_PROGRESS)
        
        # Get complaint with history
        result = service.get_complaint_with_history(complaint.id)
        
        assert result is not None
        assert result["complaint"].id == complaint.id
        assert len(result["status_history"]) == 2
        
        # Verify history is ordered by creation date
        history = result["status_history"]
        assert history[0].new_status == ComplaintStatus.UNDER_REVIEW.value
        assert history[1].new_status == ComplaintStatus.IN_PROGRESS.value
    
    def test_get_complaints_by_status(self, test_db_session, create_test_complaint):
        """Test filtering complaints by status."""
        # Create complaints with different statuses
        complaint1 = create_test_complaint()
        complaint2 = create_test_complaint()
        complaint2.status = ComplaintStatus.UNDER_REVIEW.value
        test_db_session.commit()
        
        service = ComplaintService(test_db_session)
        
        # Get submitted complaints
        submitted_complaints = service.get_complaints_by_status(ComplaintStatus.SUBMITTED)
        assert len(submitted_complaints) == 1
        assert submitted_complaints[0].id == complaint1.id
        
        # Get under review complaints
        review_complaints = service.get_complaints_by_status(ComplaintStatus.UNDER_REVIEW)
        assert len(review_complaints) == 1
        assert review_complaints[0].id == complaint2.id
    
    @patch('services.complaint_service.cache_service')
    def test_get_complaint_statistics(self, mock_cache, test_db_session, create_test_complaint):
        """Test getting complaint statistics."""
        # Create test data
        complaint1 = create_test_complaint({"category": "Roads", "priority": "high"})
        complaint2 = create_test_complaint({"category": "Garbage", "priority": "medium"})
        complaint2.status = ComplaintStatus.RESOLVED.value
        complaint2.resolved_at = datetime.utcnow()
        test_db_session.commit()
        
        service = ComplaintService(test_db_session)
        
        # Mock cache miss
        mock_cache.get.return_value = None
        
        stats = service.get_complaint_statistics()
        
        # Verify statistics
        assert stats["total_complaints"] == 2
        assert stats["status_counts"][ComplaintStatus.SUBMITTED.value] == 1
        assert stats["status_counts"][ComplaintStatus.RESOLVED.value] == 1
        assert stats["category_counts"]["Roads"] == 1
        assert stats["category_counts"]["Garbage"] == 1
        assert stats["priority_counts"]["high"] == 1
        assert stats["priority_counts"]["medium"] == 1
        assert stats["average_resolution_hours"] is not None
    
    def test_bulk_update_status(self, test_db_session, create_test_complaint, mock_notification_service):
        """Test bulk status update."""
        # Create multiple complaints
        complaint1 = create_test_complaint()
        complaint2 = create_test_complaint()
        complaint3 = create_test_complaint()
        
        service = ComplaintService(test_db_session)
        
        # Bulk update to UNDER_REVIEW
        result = service.bulk_update_status(
            complaint_ids=[complaint1.id, complaint2.id, complaint3.id],
            new_status=ComplaintStatus.UNDER_REVIEW,
            notes="Bulk review assignment"
        )
        
        # Verify results
        assert result["successful_updates"] == 3
        assert result["failed_updates"] == 0
        
        # Verify database updates
        for complaint in [complaint1, complaint2, complaint3]:
            test_db_session.refresh(complaint)
            assert complaint.status == ComplaintStatus.UNDER_REVIEW.value


class TestLocationService:
    """Test cases for LocationService."""
    
    def test_validate_coordinates_valid(self):
        """Test validation of valid coordinates."""
        service = LocationService()
        
        # Valid coordinates should not raise exception
        service.validate_coordinates(40.7128, -74.0060)  # New York
        service.validate_coordinates(0, 0)  # Equator/Prime Meridian
        service.validate_coordinates(-90, -180)  # South Pole, Date Line
        service.validate_coordinates(90, 180)  # North Pole, Date Line
    
    def test_validate_coordinates_invalid(self):
        """Test validation of invalid coordinates."""
        service = LocationService()
        
        # Invalid latitude
        with pytest.raises(LocationValidationError):
            service.validate_coordinates(91, 0)  # Latitude > 90
        
        with pytest.raises(LocationValidationError):
            service.validate_coordinates(-91, 0)  # Latitude < -90
        
        # Invalid longitude
        with pytest.raises(LocationValidationError):
            service.validate_coordinates(0, 181)  # Longitude > 180
        
        with pytest.raises(LocationValidationError):
            service.validate_coordinates(0, -181)  # Longitude < -180
    
    @patch('services.location_service.Nominatim')
    def test_reverse_geocode_success(self, mock_nominatim):
        """Test successful reverse geocoding."""
        # Mock geocoder response
        mock_geocoder = Mock()
        mock_location = Mock()
        mock_location.address = "123 Test Street, Test City, TC 12345"
        mock_geocoder.reverse.return_value = mock_location
        mock_nominatim.return_value = mock_geocoder
        
        service = LocationService()
        result = service.reverse_geocode(40.7128, -74.0060)
        
        assert result.formatted_address == "123 Test Street, Test City, TC 12345"
        mock_geocoder.reverse.assert_called_once()
    
    @patch('services.location_service.Nominatim')
    def test_reverse_geocode_failure(self, mock_nominatim):
        """Test reverse geocoding failure."""
        # Mock geocoder to return None
        mock_geocoder = Mock()
        mock_geocoder.reverse.return_value = None
        mock_nominatim.return_value = mock_geocoder
        
        service = LocationService()
        
        with pytest.raises(GeocodingError):
            service.reverse_geocode(40.7128, -74.0060)
    
    def test_find_nearby_complaints(self):
        """Test finding nearby complaints with bounding box calculation."""
        service = LocationService()
        
        result = service.find_nearby_complaints(40.7128, -74.0060, 10)  # 10km radius
        
        # Should return bounding box coordinates
        assert "min_lat" in result
        assert "max_lat" in result
        assert "min_lon" in result
        assert "max_lon" in result
        
        # Verify bounding box is reasonable
        assert result["min_lat"] < 40.7128 < result["max_lat"]
        assert result["min_lon"] < -74.0060 < result["max_lon"]


class TestFileService:
    """Test cases for FileService."""
    
    def test_init(self, test_db_session):
        """Test service initialization."""
        service = FileService(test_db_session)
        assert service.db_session == test_db_session
    
    @patch('services.file_service.storage')
    def test_upload_multiple_files_success(self, mock_storage, test_db_session, sample_file_upload):
        """Test successful multiple file upload."""
        # Mock storage operations
        mock_storage.save_file.return_value = "/uploads/test_file.jpg"
        mock_storage.create_thumbnail.return_value = "/uploads/thumbnails/test_file_thumb.jpg"
        
        service = FileService(test_db_session)
        
        # Create test files
        files = [
            sample_file_upload("test1.jpg"),
            sample_file_upload("test2.png", content_type="image/png")
        ]
        
        complaint_id = "test-complaint-id"
        result = service.upload_multiple_files(files, complaint_id)
        
        # Verify results
        assert len(result) == 2
        for file_record in result:
            assert file_record.complaint_id == complaint_id
            assert file_record.storage_url == "/uploads/test_file.jpg"
            assert file_record.thumbnail_url == "/uploads/thumbnails/test_file_thumb.jpg"
    
    def test_validate_file_type_valid(self, test_db_session):
        """Test validation of valid file types."""
        service = FileService(test_db_session)
        
        # Valid image types
        assert service._validate_file_type("image/jpeg") is True
        assert service._validate_file_type("image/png") is True
        
        # Valid video types
        assert service._validate_file_type("video/mp4") is True
        assert service._validate_file_type("video/quicktime") is True
    
    def test_validate_file_type_invalid(self, test_db_session):
        """Test validation of invalid file types."""
        service = FileService(test_db_session)
        
        # Invalid types
        assert service._validate_file_type("application/pdf") is False
        assert service._validate_file_type("text/plain") is False
        assert service._validate_file_type("application/exe") is False
    
    def test_validate_file_size_valid(self, test_db_session):
        """Test validation of valid file sizes."""
        service = FileService(test_db_session)
        
        # Valid sizes (under 10MB)
        assert service._validate_file_size(1024) is True  # 1KB
        assert service._validate_file_size(1024 * 1024) is True  # 1MB
        assert service._validate_file_size(5 * 1024 * 1024) is True  # 5MB
    
    def test_validate_file_size_invalid(self, test_db_session):
        """Test validation of invalid file sizes."""
        service = FileService(test_db_session)
        
        # Invalid sizes (over 10MB)
        assert service._validate_file_size(11 * 1024 * 1024) is False  # 11MB
        assert service._validate_file_size(50 * 1024 * 1024) is False  # 50MB


class TestCacheService:
    """Test cases for CacheService."""
    
    @patch('services.cache_service.redis_client')
    def test_cache_get_hit(self, mock_redis):
        """Test cache hit scenario."""
        # Mock Redis response
        mock_redis.get.return_value = b'{"test": "data"}'
        
        result = cache_service.get("test_key")
        assert result == {"test": "data"}
        mock_redis.get.assert_called_once_with("test_key")
    
    @patch('services.cache_service.redis_client')
    def test_cache_get_miss(self, mock_redis):
        """Test cache miss scenario."""
        # Mock Redis to return None
        mock_redis.get.return_value = None
        
        result = cache_service.get("test_key")
        assert result is None
        mock_redis.get.assert_called_once_with("test_key")
    
    @patch('services.cache_service.redis_client')
    def test_cache_set(self, mock_redis):
        """Test cache set operation."""
        test_data = {"test": "data"}
        
        cache_service.set("test_key", test_data, ttl=300)
        
        mock_redis.setex.assert_called_once()
        call_args = mock_redis.setex.call_args
        assert call_args[0][0] == "test_key"  # key
        assert call_args[0][1] == 300  # ttl
        # Value should be JSON serialized
        assert '"test": "data"' in call_args[0][2]
    
    @patch('services.cache_service.redis_client')
    def test_cache_delete(self, mock_redis):
        """Test cache delete operation."""
        cache_service.delete("test_key")
        mock_redis.delete.assert_called_once_with("test_key")
    
    @patch('services.cache_service.redis_client')
    def test_cache_clear_pattern(self, mock_redis):
        """Test clearing cache by pattern."""
        # Mock Redis scan response
        mock_redis.scan_iter.return_value = ["key1", "key2", "key3"]
        
        cache_service.clear_pattern("test_*")
        
        mock_redis.scan_iter.assert_called_once_with(match="test_*")
        mock_redis.delete.assert_called_once_with("key1", "key2", "key3")