"""Pruebas unitarias (sin navegador) de la navegación por el menú de categorías."""
import pytest

from pages.category_page import CategoryPage
from utils.data import load_products

pytestmark = pytest.mark.unit


class _Driver:
    current_url = "https://www.liverpool.com.mx/tienda/home"


def _page(monkeypatch, listing_visible: bool, heading: str = "Botas"):
    page = CategoryPage(_Driver())
    calls = []
    monkeypatch.setattr(page, "click_any", lambda loc, timeout=None: calls.append(("menu", loc[0][1])))
    monkeypatch.setattr(page, "_click_and_wait", lambda loc, label: calls.append((label, loc[0][1])))
    monkeypatch.setattr(page, "is_visible", lambda loc, timeout=3: listing_visible)
    monkeypatch.setattr(page, "heading", lambda: heading)
    monkeypatch.setattr(page, "filter_brand", lambda brand: calls.append(("marca", brand)))
    return page, calls


def test_todos_los_productos_tienen_ruta_de_menu():
    for p in load_products():
        assert p.get("menu", {}).get("ruta"), f"{p['id']} no tiene ruta de menú"
        assert all(s.strip() for s in p["menu"]["ruta"]), f"{p['id']} tiene un paso vacío"


def test_productos_con_marca_en_el_examen_filtran_por_marca():
    marcas = {p["id"]: p["menu"].get("marca") for p in load_products()}
    assert marcas["computadora_lenovo"] == "LENOVO"
    assert marcas["pantalla_sony"] == "SONY"


def test_menu_recorre_la_ruta_en_orden(monkeypatch):
    page, calls = _page(monkeypatch, listing_visible=True)
    listing = page.browse(["Zapatos", "Hombre", "Botas"])
    labels = [c[0] for c in calls]
    assert labels == ["menu", "menú Zapatos", "menú Hombre", "menú Botas"]
    assert "role='dialog'" in calls[1][1], "La categoría principal debe buscarse dentro del panel del menú"
    assert "not(ancestor::*[@role='dialog'])" in calls[2][1], "Las subcategorías no deben tomarse del panel"
    assert listing.category_name == "Botas"


def test_portada_sin_listado_abre_ver_todo(monkeypatch):
    page, calls = _page(monkeypatch, listing_visible=False, heading="Perfumes")
    page.browse(["Belleza", "Perfumes"])
    assert calls[-1][0] == "menú Ver todo"


def test_filtro_de_marca_se_aplica_al_final(monkeypatch):
    page, calls = _page(monkeypatch, listing_visible=True, heading="Laptops")
    listing = page.browse(["Electrónica", "Computación", "Laptops"], brand="LENOVO")
    assert calls[-1] == ("marca", "LENOVO")
    assert listing.category_name == "Laptops"


def test_opcion_de_marca_no_confunde_marcas_parecidas():
    xpath = CategoryPage.brand_option("LENOVO")[0][1]
    assert "='lenovo'" in xpath  # igualdad exacta: no elige "LENOVO THINK"
