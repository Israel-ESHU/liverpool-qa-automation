"""Página de resultados de búsqueda (/tienda?s=<término>).

Sincronización:
  * La home tiene ~50 enlaces /pdp/ en carruseles. Si se espera "cualquier enlace /pdp/", la espera se cumple
    sobre la home (0.09 s) y al leerlos quedan stale porque la navegación ya empezó.
  * HomePage.search() ya garantiza la transición (URL / documento nuevo). Aquí se garantiza el render:
    el listado se lee de nuevo en cada sondeo y sólo se acepta cuando es IGUAL en dos lecturas consecutivas.
  * Si un elemento queda stale durante una lectura, se descarta esa lectura completa, se registra y el siguiente
    sondeo vuelve a localizar todo desde cero. Todo dentro de un WebDriverWait con tiempo limitado.
"""
import logging
import os
import time
from collections import Counter
from urllib.parse import parse_qs, urlparse

from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.common.by import By

from pages.base_page import BasePage
from pages.brand_landing_page import BrandLandingPage
from utils import broken_links
from utils.text import matches, normalize

log = logging.getLogger("liverpool.pages.search")

# Secciones que NO son el listado de resultados: header/menú, footer, carruseles, recomendados, autocompletado.
EXCLUDED_SECTIONS = ", ".join([
    "header", "nav", "footer", "aside",
    "[class*='carousel']", "[class*='Carousel']", "[class*='swiper']", "[class*='slick']",
    "[class*='ecommend']", "[class*='uggest']", "[class*='utocomplete']",
])

# Lee TODOS los enlaces en una sola llamada (atómica respecto a la página). Si alguno está stale,
# Selenium lanza StaleElementReferenceException para la llamada completa y la lectura se repite.
_READ_LINKS_JS = """
var excluded = arguments[1];
return arguments[0].map(function (a) {
  var r = a.getBoundingClientRect();
  var c = a.closest(excluded + ',section,ul');
  var name = '(sin contenedor)';
  if (c) {
    name = c.tagName.toLowerCase() + (c.id ? '#' + c.id : '');
    if (typeof c.className === 'string' && c.className.trim()) {
      name += '.' + c.className.trim().split(/\\s+/).slice(0, 3).join('.');
    }
  }
  return {
    href: (a.href || '').split('?')[0],
    text: (a.innerText || a.title || a.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' '),
    visible: r.width > 0 && r.height > 0,
    excluded: !!a.closest(excluded),
    container: name,
    y: Math.round(r.top + window.scrollY)
  };
});
"""


def current_test() -> str:
    """Nombre de la prueba en curso (pytest lo publica en PYTEST_CURRENT_TEST)."""
    return os.environ.get("PYTEST_CURRENT_TEST", "").split(" ")[0] or "(fuera de pytest)"


class _ListingRendered:
    """Condición para WebDriverWait. Devuelve:
    - "not_found" si el sitio respondió con su página de error ("Página no encontrada"), que también contiene
      "Lo sentimos" y no debe confundirse con una búsqueda vacía (DEF-02);
    - la lista de productos cuando el listado es idéntico en dos lecturas consecutivas;
    - "empty" cuando el mensaje de sin resultados aparece en dos lecturas consecutivas y no hay productos
      (no se decide con una sola lectura de un render intermedio);
    - False para seguir esperando."""

    def __init__(self, page: "SearchResultsPage"):
        self.page = page
        self.previous: tuple | None = None
        self.reads = 0
        self.stale_relocations = 0
        self.last_rows: list[dict] = []
        self.last_locator: str | None = None
        self.empty_hits = 0

    def __call__(self, driver):
        self.reads += 1
        if self.page.is_page_not_found():
            return "not_found"
        try:
            products, rows, locator = self.page._read_products_once()
        except StaleElementReferenceException:
            self.stale_relocations += 1
            self.previous = None  # la lectura no es confiable: se reinicia la comparación
            self.empty_hits = 0
            log.info("listado: lectura #%d descartada por StaleElementReferenceException; se relocalizará",
                     self.reads)
            return False
        self.last_rows, self.last_locator = rows, locator
        no_results = self.page.no_results_text() if not products else None
        if no_results:
            self.empty_hits += 1
            log.debug("listado: lectura #%d sin productos y con %r (%d seguidas)", self.reads, no_results, self.empty_hits)
            if self.empty_hits >= 2:
                log.info("listado: sin resultados confirmado en 2 lecturas seguidas (%r)", no_results)
                return "empty"
            return False
        self.empty_hits = 0
        signature = tuple(p["href"] for p in products)
        if signature and signature == self.previous:
            return products
        self.previous = signature
        return False


