from .base import *

# Development specific configuration

# Database
# https://docs.djangoproject.com/en/6.0/ref/settings/#databases

ALLOWED_HOSTS = ['localhost', '127.0.0.1']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Use local file storage instead of S3 in dev
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'