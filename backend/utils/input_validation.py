"""
Input validation and sanitization utilities.
"""

import re
import html
import urllib.parse
from typing import Any, Dict, List, Optional, Union
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pydantic import BaseModel, ValidationError, validator
from fastapi import HTTPException, status


class InputSanitizer:
    """
    Utility class for sanitizing various types of input data.
    """
    
    @staticmethod
    def sanitize_string(value: str, max_length: Optional[int] = None, allow_html: bool = False) -> str:
        """
        Sanitize string input.
        
        Args:
            value: Input string
            max_length: Maximum allowed length
            allow_html: Whether to allow HTML tags
            
        Returns:
            Sanitized string
        """
        if not isinstance(value, str):
            value = str(value)
        
        # Remove null bytes
        value = value.replace('\x00', '')
        
        # Normalize whitespace
        value = re.sub(r'\s+', ' ', value).strip()
        
        # Handle HTML
        if not allow_html:
            # Escape HTML entities
            value = html.escape(value)
        else:
            # Allow basic HTML but escape dangerous tags
            dangerous_tags = ['script', 'iframe', 'object', 'embed', 'form', 'input']
            for tag in dangerous_tags:
                value = re.sub(f'<{tag}[^>]*>.*?</{tag}>', '', value, flags=re.IGNORECASE | re.DOTALL)
                value = re.sub(f'<{tag}[^>]*/?>', '', value, flags=re.IGNORECASE)
        
        # Truncate if necessary
        if max_length and len(value) > max_length:
            value = value[:max_length]
        
        return value
    
    @staticmethod
    def sanitize_email(email: str) -> str:
        """
        Sanitize email address.
        
        Args:
            email: Email address
            
        Returns:
            Sanitized email
        """
        if not isinstance(email, str):
            raise ValueError("Email must be a string")
        
        # Basic sanitization
        email = email.strip().lower()
        
        # Remove dangerous characters
        email = re.sub(r'[<>"\'\x00]', '', email)
        
        # Basic email format validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            raise ValueError("Invalid email format")
        
        return email
    
    @staticmethod
    def sanitize_phone(phone: str) -> str:
        """
        Sanitize phone number.
        
        Args:
            phone: Phone number
            
        Returns:
            Sanitized phone number
        """
        if not isinstance(phone, str):
            phone = str(phone)
        
        # Remove all non-digit characters except + and -
        phone = re.sub(r'[^\d+\-\s\(\)]', '', phone)
        
        # Normalize spacing
        phone = re.sub(r'\s+', ' ', phone).strip()
        
        return phone
    
    @staticmethod
    def sanitize_coordinates(latitude: float, longitude: float) -> tuple[float, float]:
        """
        Sanitize GPS coordinates.
        
        Args:
            latitude: Latitude value
            longitude: Longitude value
            
        Returns:
            Tuple of sanitized coordinates
        """
        try:
            lat = float(latitude)
            lon = float(longitude)
        except (ValueError, TypeError):
            raise ValueError("Coordinates must be numeric")
        
        # Validate ranges
        if not (-90 <= lat <= 90):
            raise ValueError("Latitude must be between -90 and 90")
        
        if not (-180 <= lon <= 180):
            raise ValueError("Longitude must be between -180 and 180")
        
        # Round to reasonable precision (about 1 meter)
        lat = round(lat, 6)
        lon = round(lon, 6)
        
        return lat, lon
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize filename for safe storage.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        if not isinstance(filename, str):
            filename = str(filename)
        
        # Remove path components
        filename = filename.split('/')[-1].split('\\')[-1]
        
        # Remove dangerous characters
        filename = re.sub(r'[<>:"|?*\x00]', '_', filename)
        
        # Remove leading/trailing dots and spaces
        filename = filename.strip('. ')
        
        # Ensure filename is not empty
        if not filename:
            filename = 'unnamed_file'
        
        # Limit length
        if len(filename) > 255:
            name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
            max_name_length = 255 - len(ext) - 1 if ext else 255
            filename = name[:max_name_length] + ('.' + ext if ext else '')
        
        return filename
    
    @staticmethod
    def sanitize_url(url: str) -> str:
        """
        Sanitize URL input.
        
        Args:
            url: URL string
            
        Returns:
            Sanitized URL
        """
        if not isinstance(url, str):
            url = str(url)
        
        # Basic sanitization
        url = url.strip()
        
        # Remove dangerous protocols
        dangerous_protocols = ['javascript:', 'data:', 'vbscript:', 'file:']
        for protocol in dangerous_protocols:
            if url.lower().startswith(protocol):
                raise ValueError(f"Dangerous protocol detected: {protocol}")
        
        # Ensure URL has a protocol
        if not re.match(r'^https?://', url, re.IGNORECASE):
            if url.startswith('//'):
                url = 'https:' + url
            elif not url.startswith('http'):
                url = 'https://' + url
        
        # Parse and reconstruct URL to normalize it
        try:
            parsed = urllib.parse.urlparse(url)
            # Reconstruct with safe components
            safe_url = urllib.parse.urlunparse((
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                parsed.path,
                parsed.params,
                parsed.query,
                ''  # Remove fragment for security
            ))
            return safe_url
        except Exception:
            raise ValueError("Invalid URL format")


