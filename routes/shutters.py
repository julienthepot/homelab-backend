#!/usr/bin/env python3
"""
Somfy Shutters/Blinds Control Routes
Endpoints for controlling Somfy devices via TaHoma Cloud API
"""

from flask import Blueprint, jsonify, request
from services.somfy_cloud import get_devices, execute_command, get_execution_history

# Create blueprint
shutters_bp = Blueprint('shutters', __name__, url_prefix='/api/shutters')


@shutters_bp.route('/devices', methods=['GET'])
def list_devices():
    """
    GET /api/shutters/devices
    
    Retrieve all available Somfy devices (shutters, blinds, awnings)
    
    Returns:
        JSON: List of devices with ID, name, type, position, availability
        {
            "devices": [
                {
                    "id": "io://1234-5678-9012/12345678",
                    "name": "Living Room Shutter",
                    "type": "PositionableRollerShutter",
                    "position": 50,
                    "available": true
                }
            ],
            "count": 3,
            "updated_at": "2026-02-22T20:30:00"
        }
        
        503: Somfy credentials not configured or authentication failed
        500: API request failed
    """
    data, status_code = get_devices()
    return jsonify(data), status_code


@shutters_bp.route('/control/<path:device_id>', methods=['POST'])
def control_device(device_id):
    """
    POST /api/shutters/control/<device_id>
    
    Control a specific Somfy device
    
    Path parameters:
        device_id: Full device URL (from /devices endpoint)
    
    Request body (JSON):
        {
            "action": "open|close|stop|my|setPosition",
            "position": 50  // Optional, only for setPosition (0-100)
        }
    
    Examples:
        POST /api/shutters/control/io://1234-5678-9012/12345678
        Body: {"action": "open"}
        
        POST /api/shutters/control/io://1234-5678-9012/12345678
        Body: {"action": "setPosition", "position": 50}
    
    Returns:
        JSON: Execution confirmation
        {
            "success": true,
            "execution_id": "abc-123-def",
            "message": "Command 'open' sent successfully",
            "timestamp": "2026-02-22T20:30:00"
        }
        
        400: Invalid action or missing parameters
        503: Authentication failed
        500: Command execution failed
    """
    # Parse request body
    if not request.is_json:
        return jsonify({'error': 'Request must be JSON'}), 400
    
    body = request.get_json()
    action = body.get('action')
    position = body.get('position')
    
    # Validate action
    valid_actions = ['open', 'close', 'stop', 'my', 'setPosition']
    if not action or action not in valid_actions:
        return jsonify({
            'error': f'Invalid action. Must be one of: {", ".join(valid_actions)}'
        }), 400
    
    # Validate position parameter for setPosition
    if action == 'setPosition':
        if position is None:
            return jsonify({'error': 'position parameter required for setPosition'}), 400
        
        if not isinstance(position, (int, float)) or position < 0 or position > 100:
            return jsonify({'error': 'position must be between 0 and 100'}), 400
        
        parameters = [int(position)]
    else:
        parameters = []
    
    # Execute command
    data, status_code = execute_command(device_id, action, parameters)
    return jsonify(data), status_code


@shutters_bp.route('/history', methods=['GET'])
def get_history():
    """
    GET /api/shutters/history
    
    Query parameters:
        limit (optional): Maximum number of executions to return (default: 10, max: 50)
    
    Returns:
        JSON: Recent command execution history
        {
            "executions": [...],
            "count": 10,
            "updated_at": "2026-02-22T20:30:00"
        }
        
        503: Authentication failed
        500: Request failed
    """
    limit = request.args.get('limit', 10, type=int)
    
    # Validate limit
    if limit < 1 or limit > 50:
        return jsonify({'error': 'limit must be between 1 and 50'}), 400
    
    data, status_code = get_execution_history(limit)
    return jsonify(data), status_code


@shutters_bp.route('/batch', methods=['POST'])
def batch_control():
    """
    POST /api/shutters/batch
    
    Control multiple devices with a single request
    
    Request body (JSON):
        {
            "actions": [
                {"device_id": "io://...", "action": "open"},
                {"device_id": "io://...", "action": "close"},
                {"device_id": "io://...", "action": "setPosition", "position": 50}
            ]
        }
    
    Returns:
        JSON: Results for each action
        {
            "results": [
                {"device_id": "io://...", "success": true, "execution_id": "..."},
                {"device_id": "io://...", "success": false, "error": "..."}
            ],
            "total": 3,
            "succeeded": 2,
            "failed": 1
        }
    """
    if not request.is_json:
        return jsonify({'error': 'Request must be JSON'}), 400
    
    body = request.get_json()
    actions = body.get('actions', [])
    
    if not actions or not isinstance(actions, list):
        return jsonify({'error': 'actions array required'}), 400
    
    if len(actions) > 20:
        return jsonify({'error': 'Maximum 20 actions per batch'}), 400
    
    results = []
    succeeded = 0
    failed = 0
    
    for item in actions:
        device_id = item.get('device_id')
        action = item.get('action')
        position = item.get('position')
        
        if not device_id or not action:
            results.append({
                'device_id': device_id,
                'success': False,
                'error': 'Missing device_id or action'
            })
            failed += 1
            continue
        
        # Prepare parameters
        if action == 'setPosition' and position is not None:
            parameters = [int(position)]
        else:
            parameters = []
        
        # Execute command
        data, status_code = execute_command(device_id, action, parameters)
        
        if status_code == 200:
            results.append({
                'device_id': device_id,
                'success': True,
                'execution_id': data.get('execution_id')
            })
            succeeded += 1
        else:
            results.append({
                'device_id': device_id,
                'success': False,
                'error': data.get('error', 'Unknown error')
            })
            failed += 1
    
    return jsonify({
        'results': results,
        'total': len(actions),
        'succeeded': succeeded,
        'failed': failed
    }), 200
