#!/usr/bin/env python3
"""
System Metrics Routes
Endpoints for real-time system monitoring data
"""

from flask import Blueprint, jsonify
from services.metrics_collector import get_system_metrics

metrics_bp = Blueprint('metrics', __name__, url_prefix='/api')


@metrics_bp.route('/metrics', methods=['GET'])
def get_metrics():
    """
    GET /api/metrics
    
    Returns real-time system metrics including CPU, memory, disk, network, 
    and process information.
    
    Returns:
        JSON: System metrics object with timestamp and detailed breakdown
        500: If metrics collection fails
    """
    data = get_system_metrics()
    
    if data:
        return jsonify(data), 200
    
    return jsonify({'error': 'Failed to collect metrics'}), 500
