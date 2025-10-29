import os
import uuid
import mimetypes
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, status, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from typing import Optional, List
import storage
import db
from models import (
    ComplaintCreate, ComplaintResponse, ComplaintUpdate, FileResponse,
    ErrorResponse, ErrorDetail, ComplaintStatus, ComplaintPriority
)
from services.location_service import location_service, LocationValidationError, GeocodingError
from services.file_service import FileService
from utils.input_validation import validate_complaint_input, InputSanitizer
from utils.file_security import scan_uploaded_file
from utils.response_formatter import ResponseFormatter

from sqlalchemy.orm import Session

router = APIRouter()

# File validation constants (using enhanced storage system)
MAX_FILES_PER_COMPLAINT = 5

class ReportIn(BaseModel):
    user_id: Optional[int] = None
    category: str
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


def validate_files_basic(files: List[UploadFile]) -> List[ErrorDetail]:
    """Basic validation for uploaded files before processing."""
    errors = []
    
    # Check number of files
    if len(files) > MAX_FILES_PER_COMPLAINT:
        errors.append(ErrorDetail(
            field="files",
            message=f"Maximum {MAX_FILES_PER_COMPLAINT} files allowed per complaint",
            code="TOO_MANY_FILES"
        ))
    
    # Basic file validation using the enhanced storage system
    from storage import ALL_ALLOWED_TYPES, MAX_FILE_SIZE
    
    for file in files:
        if not file.filename:
            continue
            
        # Check file size (if available)
        if hasattr(file, 'size') and file.size and file.size > MAX_FILE_SIZE:
            errors.append(ErrorDetail(
                field="files",
                message=f"File {file.filename} exceeds maximum size of {MAX_FILE_SIZE // (1024*1024)}MB",
                code="FILE_TOO_LARGE"
            ))
        
        # Check file type
        content_type = file.content_type
        if not content_type:
            # Try to guess content type from filename
            content_type, _ = mimetypes.guess_type(file.filename or "")
        
        if content_type and content_type not in ALL_ALLOWED_TYPES:
            allowed_types = list(ALL_ALLOWED_TYPES.keys())
            errors.append(ErrorDetail(
                field="files",
                message=f"File {file.filename} has unsupported type '{content_type}'. Allowed types: {', '.join(allowed_types)}",
                code="INVALID_FILE_TYPE"
            ))
    
    return errors


def get_db():
    """Database dependency."""
    db_session = db.SessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()


