#!/usr/bin/env python3
"""
Backend API Server
Unified API for system metrics monitoring and IDFM RER schedule proxying

Architecture:
- routes/     : API endpoint definitions
- services/   : Business logic and external API integration
- config.py   : Configuration (API keys, URLs)

Note: Static files (HTML/CSS/JS) are served by nginx, not Flask
"""

import signal
import sys
import os
import logging
from datetime import datetime
from flask import Flask, jsonify, request, session
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_session import Session
from db import init_db

# Import configuration
import config

# Import route blueprints
from routes.metrics import metrics_bp
from routes.idfm import idfm_bp
from routes.calendar import calendar_bp
from routes.netatmo import netatmo_bp
from routes.auth import auth_bp
from routes.shutters import shutters_bp
from routes.shopping import shopping_bp
from routes.tasks import tasks_bp

# ==================== Flask Application Setup ====================

app = Flask(__name__)

# ==================== Security: Session Configuration ====================
# Configure Flask-Session for secure session management
app.config['SECRET_KEY'] = config.SECRET_KEY
app.config['SESSION_TYPE'] = config.SESSION_TYPE
app.config['SESSION_FILE_DIR'] = config.SESSION_FILE_DIR
app.config['PERMANENT_SESSION_LIFETIME'] = config.PERMANENT_SESSION_LIFETIME
app.config['SESSION_COOKIE_SECURE'] = config.SESSION_COOKIE_SECURE
app.config['SESSION_COOKIE_HTTPONLY'] = config.SESSION_COOKIE_HTTPONLY
app.config['SESSION_COOKIE_SAMESITE'] = config.SESSION_COOKIE_SAMESITE
app.config['SESSION_COOKIE_NAME'] = config.SESSION_COOKIE_NAME

# Initialize Flask-Session
Session(app)

# ==================== Security: Error Logging Configuration ====================
# Configure logging to capture errors for debugging
if not app.debug:
    # In production/container mode, use stderr for logs
    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(logging.ERROR)
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
    )
    handler.setFormatter(formatter)
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.ERROR)


# ==================== Configuration Validation ====================
# Verify that required configurations are set at startup
def validate_config():
    """Validate that all required configurations are available"""
    import config
    
    required_configs = {
        'API_KEY': 'Backend API authentication key (for external services)',
        'ADMIN_PASSWORD': 'Dashboard login password',
        'SECRET_KEY': 'Flask session encryption key',
        'IDFM_API_KEY': 'IDFM API key for RER schedules',
        'NETATMO_CLIENT_ID': 'Netatmo OAuth2 client ID',
        'NETATMO_CLIENT_SECRET': 'Netatmo OAuth2 client secret',
        'NETATMO_REFRESH_TOKEN': 'Netatmo OAuth2 refresh token',
    }
    
    missing = []
    for key, description in required_configs.items():
        value = getattr(config, key, None)
        if not value:
            missing.append(f"  • {key}: {description}")
    
    if missing:
        print("\n⚠️  WARNING: Missing required configuration:", file=sys.stderr)
        for item in missing:
            print(item, file=sys.stderr)
        print("\nSet these variables in docker-compose.yml or .env file", file=sys.stderr)
        print("See backend-api/config.example.py for documentation.\n", file=sys.stderr)
        # Continue startup but with warnings
    
    return len(missing) == 0

validate_config()

# ==================== Security: CORS Configuration ====================
# Only allow requests from trusted origins (local network)
# Enable credentials to support session cookies
CORS(app, resources={
    r"/api/*": {
        "origins": [
            "http://web.home.arpa",           # Frontend via DNS
            "http://192.168.1.146",       # Frontend via IP
            "http://localhost",           # Local development
            "http://127.0.0.1"            # Local loopback
        ],
        "methods": ["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type"],
        "supports_credentials": True      # Enable session cookies
    }
})

# ==================== Database Initialization ====================
# Create tables at startup when they do not exist.
init_db()

# ==================== Security: Rate Limiting ====================
# Limit API requests to prevent abuse and DDoS
# Uses IP address as key (works behind nginx with proper headers)
# Frontend polls RER every 30s = 120 requests/hour, so set limits accordingly
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["1000 per day", "150 per hour"],  # Global limits (RER polling: 120/h + other endpoints)
    storage_uri="memory://"  # In-memory storage (suitable for single container)
)

# Skip rate limiting for health checks
limiter.exempt(lambda: request.path == '/health')


# ==================== Security: Authentication Middleware ====================
# Session-based authentication for frontend, API key for external services
API_KEY = config.API_KEY

