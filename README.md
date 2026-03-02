# Backend API Server

Flask server that acts as a secure proxy for external APIs and serves the home dashboard.

## Features

- **IDFM RER B Schedules**: Real-time train schedules for Île-de-France RER network
- **Google Calendar Integration**: Read-only access to calendar events using Service Account
- **Secure API Key Management**: Backend stores API keys, not exposed to frontend
- **CORS Proxy**: Bypasses browser CORS restrictions
- **Gzip/Deflate Decompression**: Handles compressed API responses automatically
- **Health Checks**: Built-in health endpoint for monitoring

## Architecture

```
Frontend (Browser)
    ↓ HTTP Request (no secrets)
    │
Backend API (Secure)
    ├─ Validates requests
    ├─ Adds API keys from config
    ├─ Handles compression
    └─ Returns response to frontend
    ↓
External APIs (IDFM)
```

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

1. Copy the configuration template:
```bash
cp config.example.py config.py
```

2. Add your IDFM API key to `config.py`:
```python
IDFM_API_KEY = 'your-api-key-here'
IDFM_API_URL = 'https://prim.iledefrance-mobilites.fr/var/idfm/realtime/api/v1'
```

3. **Important**: `config.py` is excluded from git to keep secrets safe

## Running

### Local Development

```bash
python metrics_server.py
```

Server runs on `http://localhost:8000`

### Docker

```bash
docker compose up -d backend-api
```

The container automatically copies `config.py` during build.

## API Endpoints

### Health Check
```
GET /health
```
Returns service status and timestamp.

### System Metrics (Real-time Monitoring)
```
GET /api/metrics
```

**Response:** JSON with real-time system metrics

```json
{
  "timestamp": "2026-02-21T14:30:45.123456",
  "cpu": {
    "percent": 25.5,
    "count": 8,
    "freq_current": 2400,
    "freq_max": 4000
  },
  "memory": {
    "total": 16.0,
    "used": 8.5,
    "available": 7.5,
    "percent": 53.1,
    "cache": 512
  },
  "disk": {
    "partitions": [
      {
        "device": "/dev/sda1",
        "mountpoint": "/",
        "total": 500.0,
        "used": 250.0,
        "percent": 50.0
      }
    ]
  },
  "network": {
    "down_speed": 5.2,
    "up_speed": 2.1,
    "bytes_recv": 125.5,
    "bytes_sent": 87.3
  },
  "system": {
    "hostname": "server-1",
    "platform": "Linux 5.10.0",
    "uptime": 3600,
    "temperature": 45.5
  },
  "processes": [
    {
      "name": "python",
      "cpu_percent": 15.0,
      "memory_mb": 256.5
    }
  ]
}
```

**Metrics Details:**
- **CPU**: Usage percentage, number of cores, current/max frequency
- **Memory**: Total, used, available, percentage used, cache size
- **Disk**: All partitions with usage statistics
- **Network**: Download/upload speeds, bytes transferred
- **System**: Hostname, OS, uptime seconds, CPU temperature
- **Processes**: Top CPU/Memory consuming processes

### Performance Dashboard Page
```
GET /performance.html
```

Interactive dashboard that:
- Updates metrics every second
- Shows CPU, memory, disk, network in real-time
- Displays system information and process list
- Falls back to demo data if API unavailable

### RER B Schedules (IDFM Proxy)
```
GET /api/rer/schedules?MonitoringRef=STIF:StopArea:SP:43175:&LineRef=STIF:Line::C01743:&monitored_stop_visit_number=10
```

**Query Parameters:**
- `MonitoringRef`: IDFM stop area code
- `LineRef`: IDFM line code (optional)
- `monitored_stop_visit_number`: Number of upcoming arrivals (default: 10)

**Response:** JSON from IDFM StopMonitoring API with train schedules

### Google Calendar Events
```
GET /api/calendar/events
GET /api/calendar/today
```

**Query Parameters (for `/events`):**
- `calendar_id` (optional): Calendar ID (default from config)
- `max_results` (optional): Max events to return (1-100, default: 10)
- `days_ahead` (optional): Days to look ahead (1-365, default: 7)

**Response Example:**
```json
{
  "timestamp": "2026-02-21T14:30:45.123456Z",
  "calendar_id": "primary",
  "events_count": 3,
  "events": [
    {
      "id": "event_id_123",
      "summary": "Meeting with team",
      "description": "Weekly sync",
      "location": "Office",
      "start": "2026-02-22T10:00:00+01:00",
      "end": "2026-02-22T11:00:00+01:00",
      "is_all_day": false,
      "status": "confirmed",
      "link": "https://calendar.google.com/..."
    }
  ]
}
```

