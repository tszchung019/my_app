import os
from .base import *

# Development specific configuration

# Database
# https://docs.djangoproject.com/en/6.0/ref/settings/#databases

ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Use local file storage instead of S3 in dev
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ── Celery — Redis as broker ─────────────────────────────────────
# Locally:  set REDIS_URL=redis://localhost:6379/0 in .env (WSL2 Redis)
# Docker:   set REDIS_URL=redis://redis:6379/0 in .env
CELERY_BROKER_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CELERY_TIMEZONE = "UTC"
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"
CELERY_RESULT_EXPIRES = 3600 # clear results from Redis after 1 hour
