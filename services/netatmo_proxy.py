#!/usr/bin/env python3
"""
Netatmo Weather Station Proxy Service
Handles OAuth2 token refresh and fetches weather data from Netatmo API
"""

import urllib.request
import urllib.parse
import json
import time
from datetime import datetime, timedelta

try:
    from config import NETATMO_CLIENT_ID, NETATMO_CLIENT_SECRET, NETATMO_REFRESH_TOKEN
except ImportError:
    NETATMO_CLIENT_ID = None
    NETATMO_CLIENT_SECRET = None
    NETATMO_REFRESH_TOKEN = None

# Token cache to avoid refreshing on every request
_token_cache = {
    'access_token': None,
    'expires_at': 0
}

NETATMO_AUTH_URL = 'https://api.netatmo.com/oauth2/token'
NETATMO_API_URL = 'https://api.netatmo.com/api/getstationsdata'


def refresh_access_token():
    """
    Refresh the Netatmo access token using the refresh token
    
    Returns:
        str: Valid access token or None if refresh fails
    """
    global _token_cache
    
    # Check if cached token is still valid (with 5 min buffer)
    if _token_cache['access_token'] and time.time() < _token_cache['expires_at'] - 300:
        print(f"[Netatmo] Using cached access token (expires in {int(_token_cache['expires_at'] - time.time())}s)")
        return _token_cache['access_token']
    
    if not NETATMO_REFRESH_TOKEN or not NETATMO_CLIENT_ID or not NETATMO_CLIENT_SECRET:
        print("[Netatmo] Missing credentials in config.py")
        return None
    
    try:
        print("[Netatmo] Refreshing access token...")
        
        data = urllib.parse.urlencode({
            'grant_type': 'refresh_token',
            'refresh_token': NETATMO_REFRESH_TOKEN,
            'client_id': NETATMO_CLIENT_ID,
            'client_secret': NETATMO_CLIENT_SECRET
        }).encode('utf-8')
        
        req = urllib.request.Request(
            NETATMO_AUTH_URL,
            data=data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
            
            access_token = result.get('access_token')
            expires_in = result.get('expires_in', 10800)  # Default 3 hours
            
            # Cache the token
            _token_cache['access_token'] = access_token
            _token_cache['expires_at'] = time.time() + expires_in
            
            print(f"[Netatmo] Token refreshed successfully (expires in {expires_in}s)")
            return access_token
            
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"[Netatmo] Token refresh failed: {e.code} - {error_body}")
        return None
    except Exception as e:
        print(f"[Netatmo] Token refresh error: {str(e)}")
        return None


def get_station_data():
    """
    Fetch weather station data from Netatmo API
    
    Returns:
        tuple: (response_dict, status_code) with formatted weather data
    """
    
    try:
        # ==================== Validation ====================
        if not NETATMO_CLIENT_ID or not NETATMO_CLIENT_SECRET or not NETATMO_REFRESH_TOKEN:
            return {
                'error': 'Netatmo credentials not configured. Check docs/NETATMO-SETUP.md'
            }, 500
        
        # ==================== Get Access Token ====================
        access_token = refresh_access_token()
        
        if not access_token:
            return {
                'error': 'Failed to refresh Netatmo access token'
            }, 500
        
        # ==================== Fetch Station Data ====================
        print(f"[Netatmo] Fetching station data...")
        
        req = urllib.request.Request(
            NETATMO_API_URL,
            headers={
                'Authorization': f'Bearer {access_token}',
                'Accept': 'application/json'
            }
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
            
            # ==================== Parse Response ====================
            if result.get('status') != 'ok':
                return {
                    'error': 'Netatmo API returned error status',
                    'details': result
                }, 500
            
            devices = result.get('body', {}).get('devices', [])
            
            if not devices:
                return {
                    'error': 'No weather station found in your Netatmo account'
                }, 404
            
            # Get first station (main indoor module)
            station = devices[0]
            station_name = station.get('station_name', 'Unknown')
            
            # Main module (indoor base station)
            main_indoor_data = station.get('dashboard_data', {})
            main_module_name = station.get('module_name', 'Station principale')
            pressure = main_indoor_data.get('Pressure')
            
            # Collect all indoor modules (main + additional)
            indoor_modules = [{
                'name': main_module_name,
                'temperature': main_indoor_data.get('Temperature'),
                'humidity': main_indoor_data.get('Humidity'),
                'co2': main_indoor_data.get('CO2'),
                'timestamp': main_indoor_data.get('time_utc'),
                'last_update': datetime.fromtimestamp(main_indoor_data.get('time_utc')).isoformat() if main_indoor_data.get('time_utc') else None
            }]
            
            # Find outdoor module and additional indoor modules
            outdoor_module = None
            
            for module in station.get('modules', []):
                module_type = module.get('type')
                module_name = module.get('module_name', 'Unknown')
                dashboard_data = module.get('dashboard_data', {})
                
                if module_type == 'NAModule1':  # Outdoor module
                    outdoor_module = {
                        'name': module_name,
                        'temperature': dashboard_data.get('Temperature'),
                        'humidity': dashboard_data.get('Humidity'),
                        'timestamp': dashboard_data.get('time_utc'),
                        'last_update': datetime.fromtimestamp(dashboard_data.get('time_utc')).isoformat() if dashboard_data.get('time_utc') else None
                    }
                    
                elif module_type == 'NAModule4':  # Additional indoor module
                    indoor_modules.append({
                        'name': module_name,
                        'temperature': dashboard_data.get('Temperature'),
                        'humidity': dashboard_data.get('Humidity'),
                        'co2': dashboard_data.get('CO2'),
                        'timestamp': dashboard_data.get('time_utc'),
                        'last_update': datetime.fromtimestamp(dashboard_data.get('time_utc')).isoformat() if dashboard_data.get('time_utc') else None
                    })
            
            # ==================== Format Response ====================
            response_data = {
                'station_name': station_name,
                'indoor_modules': indoor_modules,
                'outdoor': outdoor_module,
                'pressure': pressure,
                'updated_at': datetime.utcnow().isoformat()
            }
            
            print(f"[Netatmo] Data retrieved successfully: {station_name}")
            print(f"[Netatmo] Found {len(indoor_modules)} indoor module(s)")
            for idx, module in enumerate(indoor_modules):
                print(f"[Netatmo]   Indoor {idx+1} ({module['name']}): {module['temperature']}°C, {module['humidity']}%, CO2: {module['co2']}ppm")
            if outdoor_module:
                print(f"[Netatmo] Outdoor ({outdoor_module['name']}): {outdoor_module['temperature']}°C, {outdoor_module['humidity']}%")
            
            return response_data, 200
            
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"[Netatmo] HTTP Error {e.code}: {error_body}")
        return {
            'error': f'Netatmo API error: {e.code}',
            'details': error_body
        }, e.code
        
    except urllib.error.URLError as e:
        print(f"[Netatmo] Network error: {str(e)}")
        return {
            'error': 'Failed to connect to Netatmo API',
            'details': str(e)
        }, 503
        
    except Exception as e:
        print(f"[Netatmo] Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            'error': 'Internal server error',
            'details': str(e)
        }, 500


if __name__ == '__main__':
    # Test the service
    print("Testing Netatmo service...")
    data, status = get_station_data()
    print(f"\nStatus: {status}")
    print(f"Data: {json.dumps(data, indent=2)}")
