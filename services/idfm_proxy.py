#!/usr/bin/env python3
"""
IDFM (Île-de-France Mobilités) API Proxy Service
Handles secure proxying of RER B schedule requests with compression support
"""

import json
import urllib.request
import urllib.parse
import gzip
import io
from flask import jsonify

from config import IDFM_API_KEY, IDFM_API_URL


def proxy_rer_schedules(monitoring_ref, line_ref):
    """
    Proxy request to IDFM API for RER schedules
    
    Args:
        monitoring_ref (str): IDFM stop area reference (e.g., 'STIF:StopArea:SP:43175:')
        line_ref (str): IDFM line reference (e.g., 'STIF:Line::C01743:')
        monitored_stop_visit_number (str): Number of arrivals to fetch (default: 10)
    
    Returns:
        tuple: (response_dict, status_code) or (error_dict, error_code)
    """
    
    try:
        # ==================== Validation ====================
        if not IDFM_API_KEY:
            return {
                'error': 'IDFM API key not configured. Check server configuration.'
            }, 500
        
        if not monitoring_ref:
            return {
                'error': 'Missing required parameter: MonitoringRef'
            }, 400
        
        # ==================== Build Request ====================
        params = {
            'MonitoringRef': monitoring_ref,
            'LineRef': line_ref
        }
                
        # Build full URL with query parameters
        query_string = urllib.parse.urlencode(params)
        full_url = f"{IDFM_API_URL}/stop-monitoring?{query_string}"
        
        print(f"[IDFM] Requesting: {IDFM_API_URL}/stop-monitoring")
        print(f"[IDFM] Parameters: MonitoringRef={monitoring_ref}, LineRef={line_ref}")
        
        # ==================== Make Request ====================
        req = urllib.request.Request(
            full_url,
            headers={
                'Accept': 'application/json',
                'Accept-Encoding': 'gzip, deflate',
                'apiKey': IDFM_API_KEY
            }
        )
        
        data = None

        with urllib.request.urlopen(req, timeout=5) as response:
            # ==================== Handle Compression ====================
            if response.info().get('Content-Encoding') == 'gzip':
                buf = io.BytesIO(response.read())
                with gzip.GzipFile(fileobj=buf) as f:
                    data = json.loads(f.read().decode('utf-8'))
                    print(f"[IDFM] Response decompressed successfully")
            else:
                data = json.loads(response.read().decode('utf-8'))
                print(f"[IDFM] Response received (uncompressed)")


        if not data:
            return {'error': 'No data received from IDFM API'}, 500
        
            
        return __cleanup_response(data), 200
    
    except urllib.error.HTTPError as e:
        error_msg = f'IDFM API error: {e.code}'
        print(f"[ERROR] {error_msg}")
        return {'error': error_msg}, e.code
    
    except Exception as e:
        error_msg = f'Proxy error: {str(e)}'
        print(f"[ERROR] {error_msg}")
        return {'error': error_msg}, 500


def __cleanup_response(data):
    """Optional function to clean up or transform the IDFM response before returning to client"""

    data_simplified = {
        'timestamp': data.get('Siri', {}).get('ServiceDelivery', {}).get('ResponseTimestamp'),
        'stop_to_paris': [],
        'stop_from_paris': []
    }

    max_data_points = 5  # Limit number of arrivals for simplicity

    extract_monitoring_data = data.get('Siri', {}).get('ServiceDelivery', {}).get('StopMonitoringDelivery', [])
    if extract_monitoring_data:
        # For example, we could filter out unnecessary fields or reformat the data here
        for delivery in extract_monitoring_data:
            if 'MonitoredStopVisit' in delivery:
                for visit in delivery['MonitoredStopVisit']:

                    MonitoredVehicleJourney = visit.get('MonitoredVehicleJourney', {})

                    destinationRef = MonitoredVehicleJourney.get('DestinationRef', '').get('value', '')

                    infoValue={
                            'destinationRef': destinationRef,
                            'destination': MonitoredVehicleJourney.get('DestinationName', '')[0].get('value', '') if MonitoredVehicleJourney.get('DestinationName', '') else '',
                            'expected_arrival': MonitoredVehicleJourney.get('MonitoredCall', {}).get('ExpectedArrivalTime', ''),
                            'status': MonitoredVehicleJourney.get('MonitoredCall', {}).get('ArrivalStatus', '')
                    }
                    # STIF:StopArea:SP:473364: => Aeroport Charles de Gaulle 2 TGV (RER B direction Paris)
                    if destinationRef.endswith('STIF:StopArea:SP:473364:') or destinationRef.endswith('STIF:StopArea:SP:462394:'):
                         if len(data_simplified['stop_to_paris']) < max_data_points:
                            data_simplified['stop_to_paris'].append(infoValue)
                    elif len(data_simplified['stop_from_paris']) < max_data_points:
                        data_simplified['stop_from_paris'].append(infoValue)

    return data_simplified