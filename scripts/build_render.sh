#!/usr/bin/env bash
# Comando de build de Render: instala dependencias, compila Tailwind y recolecta estáticos.
set -euo pipefail

python -m pip install --upgrade pip
python -m pip install -r requirements-render.txt

# Tailwind se compila ANTES de collectstatic. Si Node no estuviera disponible,
# se usa el CSS compilado que está versionado en el repositorio.
if command -v npm >/dev/null 2>&1; then
  python manage.py tailwind install
  python manage.py tailwind build
else
  echo "npm no está disponible: se usa el CSS compilado del repositorio."
fi

# El CSS debe existir antes de collectstatic; si no, el despliegue falla aquí.
test -s theme/static/css/dist/styles.css

python manage.py collectstatic --noinput
python manage.py check --deploy
