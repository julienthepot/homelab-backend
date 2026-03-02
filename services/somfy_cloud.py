#!/usr/bin/env python3
"""
Somfy TaHoma Cloud API Service
Handles OAuth2 authentication and device control via Somfy Cloud API

API Documentation: https://developer.somfy.com/api/tahoma
"""

import urllib.request
import urllib.parse
import json
import time
from datetime import datetime, timedelta

try:
    from config import SOMFY_EMAIL, SOMFY_PASSWORD
except ImportError:
    SOMFY_EMAIL = None
    SOMFY_PASSWORD = None

# Somfy Cloud API endpoints
# Using Overkiz API (TaHoma uses Overkiz platform)
SOMFY_API_BASE = 'https://ha110-1.overkiz.com/enduser-mobileapi/enduserAPI'
SOMFY_LOGIN_URL = f'{SOMFY_API_BASE}/login'

# Token cache to avoid re-authentication on every request
_token_cache = {
    'access_token': None,
    'expires_at': 0,
    'cookie': None
}


def authenticate():
    """
    Authenticate with Somfy TaHoma Cloud API using login endpoint
    Returns access token (cookie) or None on failure
    
    Note: TaHoma uses Overkiz platform - authentication returns a session cookie
    """
    if not SOMFY_EMAIL or not SOMFY_PASSWORD:
        return None, "Somfy credentials not configured in config.py"
    
    # Check if cached token is still valid
    if _token_cache['cookie'] and time.time() < _token_cache['expires_at']:
        return _token_cache['cookie'], None
    
    # Authenticate with Somfy/Overkiz API
    auth_data = {
        'userId': SOMFY_EMAIL,
        'userPassword': SOMFY_PASSWORD
    }
    
    try:
        # Encode POST data as JSON
        data = json.dumps(auth_data).encode('utf-8')
        
        # Create request
        req = urllib.request.Request(
            SOMFY_LOGIN_URL,
            data=data,
            headers={
                'Content-Type': 'application/json',
                'User-Agent': 'Mozilla/5.0'
            },
            method='POST'
        )
        
        # Execute request
        with urllib.request.urlopen(req, timeout=10) as response:
            # Get session cookie from response
            cookie = response.headers.get('Set-Cookie')
            if not cookie:
                return None, "No session cookie received from Somfy"
            
            # Extract JSESSIONID cookie
            jsession = None
            for cookie_part in cookie.split(';'):
                if 'JSESSIONID' in cookie_part:
                    jsession = cookie_part.strip()
                    break
            
            if not jsession:
                return None, "JSESSIONID not found in response"
            
            # Cache token for 1 hour
            _token_cache['cookie'] = jsession
            _token_cache['expires_at'] = time.time() + 3600
            
            return jsession, None
            
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8') if e.fp else 'No details'
        return None, f"Authentication failed: {e.code} - {error_body}"
    except Exception as e:
        return None, f"Authentication error: {str(e)}"


def get_devices():
    """
    Retrieve all devices from Somfy TaHoma
    Returns list of devices with their ID, name, type, and state
    """
    cookie, error = authenticate()
    if error:
        return {'error': error}, 503
    
    try:
        # Request device list
        req = urllib.request.Request(
            f'{SOMFY_API_BASE}/setup/devices',
            headers={
                'Cookie': cookie,
                'User-Agent': 'Mozilla/5.0',
                'Content-Type': 'application/json'
            }
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            devices = json.loads(response.read().decode('utf-8'))
            
            # Filter and format devices (focus on shutters/blinds)
            formatted_devices = []
            for device in devices:
                device_type = device.get('definition', {}).get('widgetName', 'Unknown')
                
                # Only include controllable devices (shutters, blinds, awnings)
                if device_type in ['PositionableRollerShutter', 'PositionableExteriorBlind', 
                                    'RollerShutter', 'ExteriorBlind', 'Awning']:
                    
                    # Extract current position (0-100%)
                    states = device.get('states', [])
                    position = None
                    for state in states:
                        if state.get('name') == 'core:ClosureState':
                            position = state.get('value', 0)
                            break
                    
                    formatted_devices.append({
                        'id': device.get('deviceURL'),
                        'name': device.get('label', 'Unknown'),
                        'type': device_type,
                        'position': position,  # 0 = open, 100 = closed
                        'available': device.get('available', True)
                    })
            
            return {
                'devices': formatted_devices,
                'count': len(formatted_devices),
                'updated_at': datetime.now().isoformat()
            }, 200
            
    except urllib.error.HTTPError as e:
        return {'error': f'Failed to fetch devices: {e.code}'}, e.code
    except Exception as e:
        return {'error': f'Request failed: {str(e)}'}, 500


def execute_command(device_id, command, parameters=None):
    """
    Execute a command on a Somfy device
    
    Args:
        device_id: Device URL (from get_devices)
        command: Command name (e.g., 'open', 'close', 'stop', 'setPosition')
        parameters: Optional list of parameters (e.g., [50] for setPosition)
    
    Returns:
        (response_data, status_code)
    """
    cookie, error = authenticate()
    if error:
        return {'error': error}, 503
    
    # Map friendly command names to Somfy API commands
    command_map = {
        'open': 'open',
        'close': 'close',
        'stop': 'stop',
        'my': 'my',  # Preset position
        'setPosition': 'setClosure'
    }
    
    somfy_command = command_map.get(command, command)
    
    # Build command payload
    payload = {
        'label': f'Command from Home Dashboard - {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
        'actions': [{
            'deviceURL': device_id,
            'commands': [{
                'name': somfy_command,
                'parameters': parameters or []
            }]
        }]
    }
    
    try:
        # Send command
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            f'{SOMFY_API_BASE}/exec/apply',
            data=data,
            headers={
                'Cookie': cookie,
                'Content-Type': 'application/json',
                'User-Agent': 'Mozilla/5.0'
            },
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
            
            return {
                'success': True,
                'execution_id': result.get('execId'),
                'message': f'Command "{command}" sent successfully',
                'timestamp': datetime.now().isoformat()
            }, 200
            
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8') if e.fp else 'No details'
        return {'error': f'Command failed: {e.code} - {error_body}'}, e.code
    except Exception as e:
        return {'error': f'Request failed: {str(e)}'}, 500


def get_execution_history(limit=10):
    """
    Get recent command execution history
    Useful for debugging and seeing what commands were sent
    """
    cookie, error = authenticate()
    if error:
        return {'error': error}, 503
    
    try:
        req = urllib.request.Request(
            f'{SOMFY_API_BASE}/history/executions?limit={limit}',
            headers={
                'Cookie': cookie,
                'User-Agent': 'Mozilla/5.0',
                'Content-Type': 'application/json'
            }
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            history = json.loads(response.read().decode('utf-8'))
            
            return {
                'executions': history,
                'count': len(history),
                'updated_at': datetime.now().isoformat()
            }, 200
            
    except Exception as e:
        return {'error': f'Failed to fetch history: {str(e)}'}, 500
