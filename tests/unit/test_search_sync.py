"""Pruebas unitarias SIN navegador de la sincronización de búsqueda y de los listados (CF03, CF05).

Usan un driver simulado que reproduce lo que mostró diagnostico.log:
la home con carruseles, enlaces que quedan stale a mitad de la lectura y un listado que se renderiza en tandas.
Se ejecutan en segundos y no dependen de liverpool.com.mx:  pytest -m unit
"""
import pytest
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException

from pages.home_page import HomePage
from pages.search_results_page import SearchResultsPage

pytestmark = pytest.mark.unit


def row(slug, text, excluded=False, visible=True):
    return {"href": f"https://www.liverpool.com.mx/tienda/pdp/{slug}/1", "text": text, "visible": visible,
            "excluded": excluded, "container": "section.carousel" if excluded else "ul.plp", "y": 0}


HOME_CAROUSEL = [row("apple-iphone-17", "iPhone 17", excluded=True), row("videojuego-x", "Videojuego", excluded=True)]
BOTAS_1 = [row("bota-casual-hombre", "Bota casual hombre"), row("bota-piel-hombre", "Bota piel hombre")]
BOTAS_2 = BOTAS_1 + [row("bota-trabajo-hombre", "Bota de trabajo hombre")]


class FakeElement:
    def is_displayed(self):
        return True

    def is_enabled(self):  # usado por EC.staleness_of: un elemento vivo no lanza excepción
        return True


class FakeDriver:
    """Cada lectura del listado consume el siguiente 'frame' de la secuencia.
    Un frame puede ser una lista de filas o la excepción StaleElementReferenceException."""

    def __init__(self, frames, url="https://www.liverpool.com.mx/tienda?s=botas%20hombre", url_after=None):
        self.frames = list(frames)
        self.visited: list[str] = []
        self._url = url
        self.url_after = url_after  # (n_llamadas, nueva_url) para simular la transición
        self.url_calls = 0

    @property
    def current_url(self):
        self.url_calls += 1
        if self.url_after and self.url_calls >= self.url_after[0]:
            return self.url_after[1]
        return self._url

    title = "Liverpool (simulado)"

    def get(self, url):
        self.visited.append(url)

    def save_screenshot(self, path):
        self.screenshots = getattr(self, "screenshots", []) + [path]
        return True

    def find_elements(self, by, value):
        # Sólo existen enlaces de producto; "li.m-product__card" da 0 elementos, como en el sitio real.
        if "/pdp/" in value and "m-product__card" not in value:
            return [FakeElement()]
        return []

    def execute_script(self, script, *args):
        if "readyState" in script:
            return "complete"
        frame = self.frames.pop(0) if len(self.frames) > 1 else self.frames[0]
        if isinstance(frame, type) and issubclass(frame, Exception):
            raise frame("simulado")
        return frame


def test_listado_se_acepta_solo_cuando_es_estable_y_relocaliza_stale():
    # stale -> render parcial -> render completo -> completo otra vez (estable)
    frames = [StaleElementReferenceException, HOME_CAROUSEL + BOTAS_1, HOME_CAROUSEL + BOTAS_2, HOME_CAROUSEL + BOTAS_2]
    page = SearchResultsPage(FakeDriver(frames), timeout=10)
    assert page.wait_for_results() == "results"
    hrefs = [p["href"] for p in page.products()]
    assert len(hrefs) == 3, "Debe esperar a que termine el render (3 botas), no quedarse con la tanda parcial"
    assert not any("iphone" in h or "videojuego" in h for h in hrefs), "Los carruseles deben excluirse"


def test_open_product_mantiene_validacion_de_botas(monkeypatch):
    # Sólo hay productos ajenos fuera de carruseles: la aserción de 'bota' debe fallar (no se relaja 'debe_contener').
    ajenos = [row("apple-iphone-17", "iPhone 17"), row("videojuego-x", "Videojuego")]
    page = SearchResultsPage(FakeDriver([ajenos]), timeout=5)
    with pytest.raises(AssertionError, match="Ningún producto coincide"):
        page.open_product(["bota"], [])