@app.before_request
def check_authentication():
    """
    Authentication middleware supporting two modes:
    1. Session-based auth (for frontend/browser): Check session cookie
    2. API key auth (for external services): Check Authorization header
    
    Routes:
    - /health: No auth required
    - /api/auth/*: No auth required (login endpoint)
    - /api/*: Requires session OR API key
    """
    # Skip authentication for health check
    if request.path == '/health':
        return
    
    # Skip authentication for auth endpoints (login, logout)
    if request.path.startswith('/api/auth/'):
        return
    
    # Require authentication for all other /api/* routes
    if request.path.startswith('/api/'):
        # Option 1: Check for valid session (frontend)
        if session.get('authenticated'):
            return  # Session valid, allow request
        
        # Option 2: Check for API key (external services)
        auth_header = request.headers.get('Authorization', '')
        token = auth_header.replace('Bearer ', '').strip()
        
        if token and token == API_KEY:
            return  # API key valid, allow request
        
        # Neither session nor API key valid
        return jsonify({
            'error': 'Unauthorized',
            'message': 'Authentication required. Please login or provide API key.',
            'hint': 'Login at /api/auth/login or include header: Authorization: Bearer YOUR_API_KEY'
        }), 401


# ==================== Security: Response Headers ====================
@app.after_request
def set_security_headers(response):
    """Add security headers to all responses"""
    # Prevent MIME type sniffing
    response.headers['X-Content-Type-Options'] = 'nosniff'
    
    # Prevent clickjacking attacks
    response.headers['X-Frame-Options'] = 'DENY'
    
    # Prevent XSS attacks
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    # Enable HTTPS strict transport (even for local, good practice)
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    
    # Prevent revealing server info
    response.headers['Server'] = 'Backend-API'
    
    return response


# Register API blueprints
app.register_blueprint(auth_bp)  # Authentication routes (must be first)
app.register_blueprint(metrics_bp)
app.register_blueprint(idfm_bp)
app.register_blueprint(calendar_bp)
app.register_blueprint(netatmo_bp)
app.register_blueprint(shutters_bp)
app.register_blueprint(shopping_bp)
app.register_blueprint(tasks_bp)

# Apply stricter rate limits to external API endpoints
# RER: Frontend polls every 30s = 120 requests/hour (2 per second)
limiter.limit("150 per hour")(app.view_functions['idfm.get_rer_schedules'])
# Calendar: 30 requests/hour (5 minute polling)
limiter.limit("30 per hour")(app.view_functions['calendar.get_events'])
limiter.limit("30 per hour")(app.view_functions['calendar.get_today'])
# Netatmo: 20 requests/hour (3 minute polling)
limiter.limit("20 per hour")(app.view_functions['netatmo.get_netatmo_weather'])


# ==================== Security: Global Error Handler ====================
@app.errorhandler(Exception)
def handle_error(error):
    """
    Handle unexpected errors gracefully.
    
    Logs full error details server-side for debugging.
    Returns generic error message to client to prevent info disclosure.
    """
    # Log full error with traceback for debugging
    app.logger.error(
        f"Unhandled error: {type(error).__name__}: {str(error)}",
        exc_info=True
    )
    
    # Return generic error message to client
    return jsonify({
        'error': 'Internal server error',
        'message': 'An unexpected error occurred. Please try again later.',
        'timestamp': datetime.now().isoformat()
    }), 500


# Handle 404 errors
@app.errorhandler(404)
def handle_not_found(error):
    """Handle 404 Not Found errors"""
    return jsonify({
        'error': 'Not found',
        'message': 'The requested endpoint does not exist'
    }), 404


# Handle 405 errors
@app.errorhandler(405)
def handle_method_not_allowed(error):
    """Handle 405 Method Not Allowed errors"""
    return jsonify({
        'error': 'Method not allowed',
        'message': 'This HTTP method is not supported for this endpoint'
    }), 405

# ==================== Health & Status ====================

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint for container orchestration"""
    return jsonify({
        'status': 'ok',
        'timestamp': datetime.now().isoformat(),
        'service': 'backend-api'
    }), 200


# ==================== Graceful Shutdown ====================

def signal_handler(sig, frame):
    """Handle shutdown signals gracefully"""
    print('\n🛑 Shutting down gracefully...')
    sys.exit(0)

signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

# ==================== Application Entry Point ====================

if __name__ == '__main__':
    print("🚀 Starting Backend API Server...")
    print("\n� API Endpoints:")
    print("  • GET /api/metrics             → System metrics (CPU, RAM, Disk, Network)")
    print("  • GET /api/rer/schedules       → IDFM RER B schedules")
    print("  • GET /api/calendar/events     → Google Calendar upcoming events")
    print("  • GET /api/calendar/today      → Today's calendar events")
    print("  • GET /api/netatmo/weather     → Netatmo weather station data")
    print("  • GET /api/shutters/devices    → List Somfy shutters/blinds")
    print("  • POST /api/shutters/control   → Control Somfy devices")
    print("\n🏥 Health:")
    print("  • GET /health                  → Service health check")
    print("\n🌐 Frontend:")
    print("  Static files served by nginx on port 80")
    print("  API calls proxied through nginx to :8000")
    print("\nPress Ctrl+C to stop\n")
    
    # Run with threading for concurrent requests
    app.run(host='0.0.0.0', port=8000, debug=False, threaded=True)
