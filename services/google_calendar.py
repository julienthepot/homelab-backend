#!/usr/bin/env python3
"""
Google Calendar Service
Handles authentication and interactions with Google Calendar API
"""

import os
from datetime import datetime, timedelta
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Service account credentials file path
SERVICE_ACCOUNT_FILE = os.path.join(os.path.dirname(__file__), '..', 'service-account.json')

# Google Calendar API scopes
SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']


def get_calendar_service():
    """
    Create and return an authenticated Google Calendar service instance
    
    Returns:
        Resource: Google Calendar API service object
    
    Raises:
        FileNotFoundError: If service-account.json is not found
        Exception: If authentication fails
    """
    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        raise FileNotFoundError(
            f"Service account file not found: {SERVICE_ACCOUNT_FILE}\n"
            "Please follow the setup instructions in the README to create it."
        )
    
    try:
        credentials = service_account.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_FILE,
            scopes=SCOPES
        )
        service = build('calendar', 'v3', credentials=credentials)
        return service
    except Exception as e:
        raise Exception(f"Failed to authenticate with Google Calendar: {str(e)}")


def get_upcoming_events(calendar_id='primary', max_results=10, days_ahead=7):
    """
    Fetch upcoming events from Google Calendar
    
    Args:
        calendar_id (str): Calendar ID (default: 'primary' for main calendar)
        max_results (int): Maximum number of events to return
        days_ahead (int): Number of days to look ahead
    
    Returns:
        tuple: (events_data, status_code)
            events_data: List of simplified event objects or error dict
            status_code: HTTP status code
    """
    try:
        service = get_calendar_service()
        
        # Calculate time range
        now = datetime.utcnow()
        time_min = now.isoformat() + 'Z'  # 'Z' indicates UTC time
        time_max = (now + timedelta(days=days_ahead)).isoformat() + 'Z'
        
        # Call the Calendar API
        events_result = service.events().list(
            calendarId=calendar_id,
            timeMin=time_min,
            timeMax=time_max,
            maxResults=max_results,
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        events = events_result.get('items', [])
        
        # Simplify event data
        simplified_events = []
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            end = event['end'].get('dateTime', event['end'].get('date'))
            
            # Determine if it's an all-day event
            is_all_day = 'date' in event['start']
            
            simplified_event = {
                'id': event['id'],
                'summary': event.get('summary', '(No title)'),
                'description': event.get('description', ''),
                'location': event.get('location', ''),
                'start': start,
                'end': end,
                'is_all_day': is_all_day,
                'status': event.get('status', 'confirmed'),
                'link': event.get('htmlLink', '')
            }
            
            # Add attendees if present
            if 'attendees' in event:
                simplified_event['attendees'] = [
                    {
                        'email': attendee.get('email', ''),
                        'response_status': attendee.get('responseStatus', 'needsAction')
                    }
                    for attendee in event['attendees']
                ]
            
            simplified_events.append(simplified_event)
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'calendar_id': calendar_id,
            'events_count': len(simplified_events),
            'events': simplified_events
        }, 200
        
    except FileNotFoundError as e:
        return {'error': str(e), 'setup_required': True}, 500
        
    except HttpError as e:
        error_details = e.error_details if hasattr(e, 'error_details') else str(e)
        if e.resp.status == 404:
            return {
                'error': f'Calendar not found: {calendar_id}',
                'hint': 'Make sure the calendar is shared with the service account',
                'details': error_details
            }, 404
        elif e.resp.status == 403:
            return {
                'error': 'Permission denied',
                'hint': 'Make sure the calendar is shared with the service account with "See all event details" permission',
                'details': error_details
            }, 403
        else:
            return {
                'error': f'Google Calendar API error: {e.resp.status}',
                'details': error_details
            }, 500
            
    except Exception as e:
        return {'error': f'Unexpected error: {str(e)}'}, 500


def get_todays_events(calendar_id='primary'):
    """
    Fetch today's events from Google Calendar
    
    Args:
        calendar_id (str): Calendar ID (default: 'primary' for main calendar)
    
    Returns:
        tuple: (events_data, status_code)
    """
    try:
        service = get_calendar_service()
        
        # Get start and end of today (UTC)
        now = datetime.utcnow()
        start_of_day = datetime(now.year, now.month, now.day, 0, 0, 0)
        end_of_day = datetime(now.year, now.month, now.day, 23, 59, 59)
        
        time_min = start_of_day.isoformat() + 'Z'
        time_max = end_of_day.isoformat() + 'Z'
        
        # Call the Calendar API
        events_result = service.events().list(
            calendarId=calendar_id,
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        events = events_result.get('items', [])
        
        # Simplify event data (same as get_upcoming_events)
        simplified_events = []
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            end = event['end'].get('dateTime', event['end'].get('date'))
            is_all_day = 'date' in event['start']
            
            simplified_events.append({
                'id': event['id'],
                'summary': event.get('summary', '(No title)'),
                'description': event.get('description', ''),
                'location': event.get('location', ''),
                'start': start,
                'end': end,
                'is_all_day': is_all_day,
                'status': event.get('status', 'confirmed'),
                'link': event.get('htmlLink', '')
            })
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'calendar_id': calendar_id,
            'date': now.strftime('%Y-%m-%d'),
            'events_count': len(simplified_events),
            'events': simplified_events
        }, 200
        
    except Exception as e:
        return {'error': f'Failed to fetch today\'s events: {str(e)}'}, 500
