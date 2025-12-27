"""
WSGI configuration for PythonAnywhere deployment.
This file is used to run the FastAPI application on PythonAnywhere.
"""
import sys
import os
from pathlib import Path

# Add your project directory to the sys.path
project_home = '/home/YOUR_USERNAME/reddit-test-main/core'  # Update with your PythonAnywhere username
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Set environment variables
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

# Import the FastAPI app
from main import app

# PythonAnywhere uses this 'application' variable
application = app
