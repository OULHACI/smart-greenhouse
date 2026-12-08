#!/usr/bin/env bash
set -o errexit

python -m monitor.mqtt_worker &
python -m monitor.controller &
python -m monitor.simulator &

gunicorn greenhouse.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 120
