#!/usr/bin/env python3
"""
Gunicorn configuration for production deployment
Handles graceful shutdown properly
"""

import multiprocessing

# Binding
bind = "0.0.0.0:8000"

# Workers
workers = 2
worker_class = "sync"
threads = 2
timeout = 30
keepalive = 2

# Graceful shutdown
graceful_timeout = 5
max_requests = 1000
max_requests_jitter = 50

# Logging
accesslog = "-"
errorlog = "-"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s"'

# Process naming
proc_name = "backend-api"

# Server mechanics
daemon = False
pidfile = None
umask = 0
user = None
group = None
tmp_upload_dir = None

# Debugging
reload = False