@router.post("/", status_code=201)
async def create_complaint(
    # Required fields
    category: str = Form(..., max_length=100),
    title: str = Form(..., max_length=255),
    
    # Optional fields
    description: Optional[str] = Form(None),
    priority: str = Form(ComplaintPriority.MEDIUM.value),
    user_id: Optional[str] = Form(None),
    
    # Location fields
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    address: Optional[str] = Form(None),
    landmark: Optional[str] = Form(None, max_length=255),
    
    # File uploads (multiple files supported)
    files: List[UploadFile] = File(default=[]),
    
    request: Request = None,
    db_session: Session = Depends(get_db)
):
    """
    Create a new complaint with enhanced security validation and multiple file support.
    
    - **category**: Complaint category (required)
    - **title**: Brief title describing the issue (required)
    - **description**: Detailed description of the issue
    - **priority**: Priority level (low, medium, high, urgent)
    - **user_id**: ID of the user submitting the complaint
    - **latitude/longitude**: GPS coordinates of the issue location
    - **address**: Human-readable address
    - **landmark**: Nearby landmark for reference
    - **files**: Multiple image/video files (max 5 files, security scanned)
    
    Security features:
    - Input sanitization and validation
    - File security scanning
    - Malware detection
    - SQL injection prevention
    - XSS protection
    """
    
    try:
        # Prepare input data for validation
        input_data = {
            "category": category,
            "title": title,
            "description": description,
            "priority": priority,
            "latitude": latitude,
            "longitude": longitude,
            "address": address,
            "landmark": landmark
        }
        
        # Validate and sanitize input using security utilities
        sanitized_data = validate_complaint_input(input_data)
        
        # Security scan files if provided
        safe_files = []
        file_security_issues = []
        
        if files:
            # Filter out empty files
            valid_files = [f for f in files if f.filename]
            
            if len(valid_files) > MAX_FILES_PER_COMPLAINT:
                return ResponseFormatter.error(
                    error_type="Validation Error",
                    message=f"Maximum {MAX_FILES_PER_COMPLAINT} files allowed per complaint",
                    status_code=status.HTTP_400_BAD_REQUEST,
                    details=[{
                        "field": "files",
                        "message": f"Received {len(valid_files)} files, maximum {MAX_FILES_PER_COMPLAINT} allowed",
                        "code": "TOO_MANY_FILES"
                    }],
                    request=request
                )
            
            # Security scan each file
            for file in valid_files:
                try:
                    scan_result = scan_uploaded_file(file)
                    if scan_result['is_safe']:
                        safe_files.append(file)
                    else:
                        file_security_issues.extend([
                            {
                                "field": f"file_{file.filename}",
                                "message": issue,
                                "code": "SECURITY_VIOLATION"
                            }
                            for issue in scan_result['issues']
                        ])
                except Exception as e:
                    file_security_issues.append({
                        "field": f"file_{file.filename}",
                        "message": f"Security scan failed: {str(e)}",
                        "code": "SCAN_ERROR"
                    })
            
            # If any files failed security scan, reject the request
            if file_security_issues:
                return ResponseFormatter.error(
                    error_type="Security Violation",
                    message="One or more files failed security scan",
                    status_code=status.HTTP_400_BAD_REQUEST,
                    details=file_security_issues,
                    request=request
                )
        
        # Validate coordinates using location service
        if sanitized_data.get('latitude') is not None and sanitized_data.get('longitude') is not None:
            try:
                location_service.validate_coordinates(sanitized_data['latitude'], sanitized_data['longitude'])
            except LocationValidationError as e:
                return ResponseFormatter.error(
                    error_type="Location Validation Error",
                    message=str(e),
                    status_code=status.HTTP_400_BAD_REQUEST,
                    details=[{
                        "field": "coordinates",
                        "message": str(e),
                        "code": "INVALID_COORDINATES"
                    }],
                    request=request
                )
    
    except HTTPException as e:
        # Re-raise validation errors from input validation
        if hasattr(e.detail, 'get') and isinstance(e.detail, dict):
            return ResponseFormatter.error(
                error_type=e.detail.get("error", "Validation Error"),
                message=e.detail.get("message", "Input validation failed"),
                status_code=e.status_code,
                details=e.detail.get("details", []),
                request=request
            )
        else:
            return ResponseFormatter.error(
                error_type="Validation Error",
                message=str(e.detail),
                status_code=e.status_code,
                request=request
            )
    
    # Enhance location data using location service
    enhanced_address = address
    if latitude is not None and longitude is not None and not address:
        try:
            # Automatically get address from coordinates
            location_data = location_service.reverse_geocode(latitude, longitude)
            enhanced_address = location_data.formatted_address
        except (LocationValidationError, GeocodingError) as e:
            # Log the error but don't fail the complaint creation
            print(f"Warning: Could not reverse geocode coordinates: {e}")
    
    # Create complaint record
    complaint_id = str(uuid.uuid4())
    
    try:
        # Create complaint
        complaint = db.Report(
            id=complaint_id,
            user_id=user_id,
            category=category,
            title=title,
            description=description,
            status=ComplaintStatus.SUBMITTED.value,
            priority=priority_enum.value,
            latitude=latitude,
            longitude=longitude,
            address=enhanced_address,
            landmark=landmark,
        )
        
        db_session.add(complaint)
        db_session.flush()  # Get the complaint ID
        
        # Process and save files using enhanced file service
        saved_files = []
        if files:
            # Filter out empty files
            valid_files = [f for f in files if f.filename]
            
            if valid_files:
                try:
                    file_service = FileService(db_session)
                    uploaded_files = file_service.upload_multiple_files(valid_files, complaint_id)
                    saved_files = uploaded_files
                except HTTPException as e:
                    db_session.rollback()
                    raise e
                except Exception as e:
                    db_session.rollback()
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail={
                            "error": "File Upload Error",
                            "message": f"Failed to process files: {str(e)}",
                            "details": [{"field": "files", "message": str(e), "code": "FILE_PROCESSING_ERROR"}]
                        }
                    )
        
        # Commit transaction
        db_session.commit()
        
        # Refresh to get relationships
        db_session.refresh(complaint)
        
        # Build response
        response_data = {
            "id": complaint.id,
            "user_id": complaint.user_id,
            "category": complaint.category,
            "title": complaint.title,
            "description": complaint.description,
            "status": complaint.status,
            "priority": complaint.priority,
            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
            "address": complaint.address,
            "landmark": complaint.landmark,
            "created_at": complaint.created_at,
            "updated_at": complaint.updated_at,
            "resolved_at": complaint.resolved_at,
            "files": [
                {
                    "id": f.id,
                    "complaint_id": f.complaint_id,
                    "filename": f.filename,
                    "original_filename": f.original_filename,
                    "file_type": f.file_type,
                    "file_size": f.file_size,
                    "storage_url": f.storage_url,
                    "thumbnail_url": f.thumbnail_url,
                    "created_at": f.created_at
                }
                for f in saved_files
            ]
        }
        
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content=response_data
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": "Failed to create complaint",
                "details": [{"field": "general", "message": str(e), "code": "CREATION_ERROR"}]
            }
        )



@router.post("/legacy", status_code=201)
async def create_report_legacy(
    image: UploadFile = File(...),
    category: str = Form(...),
    description: Optional[str] = Form(None),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    db_session: Session = Depends(get_db)
):
    """
    Legacy endpoint for backward compatibility.
    Creates a complaint with a single image file.
    """
    
    # Validate the single image file using enhanced validation
    validation_errors = validate_files_basic([image])
    if validation_errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "Validation Error",
                "message": "Invalid file provided",
                "details": [error.dict() for error in validation_errors]
            }
        )
    
    try:
        # Use legacy storage method for backward compatibility
        file_extension = os.path.splitext(image.filename)[1]
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        storage_url = storage.save_file(image.file, unique_filename)
        
        # Create complaint
        complaint_id = str(uuid.uuid4())
        complaint = db.Report(
            id=complaint_id,
            category=category,
            title=f"{category} Issue",  # Generate a basic title
            description=description,
            status=ComplaintStatus.SUBMITTED.value,
            priority=ComplaintPriority.MEDIUM.value,
            latitude=latitude,
            longitude=longitude,
            image_url=storage_url,  # Legacy field
        )
        
        db_session.add(complaint)
        db_session.flush()
        
        # Also create a file record for consistency
        complaint_file = db.ComplaintFile(
            id=str(uuid.uuid4()),
            complaint_id=complaint_id,
            filename=unique_filename,
            original_filename=image.filename,
            file_type=image.content_type,
            file_size=getattr(image, 'size', None),
            storage_url=storage_url,
        )
        
        db_session.add(complaint_file)
        db_session.commit()
        
        # Return legacy format response
        return JSONResponse(
            status_code=201,
            content={
                "id": complaint_id,
                "category": category,
                "description": description,
                "image_url": storage_url,
                "latitude": latitude,
                "longitude": longitude,
            }
        )
        
    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/", response_model=dict)
