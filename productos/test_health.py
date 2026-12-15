from unittest import mock

from django.test import TestCase, override_settings


@override_settings(SECURE_SSL_REDIRECT=False, APP_REVISION="abc1234")
class HealthzTests(TestCase):
    def test_responde_ok_con_la_revision_publicada(self):
        r = self.client.get("/healthz/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"status": "ok", "revision": "abc1234"})

    def test_no_se_guarda_en_cache(self):
        self.assertIn("no-store", self.client.get("/healthz/")["Cache-Control"])

    def test_no_acepta_otros_metodos(self):
        self.assertEqual(self.client.post("/healthz/").status_code, 200)

    def test_con_la_base_caida_responde_503_sin_detalles(self):
        with self.assertLogs("crud_django.health", level="ERROR"):
            with mock.patch("crud_django.health.connection.cursor", side_effect=Exception("password=secreto host=interno")):
                r = self.client.get("/healthz/")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json(), {"status": "error"})
        self.assertNotIn("secreto", r.content.decode())


class HealthzSinRedireccionTests(TestCase):
    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_la_comprobacion_no_se_redirige_a_https(self):
        r = self.client.get("/healthz/")  # petición http
        self.assertEqual(r.status_code, 200)

    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_el_resto_del_sitio_si_se_redirige(self):
        self.assertEqual(self.client.get("/login/").status_code, 301)
