# Configuration Backend
# Support loading from environment variables / .env file or hard-coded values

import os
from pathlib import Path
from dotenv import load_dotenv

# ==================== Configuration Loading ====================
# Load .env file if it exists (for local development)
# Try .env.local first (for local dev only, never committed)
# Then fall back to .env (can be version controlled with dummy values)
# Priority: /app/secrets/.env (NFS mount from NAS) > local .env files
for env_file_name in ['/app/secrets/.env', '.env.local', '.env']:
    env_file = Path(env_file_name)
    if env_file.exists():
        load_dotenv(env_file)
        break

def _get_config(key: str, default: str = None) -> str:
    """Get configuration from environment or use default"""
    return os.getenv(key, default)

# ==================== Required Configurations ====================
# IMPORTANT: These values should be set via environment variables
# or .env file. Do NOT commit actual secrets to git.
# 
# For Docker: Set in docker-compose.yml environment section
# For Local Dev: Create a .env.local file at backend-api/.env.local
# 
# This file is in .gitignore - do NOT commit production secrets here

# Development defaults - only loaded if no environment variables are set
API_KEY = _get_config(
    'API_KEY',
    'dev-secret-key-change-in-production-12345'
)

IDFM_API_KEY = _get_config(
    'IDFM_API_KEY',
    '3fCRq1Qml6wLVEAxJb1OfblWlQpQHWAu'
)

GOOGLE_CALENDAR_ID = _get_config(
    'GOOGLE_CALENDAR_ID',
    '41vps5l8tf52k02rigkjkhqts8@group.calendar.google.com'
)

NETATMO_CLIENT_ID = _get_config(
    'NETATMO_CLIENT_ID',
    '699aea3d3c2ee3c1ec062587'
)

NETATMO_CLIENT_SECRET = _get_config(
    'NETATMO_CLIENT_SECRET',
    'typD5PQRXwBy8fMeksObqI9zQD7JI'
)

NETATMO_REFRESH_TOKEN = _get_config(
    'NETATMO_REFRESH_TOKEN',
    '5fe59674e6430d379a456bc8|89998fd784e9e6f504ad3444491c6969'
)

SOMFY_EMAIL = _get_config(
    'SOMFY_EMAIL',
    None
)

SOMFY_PASSWORD = _get_config(
    'SOMFY_PASSWORD',
    None
)

# ==================== Static Configuration ====================
# These don't change between environments
IDFM_API_URL = 'https://prim.iledefrance-mobilites.fr/marketplace/'

# ==================== Session Configuration ====================
# For secure session-based authentication

# Admin password for dashboard login
ADMIN_PASSWORD = _get_config(
    'ADMIN_PASSWORD',
    'change-this-password-in-production'
)

# Flask session configuration
SECRET_KEY = _get_config(
    'SECRET_KEY',
    'dev-secret-change-in-production-' + os.urandom(24).hex()
)

# Session type: filesystem (simple, no Redis needed)
SESSION_TYPE = 'filesystem'

# Session directory for filesystem sessions
SESSION_FILE_DIR = '/tmp/flask_sessions'

# Session lifetime (24 hours)
PERMANENT_SESSION_LIFETIME = 86400  # seconds

# Cookie security settings
SESSION_COOKIE_SECURE = False  # Set to True when using HTTPS
SESSION_COOKIE_HTTPONLY = True  # Prevent JavaScript access
SESSION_COOKIE_SAMESITE = 'Lax'  # CSRF protection
SESSION_COOKIE_NAME = 'homelab_session'
IDFM_API_URL = 'https://prim.iledefrance-mobilites.fr/marketplace/'

# ==================== Database Configuration ====================
# PostgreSQL database for shared persistent data (tasks, lists, etc.)
DATABASE_URL = _get_config(
    'DATABASE_URL',
    'postgresql+psycopg2://homelab:homelab@postgres:5432/homelab'
)