def list_complaints(
    # Pagination parameters
    page: int = 1,
    per_page: int = 20,
    
    # Filter parameters
    category: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    user_id: Optional[str] = None,
    
    # Date range filters
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    
    # Location-based filtering
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    radius_km: Optional[float] = None,
    
    # Search parameters
    search: Optional[str] = None,
    
    # Sorting parameters
    sort_by: str = "created_at",
    sort_order: str = "desc",
    
    db_session: Session = Depends(get_db)
):
    """
    List complaints with comprehensive filtering, pagination, and sorting.
    
    **Pagination:**
    - **page**: Page number (default: 1)
    - **per_page**: Items per page (1-100, default: 20)
    
    **Filters:**
    - **category**: Filter by complaint category
    - **status**: Filter by complaint status (submitted, under_review, in_progress, resolved, closed)
    - **priority**: Filter by priority (low, medium, high, urgent)
    - **user_id**: Filter by user who submitted the complaint
    - **date_from**: Filter complaints from this date (ISO format)
    - **date_to**: Filter complaints until this date (ISO format)
    
    **Location Search:**
    - **latitude**: Center latitude for location-based search
    - **longitude**: Center longitude for location-based search  
    - **radius_km**: Search radius in kilometers (requires lat/lon, max 100km)
    
    **Text Search:**
    - **search**: Search in title, description, and address fields
    
    **Sorting:**
    - **sort_by**: Field to sort by (created_at, updated_at, status, priority, category)
    - **sort_order**: Sort direction (asc, desc)
    """
    try:
        # Validate pagination parameters
        if page < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": "Page must be >= 1",
                    "details": [{"field": "page", "message": "Invalid page number", "code": "INVALID_PAGE"}]
                }
            )
        
        if per_page < 1 or per_page > 100:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": "Per page must be between 1 and 100",
                    "details": [{"field": "per_page", "message": "Invalid per_page value", "code": "INVALID_PER_PAGE"}]
                }
            )
        
        # Validate sort parameters
        valid_sort_fields = ["created_at", "updated_at", "status", "priority", "category"]
        if sort_by not in valid_sort_fields:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": f"Invalid sort_by field. Must be one of: {', '.join(valid_sort_fields)}",
                    "details": [{"field": "sort_by", "message": "Invalid sort field", "code": "INVALID_SORT_FIELD"}]
                }
            )
        
        if sort_order not in ["asc", "desc"]:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": "Sort order must be 'asc' or 'desc'",
                    "details": [{"field": "sort_order", "message": "Invalid sort order", "code": "INVALID_SORT_ORDER"}]
                }
            )
        
        # Build base query
        query = db_session.query(db.Report)
        
        # Apply filters
        if category:
            query = query.filter(db.Report.category == category)
        
        if status:
            # Validate status value
            valid_statuses = ["submitted", "under_review", "in_progress", "resolved", "closed"]
            if status not in valid_statuses:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "error": "Validation Error",
                        "message": f"Invalid status. Must be one of: {', '.join(valid_statuses)}",
                        "details": [{"field": "status", "message": "Invalid status", "code": "INVALID_STATUS"}]
                    }
                )
            query = query.filter(db.Report.status == status)
        
        if priority:
            # Validate priority value
            valid_priorities = ["low", "medium", "high", "urgent"]
            if priority not in valid_priorities:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "error": "Validation Error",
                        "message": f"Invalid priority. Must be one of: {', '.join(valid_priorities)}",
                        "details": [{"field": "priority", "message": "Invalid priority", "code": "INVALID_PRIORITY"}]
                    }
                )
            query = query.filter(db.Report.priority == priority)
        
        if user_id:
            query = query.filter(db.Report.user_id == user_id)
        
        # Apply date range filters
        if date_from:
            try:
                from datetime import datetime
                date_from_obj = datetime.fromisoformat(date_from.replace('Z', '+00:00'))
                query = query.filter(db.Report.created_at >= date_from_obj)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "error": "Validation Error",
                        "message": "Invalid date_from format. Use ISO format (YYYY-MM-DDTHH:MM:SS)",
                        "details": [{"field": "date_from", "message": "Invalid date format", "code": "INVALID_DATE_FORMAT"}]
                    }
                )
        
        if date_to:
            try:
                from datetime import datetime
                date_to_obj = datetime.fromisoformat(date_to.replace('Z', '+00:00'))
                query = query.filter(db.Report.created_at <= date_to_obj)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "error": "Validation Error",
                        "message": "Invalid date_to format. Use ISO format (YYYY-MM-DDTHH:MM:SS)",
                        "details": [{"field": "date_to", "message": "Invalid date format", "code": "INVALID_DATE_FORMAT"}]
                    }
                )
        
        # Apply location-based filtering
        if latitude is not None and longitude is not None:
            try:
                # Validate coordinates
                location_service.validate_coordinates(latitude, longitude)
                
                # If radius is specified, filter by distance
                if radius_km is not None:
                    if radius_km <= 0 or radius_km > 100:
                        raise HTTPException(
                            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail={
                                "error": "Validation Error",
                                "message": "Radius must be between 0 and 100 kilometers",
                                "details": [{"field": "radius_km", "message": "Invalid radius", "code": "INVALID_RADIUS"}]
                            }
                        )
                    
                    # Get bounding box for efficient filtering
                    search_params = location_service.find_nearby_complaints(latitude, longitude, radius_km)
                    
                    query = query.filter(
                        db.Report.latitude.between(search_params["min_lat"], search_params["max_lat"]),
                        db.Report.longitude.between(search_params["min_lon"], search_params["max_lon"])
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
        elif (latitude is None) != (longitude is None):
            # One coordinate provided but not the other
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": "Both latitude and longitude must be provided together",
                    "details": [{"field": "coordinates", "message": "Incomplete coordinates", "code": "INCOMPLETE_COORDINATES"}]
                }
            )
        
        # Apply text search
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                db.Report.title.ilike(search_term) |
                db.Report.description.ilike(search_term) |
                db.Report.address.ilike(search_term) |
                db.Report.landmark.ilike(search_term)
            )
        
        # Get total count before pagination
        total_count = query.count()
        
        # Apply sorting
        sort_column = getattr(db.Report, sort_by)
        if sort_order == "desc":
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())
        
        # Apply pagination
        offset = (page - 1) * per_page
        complaints = query.offset(offset).limit(per_page).all()
        
        # Calculate pagination metadata
        total_pages = (total_count + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        # Build response data
        results = []
        for complaint in complaints:
            # Get associated files
            files = [
                {
                    "id": f.id,
                    "complaint_id": f.complaint_id,
                    "filename": f.filename,
                    "original_filename": f.original_filename,
                    "file_type": f.file_type,
                    "file_size": f.file_size,
                    "storage_url": f.storage_url,
                    "thumbnail_url": f.thumbnail_url,
                    "created_at": f.created_at.isoformat() if f.created_at else None
                }
                for f in complaint.files
            ]
            
            # Get user information if available
            user_info = None
            if complaint.user:
                user_info = {
                    "id": complaint.user.id,
                    "name": complaint.user.name,
                    "email": complaint.user.email
                }
            
            complaint_data = {
                "id": complaint.id,
                "user_id": complaint.user_id,
                "category": complaint.category,
                "title": complaint.title,
                "description": complaint.description,
                "status": complaint.status,
                "priority": complaint.priority,
                "latitude": complaint.latitude,
                "longitude": complaint.longitude,
                "address": complaint.address,
                "landmark": complaint.landmark,
                "created_at": complaint.created_at.isoformat() if complaint.created_at else None,
                "updated_at": complaint.updated_at.isoformat() if complaint.updated_at else None,
                "resolved_at": complaint.resolved_at.isoformat() if complaint.resolved_at else None,
                "files": files,
                "user": user_info,
                # Legacy field for backward compatibility
                "image_url": complaint.image_url
            }
            results.append(complaint_data)
        
        # Return paginated response
        return {
            "complaints": results,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total_count,
                "pages": total_pages,
                "has_next": has_next,
                "has_prev": has_prev
            },
            "filters_applied": {
                "category": category,
                "status": status,
                "priority": priority,
                "user_id": user_id,
                "date_from": date_from,
                "date_to": date_to,
                "location_search": latitude is not None and longitude is not None,
                "radius_km": radius_km,
                "search": search,
                "sort_by": sort_by,
                "sort_order": sort_order
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve complaints: {str(e)}"
        )


@router.post("/from-address", status_code=201, response_model=ComplaintResponse)
async def create_complaint_from_address(
    # Required fields
    category: str = Form(..., max_length=100),
    title: str = Form(..., max_length=255),
    address: str = Form(..., description="Address to geocode for complaint location"),
    
    # Optional fields
    description: Optional[str] = Form(None),
    priority: str = Form(ComplaintPriority.MEDIUM.value),
    user_id: Optional[str] = Form(None),
    landmark: Optional[str] = Form(None, max_length=255),
    
    # File uploads (multiple files supported)
    files: List[UploadFile] = File(default=[]),
    
    db_session: Session = Depends(get_db)
):
    """
    Create a new complaint by providing an address that will be geocoded to coordinates.
    
    - **category**: Complaint category (required)
    - **title**: Brief title describing the issue (required)
    - **address**: Address to geocode for location (required)
    - **description**: Detailed description of the issue
    - **priority**: Priority level (low, medium, high, urgent)
    - **user_id**: ID of the user submitting the complaint
    - **landmark**: Nearby landmark for reference
    - **files**: Multiple image/video files (max 5 files, 10MB each)
    """
    
    # Validate input data
    validation_errors = []
    
    # Validate priority
    try:
        priority_enum = ComplaintPriority(priority)
    except ValueError:
        validation_errors.append(ErrorDetail(
            field="priority",
            message=f"Invalid priority. Must be one of: {', '.join([p.value for p in ComplaintPriority])}",
            code="INVALID_PRIORITY"
        ))
        priority_enum = ComplaintPriority.MEDIUM
    
    # Validate files
    if len(files) > MAX_FILES_PER_COMPLAINT:
        validation_errors.append(ErrorDetail(
            field="files",
            message=f"Maximum {MAX_FILES_PER_COMPLAINT} files allowed per complaint",
            code="TOO_MANY_FILES"
        ))
    
    # Validate files using enhanced validation
    file_validation_errors = validate_files_basic(files)
    validation_errors.extend(file_validation_errors)
    
    # Geocode the address
    latitude = None
    longitude = None
    formatted_address = address
    
    try:
        location_data = location_service.geocode_address(address)
        latitude = location_data.latitude
        longitude = location_data.longitude
        formatted_address = location_data.formatted_address
    except LocationValidationError as e:
        validation_errors.append(ErrorDetail(
            field="address",
            message=f"Address is outside service area: {str(e)}",
            code="ADDRESS_OUTSIDE_SERVICE_AREA"
        ))
    except GeocodingError as e:
        validation_errors.append(ErrorDetail(
            field="address",
            message=f"Could not geocode address: {str(e)}",
            code="GEOCODING_FAILED"
        ))
    
    # Return validation errors if any
    if validation_errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "Validation Error",
                "message": "Invalid input data provided",
                "details": [error.dict() for error in validation_errors]
            }
        )
    
    # Create complaint record
    complaint_id = str(uuid.uuid4())
    
    try:
        # Create complaint
        complaint = db.Report(
            id=complaint_id,
            user_id=user_id,
            category=category,
            title=title,
            description=description,
            status=ComplaintStatus.SUBMITTED.value,
            priority=priority_enum.value,
            latitude=latitude,
            longitude=longitude,
            address=formatted_address,
            landmark=landmark,
        )
        
        db_session.add(complaint)
        db_session.flush()  # Get the complaint ID
        
        # Process and save files (same logic as main endpoint)
        saved_files = []
        for file in files:
            if file.filename:  # Skip empty file uploads
                try:
                    # Generate unique filename
                    file_extension = os.path.splitext(file.filename)[1]
                    unique_filename = f"{uuid.uuid4().hex}{file_extension}"
                    
                    # Save file to storage
                    storage_url = storage.save_file(file.file, unique_filename)
                    
                    # Create file record
                    complaint_file = db.ComplaintFile(
                        id=str(uuid.uuid4()),
                        complaint_id=complaint_id,
                        filename=unique_filename,
                        original_filename=file.filename,
                        file_type=file.content_type,
                        file_size=getattr(file, 'size', None),
                        storage_url=storage_url,
                    )
                    
                    db_session.add(complaint_file)
                    saved_files.append(complaint_file)
                    
                except Exception as e:
                    db_session.rollback()
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail={
                            "error": "File Upload Error",
                            "message": f"Failed to save file {file.filename}: {str(e)}",
                            "details": [{"field": "files", "message": str(e), "code": "FILE_SAVE_ERROR"}]
                        }
                    )
        
        # Commit transaction
        db_session.commit()
        
        # Refresh to get relationships
        db_session.refresh(complaint)
        
        # Build response
        response_data = {
            "id": complaint.id,
            "user_id": complaint.user_id,
            "category": complaint.category,
            "title": complaint.title,
            "description": complaint.description,
            "status": complaint.status,
            "priority": complaint.priority,
            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
            "address": complaint.address,
            "landmark": complaint.landmark,
            "created_at": complaint.created_at,
            "updated_at": complaint.updated_at,
            "resolved_at": complaint.resolved_at,
            "files": [
                {
                    "id": f.id,
                    "complaint_id": f.complaint_id,
                    "filename": f.filename,
                    "original_filename": f.original_filename,
                    "file_type": f.file_type,
                    "file_size": f.file_size,
                    "storage_url": f.storage_url,
                    "thumbnail_url": f.thumbnail_url,
                    "created_at": f.created_at
                }
                for f in saved_files
            ]
        }
        
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content=response_data
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": "Failed to create complaint",
                "details": [{"field": "general", "message": str(e), "code": "CREATION_ERROR"}]
            }
        )


