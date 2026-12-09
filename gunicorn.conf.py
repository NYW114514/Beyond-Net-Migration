"""Linux cloud hosting configuration; local Windows launchers are separate."""
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '10000')}"
workers = 1
worker_class = "gthread"
threads = 2
timeout = 120
graceful_timeout = 30
accesslog = "-"
errorlog = "-"
capture_output = True
