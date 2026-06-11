# VINOSS - WSGI Configuration for PythonAnywhere
import sys
import os

# Add the project directory to the Python path
project_home = "/home/Lizl"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Change to the project directory
os.chdir(project_home)

# Import the Flask application
from app_sqlite import app as application  # noqa