@router.get("/{complaint_id}", response_model=dict)
def get_complaint(
    complaint_id: str,
    db_session: Session = Depends(get_db)
):
    """
    Get detailed information about a specific complaint including files and status history.
    
    - **complaint_id**: Unique identifier of the complaint
    
    Returns complete complaint details with:
    - Basic complaint information
    - Associated files with metadata
    - Status change history
    - User information (if available)
    """
    try:
        complaint = db_session.query(db.Report).filter(db.Report.id == complaint_id).first()
        
        if not complaint:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": "Not Found",
                    "message": f"Complaint with ID {complaint_id} not found",
                    "details": [{"field": "complaint_id", "message": "Complaint not found", "code": "NOT_FOUND"}]
                }
            )
        
        # Get associated files
        files = [
            {
                "id": f.id,
                "complaint_id": f.complaint_id,
                "filename": f.filename,
                "original_filename": f.original_filename,
                "file_type": f.file_type,
                "file_size": f.file_size,
                "storage_url": f.storage_url,
                "thumbnail_url": f.thumbnail_url,
                "created_at": f.created_at.isoformat() if f.created_at else None
            }
            for f in complaint.files
        ]
        
        # Get status history with user information
        status_history = []
        for h in complaint.status_history:
            history_item = {
                "id": h.id,
                "old_status": h.old_status,
                "new_status": h.new_status,
                "notes": h.notes,
                "changed_by": h.changed_by,
                "created_at": h.created_at.isoformat() if h.created_at else None,
                "changed_by_user": None
            }
            
            # Add user information if available
            if h.changed_by_user:
                history_item["changed_by_user"] = {
                    "id": h.changed_by_user.id,
                    "name": h.changed_by_user.name,
                    "email": h.changed_by_user.email,
                    "role": h.changed_by_user.role
                }
            
            status_history.append(history_item)
        
        # Get user information if available
        user_info = None
        if complaint.user:
            user_info = {
                "id": complaint.user.id,
                "name": complaint.user.name,
                "email": complaint.user.email,
                "phone": complaint.user.phone,
                "role": complaint.user.role,
                "created_at": complaint.user.created_at.isoformat() if complaint.user.created_at else None
            }
        
        # Get category information if available
        category_info = None
        if complaint.category_obj:
            category_info = {
                "id": complaint.category_obj.id,
                "name": complaint.category_obj.name,
                "description": complaint.category_obj.description,
                "icon": complaint.category_obj.icon,
                "color": complaint.category_obj.color
            }
        
        complaint_data = {
            "id": complaint.id,
            "user_id": complaint.user_id,
            "category": complaint.category,
            "title": complaint.title,
            "description": complaint.description,
            "status": complaint.status,
            "priority": complaint.priority,
            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
            "address": complaint.address,
            "landmark": complaint.landmark,
            "created_at": complaint.created_at.isoformat() if complaint.created_at else None,
            "updated_at": complaint.updated_at.isoformat() if complaint.updated_at else None,
            "resolved_at": complaint.resolved_at.isoformat() if complaint.resolved_at else None,
            "files": files,
            "status_history": status_history,
            "user": user_info,
            "category_info": category_info,
            # Legacy field for backward compatibility
            "image_url": complaint.image_url
        }
        
        return complaint_data
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": f"Failed to retrieve complaint: {str(e)}",
                "details": [{"field": "general", "message": str(e), "code": "RETRIEVAL_ERROR"}]
            }
        )


