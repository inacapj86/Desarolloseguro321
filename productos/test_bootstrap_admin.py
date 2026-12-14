import contextlib
import importlib.util
import io
from pathlib import Path

from django.contrib.auth import get_user_model
from django.test import TestCase

RUTA = Path(__file__).resolve().parents[1] / "scripts" / "bootstrap_admin.py"
CLAVE = "Clave-Solo-Para-Pruebas-987"


def ejecutar(env):
    spec = importlib.util.spec_from_file_location("bootstrap_admin", RUTA)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    salida = io.StringIO()
    with contextlib.redirect_stdout(salida):
        codigo = modulo.main(env)
    return codigo, salida.getvalue()


class BootstrapAdminTests(TestCase):
    def test_sin_la_variable_de_activacion_no_hace_nada(self):
        codigo, _ = ejecutar({"DJANGO_SUPERUSER_USERNAME": "adm", "DJANGO_SUPERUSER_PASSWORD": CLAVE})
        self.assertEqual(codigo, 0)
        self.assertFalse(get_user_model().objects.filter(username="adm").exists())

    def test_crea_el_superusuario_con_la_clave_del_entorno(self):
        codigo, salida = ejecutar({"BOOTSTRAP_ADMIN": "true", "DJANGO_SUPERUSER_USERNAME": "adm", "DJANGO_SUPERUSER_PASSWORD": CLAVE})
        self.assertEqual(codigo, 0)
        usuario = get_user_model().objects.get(username="adm")
        self.assertTrue(usuario.is_superuser and usuario.is_staff)
        self.assertTrue(usuario.check_password(CLAVE))
        self.assertNotIn(CLAVE, salida)  # la contraseña nunca se imprime

    def test_es_idempotente_y_no_cambia_una_cuenta_existente(self):
        get_user_model().objects.create_user("adm", password="otra-clave-ya-existente-1")
        codigo, _ = ejecutar({"BOOTSTRAP_ADMIN": "true", "DJANGO_SUPERUSER_USERNAME": "adm", "DJANGO_SUPERUSER_PASSWORD": CLAVE})
        self.assertEqual(codigo, 0)
        self.assertTrue(get_user_model().objects.get(username="adm").check_password("otra-clave-ya-existente-1"))

    def test_rechaza_una_clave_debil(self):
        codigo, _ = ejecutar({"BOOTSTRAP_ADMIN": "true", "DJANGO_SUPERUSER_USERNAME": "adm", "DJANGO_SUPERUSER_PASSWORD": "123"})
        self.assertEqual(codigo, 1)
        self.assertFalse(get_user_model().objects.filter(username="adm").exists())

    def test_falla_si_faltan_las_variables(self):
        codigo, _ = ejecutar({"BOOTSTRAP_ADMIN": "true"})
        self.assertEqual(codigo, 1)
