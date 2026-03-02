#!/usr/bin/env python3
"""
Calendar API Routes
Endpoints for Google Calendar integration
"""

from flask import Blueprint, jsonify, request
from services.google_calendar import get_upcoming_events, get_todays_events
from utils.validation import validate_calendar_id, validate_positive_int

# Import config for calendar ID
try:
    from config import GOOGLE_CALENDAR_ID
except ImportError:
    GOOGLE_CALENDAR_ID = 'primary'  # Default to primary calendar

# Create blueprint
calendar_bp = Blueprint('calendar', __name__, url_prefix='/api/calendar')


@calendar_bp.route('/events', methods=['GET'])
def get_events():
    """
    GET /api/calendar/events
    
    Query parameters:
        - calendar_id (optional): Calendar ID (default from config)
        - max_results (optional): Maximum number of events (default: 10)
        - days_ahead (optional): Number of days to look ahead (default: 7)
    
    Returns:
        JSON with upcoming events
    """
    # Get parameters from query string
    calendar_id = request.args.get('calendar_id', GOOGLE_CALENDAR_ID)
    max_results = request.args.get('max_results', 10, type=int)
    days_ahead = request.args.get('days_ahead', 7, type=int)
    
    # Validate calendar_id
    valid, error = validate_calendar_id(calendar_id)
    if not valid:
        return jsonify(error), 400
    
    # Validate max_results
    valid, error = validate_positive_int(max_results, 'max_results', min_val=1, max_val=100)
    if not valid:
        return jsonify(error), 400
    
    # Validate days_ahead
    valid, error = validate_positive_int(days_ahead, 'days_ahead', min_val=1, max_val=365)
    if not valid:
        return jsonify(error), 400
    
    # Fetch events
    data, status_code = get_upcoming_events(
        calendar_id=calendar_id,
        max_results=max_results,
        days_ahead=days_ahead
    )
    
    return jsonify(data), status_code


@calendar_bp.route('/today', methods=['GET'])
def get_today():
    """
    GET /api/calendar/today
    
    Query parameters:
        - calendar_id (optional): Calendar ID (default from config)
    
    Returns:
        JSON with today's events
    """
    calendar_id = request.args.get('calendar_id', GOOGLE_CALENDAR_ID)
    
    # Validate calendar_id
    valid, error = validate_calendar_id(calendar_id)
    if not valid:
        return jsonify(error), 400
    
    data, status_code = get_todays_events(calendar_id=calendar_id)
    
    return jsonify(data), status_code