def test_listado_que_nunca_se_estabiliza_reporta_timeout():
    frames = [BOTAS_1, BOTAS_2] * 20  # cambia en cada lectura
    page = SearchResultsPage(FakeDriver(frames), timeout=2)
    assert page.wait_for_results() == "timeout"


def test_stale_permanente_no_se_oculta_reporta_timeout():
    page = SearchResultsPage(FakeDriver([StaleElementReferenceException]), timeout=2)
    assert page.wait_for_results() == "timeout"


def test_transicion_espera_cambio_de_url():
    home_url = "https://www.liverpool.com.mx/tienda/home"
    driver = FakeDriver([[]], url=home_url, url_after=(4, "https://www.liverpool.com.mx/tienda?s=botas%20hombre"))
    HomePage(driver, timeout=5)._wait_for_transition(home_url, FakeElement())
    assert "s=botas" in driver.current_url


def test_sin_transicion_falla_explicitamente():
    home_url = "https://www.liverpool.com.mx/tienda/home"
    driver = FakeDriver([[]], url=home_url)
    with pytest.raises(TimeoutException):
        HomePage(driver, timeout=1)._wait_for_transition(home_url, FakeElement())


# Listado real de "botas hombre": el patrocinado de niño va primero y se repite.
REAL_BOTAS = [
    row("bota-de-piel-para-ni%c3%b1o", "Patrocinado HUGO Bota de piel para niño $2,89900"),
    row("bota-vaqueras-de-piel-para-hombre", "CALIFORNIA Bota Vaqueras de piel para hombre $1,18900"),
    row("botin-de-piel-para-hombre", "LEVI'S Botín de piel para hombre $1,94900"),
    row("bota-de-piel-para-ni%c3%b1o", "Patrocinado HUGO Bota de piel para niño $2,89900"),
]


def test_open_product_omite_patrocinados(monkeypatch):
    monkeypatch.setattr("pages.product_page.ProductPage.wait_loaded", lambda self: self)
    driver = FakeDriver([REAL_BOTAS])
    page = SearchResultsPage(driver, timeout=5)
    page.open_product(["bota"], [])
    assert driver.visited == ["https://www.liverpool.com.mx/tienda/pdp/bota-vaqueras-de-piel-para-hombre/1"]
    assert len(page.sponsored_products()) == 1, "El patrocinado repetido debe contarse una sola vez"


def test_pagina_de_marca_se_detecta_sin_esperar_el_listado():
    driver = FakeDriver([HOME_CAROUSEL], url="https://www.liverpool.com.mx/tienda/xbox/catst91194541")
    page = SearchResultsPage(driver, timeout=5)
    page.BRAND_LANDING_CHECK_SECONDS = 1
    assert page.wait_for_results() == "brand_landing"


def test_pagina_de_marca_sin_seccion_definida_falla_explicitamente():
    driver = FakeDriver([HOME_CAROUSEL], url="https://www.liverpool.com.mx/tienda/xbox/catst91194541")
    page = SearchResultsPage(driver, timeout=5)
    page.BRAND_LANDING_CHECK_SECONDS = 1
    with pytest.raises(AssertionError, match="landing_subcategoria"):
        page.open_product(["xbox"], [])


class FakeTextElement(FakeElement):
    def __init__(self, text):
        self.text = text

    def click(self):
        pass


class FakePdpDriver:
    """Ficha simulada: `present` mapea fragmentos de localizador -> texto del elemento visible."""

    def __init__(self, present, url="https://www.liverpool.com.mx/tienda/pdp/laptop-ideapad-slim/1189787738"):
        self.present = present
        self.current_url = url

    def find_elements(self, by, value):
        # "h1" sólo coincide exacto (el XPath de la marca también contiene "h1")
        return [FakeTextElement(t) for frag, t in self.present.items()
                if frag == value or (frag != "h1" and frag in value)]

    title = "Liverpool (simulado)"

    def execute_script(self, script, *args):
        return "complete"

    def save_screenshot(self, path):
        return True


def test_ficha_inexistente_falla_con_mensaje_explicito():
    from pages.product_page import ProductNotFoundError, ProductPage

    page = ProductPage(FakePdpDriver({"Página no encontrada": "Página no encontrada"}), timeout=2)
    with pytest.raises(ProductNotFoundError, match="no existe"):
        page.wait_loaded()
    assert page.exists() is False


