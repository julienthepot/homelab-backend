# Configuration Backend Example
# Copy as config.py or set as environment variables / .env file
# NE JAMAIS commiter config.py dans git

# ==================== Required Configuration ====================
# All of these must be set either:
# 1) As environment variables (e.g., export API_KEY=...)
# 2) In a .env file in the backend-api directory
# 3) In docker-compose.yml environment section

# Backend API Security Key - Generate a unique secret for production
# Command: openssl rand -hex 32
API_KEY = 'your-secret-api-key-change-this-in-production'

# Île-de-France Mobilités API Key
# Get from: https://opendata.iledefrance-mobilites.fr/
IDFM_API_KEY = 'your-idfm-api-key-here'

# Google Calendar ID
# Format: email@gmail.com or id@group.calendar.google.com
# Get from: Google Calendar → Settings → Calendar settings → Calendar ID
GOOGLE_CALENDAR_ID = 'your-calendar-id@group.calendar.google.com'

# Netatmo Weather Station Credentials
# Setup: See docs/NETATMO-SETUP.md
NETATMO_CLIENT_ID = 'your-netatmo-client-id'
NETATMO_CLIENT_SECRET = 'your-netatmo-client-secret'
NETATMO_REFRESH_TOKEN = 'your-netatmo-refresh-token'

# Somfy TaHoma Cloud Credentials
# Email and password for your my.tahoma.com account
SOMFY_EMAIL = 'your-somfy-email@example.com'
SOMFY_PASSWORD = 'your-somfy-password'

# ==================== Session Authentication Configuration ====================
# REQUIRED for session-based authentication (replaces API key exposure in frontend)

# Admin password for dashboard login
# Users will authenticate with this password instead of exposing API keys to browser
ADMIN_PASSWORD = 'your-secure-admin-password-change-this'

# Flask session secret key - used to encrypt session cookies
# Generate with: python -c "import os; print(os.urandom(24).hex())"
SECRET_KEY = 'your-secret-key-for-session-encryption-change-this'

# PostgreSQL connection URL for shared persistent data
# Format: postgresql+psycopg2://<user>:<password>@<host>:<port>/<database>
DATABASE_URL = 'postgresql+psycopg2://homelab:change-me@postgres:5432/homelab'

# ==================== Optional Configuration ====================
# FLASK_ENV = 'production'  # Set to 'production' for stricter error handling
