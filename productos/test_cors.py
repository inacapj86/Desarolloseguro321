"""CORS: solo el origen autorizado recibe permiso del navegador.

Estas pruebas comprueban las cabeceras que envía el servidor. La demostración
en el navegador (DevTools) se documenta aparte, porque Postman o curl no aplican CORS.
"""
from django.test import SimpleTestCase, override_settings

PERMITIDO = "http://localhost:5500"
AJENO = "http://127.0.0.1:5500"


@override_settings(CORS_ALLOWED_ORIGINS=[PERMITIDO], SECURE_SSL_REDIRECT=False)
class CorsTests(SimpleTestCase):
    def test_origen_autorizado_recibe_la_cabecera(self):
        r = self.client.get("/api/productos/", headers={"origin": PERMITIDO})
        self.assertEqual(r.headers.get("Access-Control-Allow-Origin"), PERMITIDO)

    def test_origen_no_autorizado_no_recibe_la_cabecera(self):
        r = self.client.get("/api/productos/", headers={"origin": AJENO})
        self.assertNotIn("Access-Control-Allow-Origin", r.headers)

    def test_preflight_autorizado(self):
        r = self.client.options("/api/productos/", headers={
            "origin": PERMITIDO, "access-control-request-method": "POST",
            "access-control-request-headers": "authorization,content-type"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["Access-Control-Allow-Origin"], PERMITIDO)
        self.assertIn("authorization", r.headers["Access-Control-Allow-Headers"].lower())
        self.assertIn("POST", r.headers["Access-Control-Allow-Methods"])

    def test_preflight_de_un_origen_no_autorizado(self):
        r = self.client.options("/api/productos/", headers={
            "origin": AJENO, "access-control-request-method": "POST",
            "access-control-request-headers": "authorization,content-type"})
        self.assertNotIn("Access-Control-Allow-Origin", r.headers)

    def test_no_se_usa_comodin_ni_credenciales(self):
        r = self.client.get("/api/productos/", headers={"origin": PERMITIDO})
        self.assertNotEqual(r.headers.get("Access-Control-Allow-Origin"), "*")
        self.assertNotIn("Access-Control-Allow-Credentials", r.headers)
        r = self.client.get("/api/productos/", headers={"origin": "null"})
        self.assertNotIn("Access-Control-Allow-Origin", r.headers)

    def test_las_rutas_fuera_de_la_api_no_reciben_cors(self):
        r = self.client.get("/login/", headers={"origin": PERMITIDO})
        self.assertNotIn("Access-Control-Allow-Origin", r.headers)


@override_settings(CORS_ALLOWED_ORIGINS=[], SECURE_SSL_REDIRECT=False)
class CorsSinOrigenesTests(SimpleTestCase):
    def test_sin_origenes_configurados_no_se_autoriza_ninguno(self):
        r = self.client.get("/api/productos/", headers={"origin": PERMITIDO})
        self.assertNotIn("Access-Control-Allow-Origin", r.headers)