@router.put("/{complaint_id}", response_model=dict)
def update_complaint(
    complaint_id: str,
    # Optional update fields
    category: Optional[str] = Form(None, max_length=100),
    title: Optional[str] = Form(None, max_length=255),
    description: Optional[str] = Form(None),
    status: Optional[str] = Form(None),
    priority: Optional[str] = Form(None),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    address: Optional[str] = Form(None),
    landmark: Optional[str] = Form(None, max_length=255),
    
    db_session: Session = Depends(get_db)
):
    """
    Update an existing complaint.
    Only provided fields will be updated.
    """
    try:
        complaint = db_session.query(db.Report).filter(db.Report.id == complaint_id).first()
        
        if not complaint:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": "Not Found",
                    "message": f"Complaint with ID {complaint_id} not found",
                    "details": [{"field": "complaint_id", "message": "Complaint not found", "code": "NOT_FOUND"}]
                }
            )
        
        # Validate input data
        validation_errors = []
        
        # Validate status if provided
        if status:
            try:
                ComplaintStatus(status)
            except ValueError:
                validation_errors.append(ErrorDetail(
                    field="status",
                    message=f"Invalid status. Must be one of: {', '.join([s.value for s in ComplaintStatus])}",
                    code="INVALID_STATUS"
                ))
        
        # Validate priority if provided
        if priority:
            try:
                ComplaintPriority(priority)
            except ValueError:
                validation_errors.append(ErrorDetail(
                    field="priority",
                    message=f"Invalid priority. Must be one of: {', '.join([p.value for p in ComplaintPriority])}",
                    code="INVALID_PRIORITY"
                ))
        
        # Validate coordinates
        if (latitude is not None and longitude is None) or (latitude is None and longitude is not None):
            validation_errors.append(ErrorDetail(
                field="location",
                message="Both latitude and longitude must be provided together",
                code="INCOMPLETE_COORDINATES"
            ))
        
        if latitude is not None and (latitude < -90 or latitude > 90):
            validation_errors.append(ErrorDetail(
                field="latitude",
                message="Latitude must be between -90 and 90",
                code="INVALID_LATITUDE"
            ))
        
        if longitude is not None and (longitude < -180 or longitude > 180):
            validation_errors.append(ErrorDetail(
                field="longitude",
                message="Longitude must be between -180 and 180",
                code="INVALID_LONGITUDE"
            ))
        
        if validation_errors:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": "Invalid input data provided",
                    "details": [error.dict() for error in validation_errors]
                }
            )
        
        # Track status change for history
        old_status = complaint.status
        
        # Update fields
        if category is not None:
            complaint.category = category
        if title is not None:
            complaint.title = title
        if description is not None:
            complaint.description = description
        if status is not None:
            complaint.status = status
        if priority is not None:
            complaint.priority = priority
        if latitude is not None:
            complaint.latitude = latitude
        if longitude is not None:
            complaint.longitude = longitude
        if address is not None:
            complaint.address = address
        if landmark is not None:
            complaint.landmark = landmark
        
        # Add status history if status changed
        if status and status != old_status:
            status_history = db.ComplaintStatusHistory(
                id=str(uuid.uuid4()),
                complaint_id=complaint_id,
                old_status=old_status,
                new_status=status,
                notes=f"Status updated via API"
            )
            db_session.add(status_history)
        
        db_session.commit()
        db_session.refresh(complaint)
        
        # Return updated complaint
        files = [
            {
                "id": f.id,
                "complaint_id": f.complaint_id,
                "filename": f.filename,
                "original_filename": f.original_filename,
                "file_type": f.file_type,
                "file_size": f.file_size,
                "storage_url": f.storage_url,
                "thumbnail_url": f.thumbnail_url,
                "created_at": f.created_at.isoformat() if f.created_at else None
            }
            for f in complaint.files
        ]
        
        return {
            "id": complaint.id,
            "user_id": complaint.user_id,
            "category": complaint.category,
            "title": complaint.title,
            "description": complaint.description,
            "status": complaint.status,
            "priority": complaint.priority,
            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
            "address": complaint.address,
            "landmark": complaint.landmark,
            "created_at": complaint.created_at.isoformat() if complaint.created_at else None,
            "updated_at": complaint.updated_at.isoformat() if complaint.updated_at else None,
            "resolved_at": complaint.resolved_at.isoformat() if complaint.resolved_at else None,
            "files": files,
            "image_url": complaint.image_url
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": f"Failed to update complaint: {str(e)}",
                "details": [{"field": "general", "message": str(e), "code": "UPDATE_ERROR"}]
            }
        )

