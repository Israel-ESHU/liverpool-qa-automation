"""Descarte de fichas inexistentes al abrir un producto del listado (DEF-04), sin navegador."""
import csv

import pytest
from selenium.common.exceptions import TimeoutException

from pages.product_page import ProductNotFoundError, ProductPage
from pages.search_results_page import SearchResultsPage
from utils import broken_links
from utils.data import product

pytestmark = pytest.mark.unit

BASE = "https://www.liverpool.com.mx/tienda/pdp"


def item(slug, pid, text, sponsored=False):
    return {"href": f"{BASE}/{slug}/{pid}", "text": text, "sponsored": sponsored}


CONSOLA_ROTA = item("consola-xbox-series-s-de-1-tb", "1163096729", "MICROSOFT Consola Xbox Series S de 1 TB")
CONTROL = item("control-inalambrico-xbox", "111", "MICROSOFT Control inalámbrico Xbox consola Series")
CONSOLA_OK = item("consola-fija-xbox-series-s-de-1-tb", "1182061367", "MICROSOFT XBOX Consola fija xbox series s de 1 tb")


class Driver:
    def __init__(self):
        self.visited = []
        self.current_url = "https://www.liverpool.com.mx/tienda?s=xbox%20series%20s"

    def get(self, url):
        self.visited.append(url)
        self.current_url = url


@pytest.fixture
def listing(monkeypatch, tmp_path):
    """Listado simulado. `dead` = URLs que muestran 'Página no encontrada'; `errors` = URL -> excepción."""
    state = {"dead": set(), "errors": {}}

    def wait_loaded(page):
        url = page.driver.current_url
        if url in state["errors"]:
            raise state["errors"][url]
        if url in state["dead"]:
            raise ProductNotFoundError(f"La ficha del producto no existe (Página no encontrada): {url}")
        return page

    monkeypatch.setattr(ProductPage, "wait_loaded", wait_loaded)
    monkeypatch.setattr(ProductPage, "record_evidence", lambda page, label: f"reports/evidencia/{label}.png")
    monkeypatch.setattr(broken_links, "REPORT", tmp_path / "enlaces_rotos.csv")

    def make(items):
        page = SearchResultsPage(Driver(), timeout=1)
        page._products = list(items)
        monkeypatch.setattr(page, "wait_for_results", lambda timeout=None: "results")
        return page

    return make, state


def test_ficha_inexistente_se_descarta_con_url_id_motivo_y_evidencia(listing):
    make, state = listing
    state["dead"].add(CONSOLA_ROTA["href"])
    page = make([CONSOLA_ROTA, CONSOLA_OK])
    pdp = page.open_product_for(product("xbox"))
    assert page.driver.visited == [CONSOLA_ROTA["href"], CONSOLA_OK["href"]]
    (descartado,) = pdp.discarded_candidates
    assert descartado["id"] == "1163096729"
    assert descartado["url"] == CONSOLA_ROTA["href"]
    assert "Página no encontrada" in descartado["motivo"]
    assert descartado["evidencia"].endswith("ficha_inexistente_1163096729.png")


def test_el_sustituto_debe_ser_una_consola_xbox(listing):
    # Entre la consola rota y la válida hay un control: el filtro de xbox lo excluye y no se abre.
    make, state = listing
    state["dead"].add(CONSOLA_ROTA["href"])
    page = make([CONSOLA_ROTA, CONTROL, CONSOLA_OK])
    page.open_product_for(product("xbox"))
    assert CONTROL["href"] not in page.driver.visited
    assert page.driver.visited[-1] == CONSOLA_OK["href"]


def test_maximo_tres_candidatos_y_falla_si_ninguno_existe(listing):
    make, state = listing
    rotas = [item(f"consola-xbox-{n}", str(n), f"MICROSOFT Consola Xbox {n}") for n in range(5)]
    state["dead"].update(r["href"] for r in rotas)
    page = make(rotas)
    with pytest.raises(AssertionError, match="Ningún candidato válido"):
        page.open_product_for(product("xbox"))
    assert len(page.driver.visited) == 3


@pytest.mark.parametrize("error", [TimeoutException("la ficha no cargó"), RuntimeError("inesperado")])
def test_otros_errores_no_se_recuperan(listing, error):
    # Sólo se descarta una ficha confirmada como inexistente: timeouts y errores inesperados se propagan.
    make, state = listing
    state["errors"][CONSOLA_ROTA["href"]] = error
    page = make([CONSOLA_ROTA, CONSOLA_OK])
    with pytest.raises(type(error)):
        page.open_product_for(product("xbox"))
    assert page.driver.visited == [CONSOLA_ROTA["href"]]


def test_sin_descartes_la_lista_queda_vacia(listing):
    make, _ = listing
    pdp = make([CONSOLA_OK]).open_product_for(product("xbox"))
    assert pdp.discarded_candidates == []


def test_descarte_genera_ticket_de_jira(listing):
    make, state = listing
    state["dead"].add(CONSOLA_ROTA["href"])
    make([CONSOLA_ROTA, CONSOLA_OK]).open_product_for(product("xbox"))
    with open(broken_links.REPORT, encoding="utf-8", newline="") as fh:
        (ticket,) = list(csv.DictReader(fh))
    assert ticket["Issue Type"] == "Bug"
    assert '"xbox series s"' in ticket["Summary"] and "1163096729" in ticket["Summary"]
    assert CONSOLA_ROTA["href"] in ticket["Description"]
    assert "ficha_inexistente_1163096729.png" in ticket["Description"]


def test_un_enlace_se_reporta_una_sola_vez(tmp_path):
    report = tmp_path / "enlaces_rotos.csv"
    args = ("perfume", "patrocinado", "BURBERRY Eau de parfum", f"{BASE}/eau-de-parfum/1209259407", "captura.png", "CF09")
    assert broken_links.record(*args, path=report) is True
    assert broken_links.record(*args, path=report) is False
    with open(report, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1 and list(rows[0]) == broken_links.COLUMNS
