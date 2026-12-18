"""Panel lateral de tallas y validación de la ficha, sin navegador.

Panel: en algunas fichas (mocasines) la talla se elige en un panel lateral que tarda en cerrarse y tapa
"Agregar a mi bolsa". La talla sólo se da por elegida cuando un clic en el centro del botón llegaría al botón.
"""
from types import SimpleNamespace

import pytest

from pages import product_page
from pages.product_page import ProductPage
from tests.test_functional import assert_ficha_corresponde
from utils.data import product

pytestmark = pytest.mark.unit


class FakeEl:
    def __init__(self, text="", on_click=None, displayed=True):
        self.text = text
        self._on_click = on_click
        self.displayed = displayed

    def is_displayed(self):
        return self.displayed

    def click(self):
        if self._on_click:
            self._on_click()


class FakePanelDriver:
    """Ficha con talla pendiente. Con `panel=True` las opciones sólo aparecen al abrir el selector;
    `blockers` es lo que hay en el centro del botón en cada comprobación (None = el botón está libre)."""

    current_url = "https://www.liverpool.com.mx/tienda/pdp/mocasin-para-hombre/1187224321"

    def __init__(self, blockers, panel=True):
        self.blockers = list(blockers)
        self.blocker_checks = 0
        self.panel_open = not panel
        self.size_selected = False
        self.label = FakeEl("Tamaño: Selecciona una opción", on_click=self._open_panel)
        self.option = FakeEl("25 cm", on_click=self._select)
        self.button = FakeEl("Agregar a mi bolsa")

    def _open_panel(self):
        self.panel_open = True

    def _select(self):
        self.size_selected = True
        self.option.displayed = False  # la opción se oculta aunque el panel todavía tape el botón

    def find_elements(self, by, value):
        if "Selecciona una opción" in value:
            return [] if self.size_selected else [self.label]
        if value == "opc_pdp_addCartButton":
            return [self.button]
        return []  # sin <select> de talla ni botón "Aplicar"

    def execute_script(self, script, *args):
        if script is product_page._FIRST_SIZE_OPTION_JS:
            return self.option if self.panel_open else None
        if script is product_page._BLOCKER_AT_CENTER_JS:
            self.blocker_checks += 1
            return self.blockers.pop(0) if len(self.blockers) > 1 else self.blockers[0]
        return None  # scrollIntoView


def test_panel_de_tallas_espera_a_que_el_boton_quede_libre():
    panel = "<p class='panel-tallas'>"
    driver = FakePanelDriver([panel, panel, None])
    assert ProductPage(driver, timeout=2).select_first_available_size() == "25 cm"
    assert driver.blocker_checks == 3, "Debe seguir comprobando hasta que el botón deje de estar tapado"


def test_panel_de_tallas_que_sigue_tapando_el_boton_falla_con_el_elemento():
    driver = FakePanelDriver(["<p class='panel-tallas'>"])
    page = ProductPage(driver, timeout=2)
    page.SIZE_PANEL_CLOSE_SECONDS = 0.5
    with pytest.raises(AssertionError, match="sigue tapado por <p class='panel-tallas'>"):
        page.select_first_available_size()
    # La opción ya no se ve: esperar sólo a que se oculte habría dejado pasar el botón tapado.
    assert driver.option.displayed is False


def test_talla_sin_panel_no_revisa_el_boton():
    driver = FakePanelDriver(["<p class='no-deberia-consultarse'>"], panel=False)
    assert ProductPage(driver, timeout=2).select_first_available_size() == "25 cm"
    assert driver.blocker_checks == 0


def test_boton_no_visible_se_reporta_como_tapado():
    driver = FakePanelDriver([None])
    driver.button.displayed = False
    assert "no visible" in ProductPage(driver, timeout=2).add_to_bag_blocker()


def ficha(brand, name, url, breadcrumb=""):
    return SimpleNamespace(brand=brand, name=name, url=url, description=f"{brand} {name} {url}",
                           product_code="", slug=url.rsplit("/", 1)[-1], breadcrumb=breadcrumb)


PDP = "https://www.liverpool.com.mx/tienda/pdp"


def test_ficha_de_perfume_exige_alguna_de():
    perfume = product("perfume")
    assert_ficha_corresponde(ficha("FERRIONI", "Eau de parfum floral para mujer", f"{PDP}/eau-de-parfum-floral/1137285114"),
                             perfume)
    with pytest.raises(AssertionError, match="Producto incorrecto para perfume"):
        assert_ficha_corresponde(ficha("NIVEA", "Crema corporal hidratante 400 ml", f"{PDP}/crema-corporal/1100000001"),
                                 perfume)


def test_ficha_de_xbox_aplica_las_exclusiones():
    xbox = product("xbox")
    with pytest.raises(AssertionError, match="Producto incorrecto para xbox"):
        assert_ficha_corresponde(ficha("MICROSOFT", "Control inalámbrico para consola Xbox",
                                       f"{PDP}/control-inalambrico-xbox/1100000002", "Home > Videojuegos > Consolas Xbox"),
                                 xbox)
