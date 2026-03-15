#!/bin/bash

# Exit immediately if any command fails
set -e

echo "==================================================="
echo " Starting Django entrypoint..."
echo "==================================================="

# ── Wait for the database to be ready ───────────────────────────
echo "Waiting for database..."
until python -c "
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'my_app.settings')
django.setup()
from django.db import connection
connection.ensure_connection()
print('Database is ready.')
" 2>/dev/null; do
    echo "Database not ready — retrying in 2 seconds..."
    sleep 2
done

# ── Run migrations ───────────────────────────────────────────────
echo ""
echo "Running migrations..."
python manage.py migrate --noinput

# ── Collect static files ─────────────────────────────────────────
echo ""
echo "Collecting static files..."
python manage.py collectstatic --noinput

# ── Create superuser (if not already exists) ─────────────────────
echo ""
echo "Creating superuser if not exists..."
python manage.py shell << EOF
from django.contrib.auth import get_user_model
import os

User = get_user_model()

username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
email    = os.environ.get('DJANGO_SUPERUSER_EMAIL',    'admin@example.com')
password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', 'admin')

if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print(f"Superuser '{username}' created.")
else:
    print(f"Superuser '{username}' already exists — skipping.")
EOF

# ── Signal that django-app is fully ready ────────────────────────
# Write a ready file that the healthcheck looks for.
# celery-worker and celery-beat depend on this healthcheck passing
# before they start — guaranteeing migrations are done first.
touch /app/.django_ready
echo ""
echo "==================================================="
echo " Django is ready."
echo "==================================================="

exec "$@"