class SearchResultsPage(BasePage):
    # Las fichas de producto enlazan a /tienda/pdp/<slug>/<id>.
    # "li.m-product__card" hoy no existe en el sitio (0 elementos): la protección real es EXCLUDED_SECTIONS
    # más la espera de transición y de render.
    PRODUCT_LINKS = [
        (By.CSS_SELECTOR, "li.m-product__card a[href*='/pdp/']"),
        (By.CSS_SELECTOR, "a[href*='/tienda/pdp/']"),
        (By.CSS_SELECTOR, "a[href*='/pdp/']"),
    ]
    NO_RESULTS = [
        (By.XPATH, "//*[contains(text(),'Lo sentimos')]"),
        (By.XPATH, "//*[contains(text(),'No encontramos') or contains(text(),'no encontramos')]"),
        (By.XPATH, "//*[contains(text(),'Sin resultados') or contains(text(),'sin resultados') or contains(text(),'0 resultados')]"),
        # Subcategoría sin productos (p. ej. Xbox → Consolas, DEF-03): el contador dice "0 artículos".
        # El contador puede venir en varios nodos ("0" + "artículos"): se compara el texto completo del elemento.
        (By.XPATH, "//*[normalize-space(.)='0 artículos']"),
    ]
    POLL_SECONDS = 0.5  # intervalo del WebDriverWait (el listado debe repetirse al menos con esta separación)

    url_before_search: str | None = None  # lo asigna HomePage.search(), para diagnóstico
    last_evidence: str = ""
    navigated: bool = True  # False si la búsqueda (navegación opcional) no salió de la página anterior
    category_name: str = ""  # h1 del listado cuando se llegó por el menú de categorías

    def __init__(self, driver, timeout: int | None = None):
        super().__init__(driver, timeout)
        self._products: list[dict] = []

    # ---------------- Lectura ----------------
    def _read_products_once(self) -> tuple[list[dict], list[dict], str | None]:
        """Una lectura del listado. Puede lanzar StaleElementReferenceException (la maneja _ListingRendered)."""
        for by, value in self.PRODUCT_LINKS:
            elements = self.driver.find_elements(by, value)
            if not elements:
                continue
            rows = self.driver.execute_script(_READ_LINKS_JS, elements, EXCLUDED_SECTIONS)
            seen: dict[str, dict] = {}
            for r in rows:
                # Los anuncios muestran la etiqueta "Patrocinado" al inicio de su tarjeta.
                r["sponsored"] = normalize(r["text"]).startswith("patrocinado")
                if r["visible"] and not r["excluded"] and r["href"]:
                    if r["href"] not in seen or (r["text"] and not seen[r["href"]]["text"]):
                        seen[r["href"]] = {"href": r["href"], "text": r["text"], "sponsored": r["sponsored"]}
            if seen:
                return list(seen.values()), rows, value
        return [], [], None

    def _log_listing(self, cond: _ListingRendered):
        rows = cond.last_rows
        kept = [r for r in rows if r["visible"] and not r["excluded"]]
        log.info("listado: %d lecturas, %d relocalizaciones por stale | localizador=%r | %d enlaces, %d válidos, "
                 "%d excluidos por sección, %d patrocinados | por contenedor=%s",
                 cond.reads, cond.stale_relocations, cond.last_locator, len(rows), len(kept),
                 sum(r["excluded"] for r in rows), sum(r.get("sponsored", False) for r in kept),
                 dict(Counter(r["container"] for r in kept)))
        for n, r in enumerate(rows[:40]):
            tag = "EXCL" if r["excluded"] else ("PATR" if r.get("sponsored") else "ok  ")
            log.debug("  [%02d] %s y=%5d | %-45.45s | %-55.55s | %s", n, tag,
                      r["y"], r["container"], r["text"], r["href"])

    # ---------------- Esperas ----------------
    def wait_for_results(self, timeout: float | None = None) -> str:
        """Espera a que el listado esté renderizado y estable.
        Estados (distintos a propósito, cada uno con su mensaje):
        'results'       listado estable con productos
        'empty'         el sitio dice que no hay resultados
        'not_found'     el sitio respondió con su página de error "Página no encontrada"
        'brand_landing' página de marca, sin listado
        'timeout'       no se pudo determinar en el tiempo límite"""
        started = time.monotonic()
        if self.is_brand_landing():
            log.info("wait_for_results: página de marca, sin listado | URL=%s", self.url)
            self._products = []
            return "brand_landing"
        cond = _ListingRendered(self)
        try:
            outcome = self.wait(timeout, poll=self.POLL_SECONDS).until(cond)
        except TimeoutException:
            log.warning("wait_for_results: TIMEOUT tras %.1fs | URL=%s | lecturas=%d | stale=%d | "
                        "último listado=%d productos (inestable o vacío)", time.monotonic() - started, self.url,
                        cond.reads, cond.stale_relocations, len(cond.previous or ()))
            self._log_listing(cond)
            self._products = []
            self.record_evidence("listado_timeout")
            return "timeout"

        elapsed = time.monotonic() - started
        if outcome == "not_found":
            log.warning("wait_for_results: el sitio respondió 'Página no encontrada' (%.2fs) | URL=%s", elapsed, self.url)
            self._products = []
            self.last_evidence = self.record_evidence("busqueda_pagina_no_encontrada")
            return "not_found"
        if outcome == "empty":
            log.info("wait_for_results: sin resultados (%.2fs) | URL=%s", elapsed, self.url)
            self._products = []
            return "empty"

        self._products = outcome
        log.info("wait_for_results: listado estable en %.2fs | %d productos | URL=%s", elapsed, len(outcome), self.url)
        self._log_listing(cond)
        self.dismiss_popups()
        return "results"

    BRAND_LANDING_CHECK_SECONDS = 5  # en los listados "Ordenar por" aparece en ~1 s

    def is_brand_landing(self) -> bool:
        """URL /catst… sin el selector "Ordenar por" que tienen los listados (espera explícita acotada)."""
        if not BrandLandingPage.url_looks_like_brand_page(self.url):
            return False
        return not self.is_visible(BrandLandingPage.LISTING_MARKERS, timeout=self.BRAND_LANDING_CHECK_SECONDS)

    # ---------------- API pública ----------------
    def products(self, include_sponsored: bool = False) -> list[dict]:
        """Productos del listado estable. Por defecto sólo los orgánicos: los patrocinados rotan
        y no deben decidir qué producto certifica el flujo."""
        if not self._products:
            self.wait_for_results()
        return [p for p in self._products if include_sponsored or not p["sponsored"]]

    def sponsored_products(self) -> list[dict]:
        return [p for p in self.products(include_sponsored=True) if p["sponsored"]]

    def has_results(self) -> bool:
        return self.wait_for_results() == "results"

    def no_results_text(self) -> str | None:
        """Texto del mensaje de sin resultados visible (para el log), o None."""
        el = self._first_visible(self.NO_RESULTS)
        if el is None:
            return None
        try:
            return el.text.strip()[:60] or "(sin texto)"
        except StaleElementReferenceException:
            return None

    def has_no_results_message(self) -> bool:
        return self.is_visible(self.NO_RESULTS, timeout=3)

    def open_product_for(self, product: dict, index: int = 0):
        """Abre el producto descrito por un registro de data/products.json."""
        return self.open_product(product.get("debe_contener"), product.get("alguna_de"), index,
                                 landing_section=product.get("landing_subcategoria"), exclude=product.get("excluir"))

    def open_product(self, required=None, any_of=None, index: int = 0, landing_section: str | None = None,
                     exclude=None):
        """Abre el primer producto ORGÁNICO cuyo nombre/slug cumpla con las palabras clave.
        Si ninguno cumple `any_of`, se relaja el filtro a sólo `required` (que siempre se exige).
        Si la búsqueda llevó a una página de marca, entra primero a `landing_section`.
        Si la ficha elegida no existe, intenta los siguientes candidatos (máx. MAX_CANDIDATES, ver DEF-04)."""
        state = self.wait_for_results()
        if state == "brand_landing":
            assert landing_section, (f"La búsqueda redirigió a una página de marca ({self.url}) y el producto no "
                                     f"define 'landing_subcategoria' en data/products.json")
            sections = [landing_section] if isinstance(landing_section, str) else list(landing_section)
            landing_url = self.url
            tried = []
            for section in sections:
                listing = BrandLandingPage(self.driver).open_section(section)
                section_state = listing.wait_for_results()
                if section_state == "results":
                    if tried:
                        log.warning("open_product: se usó la sección %r porque %s no tenían productos", section, tried)
                    return listing.open_product(required, any_of, index, exclude=exclude)
                tried.append(f"{section} ({section_state})")
                self.driver.get(landing_url)
                self.wait_page_ready()
            raise AssertionError(f"La página de marca no tiene productos en {tried}: {landing_url}. "
                                 f"Sin productos de esa categoría disponibles hoy en el sitio (ver RN09)")
        messages = {
            "not_found": (f"El sitio respondió 'Página no encontrada' en una URL de búsqueda válida: {self.url}. "
                          f"Posible defecto intermitente del sitio (DEF-02). Evidencia: {self.last_evidence}"),
            "empty": f"La búsqueda no tiene resultados según el sitio: {self.url}",
            "timeout": f"El listado no se estabilizó en el tiempo límite: {self.url}",
        }
        assert state == "results", messages.get(state, f"Estado inesperado de la búsqueda ({state}): {self.url}")
        skipped = len(self.sponsored_products())
        if skipped:
            log.info("open_product: %d patrocinados omitidos; se eligen sólo resultados orgánicos", skipped)
        candidates = self.candidates(required, any_of, exclude)
        assert candidates, (f"Ningún producto coincide con {required}/{any_of}. "
                            f"Encontrados: {[p['href'] for p in self.products()[:5]]}")
        return self._open_first_existing(candidates[min(index, len(candidates) - 1):][:self.MAX_CANDIDATES])

    def search_label(self) -> str:
        """Cómo se llegó al listado, para los reportes: el término buscado o la categoría del menú."""
        term = parse_qs(urlparse(self.url).query).get("s")
        return term[0] if term else (self.category_name or self.url)

    MAX_CANDIDATES = 3  # fichas a intentar cuando el listado enlaza a productos que ya no existen (DEF-04)

    def candidates(self, required=None, any_of=None, exclude=None) -> list[dict]:
        """Resultados ORGÁNICOS que cumplen las palabras clave, en el orden del listado.
        Si ninguno cumple `any_of`, se relaja a sólo `required` (que siempre se exige)."""
        items = self.products()
        found = [p for p in items if matches(p["text"] + " " + p["href"], required, any_of, exclude)]
        log.info("open_product: filtro debe_contener=%s alguna_de=%s excluir=%s -> %d de %d coinciden",
                 required, any_of, exclude, len(found), len(items))
        if not found:
            found = [p for p in items if matches(p["text"] + " " + p["href"], required, exclude=exclude)]
            log.info("open_product: filtro relajado (sólo debe_contener) -> %d coinciden", len(found))
        return found

    def _open_first_existing(self, candidates: list[dict]):
        """Abre el primer candidato cuya ficha existe. Sólo se descarta una ficha CONFIRMADA como inexistente
        (el sitio muestra "Página no encontrada"); cualquier otro error (timeout, stale, bloqueo) se propaga.
        Cada descarte deja URL, ID, motivo y captura en el log. Falla si ninguno de los candidatos existe."""
        from pages.product_page import ProductNotFoundError, ProductPage

        source = self.search_label()
        self.discarded: list[dict] = []
        for n, chosen in enumerate(candidates, start=1):
            log.info("open_product: elegido %s (%s)", chosen["href"], chosen["text"][:60])
            self.driver.get(chosen["href"])  # misma pestaña, evita manejar ventanas nuevas
            page = ProductPage(self.driver)
            try:
                page.wait_loaded()
            except ProductNotFoundError:
                product_id = chosen["href"].rstrip("/").rsplit("/", 1)[-1]
                entry = {"id": product_id, "url": chosen["href"],
                         "motivo": "ficha inexistente: el sitio muestra 'Página no encontrada'",
                         "evidencia": page.record_evidence(f"ficha_inexistente_{product_id}")}
                self.discarded.append(entry)
                broken_links.record(source, "orgánico", chosen["text"][:80], chosen["href"], entry["evidencia"],
                                    current_test())
                log.warning("open_product: candidato %d de %d descartado (DEF-04) | id=%s | motivo=%s | URL=%s | "
                            "evidencia=%s", n, len(candidates), entry["id"], entry["motivo"], entry["url"],
                            entry["evidencia"])
                continue
            if self.discarded:
                log.warning("open_product: se usó el candidato %d de %d tras descartar %s", n, len(candidates),
                            [d["id"] for d in self.discarded])
            page.discarded_candidates = list(self.discarded)
            return page
        raise AssertionError(
            f"Ningún candidato válido: las {len(candidates)} fichas intentadas no existen (DEF-04): "
            + "; ".join(f"{d['id']} {d['url']} (evidencia: {d['evidencia']})" for d in self.discarded))
