"""
File security utilities for upload validation and scanning.
"""

import os
import hashlib
import mimetypes
from typing import List, Dict, Optional, Tuple, Set
from pathlib import Path
from PIL import Image
import tempfile
import subprocess
import re

from fastapi import UploadFile, HTTPException, status

# Try to import python-magic, fall back to mimetypes if not available
try:
    import magic
    MAGIC_AVAILABLE = True
except ImportError:
    MAGIC_AVAILABLE = False
    print("python-magic not available, falling back to mimetypes module")


class FileSecurityScanner:
    """
    Comprehensive file security scanner for uploaded files.
    
    Features:
    - File type validation
    - Malware signature detection
    - Image metadata sanitization
    - File size limits
    - Filename sanitization
    - Content validation
    """
    
    def __init__(self):
        # Allowed file types and their MIME types
        self.allowed_types = {
            'image': {
                'extensions': {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'},
                'mime_types': {
                    'image/jpeg', 'image/png', 'image/gif', 
                    'image/bmp', 'image/webp'
                },
                'max_size': 10 * 1024 * 1024,  # 10MB
                'max_dimensions': (4096, 4096)
            },
            'video': {
                'extensions': {'.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm'},
                'mime_types': {
                    'video/mp4', 'video/avi', 'video/quicktime',
                    'video/x-ms-wmv', 'video/x-flv', 'video/webm'
                },
                'max_size': 100 * 1024 * 1024,  # 100MB
                'max_duration': 300  # 5 minutes
            }
        }
        
        # Dangerous file extensions to always reject
        self.dangerous_extensions = {
            '.exe', '.bat', '.cmd', '.com', '.pif', '.scr', '.vbs', '.js',
            '.jar', '.app', '.deb', '.pkg', '.dmg', '.iso', '.msi', '.dll',
            '.so', '.dylib', '.php', '.asp', '.jsp', '.py', '.rb', '.pl',
            '.sh', '.ps1', '.psm1', '.psd1'
        }
        
        # Known malware signatures (simplified examples)
        self.malware_signatures = [
            b'EICAR-STANDARD-ANTIVIRUS-TEST-FILE',  # EICAR test file
            b'\x4d\x5a\x90\x00',  # PE executable header
            b'\x7f\x45\x4c\x46',  # ELF executable header
            b'\xfe\xed\xfa\xce',  # Mach-O executable header
            b'\xfe\xed\xfa\xcf',  # Mach-O 64-bit executable header
        ]
        
        # Suspicious patterns in filenames
        self.suspicious_filename_patterns = [
            r'\.\./',  # Path traversal
            r'[<>:"|?*]',  # Invalid filename characters
            r'^\.',  # Hidden files
            r'(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)',  # Windows reserved names
        ]
        
        self.compiled_filename_patterns = [
            re.compile(pattern, re.IGNORECASE) 
            for pattern in self.suspicious_filename_patterns
        ]
    
    def validate_filename(self, filename: str) -> Tuple[bool, List[str]]:
        """
        Validate and sanitize filename.
        
        Args:
            filename: Original filename
            
        Returns:
            (is_valid, list_of_issues)
        """
        issues = []
        
        if not filename:
            issues.append("Filename cannot be empty")
            return False, issues
        
        # Check for suspicious patterns
        for pattern in self.compiled_filename_patterns:
            if pattern.search(filename):
                issues.append(f"Filename contains suspicious pattern: {pattern.pattern}")
        
        # Check filename length
        if len(filename) > 255:
            issues.append("Filename too long (max 255 characters)")
        
        # Check for null bytes
        if '\x00' in filename:
            issues.append("Filename contains null bytes")
        
        # Check extension
        file_ext = Path(filename).suffix.lower()
        if file_ext in self.dangerous_extensions:
            issues.append(f"Dangerous file extension: {file_ext}")
        
        return len(issues) == 0, issues
    
    def sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename by removing dangerous characters.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove path components
        filename = os.path.basename(filename)
        
        # Remove null bytes
        filename = filename.replace('\x00', '')
        
        # Replace dangerous characters
        filename = re.sub(r'[<>:"|?*]', '_', filename)
        
        # Remove leading dots
        filename = filename.lstrip('.')
        
        # Ensure filename is not empty
        if not filename:
            filename = 'unnamed_file'
        
        # Limit length
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            max_name_length = 255 - len(ext)
            filename = name[:max_name_length] + ext
        
        return filename
    
    def detect_file_type(self, file_content: bytes, filename: str) -> Tuple[str, str]:
        """
        Detect actual file type from content and filename.
        
        Args:
            file_content: File content bytes
            filename: Original filename
            
        Returns:
            (detected_type, mime_type)
        """
        mime_type = None
        
        # Use python-magic to detect MIME type from content if available
        if MAGIC_AVAILABLE:
            try:
                mime_type = magic.from_buffer(file_content, mime=True)
            except Exception as e:
                print(f"Magic detection failed: {e}")
                mime_type = None
        
        # Fallback to filename-based detection
        if not mime_type:
            mime_type, _ = mimetypes.guess_type(filename)
            if not mime_type:
                mime_type = 'application/octet-stream'
        
        # Determine file category
        if mime_type.startswith('image/'):
            return 'image', mime_type
        elif mime_type.startswith('video/'):
            return 'video', mime_type
        else:
            return 'unknown', mime_type
    
    def validate_file_type(self, file_type: str, mime_type: str, filename: str) -> Tuple[bool, List[str]]:
        """
        Validate file type against allowed types.
        
        Args:
            file_type: Detected file type category
            mime_type: Detected MIME type
            filename: Original filename
            
        Returns:
            (is_valid, list_of_issues)
        """
        issues = []
        
        if file_type not in self.allowed_types:
            issues.append(f"File type '{file_type}' is not allowed")
            return False, issues
        
        allowed_config = self.allowed_types[file_type]
        
        # Check MIME type
        if mime_type not in allowed_config['mime_types']:
            issues.append(f"MIME type '{mime_type}' is not allowed for {file_type} files")
        
        # Check file extension
        file_ext = Path(filename).suffix.lower()
        if file_ext not in allowed_config['extensions']:
            issues.append(f"File extension '{file_ext}' is not allowed for {file_type} files")
        
        return len(issues) == 0, issues
    
    def scan_for_malware(self, file_content: bytes) -> Tuple[bool, List[str]]:
        """
        Scan file content for malware signatures.
        
        Args:
            file_content: File content bytes
            
        Returns:
            (is_clean, list_of_threats)
        """
        threats = []
        
        # Check for known malware signatures
        for signature in self.malware_signatures:
            if signature in file_content:
                threats.append(f"Malware signature detected: {signature.hex()}")
        
        # Check for suspicious patterns in content
        if b'<script' in file_content.lower():
            threats.append("Suspicious script content detected")
        
        if b'javascript:' in file_content.lower():
            threats.append("JavaScript URL detected")
        
        # Check for embedded executables in images
        if file_content.startswith(b'\xff\xd8\xff'):  # JPEG header
            # Look for PE header within JPEG
            if b'\x4d\x5a' in file_content[100:]:  # Skip JPEG header area
                threats.append("Embedded executable detected in image")
        
        return len(threats) == 0, threats
    
    def validate_image(self, file_content: bytes) -> Tuple[bool, List[str]]:
        """
        Validate image file and check dimensions.
        
        Args:
            file_content: Image file content
            
        Returns:
            (is_valid, list_of_issues)
        """
        issues = []
        
        try:
            # Create temporary file for PIL
            with tempfile.NamedTemporaryFile() as temp_file:
                temp_file.write(file_content)
                temp_file.flush()
                
                # Open with PIL
                with Image.open(temp_file.name) as img:
                    width, height = img.size
                    
                    # Check dimensions
                    max_width, max_height = self.allowed_types['image']['max_dimensions']
                    if width > max_width or height > max_height:
                        issues.append(f"Image dimensions {width}x{height} exceed maximum {max_width}x{max_height}")
                    
                    # Check for suspicious metadata
                    if hasattr(img, '_getexif') and img._getexif():
                        exif = img._getexif()
                        # Check for suspicious EXIF data
                        for tag_id, value in exif.items():
                            if isinstance(value, str) and len(value) > 1000:
                                issues.append("Suspicious EXIF data detected")
                                break
        
        except Exception as e:
            issues.append(f"Invalid image file: {str(e)}")
        
        return len(issues) == 0, issues
    
    def validate_file_size(self, file_size: int, file_type: str) -> Tuple[bool, List[str]]:
        """
        Validate file size against limits.
        
        Args:
            file_size: File size in bytes
            file_type: File type category
            
        Returns:
            (is_valid, list_of_issues)
        """
        issues = []
        
        if file_type in self.allowed_types:
            max_size = self.allowed_types[file_type]['max_size']
            if file_size > max_size:
                issues.append(f"File size {file_size} bytes exceeds maximum {max_size} bytes for {file_type} files")
        
        return len(issues) == 0, issues
    
    def comprehensive_scan(self, upload_file: UploadFile) -> Dict[str, any]:
        """
        Perform comprehensive security scan on uploaded file.
        
        Args:
            upload_file: FastAPI UploadFile object
            
        Returns:
            Dictionary with scan results
        """
        results = {
            'is_safe': True,
            'issues': [],
            'warnings': [],
            'file_info': {
                'original_filename': upload_file.filename,
                'sanitized_filename': '',
                'detected_type': '',
                'mime_type': '',
                'file_size': 0
            }
        }
        
        try:
            # Read file content
            file_content = upload_file.file.read()
            upload_file.file.seek(0)  # Reset file pointer
            
            results['file_info']['file_size'] = len(file_content)
            
            # Validate filename
            filename_valid, filename_issues = self.validate_filename(upload_file.filename)
            if not filename_valid:
                results['issues'].extend(filename_issues)
                results['is_safe'] = False
            
            # Sanitize filename
            results['file_info']['sanitized_filename'] = self.sanitize_filename(upload_file.filename)
            
            # Detect file type
            file_type, mime_type = self.detect_file_type(file_content, upload_file.filename)
            results['file_info']['detected_type'] = file_type
            results['file_info']['mime_type'] = mime_type
            
            # Validate file type
            type_valid, type_issues = self.validate_file_type(file_type, mime_type, upload_file.filename)
            if not type_valid:
                results['issues'].extend(type_issues)
                results['is_safe'] = False
            
            # Validate file size
            size_valid, size_issues = self.validate_file_size(len(file_content), file_type)
            if not size_valid:
                results['issues'].extend(size_issues)
                results['is_safe'] = False
            
            # Scan for malware
            malware_clean, malware_threats = self.scan_for_malware(file_content)
            if not malware_clean:
                results['issues'].extend(malware_threats)
                results['is_safe'] = False
            
            # Additional validation for images
            if file_type == 'image':
                image_valid, image_issues = self.validate_image(file_content)
                if not image_valid:
                    results['issues'].extend(image_issues)
                    results['is_safe'] = False
            
        except Exception as e:
            results['issues'].append(f"Error during file scan: {str(e)}")
            results['is_safe'] = False
        
        return results


# Convenience functions
def scan_uploaded_file(upload_file: UploadFile) -> Dict[str, any]:
    """
    Scan uploaded file for security issues.
    
    Args:
        upload_file: FastAPI UploadFile object
        
    Returns:
        Scan results dictionary
    """
    scanner = FileSecurityScanner()
    return scanner.comprehensive_scan(upload_file)


def validate_and_sanitize_filename(filename: str) -> str:
    """
    Validate and sanitize filename.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
        
    Raises:
        HTTPException: If filename is invalid
    """
    scanner = FileSecurityScanner()
    
    is_valid, issues = scanner.validate_filename(filename)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Invalid Filename",
                "message": "Filename contains security issues",
                "details": [
                    {"field": "filename", "message": issue, "code": "INVALID_FILENAME"}
                    for issue in issues
                ]
            }
        )
    
    return scanner.sanitize_filename(filename)


def require_safe_file(upload_file: UploadFile) -> Dict[str, any]:
    """
    Require uploaded file to be safe, raise exception if not.
    
    Args:
        upload_file: FastAPI UploadFile object
        
    Returns:
        File info if safe
        
    Raises:
        HTTPException: If file is not safe
    """
    scan_results = scan_uploaded_file(upload_file)
    
    if not scan_results['is_safe']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Unsafe File",
                "message": "File failed security scan",
                "details": [
                    {"field": "file", "message": issue, "code": "SECURITY_VIOLATION"}
                    for issue in scan_results['issues']
                ]
            }
        )
    
    return scan_results['file_info']