class InputValidator:
    """
    Utility class for validating input data.
    """
    
    @staticmethod
    def validate_string_length(value: str, min_length: int = 0, max_length: int = None) -> bool:
        """Validate string length."""
        if not isinstance(value, str):
            return False
        
        length = len(value)
        if length < min_length:
            return False
        
        if max_length is not None and length > max_length:
            return False
        
        return True
    
    @staticmethod
    def validate_email_format(email: str) -> bool:
        """Validate email format."""
        if not isinstance(email, str):
            return False
        
        # RFC 5322 compliant email regex (simplified)
        pattern = r'^[a-zA-Z0-9.!#$%&\'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def validate_phone_format(phone: str) -> bool:
        """Validate phone number format."""
        if not isinstance(phone, str):
            return False
        
        # Remove all non-digit characters
        digits_only = re.sub(r'\D', '', phone)
        
        # Check if it has reasonable length (7-15 digits)
        return 7 <= len(digits_only) <= 15
    
    @staticmethod
    def validate_coordinates(latitude: float, longitude: float) -> bool:
        """Validate GPS coordinates."""
        try:
            lat = float(latitude)
            lon = float(longitude)
            return -90 <= lat <= 90 and -180 <= lon <= 180
        except (ValueError, TypeError):
            return False
    
    @staticmethod
    def validate_file_extension(filename: str, allowed_extensions: set) -> bool:
        """Validate file extension."""
        if not isinstance(filename, str):
            return False
        
        ext = filename.lower().split('.')[-1] if '.' in filename else ''
        return f'.{ext}' in allowed_extensions
    
    @staticmethod
    def validate_mime_type(mime_type: str, allowed_types: set) -> bool:
        """Validate MIME type."""
        if not isinstance(mime_type, str):
            return False
        
        return mime_type.lower() in allowed_types
    
    @staticmethod
    def validate_enum_value(value: str, allowed_values: set) -> bool:
        """Validate enum value."""
        if not isinstance(value, str):
            return False
        
        return value in allowed_values
    
    @staticmethod
    def validate_date_range(date_value: datetime, min_date: datetime = None, max_date: datetime = None) -> bool:
        """Validate date is within range."""
        if not isinstance(date_value, datetime):
            return False
        
        if min_date and date_value < min_date:
            return False
        
        if max_date and date_value > max_date:
            return False
        
        return True
    
    @staticmethod
    def validate_numeric_range(value: Union[int, float], min_value: Union[int, float] = None, max_value: Union[int, float] = None) -> bool:
        """Validate numeric value is within range."""
        try:
            num_value = float(value)
        except (ValueError, TypeError):
            return False
        
        if min_value is not None and num_value < min_value:
            return False
        
        if max_value is not None and num_value > max_value:
            return False
        
        return True


class SecureInputValidator(BaseModel):
    """
    Pydantic model for secure input validation with built-in sanitization.
    """
    
    @validator('*', pre=True)
    def sanitize_strings(cls, v):
        """Automatically sanitize string inputs."""
        if isinstance(v, str):
            return InputSanitizer.sanitize_string(v)
        return v


