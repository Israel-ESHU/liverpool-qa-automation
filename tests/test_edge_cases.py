"""Edge cases: límites de entrada, duplicados, persistencia y navegación."""
import pytest

from pages.cart_page import CartPage
from pages.product_page import ProductPage
from pages.brand_landing_page import BrandLandingPage
from utils.data import product

pytestmark = pytest.mark.edge


# Una sola entrada combina mayúsculas, acento de más y espacios; minúsculas ya lo cubre CF05 ("mocasines hombre").
def test_ce01_busqueda_tolera_mayusculas_acentos_y_espacios(home):
    term = "   MOCASÍNES   "
    assert home.search(term).has_results(), f"'{term}' no devolvió productos"


# CE02 agrupa los antiguos CE02 (texto largo) y CE03 (caracteres especiales); símbolos y emoji van juntos
# porque el sitio los trata igual (no navega, RN06).
@pytest.mark.parametrize("term", ["xbox " * 100, "#$%&/()😀", "ñandú"],
                         ids=["500_caracteres", "simbolos_y_emoji", "enie"])
def test_ce02_busqueda_entradas_limite(home, term):
    # Con símbolos o emoji el buscador no navega (RN06); sólo se espera el listado si hubo navegación.
    results = home.search(term, navigation="optional")
    if results.navigated:
        results.wait_for_results(timeout=10)
    assert not results.has_server_error(), f"'{term[:30]}' provocó error del servidor"
    # El título de resultados es el término buscado, no "Liverpool": se valida dominio + buscador visible.
    assert results.is_waf_blocked() or results.is_liverpool_page(), f"La página no es del sitio: {results.url}"


def test_ce04_mismo_producto_dos_veces(clean_bag):
    p = product("perfume")
    pdp = clean_bag.search(p["busqueda"]).open_product_for(p)
    pdp.add_to_bag()
    assert pdp.wait_added(0)
    pdp.close_added_modal()
    pdp.driver.refresh()
    pdp.wait_loaded()
    pdp.add_to_bag()
    assert pdp.wait_added(1), "No hubo confirmación de la segunda unidad"
    cart = CartPage(pdp.driver).open()
    assert cart.contains_product(pdp.slug)
    # Se valida con el resumen de la bolsa ("Subtotal (N productos)"), no con el contador del header.
    assert cart.units_in_summary() == 2, f"La bolsa muestra {cart.units_in_summary()} unidades, se esperaban 2"
    assert cart.line_count() in (1, 2)  # RN20: 1 línea con cantidad 2, o 2 líneas


# CE05 (recargar la bolsa) quedó dentro de CF05 y CE06 (botón atrás) dentro de CF03.


def test_ce07_url_de_producto_inexistente(home):
    """Criterio: un producto inexistente debe mostrar "Página no encontrada", igual que un producto retirado
    (DEF-01). Ver el header sin ese aviso no basta (RN16)."""
    home.driver.get("https://www.liverpool.com.mx/tienda/pdp/producto-que-no-existe/9999999999999")
    pdp = ProductPage(home.driver)
    shown = pdp.is_visible(pdp.NOT_FOUND, timeout=15)
    pdp.record_evidence("ce07_producto_inexistente")
    assert shown, f"Tras 15 s no se mostró 'Página no encontrada' para un producto inexistente: {pdp.url}"
    assert not pdp.has_server_error()


# Las búsquedas que coinciden con una marca de consolas redirigen a su página de marca, cuya sección Consolas
# debe listar consolas. Xbox vigila que no vuelva DEF-03 (sección vacía; corregido en el sitio el 18-dic-2026).
@pytest.mark.parametrize("brand,section", [
    ("xbox", "Consolas"),
    ("playstation", "Consolas"),
], ids=["xbox", "playstation"])
def test_ce10_busqueda_de_marca_lleva_a_pagina_de_marca(home, brand, section):
    results = home.search(brand)
    state = results.wait_for_results()
    assert state == "brand_landing", f"'{brand}' no redirigió a una página de marca (estado={state}, URL={results.url})"
    listing = BrandLandingPage(home.driver).open_section(section)
    assert listing.has_results(), f"La sección '{section}' de {brand} no mostró productos: {listing.url}"
