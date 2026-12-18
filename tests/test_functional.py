"""Casos funcionales: el flujo que pide el examen.
1. Navegar en productos  2. Agregarlos a la bolsa  3. Ir a 'Comprar ahora' (sin pagar)."""
import pytest

from pages.cart_page import CartPage
from pages.home_page import HomePage
from pages.product_page import ProductPage
from pages.search_results_page import SearchResultsPage, current_test
from utils import broken_links
from utils.data import load_products, product
from utils.text import matches, normalize

PRODUCTS = load_products()
IDS = [p["id"] for p in PRODUCTS]

pytestmark = pytest.mark.functional


# CF01 (la home carga) quedó dentro de CF02: es la precondición del examen ("con una sesión iniciada").
@pytest.mark.smoke
def test_cf02_home_con_sesion_iniciada(logged_home):
    assert "liverpool" in logged_home.title.lower()
    assert logged_home.is_visible(logged_home.SEARCH_INPUT), "No se muestra el buscador"
    assert not logged_home.has_server_error()
    assert logged_home.is_logged_in()


def assert_ficha_corresponde(pdp, p):
    """La ficha abierta es la del producto buscado. Se usa en CF03 y CF05."""
    # Marca + nombre + URL: la marca (p. ej. LENOVO, SONY) se muestra aparte del título en la ficha.
    # Mismos filtros que al elegir en el listado: el perfume no tiene `debe_contener`, sólo `alguna_de`.
    assert matches(pdp.description, p["debe_contener"], p["alguna_de"], p.get("excluir")), \
        f"Producto incorrecto para {p['id']}: {pdp.brand} | {pdp.name} ({pdp.url})"
    if pdp.product_code:
        assert pdp.product_code == pdp.slug, f"El código de la ficha ({pdp.product_code}) no es el del enlace ({pdp.url})"
    if p.get("categoria_esperada"):
        # Categoría real del producto según el sitio (breadcrumb), no sólo su nombre: un cargador o un juego
        # "para Xbox Series" no es una consola.
        category = pdp.breadcrumb
        assert category, f"No se pudo leer la categoría de la ficha de {p['id']}: {pdp.url}"
        assert matches(category, p["categoria_esperada"]), \
            f"{p['id']}: la categoría {category!r} no corresponde a {p['categoria_esperada']} ({pdp.url})"


@pytest.mark.parametrize("p", PRODUCTS, ids=IDS)
def test_cf03_navegar_por_menu_a_producto(home, p):
    """Paso 1 del examen: navegar por el menú de categorías hasta cada producto
    (p. ej. Categorías > Zapatos > Hombre > Botas) y validar listado, filtro de marca y ficha.
    Incluye el antiguo CE06: al regresar de la ficha se conserva el listado."""
    menu = p["menu"]
    listing = home.browse_to(p)
    assert normalize(listing.category_name) == normalize(menu["ruta"][-1]), \
        f"El menú llevó a {listing.category_name!r}, se esperaba {menu['ruta'][-1]!r} ({listing.url})"
    state = listing.wait_for_results()
    assert state == "results", f"La categoría {' > '.join(menu['ruta'])} no mostró productos ({state}): {listing.url}"
    if menu.get("marca"):
        otros = [x["text"][:60] for x in listing.products(include_sponsored=True)
                 if x["text"] and not matches(x["text"], [menu["marca"]])]
        assert not otros, f"El filtro de marca {menu['marca']} muestra otras marcas: {otros[:3]}"
    pdp = listing.open_product_for(p)
    assert_ficha_corresponde(pdp, p)
    assert pdp.is_visible(pdp.ADD_TO_BAG), "La ficha no muestra 'Agregar a mi bolsa'"
    pdp.driver.back()
    assert SearchResultsPage(pdp.driver).has_results(), "Al regresar de la ficha se perdió el listado"


# CF04 (agregar 1 producto) se retiró: CF05 agrega los 6, incluidos el de talla (botas) y la consola.