def test_ficha_valida_incluye_marca_y_codigo():
    from pages.product_page import ProductPage

    driver = FakePdpDriver({
        "h1": "Laptop IDEAPAD Slim 15.6 pulgadas",
        "preceding::a": "LENOVO",
        "Código de producto": "Código de producto: 1189787738",
    })
    page = ProductPage(driver, timeout=2).wait_loaded()
    assert "LENOVO" in page.description and "IDEAPAD" in page.description
    assert page.product_code == page.slug == "1189787738"


def test_sesion_se_detecta_por_el_saludo_de_la_home():
    from pages.base_page import BasePage

    driver = FakePdpDriver({"'Hola,'": "Hola, Cliente"}, url="https://www.liverpool.com.mx/tienda/home")
    assert BasePage(driver).is_logged_in(timeout=1) is True


def test_sin_saludo_no_hay_sesion():
    from pages.base_page import BasePage

    driver = FakePdpDriver({}, url="https://www.liverpool.com.mx/tienda/home")
    assert BasePage(driver).is_logged_in(timeout=0.5) is False


def test_talla_pendiente_se_detecta_por_la_etiqueta():
    from pages.product_page import ProductPage

    sin_talla = FakePdpDriver({"Seleccione una opción": "Tamaño: Seleccione una opción"})
    con_talla = FakePdpDriver({})
    assert ProductPage(sin_talla).requires_size() is True
    assert ProductPage(con_talla).requires_size() is False


def test_bloqueo_del_firewall_no_es_error_de_servidor():
    from pages.base_page import BasePage

    page = BasePage(FakePdpDriver({"Access Denied": "Access Denied"}))
    assert page.is_waf_blocked() is True
    assert page.has_server_error() is False


def test_unidades_se_leen_del_resumen_de_la_bolsa():
    from pages.cart_page import CartPage

    assert CartPage(FakePdpDriver({"Subtotal (": "Subtotal (2 productos):"})).units_in_summary() == 2
    assert CartPage(FakePdpDriver({})).units_in_summary() == 0


def test_comprar_usa_el_boton_del_resumen_y_no_el_de_cada_producto():
    from pages.cart_page import CartPage

    first_checkout = CartPage.CHECKOUT[0][1]
    assert "'Comprar'" in first_checkout and "Comprar ahora" not in first_checkout


def test_talla_pendiente_con_la_variante_selecciona():
    from pages.product_page import ProductPage

    mocasin = FakePdpDriver({"Selecciona una opción": "Selecciona una opción"})
    assert ProductPage(mocasin).requires_size() is True


def test_el_id_del_producto_se_conserva_al_ir_a_la_bolsa():
    from pages.product_page import ProductPage

    driver = FakePdpDriver({"h1": "Bota Vaqueras de piel para hombre"},
                           url="https://www.liverpool.com.mx/tienda/pdp/bota-vaqueras-de-piel-para-hombre/99987467803")
    pdp = ProductPage(driver, timeout=2).wait_loaded()
    driver.current_url = "https://www.liverpool.com.mx/tienda/cart"
    assert pdp.slug == "99987467803"


def test_sin_modal_de_garantia_no_se_hace_nada():
    from pages.product_page import ProductPage

    page = ProductPage(FakePdpDriver({}), timeout=2)
    page.WARRANTY_MODAL_SECONDS = 0.5
    assert page.decline_warranty_offer() is False


class FakeDriverConContador(FakeDriver):
    """Como FakeDriver, pero muestra "0 artículos" mientras el listado todavía no trae productos."""

    def find_elements(self, by, value):
        if "0 artículos" in value and self.showing_zero:
            return [FakeTextElement("0 artículos")]
        return super().find_elements(by, value)

    def execute_script(self, script, *args):
        result = super().execute_script(script, *args)
        if isinstance(result, list):
            self.showing_zero = not result
        return result

    showing_zero = True


def test_cero_articulos_momentaneo_no_se_toma_como_sin_resultados():
    # Carga real observada (CF05, mocasines): "0 artículos" un instante y luego el listado.
    frames = [[], BOTAS_1, BOTAS_1]
    page = SearchResultsPage(FakeDriverConContador(frames), timeout=5)
    assert page.wait_for_results() == "results"


