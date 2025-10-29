"""
File management API endpoints with enhanced security scanning.
"""

from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, Request
from sqlalchemy.orm import Session

import db
from services.file_service import FileService
from models import FileResponse, ErrorResponse
from utils.file_security import scan_uploaded_file, require_safe_file
from utils.response_formatter import ResponseFormatter

router = APIRouter(prefix="/files", tags=["files"])


def get_db():
    """Get database session."""
    db_session = db.SessionLocal()
    try:
        yield db_session
    finally:
        db.close()


@router.post("/upload/{complaint_id}")
async def upload_files(
    complaint_id: str,
    files: List[UploadFile] = File(...),
    request: Request = None,
    db: Session = Depends(get_db)
):
    """
    Upload multiple files for a complaint with comprehensive security scanning.
    
    - **complaint_id**: ID of the complaint to attach files to
    - **files**: List of files to upload (max 10MB each for images, 100MB for videos)
    
    Supported file types:
    - Images: JPEG, PNG, GIF, BMP, WebP
    - Videos: MP4, MOV, AVI, WMV, FLV, WebM
    
    Security features:
    - File type validation based on content, not just extension
    - Malware signature detection
    - Image metadata sanitization
    - Filename sanitization
    - File size limits
    """
    if not files:
        return ResponseFormatter.error(
            error_type="Validation Error",
            message="No files provided",
            status_code=status.HTTP_400_BAD_REQUEST,
            request=request
        )
    
    if len(files) > 10:  # Limit number of files per upload
        return ResponseFormatter.error(
            error_type="Validation Error", 
            message="Maximum 10 files allowed per upload",
            status_code=status.HTTP_400_BAD_REQUEST,
            request=request
        )
    
    # Security scan all files first
    scan_results = []
    safe_files = []
    security_issues = []
    
    for file in files:
        try:
            # Perform security scan
            scan_result = scan_uploaded_file(file)
            scan_results.append({
                "filename": file.filename,
                "scan_result": scan_result
            })
            
            if scan_result['is_safe']:
                safe_files.append(file)
            else:
                security_issues.extend([
                    {
                        "field": f"file_{file.filename}",
                        "message": issue,
                        "code": "SECURITY_VIOLATION"
                    }
                    for issue in scan_result['issues']
                ])
        except Exception as e:
            security_issues.append({
                "field": f"file_{file.filename}",
                "message": f"Security scan failed: {str(e)}",
                "code": "SCAN_ERROR"
            })
    
    # If any files failed security scan, reject the entire upload
    if security_issues:
        return ResponseFormatter.error(
            error_type="Security Violation",
            message="One or more files failed security scan",
            status_code=status.HTTP_400_BAD_REQUEST,
            details=security_issues,
            request=request
        )
    
    # All files passed security scan, proceed with upload
    file_service = FileService(db)
    
    try:
        uploaded_files = file_service.upload_multiple_files(safe_files, complaint_id)
        
        return ResponseFormatter.success(
            message=f"Successfully uploaded {len(uploaded_files)} files",
            data={
                "files": uploaded_files,
                "security_scan_results": scan_results
            },
            request=request
        )
    except HTTPException:
        raise
    except Exception as e:
        return ResponseFormatter.error(
            error_type="Upload Error",
            message="File upload failed",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=[{
                "field": "upload",
                "message": str(e),
                "code": "UPLOAD_FAILED"
            }],
            request=request
        )


