#!/usr/bin/env python3
"""
Input Validation Utilities
Centralized parameter validation for API endpoints
"""

import re
from flask import jsonify


def validate_calendar_id(calendar_id: str) -> tuple:
    """
    Validate Google Calendar ID format.
    
    Valid formats:
    - Email: example@gmail.com or id@group.calendar.google.com
    - ID: alphanumeric with @ and . characters
    
    Args:
        calendar_id: Calendar ID to validate
        
    Returns:
        (True, None) if valid
        (False, error_dict) if invalid
    """
    if not calendar_id or not isinstance(calendar_id, str):
        return False, {'error': 'calendar_id must be a non-empty string'}
    
    # Limit length to prevent buffer overflow attempts
    if len(calendar_id) > 255:
        return False, {'error': 'calendar_id is too long (max 255 characters)'}
    
    # Only allow safe characters for calendar IDs (alphanumeric, @, ., -, _)
    if not re.match(r'^[a-zA-Z0-9@._\-]+$', calendar_id):
        return False, {'error': 'calendar_id contains invalid characters'}
    
    return True, None


def validate_positive_int(value: int, param_name: str, min_val: int = 1, max_val: int = None) -> tuple:
    """
    Validate integer parameter is within acceptable range.
    
    Args:
        value: Value to validate
        param_name: Parameter name for error messages
        min_val: Minimum acceptable value (default 1)
        max_val: Maximum acceptable value (default None for no limit)
        
    Returns:
        (True, None) if valid
        (False, error_dict) if invalid
    """
    if not isinstance(value, int):
        return False, {'error': f'{param_name} must be an integer'}
    
    if value < min_val:
        return False, {'error': f'{param_name} must be >= {min_val}'}
    
    if max_val is not None and value > max_val:
        return False, {'error': f'{param_name} must be <= {max_val}'}
    
    return True, None


def validate_query_params(params: dict, schema: dict) -> tuple:
    """
    Validate multiple query parameters against a schema.
    
    Schema format:
    {
        'param_name': {
            'type': 'int' or 'str',
            'required': True/False,
            'min': int,      # Only for int type
            'max': int,      # Only for int type
            'max_len': int,  # Only for str type
            'pattern': regex  # Only for str type
        }
    }
    
    Args:
        params: Dictionary of parameters to validate
        schema: Validation schema
        
    Returns:
        (True, None) if all valid
        (False, error_dict) if any invalid
    """
    errors = []
    
    for param_name, param_schema in schema.items():
        param_type = param_schema.get('type', 'str')
        required = param_schema.get('required', False)
        value = params.get(param_name)
        
        # Check required
        if required and value is None:
            errors.append({'error': f'{param_name} is required'})
            continue
        
        if value is None:
            continue
        
        # Type validation
        if param_type == 'int':
            try:
                value = int(value)
            except (ValueError, TypeError):
                errors.append({'error': f'{param_name} must be an integer'})
                continue
            
            min_val = param_schema.get('min', 1)
            max_val = param_schema.get('max')
            
            if value < min_val:
                errors.append({'error': f'{param_name} must be >= {min_val}'})
            elif max_val is not None and value > max_val:
                errors.append({'error': f'{param_name} must be <= {max_val}'})
        
        elif param_type == 'str':
            max_len = param_schema.get('max_len')
            pattern = param_schema.get('pattern')
            
            if max_len and len(value) > max_len:
                errors.append({'error': f'{param_name} is too long (max {max_len} characters)'})
            
            if pattern and not re.match(pattern, value):
                errors.append({'error': f'{param_name} format is invalid'})
    
    if errors:
        return False, errors[0]
    
    return True, None
