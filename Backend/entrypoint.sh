#!/bin/bash
set -e

echo "Creating data directory..."
mkdir -p /app/data

echo "Running migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Initializing data..."
python init_data.py

echo "Starting server..."
exec gunicorn student_system.wsgi:application --bind 0.0.0.0:8000 --workers 2