## Google Calendar Setup

### 1. Create Service Account

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project or select existing
3. Enable **Google Calendar API**:
   - APIs & Services → Library → Search "Google Calendar API" → Enable
4. Create Service Account:
   - APIs & Services → Credentials → **+ CREATE CREDENTIALS** → Service account
   - Name: `home-dashboard-backend`
   - No role needed (permissions managed at calendar level)
5. **Create Key**:
   - Click on the service account → Keys tab → Add Key → JSON
   - Download the JSON file
6. **Rename and place** the file:
   ```bash
   mv ~/Downloads/[project-name]-[random].json backend-api/service-account.json
   ```

### 2. Share Calendar with Service Account

1. Open [Google Calendar](https://calendar.google.com)
2. Find your calendar → Click ⋮ (three dots) → **Settings and sharing**
3. Scroll to **"Share with specific people"**
4. Click **+ Add people**
5. Enter the service account email:
   - Find it in `service-account.json`: look for `"client_email"`
   - Format: `home-dashboard-backend@[project-id].iam.gserviceaccount.com`
6. Set permission:
   - **"See all event details"** (read-only, recommended)
   - Or **"Make changes to events"** (if you want to create events later)
7. Click **Send**

### 3. Configure Calendar ID

Edit `config.py`:
```python
# Use 'primary' for your main calendar
GOOGLE_CALENDAR_ID = 'primary'

# Or use a specific calendar ID (Settings → Calendar ID)
GOOGLE_CALENDAR_ID = 'abcd1234@group.calendar.google.com'

# Or use your Gmail address for the main calendar
GOOGLE_CALENDAR_ID = 'your-email@gmail.com'
```

**To find Calendar ID:**
- Google Calendar → Calendar settings → Scroll to "Integrate calendar" → **Calendar ID**

### 4. Accessing Shared Calendars

If someone shared their calendar with you:
1. Ask them to share it with the service account email (from step 2.5)
2. Use their calendar ID in the API request or config

### Notes

- ✅ Service account credentials **never expire** (unless revoked)
- ✅ No browser authentication needed
- ✅ Perfect for server-side automation
- ✅ Can access multiple calendars (just share each one with the service account)
- ⚠️ Keep `service-account.json` **secret** (already in `.gitignore`)

## Security

✅ **Safe**: API keys and service account credentials stored only in backend
✅ **Protected**: Secrets excluded from git (`.gitignore`)
✅ **Template**: `config.example.py` guides deployment
✅ **Production Ready**: Built with Gunicorn for production
✅ **Service Account**: Google Calendar access without user authentication

## Requirements

- Python 3.11+
- Flask
- Flask-CORS
- psutil (system metrics)
- google-api-python-client (Google Calendar)
- google-auth-httplib2
- google-auth-oauthlib
- Gunicorn (production)

## Environment

- **Port**: 8000
- **Workers**: 2 gunicorn workers
- **Timeout**: 30 seconds
- **Health checks**: Every 30 seconds

## Troubleshooting

**Error: "IDFM API key not configured"**
- Ensure `config.py` exists in `/app` (automated by Docker)
- Verify API key is valid and has StopMonitoring permissions

**Error: 403 from IDFM API**
- Check API key validity on https://prim.iledefrance-mobilites.fr/
- Verify correct endpoints and parameters

**Compressed data errors**
- Backend handles gzip/deflate automatically
- Check logs: `docker compose logs backend-api`

## Files

- `backend_api.py` - Main Flask application
- `gunicorn_config.py` - Production WSGI server config
- `config.example.py` - Configuration template (tracked in git)
- `config.py` - Your secrets (NOT tracked, local only)
- `service-account.json` - Google service account credentials (NOT tracked)
- `routes/` - API endpoint blueprints
  - `metrics.py` - System metrics endpoints
  - `idfm.py` - IDFM RER schedules
  - `calendar.py` - Google Calendar endpoints
- `services/` - Business logic
  - `metrics_collector.py` - System metrics collection
  - `idfm_proxy.py` - IDFM API proxy
  - `google_calendar.py` - Google Calendar API service
- `Dockerfile` - Container image definition
- `requirements.txt` - Python dependencies
