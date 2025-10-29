import os
import uuid
import hashlib
import mimetypes
from io import BufferedReader, BytesIO
from typing import Dict, List, Optional, Tuple, Union
from pathlib import Path
import boto3
from botocore.exceptions import NoCredentialsError
from PIL import Image, ImageOps
from PIL.ExifTags import TAGS
import logging

logger = logging.getLogger(__name__)

try:
    import magic
    MAGIC_AVAILABLE = True
except ImportError:
    MAGIC_AVAILABLE = False
    logger.warning("python-magic not available, falling back to mimetypes module")

# Configuration
S3_BUCKET = os.getenv("S3_BUCKET_NAME")
S3_REGION = os.getenv("S3_REGION")
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", 10 * 1024 * 1024))  # 10MB default
THUMBNAIL_SIZE = (300, 300)

# Supported file types
ALLOWED_IMAGE_TYPES = {
    'image/jpeg': ['.jpg', '.jpeg'],
    'image/png': ['.png'],
    'image/gif': ['.gif'],
    'image/webp': ['.webp']
}

ALLOWED_VIDEO_TYPES = {
    'video/mp4': ['.mp4'],
    'video/quicktime': ['.mov'],
    'video/x-msvideo': ['.avi'],
    'video/webm': ['.webm']
}

ALLOWED_DOCUMENT_TYPES = {
    'application/pdf': ['.pdf'],
    'text/plain': ['.txt'],
    'application/msword': ['.doc'],
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx']
}

ALL_ALLOWED_TYPES = {**ALLOWED_IMAGE_TYPES, **ALLOWED_VIDEO_TYPES, **ALLOWED_DOCUMENT_TYPES}

# Directory setup
UPLOADS_DIR = os.path.join(os.path.dirname(__file__), "uploads")
THUMBNAILS_DIR = os.path.join(UPLOADS_DIR, "thumbnails")

for directory in [UPLOADS_DIR, THUMBNAILS_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)


class FileValidationError(Exception):
    """Custom exception for file validation errors."""
    pass


class FileMetadata:
    """Class to hold file metadata information."""
    
    def __init__(self):
        self.filename: str = ""
        self.original_filename: str = ""
        self.file_type: str = ""
        self.file_size: int = 0
        self.mime_type: str = ""
        self.file_hash: str = ""
        self.dimensions: Optional[Tuple[int, int]] = None
        self.duration: Optional[float] = None
        self.exif_data: Optional[Dict] = None
        self.is_safe: bool = True
        self.scan_results: Dict = {}


def generate_unique_filename(original_filename: str) -> str:
    """Generate a unique filename while preserving the extension."""
    file_extension = Path(original_filename).suffix.lower()
    unique_id = str(uuid.uuid4())
    return f"{unique_id}{file_extension}"


def calculate_file_hash(file_content: bytes) -> str:
    """Calculate SHA-256 hash of file content."""
    return hashlib.sha256(file_content).hexdigest()


def detect_file_type(file_content: bytes, filename: str) -> Tuple[str, str]:
    """Detect file type using python-magic and filename extension."""
    mime_type = None
    
    if MAGIC_AVAILABLE:
        try:
            # Use python-magic for accurate MIME type detection
            mime_type = magic.from_buffer(file_content, mime=True)
        except Exception as e:
            logger.warning(f"Failed to detect MIME type with magic: {e}")
    
    if not mime_type:
        # Fallback to mimetypes module
        mime_type, _ = mimetypes.guess_type(filename)
        if not mime_type:
            # Additional fallback based on file extension
            file_extension = Path(filename).suffix.lower()
            extension_to_mime = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.gif': 'image/gif',
                '.webp': 'image/webp',
                '.mp4': 'video/mp4',
                '.mov': 'video/quicktime',
                '.avi': 'video/x-msvideo',
                '.webm': 'video/webm',
                '.pdf': 'application/pdf',
                '.txt': 'text/plain',
                '.doc': 'application/msword',
                '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            }
            mime_type = extension_to_mime.get(file_extension, "application/octet-stream")
    
    file_extension = Path(filename).suffix.lower()
    return mime_type, file_extension