def test_cero_articulos_persistente_si_es_sin_resultados():
    page = SearchResultsPage(FakeDriverConContador([[]]), timeout=5)
    assert page.wait_for_results() == "empty"


class FakeBotonRedibujado(FakeTextElement):
    """El primer clic llega cuando la página ya redibujó el botón (stale)."""

    clicks = 0

    def click(self):
        FakeBotonRedibujado.clicks += 1
        if FakeBotonRedibujado.clicks == 1:
            raise StaleElementReferenceException("simulado")


class FakeDriverBolsa(FakePdpDriver):
    def find_elements(self, by, value):
        return [FakeBotonRedibujado("Eliminar")] if "Eliminar" in value else []


def test_clic_se_relocaliza_si_el_boton_se_redibuja():
    from pages.base_page import BasePage

    FakeBotonRedibujado.clicks = 0
    BasePage(FakeDriverBolsa({}), timeout=3).click_any([("xpath", "//button[normalize-space()='Eliminar']")])
    assert FakeBotonRedibujado.clicks == 2


class FakeDriverPaginaNoEncontrada(FakeDriver):
    """Búsqueda válida que el sitio responde con su página de error (DEF-02).
    La página de error también dice "Lo sentimos", igual que una búsqueda vacía."""

    def find_elements(self, by, value):
        if "Página no encontrada" in value or "Lo sentimos" in value:
            return [FakeTextElement("Página no encontrada")]
        return super().find_elements(by, value)


def test_pagina_no_encontrada_no_se_confunde_con_busqueda_vacia():
    driver = FakeDriverPaginaNoEncontrada([[]], url="https://www.liverpool.com.mx/tienda?s=mocasines%20hombre")
    page = SearchResultsPage(driver, timeout=5)
    assert page.wait_for_results() == "not_found"
    assert driver.screenshots, "Debe guardarse evidencia de la página de error"


def test_open_product_explica_la_pagina_no_encontrada():
    driver = FakeDriverPaginaNoEncontrada([[]], url="https://www.liverpool.com.mx/tienda?s=mocasines%20hombre")
    with pytest.raises(AssertionError, match="Página no encontrada"):
        SearchResultsPage(driver, timeout=5).open_product(["mocasin"], [])


class FakeBolsa(FakePdpDriver):
    """Bolsa con N productos. "Eliminar" abre el diálogo; "Aceptar" quita un producto y lo cierra."""

    def __init__(self, lines, dialog_open=False):
        super().__init__({}, url="https://www.liverpool.com.mx/tienda/cart")
        self.lines, self.dialog_open, self.eliminar_clicks = lines, dialog_open, 0

    def find_elements(self, by, value):
        bolsa = self

        class Boton(FakeTextElement):
            def __init__(self, text, action):
                super().__init__(text)
                self.action = action

            def click(self):
                self.action()

        def eliminar():
            bolsa.eliminar_clicks += 1
            bolsa.dialog_open = True

        def aceptar():
            bolsa.lines -= 1
            bolsa.dialog_open = False

        if "Estás seguro" in value and "Aceptar" in value:
            return [Boton("Aceptar", aceptar)] if self.dialog_open else []
        if "Estás seguro" in value:
            return [FakeTextElement("¿Estás seguro de que quieres eliminar este artículo?")] if self.dialog_open else []
        if "normalize-space()='Eliminar'" in value:
            return [Boton("Eliminar", eliminar) for _ in range(self.lines)]
        return []


def test_eliminar_con_dialogo_ya_abierto_no_repite_el_clic():
    from pages.cart_page import CartPage

    bolsa = FakeBolsa(lines=2, dialog_open=True)  # un clic anterior sí llegó y abrió el diálogo
    CartPage(bolsa, timeout=3).remove_first()
    assert bolsa.eliminar_clicks == 0 and bolsa.lines == 1


def test_vaciar_bolsa_quita_uno_por_uno():
    from pages.cart_page import CartPage

    bolsa = FakeBolsa(lines=3)
    CartPage(bolsa, timeout=3).empty()
    assert bolsa.lines == 0 and bolsa.eliminar_clicks == 3


