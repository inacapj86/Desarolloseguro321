"""Crea el administrador inicial a partir de variables de entorno.

Sirve para el alta inicial en Render, donde no hay consola gratuita. La contraseña
nunca está escrita en este archivo: se carga desde DJANGO_SUPERUSER_PASSWORD.

Variables:
  BOOTSTRAP_ADMIN=true            activa el script (cualquier otro valor lo omite)
  DJANGO_SUPERUSER_USERNAME       nombre de la cuenta
  DJANGO_SUPERUSER_PASSWORD       contraseña (se valida con las reglas de Django)
  DJANGO_SUPERUSER_EMAIL          opcional

Después de confirmar el acceso, retire estas variables del entorno.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main(env=None):
    env = os.environ if env is None else env
    if env.get("BOOTSTRAP_ADMIN", "").strip().lower() != "true":
        print("Bootstrap omitido: BOOTSTRAP_ADMIN no es 'true'.")
        return 0

    usuario = env.get("DJANGO_SUPERUSER_USERNAME", "").strip()
    clave = env.get("DJANGO_SUPERUSER_PASSWORD", "")
    correo = env.get("DJANGO_SUPERUSER_EMAIL", "").strip()
    if not usuario or not clave:
        print("ERROR: faltan DJANGO_SUPERUSER_USERNAME o DJANGO_SUPERUSER_PASSWORD.")
        return 1

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "crud_django.settings")
    import django

    django.setup()
    from django.contrib.auth import get_user_model
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError

    modelo = get_user_model()
    if modelo.objects.filter(**{modelo.USERNAME_FIELD: usuario}).exists():
        print("La cuenta inicial ya existe: no se modifica.")
        return 0
    try:
        validate_password(clave)
    except ValidationError as error:
        print("ERROR: la contraseña no cumple las reglas: " + " ".join(error.messages))
        return 1

    modelo.objects.create_superuser(username=usuario, email=correo, password=clave)
    print("Cuenta inicial creada. Retire BOOTSTRAP_ADMIN y DJANGO_SUPERUSER_* del entorno.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
