"""Casos negativos: entradas inválidas y acciones no permitidas."""
import logging
import uuid

import pytest

from pages.cart_page import CartPage
from utils.data import product

pytestmark = pytest.mark.negative
log = logging.getLogger("liverpool.tests")


def _fake_email() -> str:
    # Correo inexistente: así nunca se bloquea una cuenta real por intentos fallidos.
    return f"qa.auto.{uuid.uuid4().hex[:8]}@example.com"


def test_cn01_login_contrasena_incorrecta(anon_home):
    login = anon_home.go_to_login()
    login.login(_fake_email(), "ContrasenaIncorrecta#123")
    assert login.error_message(), "No se mostró mensaje de error con credenciales inválidas"
    assert not anon_home.is_logged_in(timeout=2)


def test_cn02_login_correo_formato_invalido(anon_home):
    # El formulario pide correo y contraseña en la misma pantalla (RN01): se llenan ambos para que la
    # validación que se pruebe sea la del correo y no la del campo vacío.
    login = anon_home.go_to_login()
    login.login("correo-sin-arroba", "ContrasenaDePrueba#123")
    error = login.error_message(timeout=5) or login.html5_validation_message()
    assert login.is_on_login(), "Con un correo inválido no debería salir del login"
    assert error, "El sitio no indicó que el correo es inválido"


def test_cn04_busqueda_sin_resultados(home):
    results = home.search("xqzw" + uuid.uuid4().hex[:10])
    assert results.wait_for_results() == "empty" or results.has_no_results_message()
    assert not results.has_server_error()


@pytest.mark.parametrize(
    "payload",
    ["<script>alert('xss')</script>", "' OR '1'='1' --"],
    ids=["xss", "sql_injection"],
)
def test_cn06_busqueda_con_inyeccion_es_segura(home, payload):
    """Seguro = no se ejecuta el script y el sitio responde normal o el firewall bloquea la petición (RN21).
    Falla con un error de servidor real o con una página que no es del sitio."""
    results = home.search(payload, navigation="optional")
    assert not results.alert_present(), "Se ejecutó JavaScript inyectado (XSS)"
    if results.is_waf_blocked():
        log.info("CN06: el firewall bloqueó el payload %r (comportamiento seguro)", payload)
        return
    if results.navigated:
        results.wait_for_results(timeout=10)
    assert not results.alert_present(), "Se ejecutó JavaScript inyectado (XSS)"
    assert not results.has_server_error(), "El payload provocó un error del servidor"
    assert results.is_liverpool_page(), f"La respuesta no es una página del sitio: {results.url}"


def test_cn07_zapato_sin_talla_no_se_agrega(clean_bag):
    p = product("botas_hombre")
    pdp = clean_bag.search(p["busqueda"]).open_product_for(p)
    if not pdp.requires_size():
        pytest.skip("El producto elegido no tiene selector de talla")
    if pdp.is_add_to_bag_enabled():
        pdp.add_to_bag(select_size=False)
        assert pdp.size_required_message_visible() or not pdp.wait_added(0, timeout=5), \
            "Se agregó un zapato sin seleccionar talla"
    assert CartPage(pdp.driver).open().is_empty()


def test_cn08_checkout_con_bolsa_vacia(clean_bag):
    cart = CartPage(clean_bag.driver).open()
    assert cart.is_empty()
    assert not cart.is_checkout_available(), "Con la bolsa vacía no debería poder ir a pagar"