def validate_file_type(mime_type: str, file_extension: str) -> bool:
    """Validate if the file type is allowed."""
    if mime_type not in ALL_ALLOWED_TYPES:
        return False
    
    allowed_extensions = ALL_ALLOWED_TYPES[mime_type]
    return file_extension in allowed_extensions


def validate_file_size(file_size: int) -> bool:
    """Validate if the file size is within limits."""
    return file_size <= MAX_FILE_SIZE


def scan_file_for_malware(file_content: bytes, filename: str) -> Dict:
    """
    Basic file security scanning.
    In production, this should integrate with a proper antivirus service.
    """
    scan_results = {
        "scanned": True,
        "threats_found": [],
        "is_safe": True,
        "scan_engine": "basic"
    }
    
    # Basic checks for suspicious patterns
    suspicious_patterns = [
        b'<script',
        b'javascript:',
        b'vbscript:',
        b'onload=',
        b'onerror=',
        b'<?php',
        b'<%',
        b'exec(',
        b'system(',
        b'shell_exec('
    ]
    
    file_lower = file_content.lower()
    for pattern in suspicious_patterns:
        if pattern in file_lower:
            scan_results["threats_found"].append(f"Suspicious pattern detected: {pattern.decode('utf-8', errors='ignore')}")
            scan_results["is_safe"] = False
    
    # Check for executable file signatures
    executable_signatures = [
        b'\x4d\x5a',  # PE executable
        b'\x7f\x45\x4c\x46',  # ELF executable
        b'\xfe\xed\xfa',  # Mach-O executable
    ]
    
    for signature in executable_signatures:
        if file_content.startswith(signature):
            scan_results["threats_found"].append("Executable file detected")
            scan_results["is_safe"] = False
            break
    
    return scan_results


def extract_image_metadata(file_content: bytes) -> Dict:
    """Extract metadata from image files."""
    metadata = {}
    
    try:
        with Image.open(BytesIO(file_content)) as img:
            # Basic image info
            metadata["dimensions"] = img.size
            metadata["format"] = img.format
            metadata["mode"] = img.mode
            
            # Extract EXIF data if available
            if hasattr(img, '_getexif') and img._getexif() is not None:
                exif_data = {}
                for tag_id, value in img._getexif().items():
                    tag = TAGS.get(tag_id, tag_id)
                    exif_data[tag] = str(value)  # Convert to string for JSON serialization
                metadata["exif"] = exif_data
                
    except Exception as e:
        logger.warning(f"Failed to extract image metadata: {e}")
        metadata["error"] = str(e)
    
    return metadata


def generate_thumbnail(file_content: bytes, mime_type: str) -> Optional[bytes]:
    """Generate thumbnail for image files."""
    if mime_type not in ALLOWED_IMAGE_TYPES:
        return None
    
    try:
        with Image.open(BytesIO(file_content)) as img:
            # Convert to RGB if necessary (for PNG with transparency, etc.)
            if img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background
            
            # Auto-orient based on EXIF data
            img = ImageOps.exif_transpose(img)
            
            # Generate thumbnail
            img.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
            
            # Save to bytes
            thumbnail_buffer = BytesIO()
            img.save(thumbnail_buffer, format='JPEG', quality=85, optimize=True)
            return thumbnail_buffer.getvalue()
            
    except Exception as e:
        logger.error(f"Failed to generate thumbnail: {e}")
        return None


