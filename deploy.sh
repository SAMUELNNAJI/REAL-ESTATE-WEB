#!/usr/bin/env bash
set -euo pipefail

python manage.py migrate --no-input
python manage.py collectstatic --no-input
python manage.py ensure_superuser

exec gunicorn norvel_backend.wsgi \
  --workers 2 \
  --threads 4 \
  --worker-class gthread \
  --log-file -