def validate_complaint_input(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and sanitize complaint input data.
    
    Args:
        data: Raw input data
        
    Returns:
        Validated and sanitized data
        
    Raises:
        HTTPException: If validation fails
    """
    errors = []
    sanitized_data = {}
    
    # Validate and sanitize title
    if 'title' in data:
        title = data['title']
        if not isinstance(title, str) or not title.strip():
            errors.append({"field": "title", "message": "Title is required", "code": "REQUIRED"})
        elif len(title.strip()) > 255:
            errors.append({"field": "title", "message": "Title too long (max 255 characters)", "code": "TOO_LONG"})
        else:
            sanitized_data['title'] = InputSanitizer.sanitize_string(title, max_length=255)
    
    # Validate and sanitize description
    if 'description' in data:
        description = data['description']
        if description is not None:
            if not isinstance(description, str):
                errors.append({"field": "description", "message": "Description must be a string", "code": "INVALID_TYPE"})
            elif len(description) > 2000:
                errors.append({"field": "description", "message": "Description too long (max 2000 characters)", "code": "TOO_LONG"})
            else:
                sanitized_data['description'] = InputSanitizer.sanitize_string(description, max_length=2000)
    
    # Validate category
    if 'category' in data:
        category = data['category']
        allowed_categories = {'Roads', 'Garbage', 'Traffic Signals', 'Street Lights', 'Water Issues', 'Parks', 'Noise', 'Other'}
        if not isinstance(category, str) or category not in allowed_categories:
            errors.append({"field": "category", "message": f"Invalid category. Allowed: {', '.join(allowed_categories)}", "code": "INVALID_ENUM"})
        else:
            sanitized_data['category'] = category
    
    # Validate coordinates
    if 'latitude' in data and 'longitude' in data:
        try:
            lat, lon = InputSanitizer.sanitize_coordinates(data['latitude'], data['longitude'])
            sanitized_data['latitude'] = lat
            sanitized_data['longitude'] = lon
        except ValueError as e:
            errors.append({"field": "coordinates", "message": str(e), "code": "INVALID_COORDINATES"})
    
    # Validate address
    if 'address' in data:
        address = data['address']
        if address is not None:
            if not isinstance(address, str):
                errors.append({"field": "address", "message": "Address must be a string", "code": "INVALID_TYPE"})
            elif len(address) > 500:
                errors.append({"field": "address", "message": "Address too long (max 500 characters)", "code": "TOO_LONG"})
            else:
                sanitized_data['address'] = InputSanitizer.sanitize_string(address, max_length=500)
    
    # Validate landmark
    if 'landmark' in data:
        landmark = data['landmark']
        if landmark is not None:
            if not isinstance(landmark, str):
                errors.append({"field": "landmark", "message": "Landmark must be a string", "code": "INVALID_TYPE"})
            elif len(landmark) > 255:
                errors.append({"field": "landmark", "message": "Landmark too long (max 255 characters)", "code": "TOO_LONG"})
            else:
                sanitized_data['landmark'] = InputSanitizer.sanitize_string(landmark, max_length=255)
    
    # Validate priority
    if 'priority' in data:
        priority = data['priority']
        allowed_priorities = {'low', 'medium', 'high', 'urgent'}
        if not isinstance(priority, str) or priority not in allowed_priorities:
            errors.append({"field": "priority", "message": f"Invalid priority. Allowed: {', '.join(allowed_priorities)}", "code": "INVALID_ENUM"})
        else:
            sanitized_data['priority'] = priority
    
    if errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "Validation Error",
                "message": "Input validation failed",
                "details": errors
            }
        )
    
    return sanitized_data


def validate_user_input(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and sanitize user input data.
    
    Args:
        data: Raw input data
        
    Returns:
        Validated and sanitized data
        
    Raises:
        HTTPException: If validation fails
    """
    errors = []
    sanitized_data = {}
    
    # Validate email
    if 'email' in data:
        try:
            sanitized_data['email'] = InputSanitizer.sanitize_email(data['email'])
        except ValueError as e:
            errors.append({"field": "email", "message": str(e), "code": "INVALID_EMAIL"})
    
    # Validate name
    if 'name' in data:
        name = data['name']
        if name is not None:
            if not isinstance(name, str):
                errors.append({"field": "name", "message": "Name must be a string", "code": "INVALID_TYPE"})
            elif len(name.strip()) > 255:
                errors.append({"field": "name", "message": "Name too long (max 255 characters)", "code": "TOO_LONG"})
            else:
                sanitized_data['name'] = InputSanitizer.sanitize_string(name, max_length=255)
    
    # Validate phone
    if 'phone' in data:
        phone = data['phone']
        if phone is not None:
            if not isinstance(phone, str):
                errors.append({"field": "phone", "message": "Phone must be a string", "code": "INVALID_TYPE"})
            elif not InputValidator.validate_phone_format(phone):
                errors.append({"field": "phone", "message": "Invalid phone number format", "code": "INVALID_PHONE"})
            else:
                sanitized_data['phone'] = InputSanitizer.sanitize_phone(phone)
    
    # Validate password
    if 'password' in data:
        password = data['password']
        if not isinstance(password, str):
            errors.append({"field": "password", "message": "Password must be a string", "code": "INVALID_TYPE"})
        elif len(password) < 8:
            errors.append({"field": "password", "message": "Password must be at least 8 characters", "code": "TOO_SHORT"})
        elif len(password) > 128:
            errors.append({"field": "password", "message": "Password too long (max 128 characters)", "code": "TOO_LONG"})
        else:
            # Don't sanitize passwords, just validate
            sanitized_data['password'] = password
    
    if errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "Validation Error",
                "message": "Input validation failed",
                "details": errors
            }
        )
    
    return sanitized_data