@router.get("/search/advanced", response_model=dict)
def search_complaints(
    # Text search
    query: Optional[str] = None,
    
    # Pagination
    page: int = 1,
    per_page: int = 20,
    
    # Filters
    category: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    user_id: Optional[str] = None,
    
    # Date range
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    
    # Location search
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    radius_km: Optional[float] = None,
    
    # Sorting
    sort_by: str = "created_at",
    sort_order: str = "desc",
    
    db_session: Session = Depends(get_db)
):
    """
    Advanced search for complaints with comprehensive filtering and text search.
    
    **Text Search:**
    - **query**: Search text (searches in title, description, address, landmark)
    
    **Pagination:**
    - **page**: Page number (default: 1)
    - **per_page**: Items per page (1-100, default: 20)
    
    **Filters:**
    - **category**: Filter by complaint category
    - **status**: Filter by status (submitted, under_review, in_progress, resolved, closed)
    - **priority**: Filter by priority (low, medium, high, urgent)
    - **user_id**: Filter by user who submitted
    - **date_from**: Filter from date (ISO format)
    - **date_to**: Filter until date (ISO format)
    
    **Location Search:**
    - **latitude/longitude**: Center point for location search
    - **radius_km**: Search radius in kilometers (max 100km)
    
    **Sorting:**
    - **sort_by**: Field to sort by (created_at, updated_at, status, priority, category)
    - **sort_order**: Sort direction (asc, desc)
    """
    try:
        # Validate pagination
        if page < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": "Page must be >= 1",
                    "details": [{"field": "page", "message": "Invalid page", "code": "INVALID_PAGE"}]
                }
            )
        
        if per_page < 1 or per_page > 100:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": "Per page must be between 1 and 100",
                    "details": [{"field": "per_page", "message": "Invalid per_page", "code": "INVALID_PER_PAGE"}]
                }
            )
        
        # Build query
        search_query = db_session.query(db.Report)
        
        # Apply text search with relevance scoring
        if query:
            search_term = f"%{query}%"
            search_query = search_query.filter(
                db.Report.title.ilike(search_term) |
                db.Report.description.ilike(search_term) |
                db.Report.address.ilike(search_term) |
                db.Report.landmark.ilike(search_term) |
                db.Report.category.ilike(search_term)
            )
        
        # Apply filters
        if category:
            search_query = search_query.filter(db.Report.category == category)
        
        if status:
            valid_statuses = ["submitted", "under_review", "in_progress", "resolved", "closed"]
            if status not in valid_statuses:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "error": "Validation Error",
                        "message": f"Invalid status. Must be one of: {', '.join(valid_statuses)}",
                        "details": [{"field": "status", "message": "Invalid status", "code": "INVALID_STATUS"}]
                    }
                )
            search_query = search_query.filter(db.Report.status == status)
        
        if priority:
            valid_priorities = ["low", "medium", "high", "urgent"]
            if priority not in valid_priorities:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "error": "Validation Error",
                        "message": f"Invalid priority. Must be one of: {', '.join(valid_priorities)}",
                        "details": [{"field": "priority", "message": "Invalid priority", "code": "INVALID_PRIORITY"}]
                    }
                )
            search_query = search_query.filter(db.Report.priority == priority)
        
        if user_id:
            search_query = search_query.filter(db.Report.user_id == user_id)
        
        # Apply date filters
        if date_from:
            try:
                from datetime import datetime
                date_from_obj = datetime.fromisoformat(date_from.replace('Z', '+00:00'))
                search_query = search_query.filter(db.Report.created_at >= date_from_obj)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "error": "Validation Error",
                        "message": "Invalid date_from format. Use ISO format",
                        "details": [{"field": "date_from", "message": "Invalid date format", "code": "INVALID_DATE"}]
                    }
                )
        
        if date_to:
            try:
                from datetime import datetime
                date_to_obj = datetime.fromisoformat(date_to.replace('Z', '+00:00'))
                search_query = search_query.filter(db.Report.created_at <= date_to_obj)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "error": "Validation Error",
                        "message": "Invalid date_to format. Use ISO format",
                        "details": [{"field": "date_to", "message": "Invalid date format", "code": "INVALID_DATE"}]
                    }
                )
        
        # Apply location search
        if latitude is not None and longitude is not None:
            try:
                location_service.validate_coordinates(latitude, longitude)
                
                if radius_km is not None:
                    if radius_km <= 0 or radius_km > 100:
                        raise HTTPException(
                            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail={
                                "error": "Validation Error",
                                "message": "Radius must be between 0 and 100 kilometers",
                                "details": [{"field": "radius_km", "message": "Invalid radius", "code": "INVALID_RADIUS"}]
                            }
                        )
                    
                    search_params = location_service.find_nearby_complaints(latitude, longitude, radius_km)
                    search_query = search_query.filter(
                        db.Report.latitude.between(search_params["min_lat"], search_params["max_lat"]),
                        db.Report.longitude.between(search_params["min_lon"], search_params["max_lon"])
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
        elif (latitude is None) != (longitude is None):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": "Both latitude and longitude must be provided together",
                    "details": [{"field": "coordinates", "message": "Incomplete coordinates", "code": "INCOMPLETE_COORDINATES"}]
                }
            )
        
        # Get total count
        total_count = search_query.count()
        
        # Apply sorting
        valid_sort_fields = ["created_at", "updated_at", "status", "priority", "category"]
        if sort_by not in valid_sort_fields:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": f"Invalid sort_by. Must be one of: {', '.join(valid_sort_fields)}",
                    "details": [{"field": "sort_by", "message": "Invalid sort field", "code": "INVALID_SORT_FIELD"}]
                }
            )
        
        if sort_order not in ["asc", "desc"]:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": "Validation Error",
                    "message": "Sort order must be 'asc' or 'desc'",
                    "details": [{"field": "sort_order", "message": "Invalid sort order", "code": "INVALID_SORT_ORDER"}]
                }
            )
        
        sort_column = getattr(db.Report, sort_by)
        if sort_order == "desc":
            search_query = search_query.order_by(sort_column.desc())
        else:
            search_query = search_query.order_by(sort_column.asc())
        
        # Apply pagination
        offset = (page - 1) * per_page
        complaints = search_query.offset(offset).limit(per_page).all()
        
        # Calculate pagination metadata
        total_pages = (total_count + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        # Build results
        results = []
        for complaint in complaints:
            files = [
                {
                    "id": f.id,
                    "complaint_id": f.complaint_id,
                    "filename": f.filename,
                    "original_filename": f.original_filename,
                    "file_type": f.file_type,
                    "storage_url": f.storage_url,
                    "created_at": f.created_at.isoformat() if f.created_at else None
                }
                for f in complaint.files
            ]
            
            user_info = None
            if complaint.user:
                user_info = {
                    "id": complaint.user.id,
                    "name": complaint.user.name,
                    "email": complaint.user.email
                }
            
            complaint_data = {
                "id": complaint.id,
                "user_id": complaint.user_id,
                "category": complaint.category,
                "title": complaint.title,
                "description": complaint.description,
                "status": complaint.status,
                "priority": complaint.priority,
                "latitude": complaint.latitude,
                "longitude": complaint.longitude,
                "address": complaint.address,
                "landmark": complaint.landmark,
                "created_at": complaint.created_at.isoformat() if complaint.created_at else None,
                "updated_at": complaint.updated_at.isoformat() if complaint.updated_at else None,
                "resolved_at": complaint.resolved_at.isoformat() if complaint.resolved_at else None,
                "files": files,
                "user": user_info,
                "image_url": complaint.image_url
            }
            results.append(complaint_data)
        
        return {
            "complaints": results,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total_count,
                "pages": total_pages,
                "has_next": has_next,
                "has_prev": has_prev
            },
            "search_params": {
                "query": query,
                "category": category,
                "status": status,
                "priority": priority,
                "user_id": user_id,
                "date_from": date_from,
                "date_to": date_to,
                "location_search": latitude is not None and longitude is not None,
                "radius_km": radius_km,
                "sort_by": sort_by,
                "sort_order": sort_order
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}"
        )