def save_file_to_storage(file_content: bytes, filename: str, is_thumbnail: bool = False) -> str:
    """Save file to either S3 or local storage."""
    storage_path = f"thumbnails/{filename}" if is_thumbnail else filename
    
    if S3_BUCKET and os.getenv("AWS_ACCESS_KEY_ID") and os.getenv("AWS_SECRET_ACCESS_KEY"):
        s3 = boto3.client("s3", region_name=S3_REGION)
        try:
            s3.put_object(
                Bucket=S3_BUCKET,
                Key=storage_path,
                Body=file_content,
                ACL="public-read"
            )
            
            if S3_REGION:
                url = f"https://{S3_BUCKET}.s3.{S3_REGION}.amazonaws.com/{storage_path}"
            else:
                url = f"https://{S3_BUCKET}.s3.amazonaws.com/{storage_path}"
            return url
        except NoCredentialsError:
            logger.warning("AWS credentials not found, falling back to local storage")
        except Exception as e:
            logger.error(f"Failed to upload to S3: {e}")
    
    # Fallback to local storage
    local_dir = THUMBNAILS_DIR if is_thumbnail else UPLOADS_DIR
    local_path = os.path.join(local_dir, filename)
    
    with open(local_path, "wb") as f:
        f.write(file_content)
    
    return f"/uploads/{storage_path}"


def process_file_upload(file_obj: Union[BufferedReader, BytesIO], original_filename: str) -> FileMetadata:
    """
    Process a file upload with validation, metadata extraction, and storage.
    
    Args:
        file_obj: File object to process
        original_filename: Original filename from upload
        
    Returns:
        FileMetadata object with all file information
        
    Raises:
        FileValidationError: If file validation fails
    """
    # Reset file pointer
    try:
        file_obj.seek(0)
    except Exception:
        pass
    
    # Read file content
    file_content = file_obj.read()
    file_size = len(file_content)
    
    # Initialize metadata
    metadata = FileMetadata()
    metadata.original_filename = original_filename
    metadata.file_size = file_size
    
    # Validate file size
    if not validate_file_size(file_size):
        raise FileValidationError(f"File size {file_size} exceeds maximum allowed size {MAX_FILE_SIZE}")
    
    # Detect file type
    mime_type, file_extension = detect_file_type(file_content, original_filename)
    metadata.mime_type = mime_type
    metadata.file_type = file_extension
    
    # Validate file type
    if not validate_file_type(mime_type, file_extension):
        raise FileValidationError(f"File type {mime_type} ({file_extension}) is not allowed")
    
    # Generate unique filename
    unique_filename = generate_unique_filename(original_filename)
    metadata.filename = unique_filename
    
    # Calculate file hash
    metadata.file_hash = calculate_file_hash(file_content)
    
    # Security scanning
    scan_results = scan_file_for_malware(file_content, original_filename)
    metadata.scan_results = scan_results
    metadata.is_safe = scan_results["is_safe"]
    
    if not metadata.is_safe:
        raise FileValidationError(f"File failed security scan: {', '.join(scan_results['threats_found'])}")
    
    # Extract metadata for images
    if mime_type in ALLOWED_IMAGE_TYPES:
        image_metadata = extract_image_metadata(file_content)
        if "dimensions" in image_metadata:
            metadata.dimensions = image_metadata["dimensions"]
        if "exif" in image_metadata:
            metadata.exif_data = image_metadata["exif"]
    
    # Save main file
    storage_url = save_file_to_storage(file_content, unique_filename)
    
    # Generate and save thumbnail for images
    thumbnail_url = None
    if mime_type in ALLOWED_IMAGE_TYPES:
        thumbnail_content = generate_thumbnail(file_content, mime_type)
        if thumbnail_content:
            thumbnail_filename = f"thumb_{unique_filename}"
            thumbnail_url = save_file_to_storage(thumbnail_content, thumbnail_filename, is_thumbnail=True)
    
    return metadata, storage_url, thumbnail_url


# Legacy function for backward compatibility
def save_file(file_obj: BufferedReader, filename: str) -> str:
    """
    Legacy function for backward compatibility.
    Use process_file_upload for new implementations.
    """
    try:
        metadata, storage_url, _ = process_file_upload(file_obj, filename)
        return storage_url
    except FileValidationError as e:
        logger.error(f"File validation failed: {e}")
        raise
    except Exception as e:
        logger.error(f"File processing failed: {e}")
        raise
