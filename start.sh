#!/bin/bash
# Start the metrics API server

cd "$(dirname "$0")"

echo "📊 Starting Metrics API Server..."
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed"
    exit 1
fi

# Check if requirements are installed
if ! python3 -c "import flask" 2>/dev/null; then
    echo "📦 Installing dependencies..."
    pip install -r requirements.txt
fi

echo "🚀 Metrics server starting on http://localhost:8000"
echo "   Dashboard: http://localhost:8000/"
echo "   Performance: http://localhost:8000/performance.html"
echo "   API: http://localhost:8000/api/metrics"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Use gunicorn if available (production-ready), otherwise use Flask dev server
if python3 -c "import gunicorn" 2>/dev/null; then
    echo "Using Gunicorn (production server)..."
    gunicorn --config gunicorn_config.py metrics_server:app
else
    echo "Using Flask dev server (install gunicorn for production)..."
    python3 metrics_server.py
fi
