import os
import sys

# Ensure current project directory is in python path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# Wrap FastAPI ASGI app into WSGI for cPanel Phusion Passenger
from a2wsgi import ASGIMiddleware
from backend.main import app as asgi_app

application = ASGIMiddleware(asgi_app)
