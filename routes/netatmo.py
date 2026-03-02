#!/usr/bin/env python3
"""
Netatmo Weather Station Routes
Endpoints for Netatmo personal weather station data
"""

from flask import Blueprint, jsonify
from services.netatmo_proxy import get_station_data

netatmo_bp = Blueprint('netatmo', __name__, url_prefix='/api')


@netatmo_bp.route('/netatmo/weather', methods=['GET'])
def get_netatmo_weather():
    """
    GET /api/netatmo/weather
    
    Fetch current weather data from Netatmo personal weather station.
    Handles OAuth2 token refresh automatically.
    Supports multiple indoor modules.
    
    Returns:
        JSON: Weather data with indoor/outdoor measurements
        {
            "station_name": "My Station",
            "indoor_modules": [
                {
                    "name": "Living Room",
                    "temperature": 21.5,
                    "humidity": 45,
                    "co2": 650,
                    "timestamp": 1234567890,
                    "last_update": "2024-01-01T12:00:00"
                },
                {
                    "name": "Bedroom",
                    "temperature": 19.0,
                    "humidity": 50,
                    "co2": 500,
                    "timestamp": 1234567890,
                    "last_update": "2024-01-01T12:00:00"
                }
            ],
            "outdoor": {
                "name": "Garden",
                "temperature": 15.2,
                "humidity": 70,
                "timestamp": 1234567890,
                "last_update": "2024-01-01T12:00:00"
            },
            "pressure": 1013.5,
            "updated_at": "2024-01-01T12:00:00"
        }
        
        500: Credentials not configured or token refresh failed
        404: No weather station found
        503: Network error connecting to Netatmo
    """
    data, status_code = get_station_data()
    return jsonify(data), status_code
