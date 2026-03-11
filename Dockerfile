FROM python:3.11-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the backend API application (all modules)
COPY backend_api.py .
COPY gunicorn_config.py .
COPY config.py .
COPY db.py .
COPY models.py .
COPY routes/ ./routes/
COPY services/ ./services/
COPY utils/ ./utils/

# Copy Google Calendar service account (if exists)
# This file must be created separately - see README
COPY service-account.json .

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python3 -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

# Use gunicorn for production (better signal handling)
CMD ["gunicorn", "--config", "gunicorn_config.py", "backend_api:app"]
