"""Configuración aislada para pruebas en CI (GitHub Actions).

Usa la configuración normal, pero impide que las pruebas toquen una base real:
DATABASE_URL debe apuntar a una base temporal (el servicio PostgreSQL del job).
"""
import os

from .settings import *  # noqa: F401,F403

_url = os.environ.get("DATABASE_URL", "").lower()
if "neon.tech" in _url or "render.com" in _url:
    raise RuntimeError("CI no debe usar la base de datos de Neon ni la de Render.")

DEBUG = False
SECURE_SSL_REDIRECT = False
# Hash rápido solo para pruebas: acelera la creación de usuarios.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