@router.post("/upload/{complaint_id}/single")
async def upload_single_file(
    complaint_id: str,
    file: UploadFile = File(...),
    request: Request = None,
    db: Session = Depends(get_db)
):
    """
    Upload a single file for a complaint with security scanning.
    
    - **complaint_id**: ID of the complaint to attach the file to
    - **file**: File to upload (max 10MB for images, 100MB for videos)
    """
    try:
        # Perform comprehensive security scan
        file_info = require_safe_file(file)
        
        file_service = FileService(db)
        uploaded_file = file_service.upload_file(file, complaint_id)
        
        return ResponseFormatter.success(
            message="File uploaded successfully",
            data={
                "file": uploaded_file,
                "security_info": file_info
            },
            request=request
        )
    except HTTPException as e:
        # Re-raise HTTPException with proper formatting
        if hasattr(e.detail, 'get') and isinstance(e.detail, dict):
            return ResponseFormatter.error(
                error_type=e.detail.get("error", "Upload Error"),
                message=e.detail.get("message", "File upload failed"),
                status_code=e.status_code,
                details=e.detail.get("details", []),
                request=request
            )
        else:
            return ResponseFormatter.error(
                error_type="Upload Error",
                message=str(e.detail),
                status_code=e.status_code,
                request=request
            )
    except Exception as e:
        return ResponseFormatter.error(
            error_type="Upload Error",
            message="File upload failed",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=[{
                "field": "upload",
                "message": str(e),
                "code": "UPLOAD_FAILED"
            }],
            request=request
        )


@router.get("/{file_id}", response_model=FileResponse)
async def get_file(
    file_id: str,
    db: Session = Depends(get_db)
):
    """
    Get file information by ID.
    
    - **file_id**: ID of the file
    """
    file_service = FileService(db)
    file_info = file_service.get_file(file_id)
    
    if not file_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    return file_info


@router.get("/complaint/{complaint_id}", response_model=List[FileResponse])
async def get_files_by_complaint(
    complaint_id: str,
    db: Session = Depends(get_db)
):
    """
    Get all files for a specific complaint.
    
    - **complaint_id**: ID of the complaint
    """
    file_service = FileService(db)
    files = file_service.get_files_by_complaint(complaint_id)
    return files


@router.delete("/{file_id}")
async def delete_file(
    file_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a file by ID.
    
    - **file_id**: ID of the file to delete
    """
    file_service = FileService(db)
    success = file_service.delete_file(file_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    return {"message": "File deleted successfully"}


@router.get("/{file_id}/metadata")
async def get_file_metadata(
    file_id: str,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get detailed file metadata.
    
    - **file_id**: ID of the file
    """
    file_service = FileService(db)
    metadata = file_service.get_file_metadata(file_id)
    
    if not metadata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    return metadata


@router.post("/validate")
async def validate_files(
    files: List[UploadFile] = File(...),
    request: Request = None,
    db: Session = Depends(get_db)
):
    """
    Validate files with comprehensive security scanning without uploading them.
    
    - **files**: List of files to validate
    
    Returns detailed security scan results for each file.
    """
    if not files:
        return ResponseFormatter.error(
            error_type="Validation Error",
            message="No files provided",
            status_code=status.HTTP_400_BAD_REQUEST,
            request=request
        )
    
    validation_results = []
    
    for file in files:
        try:
            # Perform security scan
            scan_result = scan_uploaded_file(file)
            validation_results.append({
                "filename": file.filename,
                "is_safe": scan_result['is_safe'],
                "file_info": scan_result['file_info'],
                "issues": scan_result['issues'],
                "warnings": scan_result.get('warnings', [])
            })
        except Exception as e:
            validation_results.append({
                "filename": file.filename,
                "is_safe": False,
                "file_info": {},
                "issues": [f"Validation failed: {str(e)}"],
                "warnings": []
            })
    
    # Summary statistics
    safe_files = [r for r in validation_results if r['is_safe']]
    unsafe_files = [r for r in validation_results if not r['is_safe']]
    
    return ResponseFormatter.success(
        message=f"Validated {len(files)} files",
        data={
            "validation_results": validation_results,
            "summary": {
                "total_files": len(files),
                "safe_files": len(safe_files),
                "unsafe_files": len(unsafe_files),
                "all_files_safe": len(unsafe_files) == 0
            }
        },
        request=request
    )


@router.get("/types/allowed")
async def get_allowed_file_types():
    """
    Get list of allowed file types and their extensions.
    """
    from ..storage import ALL_ALLOWED_TYPES, MAX_FILE_SIZE
    
    return {
        "allowed_types": ALL_ALLOWED_TYPES,
        "max_file_size": MAX_FILE_SIZE,
        "max_file_size_mb": MAX_FILE_SIZE / (1024 * 1024)
    }