#!/usr/bin/env python3
"""
IDFM RER Schedules Routes
Endpoints for Île-de-France Mobilités transit information
"""

from flask import Blueprint, request, jsonify
from services.idfm_proxy import proxy_rer_schedules

idfm_bp = Blueprint('idfm', __name__, url_prefix='/api')


@idfm_bp.route('/rer/schedules', methods=['GET'])
def get_rer_schedules():
    """
    GET /api/rer/schedules
    
    Proxy endpoint for IDFM RER schedule requests.
    Handles CORS, compression, and secure API key injection.
    
    Returns:
        JSON: IDFM StopMonitoring API response with train schedules
        400: Missing required parameters
        500: API key not configured
        500: IDFM API error
    """
    # Call proxy service
    data, status_code = proxy_rer_schedules(
        monitoring_ref="STIF:StopArea:SP:43175:",
        line_ref="STIF:Line::C01743:"
    )
    
    return jsonify(data), status_code
