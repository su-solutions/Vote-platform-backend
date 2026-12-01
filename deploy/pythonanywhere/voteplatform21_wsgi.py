"""Contents for /var/www/voteplatform21_pythonanywhere_com_wsgi.py."""
import sys

project_home = '/home/voteplatform21/Vote-platform-backend'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

from pythonanywhere_wsgi import application
