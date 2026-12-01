"""Public demo profile for PythonAnywhere free (one worker, SQLite)."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / '.env')
# These are profile invariants: no external database, broker, or storage.
os.environ['DJANGO_ENV'] = 'pythonanywhere'
os.environ['DEPLOYMENT_STAGE'] = 'production'
os.environ['DB_ENGINE'] = 'sqlite'
os.environ['REDIS_URL'] = ''
os.environ['AWS_STORAGE_BUCKET_NAME'] = ''
os.environ['CELERY_TASK_ALWAYS_EAGER'] = 'True'
# Celery also reads these environment variables directly, before Django config.
os.environ['CELERY_BROKER_URL'] = 'memory://'
os.environ['CELERY_RESULT_BACKEND'] = 'cache+memory://'

from .settings import *  # noqa: F401,F403,E402

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {'timeout': 30},
    },
}
# Share invalidations, OTP limits and auth cache between web and console commands.
# Unlike locmem this cache also survives web worker reloads.
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'pythonanywhere_cache',
        'OPTIONS': {'MAX_ENTRIES': 2000},
    },
}
DATABASE_ROUTERS = []
CELERY_BROKER_URL = 'memory://'
CELERY_RESULT_BACKEND = 'cache+memory://'
CELERY_TASK_STORE_EAGER_RESULT = False
METRICS_ENABLED = False
MOCK_SMS = False  # Demo users sign in using email/password; no SMS delivery.
DEBUG = False
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 3600
CORS_ALLOW_ALL_ORIGINS = False
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}