@router.delete("/{complaint_id}", response_model=dict)
def delete_complaint(
    complaint_id: str,
    db_session: Session = Depends(get_db)
):
    """
    Delete a complaint and all associated files.
    
    - **complaint_id**: Unique identifier of the complaint to delete
    
    Note: This will permanently delete the complaint and all associated files.
    """
    try:
        complaint = db_session.query(db.Report).filter(db.Report.id == complaint_id).first()
        
        if not complaint:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": "Not Found",
                    "message": f"Complaint with ID {complaint_id} not found",
                    "details": [{"field": "complaint_id", "message": "Complaint not found", "code": "NOT_FOUND"}]
                }
            )
        
        # Delete associated files from storage
        for file_record in complaint.files:
            try:
                # Delete physical file
                import os
                file_path = file_record.storage_url
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)
                
                # Delete thumbnail if exists
                if file_record.thumbnail_url and os.path.exists(file_record.thumbnail_url):
                    os.remove(file_record.thumbnail_url)
                    
            except Exception as e:
                # Log error but don't fail the deletion
                print(f"Warning: Could not delete file {file_record.filename}: {e}")
        
        # Delete the complaint (cascade will handle related records)
        db_session.delete(complaint)
        db_session.commit()
        
        return {
            "success": True,
            "message": f"Complaint {complaint_id} has been successfully deleted",
            "deleted_complaint_id": complaint_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal Server Error",
                "message": f"Failed to delete complaint: {str(e)}",
                "details": [{"field": "general", "message": str(e), "code": "DELETE_ERROR"}]
            }
        )