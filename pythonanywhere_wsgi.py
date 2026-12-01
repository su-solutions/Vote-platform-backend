"""Import this application from the WSGI file linked in PythonAnywhere Web tab.

See DEPLOY_PYTHONANYWHERE.md. This file stays in the repository, next to manage.py.
"""
import os
import sys
from pathlib import Path

project_home = str(Path(__file__).resolve().parent)
if project_home not in sys.path:
    sys.path.insert(0, project_home)

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings_pythonanywhere'

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
