"""
WSGI config for PythonAnywhere deployment - Pure Django version.
"""

import os
import sys
from pathlib import Path

# Build paths
project_home = '/home/panpop/core'  # Update this path for your PythonAnywhere username

# Add project directory to path
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Change to working directory
os.chdir(project_home)

# Set Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

# Setup Django
import django
django.setup()

# Get the Django WSGI application
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