def _pdp_xbox(categoria, nombre):
    from pages.product_page import ProductPage

    driver = FakePdpDriver({"h1": nombre, "readcrumb": categoria, "Código de producto": "Código de producto: 1102041093"},
                           url="https://www.liverpool.com.mx/tienda/pdp/producto-xbox/1102041093")
    return ProductPage(driver, timeout=2).wait_loaded()


def test_xbox_exige_categoria_de_consola():
    from tests.test_functional import assert_ficha_corresponde
    from utils.data import product

    # El nombre pasa los filtros (dice "xbox" y "consola", sin palabras excluidas): sólo la categoría lo detecta.
    base = _pdp_xbox("Home > Videojuegos > Accesorios Xbox", "Base vertical para consola Xbox Series S")
    with pytest.raises(AssertionError, match="no corresponde"):
        assert_ficha_corresponde(base, product("xbox"))
    consola = _pdp_xbox("Microsoft > Consolas Xbox", "Consola Xbox Series S de 512 GB")
    assert_ficha_corresponde(consola, product("xbox"))


def test_xbox_ya_no_tiene_respaldo_a_accesorios():
    from utils.data import product

    assert product("xbox")["landing_subcategoria"] == "Consolas"


def test_sin_existencias_no_se_intenta_agregar():
    from pages.product_page import ProductPage

    page = ProductPage(FakePdpDriver({"No hay existencias": "No hay existencias."}), timeout=2)
    with pytest.raises(AssertionError, match="agotado"):
        page.add_to_bag()


XBOX_SERIES_S = [
    row("star-wars-outlaws-juego-digital-consola-xbox-series", "X-BOX Star Wars Outlaws Juego digital consola Xbox Series S/X"),
    row("cargador-de-pilas-xbox-series-usb-tipo-c", "BIONIK Cargador de pilas Xbox Series USB tipo C"),
    row("consola-xbox-series-s-de-512-gb", "MICROSOFT Consola Xbox Series S de 512 GB"),
]


def test_xbox_elige_la_consola_y_no_juegos_ni_accesorios(monkeypatch):
    from utils.data import product

    monkeypatch.setattr("pages.product_page.ProductPage.wait_loaded", lambda self: self)
    driver = FakeDriver([XBOX_SERIES_S], url="https://www.liverpool.com.mx/tienda?s=xbox%20series%20s")
    SearchResultsPage(driver, timeout=5).open_product_for(product("xbox"))
    assert driver.visited == ["https://www.liverpool.com.mx/tienda/pdp/consola-xbox-series-s-de-512-gb/1"]



class _BlockedElement:
    """Elemento que lanza ElementClickInterceptedException las primeras `blocked` veces."""
    tag_name = "button"
    text = "Agregar a mi bolsa"

    def __init__(self, blocked: int):
        self.blocked = blocked
        self.native_clicks = 0

    def is_displayed(self):
        return True

    def click(self):
        from selenium.common.exceptions import ElementClickInterceptedException
        if self.blocked:
            self.blocked -= 1
            raise ElementClickInterceptedException("Element is not clickable: other element would receive the click: <div class='modal'>")
        self.native_clicks += 1


class _ClickDriver:
    def __init__(self, el):
        self.el = el
        self.js_clicks = 0

    def find_elements(self, by, value):
        return [self.el] if value == "btn" else []

    def execute_script(self, script, *args):
        if "click()" in script:
            self.js_clicks += 1


def test_clic_tapado_se_reintenta_nativo_tras_cerrar_popups():
    from pages.base_page import BasePage
    el = _BlockedElement(blocked=1)
    driver = _ClickDriver(el)
    BasePage(driver, timeout=2).click_any([("css selector", "btn")])
    assert el.native_clicks == 1 and driver.js_clicks == 0


def test_clic_por_javascript_solo_como_ultimo_recurso_y_con_warning(caplog):
    from pages.base_page import BasePage
    el = _BlockedElement(blocked=2)
    driver = _ClickDriver(el)
    with caplog.at_level("WARNING"):
        BasePage(driver, timeout=2).click_any([("css selector", "btn")])
    assert driver.js_clicks == 1
    assert any("clic por JavaScript" in r.message and "<div class='modal'>" in r.message for r in caplog.records)
