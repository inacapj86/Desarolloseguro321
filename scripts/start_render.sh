#!/usr/bin/env bash
# Comando de start de Render: migra la base, crea el admin inicial (si se pidió) y arranca gunicorn.
set -euo pipefail

python manage.py migrate --noinput
python scripts/bootstrap_admin.py

exec gunicorn crud_django.wsgi:application \
  --bind "0.0.0.0:${PORT:-10000}" \
  --workers "${WEB_CONCURRENCY:-1}" \
  --timeout 90 \
  --access-logfile -
