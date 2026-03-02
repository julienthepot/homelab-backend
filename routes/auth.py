"""
Authentication routes for session management.

This module provides login/logout endpoints for dashboard access.
Instead of exposing API keys to the frontend, users authenticate with 
a password and receive a secure session cookie.
"""

from flask import Blueprint, request, session, jsonify
from functools import wraps
import logging
import os

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


def require_session(f):
    """
    Decorator to protect routes that require authentication.
    
    Checks if the user has a valid session. If not, returns 401.
    This replaces the API key check for frontend requests.
    
    Usage:
        @app.route('/api/protected')
        @require_session
        def protected_route():
            return jsonify({'data': 'secret'})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('authenticated'):
            logger.warning(f"Unauthorized access attempt to {request.path}")
            return jsonify({'error': 'Authentication required. Please login.'}), 401
        return f(*args, **kwargs)
    return decorated_function


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user with password and create session.
    
    Request body:
        {
            "password": "string"
        }
    
    Returns:
        200: {"success": true, "message": "Logged in successfully"}
        400: {"error": "Password is required"}
        401: {"error": "Invalid password"}
    """
    try:
        data = request.get_json()
        
        if not data or 'password' not in data:
            return jsonify({'error': 'Password is required'}), 400
        
        password = data.get('password')
        admin_password = os.getenv('ADMIN_PASSWORD')
        
        if not admin_password:
            logger.error("ADMIN_PASSWORD not configured in environment")
            return jsonify({'error': 'Server configuration error'}), 500
        
        if password == admin_password:
            session['authenticated'] = True
            session.permanent = True  # Use configured permanent session lifetime
            logger.info(f"Successful login from {request.remote_addr}")
            return jsonify({
                'success': True, 
                'message': 'Logged in successfully'
            }), 200
        
        logger.warning(f"Failed login attempt from {request.remote_addr}")
        return jsonify({'error': 'Invalid password'}), 401
        
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return jsonify({'error': 'Authentication failed'}), 500


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """
    Logout user and destroy session.
    
    Returns:
        200: {"success": true, "message": "Logged out successfully"}
    """
    try:
        was_authenticated = session.get('authenticated', False)
        session.clear()
        
        if was_authenticated:
            logger.info(f"User logged out from {request.remote_addr}")
        
        return jsonify({
            'success': True, 
            'message': 'Logged out successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Logout error: {str(e)}")
        return jsonify({'error': 'Logout failed'}), 500


@auth_bp.route('/status', methods=['GET'])
def status():
    """
    Check authentication status.
    
    Returns:
        200: {"authenticated": true/false}
    """
    return jsonify({
        'authenticated': session.get('authenticated', False)
    }), 200