@pytest.mark.e2e
def test_cf05_flujo_completo_seis_productos_y_comprar_ahora(clean_bag, products):
    """Pasos 2 y 3 del examen: 6 productos -> bolsa -> Comprar. Llega a cada producto por el buscador
    (CF03 cubre el menú), así cada camino de navegación se prueba una vez por producto.
    Incluye el antiguo CE05: la bolsa se conserva al recargar."""
    driver = clean_bag.driver
    added = []
    for step, p in enumerate(products, start=1):
        home = HomePage(driver).open()
        home.record_evidence(f"cf05_{step}_{p['id']}_home")  # sesión y estado antes de buscar
        before = home.bag_count()
        pdp = home.search(p["busqueda"]).open_product_for(p)
        assert_ficha_corresponde(pdp, p)
        pdp.add_to_bag(select_size=p["requiere_talla"])
        assert pdp.wait_added(before), f"No se agregó {p['id']} ({pdp.url})"
        pdp.close_added_modal()
        pdp.record_evidence(f"cf05_{step}_{p['id']}_agregado")  # estado del navegador después de agregar
        added.append(pdp.slug)

    cart = CartPage(driver).open()
    cart.record_evidence("cf05_bolsa")
    # Exactamente 6: una línea de más indicaría, por ejemplo, una garantía extendida agregada sin pedirla.
    assert cart.line_count() == len(products), f"Esperaba {len(products)} líneas, hay {cart.line_count()}"
    missing = [s for s in added if not cart.contains_product(s)]
    assert not missing, f"Productos no encontrados en la bolsa: {missing}"
    cart.driver.refresh()
    cart.wait_loaded()
    assert cart.line_count() == len(products), f"Tras recargar, la bolsa tiene {cart.line_count()} líneas"

    checkout = cart.proceed_to_checkout()
    assert checkout.is_loaded(), f"No se llegó al checkout: {checkout.url}"
    checkout.record_evidence("cf05_checkout")
    # Fin del flujo: NO se elige forma de pago ni se confirma la compra.


def test_cf06_comprar_ahora_desde_ficha(clean_bag):
    p = product("xbox")
    pdp = clean_bag.search(p["busqueda"]).open_product_for(p)
    checkout = pdp.buy_now()
    loaded = checkout.is_loaded()
    if not loaded:
        checkout.record_evidence("cf06_comprar_ahora_sin_checkout")
    assert loaded, f"'Comprar ahora' no llevó al checkout: {checkout.url}"


def test_cf07_eliminar_producto_de_bolsa(clean_bag):
    p = product("perfume")
    pdp = clean_bag.search(p["busqueda"]).open_product_for(p)
    pdp.add_to_bag()
    assert pdp.wait_added(0)
    cart = CartPage(pdp.driver).open()
    cart.remove_first()
    assert cart.is_empty()


# Búsquedas donde se encontraron enlaces a fichas inexistentes: DEF-01 (anuncio de perfume) y DEF-04 (consola Xbox).
LINK_CHECK_PRODUCTS = ["perfume", "xbox"]
MAX_LINKS_PER_KIND = 3


def test_cf09_enlaces_del_listado_llevan_a_ficha_valida(home):
    """Prueba independiente de enlaces rotos. Por cada búsqueda revisa hasta 3 patrocinados y los 3 primeros
    candidatos orgánicos que usa el flujo. CF03, CF05 y CF06 descartan una ficha inexistente con evidencia y
    siguen con el siguiente candidato; esta prueba es la que falla mientras el sitio enlace a alguna."""
    driver = home.driver
    rotos, revisados = [], 0
    for product_id in LINK_CHECK_PRODUCTS:
        p = product(product_id)
        results = HomePage(driver).open().search(p["busqueda"])
        assert results.wait_for_results() == "results", f"La búsqueda {p['busqueda']!r} no mostró productos"
        links = (results.sponsored_products()[:MAX_LINKS_PER_KIND]
                 + results.candidates(p["debe_contener"], p["alguna_de"], p.get("excluir"))[:MAX_LINKS_PER_KIND])
        for link in links:
            revisados += 1
            driver.get(link["href"])
            pdp = ProductPage(driver)
            if not pdp.exists():
                kind = "patrocinado" if link["sponsored"] else "orgánico"
                evidence = pdp.record_evidence(f"enlace_roto_{link['href'].rsplit('/', 1)[-1]}")
                broken_links.record(p["busqueda"], kind, link["text"][:80], link["href"], evidence, current_test())
                rotos.append(f"[{p['busqueda']}] {kind}: {link['text'][:60]} -> {link['href']}")
    assert revisados, "No se revisó ningún enlace"
    assert not rotos, ("Enlaces del listado que llevan a 'Página no encontrada' (tickets en "
                       "reports/enlaces_rotos.csv):\n" + "\n".join(rotos))
