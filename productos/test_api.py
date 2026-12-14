"""Pruebas de la API REST (Evaluación 4).

Cubren, entre otras, las cuatro pruebas pedidas por la guía:
  1. operación válida          -> test_crear_producto_valido_...
  2. entrada inválida          -> test_crear_con_entrada_invalida_...
  3. solicitud sin autenticar  -> test_sin_token_...
  4. operación sin permiso     -> test_usuario_no_puede_..._ajeno
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Producto

CLAVE = "Clave-De-Prueba-123"
LISTA = "/api/productos/"


def detalle(pk):
    return f"/api/productos/{pk}/"


@override_settings(SECURE_SSL_REDIRECT=False)
class ApiBase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.ana = User.objects.create_user("ana", password=CLAVE)
        cls.beto = User.objects.create_user("beto", password=CLAVE)
        cls.jefa = User.objects.create_user("jefa", password=CLAVE, is_staff=True)
        cls.p_ana = Producto.objects.create(
            nombre="De Ana", descripcion="x", precio=Decimal("10"), stock=5,
            costo_interno=Decimal("4.50"), propietario=cls.ana)
        cls.p_beto = Producto.objects.create(
            nombre="De Beto", descripcion="x", precio=Decimal("20"), stock=7,
            costo_interno=Decimal("9.00"), propietario=cls.beto)

    def setUp(self):
        cache.clear()  # reinicia los contadores del límite de intentos

    def como(self, usuario):
        token, _ = Token.objects.get_or_create(user=usuario)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)

    @staticmethod
    def datos(**cambios):
        base = {"nombre": "Cuaderno", "descripcion": "Cuaderno universitario", "precio": "19.99", "stock": 50}
        base.update(cambios)
        return base


class LoginApiTests(ApiBase):
    def test_login_valido_devuelve_token(self):
        r = self.client.post("/api/auth/token/", {"username": "ana", "password": CLAVE}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["token"], Token.objects.get(user=self.ana).key)
        self.assertFalse(r.json()["es_personal"])

    def test_login_con_credenciales_invalidas_responde_401_y_no_crea_token(self):
        r = self.client.post("/api/auth/token/", {"username": "ana", "password": "incorrecta"}, format="json")
        self.assertEqual(r.status_code, 401)
        self.assertNotIn("token", r.json())
        self.assertFalse(Token.objects.filter(user=self.ana).exists())

    def test_login_sin_campos_responde_400(self):
        r = self.client.post("/api/auth/token/", {"username": "ana"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_login_limita_los_intentos_por_usuario(self):
        for _ in range(10):
            r = self.client.post("/api/auth/token/", {"username": "ana", "password": "mala"}, format="json")
            self.assertEqual(r.status_code, 401)
        r = self.client.post("/api/auth/token/", {"username": "ana", "password": CLAVE}, format="json")
        self.assertEqual(r.status_code, 429)  # bloqueado aunque ahora la clave sea correcta

    def test_logout_invalida_el_token(self):
        self.como(self.ana)
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get(LISTA).status_code, 401)


class OperacionValidaTests(ApiBase):
    def test_crear_producto_valido_asigna_propietario_y_oculta_campos_internos(self):
        self.como(self.ana)
        r = self.client.post(LISTA, self.datos(), format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Producto.objects.get(pk=r.json()["id"]).propietario, self.ana)
        self.assertNotIn("costo_interno", r.json())
        self.assertNotIn("propietario", r.json())

    def test_listado_solo_muestra_los_productos_propios(self):
        self.como(self.ana)
        r = self.client.get(LISTA)
        self.assertEqual(r.status_code, 200)
        self.assertEqual([p["nombre"] for p in r.json()], ["De Ana"])

    def test_el_propietario_enviado_por_el_cliente_se_ignora(self):
        self.como(self.ana)
        r = self.client.post(LISTA, self.datos(propietario=self.beto.pk, id=999), format="json")
        self.assertEqual(r.status_code, 201)
        creado = Producto.objects.get(pk=r.json()["id"])
        self.assertEqual(creado.propietario, self.ana)
        self.assertNotEqual(creado.pk, 999)

    def test_editar_y_eliminar_un_producto_propio(self):
        self.como(self.ana)
        r = self.client.patch(detalle(self.p_ana.pk), {"stock": 9}, format="json")
        self.assertEqual(r.status_code, 200)
        self.p_ana.refresh_from_db()
        self.assertEqual(self.p_ana.stock, 9)
        self.assertEqual(self.client.delete(detalle(self.p_ana.pk)).status_code, 204)
        self.assertFalse(Producto.objects.filter(pk=self.p_ana.pk).exists())

    def test_las_respuestas_no_se_guardan_en_cache(self):
        self.como(self.ana)
        self.assertIn("no-store", self.client.get(LISTA)["Cache-Control"])


class EntradaInvalidaTests(ApiBase):
    def test_crear_con_entrada_invalida_responde_400_y_no_cambia_la_base(self):
        self.como(self.ana)
        total = Producto.objects.count()
        invalidas = [
            ({"precio": "-5"}, "precio"),
            ({"precio": "0"}, "precio"),
            ({"precio": "1.234"}, "precio"),
            ({"precio": "abc"}, "precio"),
            ({"stock": -1}, "stock"),
            ({"stock": 10001}, "stock"),
            ({"nombre": "   "}, "nombre"),
            ({"nombre": "x" * 101}, "nombre"),
            ({"descripcion": ""}, "descripcion"),
        ]
        for cambio, campo in invalidas:
            r = self.client.post(LISTA, self.datos(**cambio), format="json")
            self.assertEqual(r.status_code, 400, cambio)
            self.assertIn(campo, r.json(), cambio)
        self.assertEqual(Producto.objects.count(), total)

    def test_faltan_campos_obligatorios(self):
        self.como(self.ana)
        r = self.client.post(LISTA, {"nombre": "Solo nombre"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Producto.objects.filter(nombre="Solo nombre").count(), 0)

    def test_actualizar_con_entrada_invalida_no_modifica_el_registro(self):
        self.como(self.ana)
        r = self.client.put(detalle(self.p_ana.pk), self.datos(precio="-1"), format="json")
        self.assertEqual(r.status_code, 400)
        self.p_ana.refresh_from_db()
        self.assertEqual((self.p_ana.nombre, self.p_ana.precio, self.p_ana.stock), ("De Ana", Decimal("10.00"), 5))

    def test_solo_se_acepta_json(self):
        self.como(self.ana)
        r = self.client.post(LISTA, self.datos(), format="multipart")
        self.assertEqual(r.status_code, 415)


class SinAutenticacionTests(ApiBase):
    def test_sin_token_ninguna_ruta_privada_responde(self):
        total = Producto.objects.count()
        pk = self.p_ana.pk
        pedidos = [
            self.client.get(LISTA), self.client.post(LISTA, self.datos(), format="json"),
            self.client.get(detalle(pk)), self.client.put(detalle(pk), self.datos(), format="json"),
            self.client.patch(detalle(pk), {"stock": 1}, format="json"), self.client.delete(detalle(pk)),
        ]
        for r in pedidos:
            self.assertEqual(r.status_code, 401)
        self.assertEqual(Producto.objects.count(), total)
        self.p_ana.refresh_from_db()
        self.assertEqual(self.p_ana.stock, 5)

    def test_un_token_inventado_se_rechaza(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + "0" * 40)
        self.assertEqual(self.client.get(LISTA).status_code, 401)


class SinPermisoTests(ApiBase):
    def test_usuario_no_puede_ver_modificar_ni_eliminar_un_producto_ajeno(self):
        self.como(self.ana)
        pk = self.p_beto.pk
        self.assertEqual(self.client.get(detalle(pk)).status_code, 404)
        self.assertEqual(self.client.put(detalle(pk), self.datos(nombre="Robado"), format="json").status_code, 404)
        self.assertEqual(self.client.patch(detalle(pk), {"stock": 0}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(detalle(pk)).status_code, 404)
        self.p_beto.refresh_from_db()
        self.assertEqual((self.p_beto.nombre, self.p_beto.stock), ("De Beto", 7))

    def test_cambiar_el_identificador_no_revela_productos_ajenos(self):
        self.como(self.ana)
        propios = {p["id"] for p in self.client.get(LISTA).json()}
        for pk in range(1, self.p_beto.pk + 5):
            esperado = 200 if pk in propios else 404
            self.assertEqual(self.client.get(detalle(pk)).status_code, esperado, pk)

    def test_usuario_normal_no_ve_ni_cambia_el_costo_interno(self):
        self.como(self.ana)
        r = self.client.get(detalle(self.p_ana.pk))
        self.assertNotIn("costo_interno", r.json())
        self.client.patch(detalle(self.p_ana.pk), {"costo_interno": "0.01"}, format="json")
        self.p_ana.refresh_from_db()
        self.assertEqual(self.p_ana.costo_interno, Decimal("4.50"))

    def test_personal_ve_todo_y_puede_editar_el_costo_interno(self):
        self.como(self.jefa)
        r = self.client.get(LISTA)
        self.assertEqual({p["nombre"] for p in r.json()}, {"De Ana", "De Beto"})
        self.assertIn("costo_interno", r.json()[0])
        self.assertEqual(self.client.patch(detalle(self.p_ana.pk), {"costo_interno": "5.25"}, format="json").status_code, 200)
        self.p_ana.refresh_from_db()
        self.assertEqual(self.p_ana.costo_interno, Decimal("5.25"))
