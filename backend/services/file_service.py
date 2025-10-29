"""
File service for handling file operations and management.
"""

import logging
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from fastapi import UploadFile, HTTPException
from io import BytesIO

import db
import storage
from models import FileResponse

logger = logging.getLogger(__name__)


class FileService:
    """Service class for file operations."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def upload_file(self, file: UploadFile, complaint_id: str) -> FileResponse:
        """
        Upload and process a single file for a complaint.
        
        Args:
            file: FastAPI UploadFile object
            complaint_id: ID of the complaint this file belongs to
            
        Returns:
            FileResponse object with file information
            
        Raises:
            HTTPException: If file processing fails
        """
        try:
            # Create BytesIO object from uploaded file
            file_content = file.file.read()
            file_obj = BytesIO(file_content)
            
            # Process the file upload using storage module
            import uuid
            import os
            file_extension = os.path.splitext(file.filename or "unknown")[1]
            unique_filename = f"{uuid.uuid4().hex}{file_extension}"
            storage_url = storage.save_file(file_obj, unique_filename)
            
            # Create metadata
            metadata = {
                'filename': unique_filename,
                'original_filename': file.filename,
                'file_type': file.content_type,
                'file_size': len(file_content)
            }
            thumbnail_url = None
            
            # Create database record
            db_file = db.ComplaintFile(
                complaint_id=complaint_id,
                filename=metadata['filename'],
                original_filename=metadata['original_filename'],
                file_type=metadata['file_type'],
                file_size=metadata['file_size'],
                storage_url=storage_url,
                thumbnail_url=thumbnail_url
            )
            
            self.db.add(db_file)
            self.db.commit()
            self.db.refresh(db_file)
            
            logger.info(f"File uploaded successfully: {db_file.id}")
            
            return FileResponse(
                id=db_file.id,
                complaint_id=db_file.complaint_id,
                filename=db_file.filename,
                original_filename=db_file.original_filename,
                file_type=db_file.file_type,
                file_size=db_file.file_size,
                storage_url=db_file.storage_url,
                thumbnail_url=db_file.thumbnail_url,
                created_at=db_file.created_at
            )
            
        except Exception as validation_error:
            if "validation" in str(validation_error).lower():
                logger.error(f"File validation failed: {validation_error}")
                raise HTTPException(status_code=400, detail=str(validation_error))
        except Exception as e:
            logger.error(f"File upload failed: {e}")
            self.db.rollback()
            raise HTTPException(status_code=500, detail="File upload failed")
    
    def upload_multiple_files(self, files: List[UploadFile], complaint_id: str) -> List[FileResponse]:
        """
        Upload and process multiple files for a complaint.
        
        Args:
            files: List of FastAPI UploadFile objects
            complaint_id: ID of the complaint these files belong to
            
        Returns:
            List of FileResponse objects
        """
        uploaded_files = []
        failed_files = []
        
        for file in files:
            try:
                file_response = self.upload_file(file, complaint_id)
                uploaded_files.append(file_response)
            except HTTPException as e:
                failed_files.append({
                    "filename": file.filename,
                    "error": e.detail
                })
                logger.warning(f"Failed to upload file {file.filename}: {e.detail}")
        
        if failed_files and not uploaded_files:
            # All files failed
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "All file uploads failed",
                    "failed_files": failed_files
                }
            )
        elif failed_files:
            # Some files failed, log warning but continue
            logger.warning(f"Some files failed to upload: {failed_files}")
        
        return uploaded_files
    
    def get_file(self, file_id: str) -> Optional[FileResponse]:
        """
        Get file information by ID.
        
        Args:
            file_id: ID of the file
            
        Returns:
            FileResponse object or None if not found
        """
        db_file = self.db.query(db.ComplaintFile).filter(db.ComplaintFile.id == file_id).first()
        
        if not db_file:
            return None
        
        return FileResponse(
            id=db_file.id,
            complaint_id=db_file.complaint_id,
            filename=db_file.filename,
            original_filename=db_file.original_filename,
            file_type=db_file.file_type,
            file_size=db_file.file_size,
            storage_url=db_file.storage_url,
            thumbnail_url=db_file.thumbnail_url,
            created_at=db_file.created_at
        )
    
    def get_files_by_complaint(self, complaint_id: str) -> List[FileResponse]:
        """
        Get all files for a specific complaint.
        
        Args:
            complaint_id: ID of the complaint
            
        Returns:
            List of FileResponse objects
        """
        db_files = self.db.query(db.ComplaintFile).filter(
            db.ComplaintFile.complaint_id == complaint_id
        ).all()
        
        return [
            FileResponse(
                id=db_file.id,
                complaint_id=db_file.complaint_id,
                filename=db_file.filename,
                original_filename=db_file.original_filename,
                file_type=db_file.file_type,
                file_size=db_file.file_size,
                storage_url=db_file.storage_url,
                thumbnail_url=db_file.thumbnail_url,
                created_at=db_file.created_at
            )
            for db_file in db_files
        ]
    
    def delete_file(self, file_id: str) -> bool:
        """
        Delete a file by ID.
        
        Args:
            file_id: ID of the file to delete
            
        Returns:
            True if deleted successfully, False if not found
        """
        db_file = self.db.query(db.ComplaintFile).filter(db.ComplaintFile.id == file_id).first()
        
        if not db_file:
            return False
        
        try:
            self.db.delete(db_file)
            self.db.commit()
            logger.info(f"File deleted successfully: {file_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete file {file_id}: {e}")
            self.db.rollback()
            return False
    
    def get_file_metadata(self, file_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed file metadata.
        
        Args:
            file_id: ID of the file
            
        Returns:
            Dictionary with file metadata or None if not found
        """
        db_file = self.db.query(db.ComplaintFile).filter(db.ComplaintFile.id == file_id).first()
        
        if not db_file:
            return None
        
        metadata = {
            "id": db_file.id,
            "complaint_id": db_file.complaint_id,
            "filename": db_file.filename,
            "original_filename": db_file.original_filename,
            "file_type": db_file.file_type,
            "file_size": db_file.file_size,
            "storage_url": db_file.storage_url,
            "thumbnail_url": db_file.thumbnail_url,
            "created_at": db_file.created_at.isoformat() if db_file.created_at else None
        }
        
        return metadata
    
    def validate_file_types(self, files: List[UploadFile]) -> Dict[str, List[str]]:
        """
        Validate file types without processing them.
        
        Args:
            files: List of FastAPI UploadFile objects
            
        Returns:
            Dictionary with 'valid' and 'invalid' file lists
        """
        from storage import ALL_ALLOWED_TYPES
        
        valid_files = []
        invalid_files = []
        
        for file in files:
            if file.content_type in ALL_ALLOWED_TYPES:
                valid_files.append(file.filename)
            else:
                invalid_files.append(file.filename)
        
        return {
            "valid": valid_files,
            "invalid": invalid_files
        }