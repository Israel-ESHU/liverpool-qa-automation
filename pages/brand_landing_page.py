"""Página de marca (/tienda/<marca>/catst<número>): banners + submenú de secciones, sin grilla de resultados.

Observado en el sitio: la búsqueda "xbox" redirige a /tienda/xbox/catst91194541. PlayStation y Nintendo tienen
páginas equivalentes (catst79512364, catst85512729), cada una con nombres de sección propios
(Nintendo usa "Videojuegos" donde Xbox y PlayStation usan "Juegos"). Por eso la sección se recibe como dato.
"""
import re

from selenium.webdriver.common.by import By

from pages.base_page import BasePage, log

BRAND_LANDING_URL = re.compile(r"/catst\d+", re.IGNORECASE)


class BrandLandingPage(BasePage):
    # Los listados (resultados de búsqueda y subcategorías) muestran el selector "Ordenar por";
    # las páginas de marca no. Así se distinguen aunque ambas tengan URL /catst….
    LISTING_MARKERS = [(By.XPATH, "//*[contains(text(),'Ordenar por')]")]

    @staticmethod
    def url_looks_like_brand_page(url: str) -> bool:
        return bool(BRAND_LANDING_URL.search(url or ""))

    def section_locators(self, name: str):
        lower = "translate(normalize-space(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÓÚ', 'abcdefghijklmnopqrstuvwxyzáéíóú')"
        return [
            (By.XPATH, f"//a[normalize-space()='{name}']"),
            (By.XPATH, f"//a[{lower}='{name.lower()}']"),
        ]

    def open_section(self, name: str):
        """Entra a la sección del submenú (p. ej. "Consolas") y devuelve su listado de productos."""
        from pages.search_results_page import SearchResultsPage

        url_before = self.url
        old_root = self.driver.find_element(By.TAG_NAME, "html")
        log.info("landing: página de marca %s | abriendo sección %r", url_before, name)
        self.click_any(self.section_locators(name))
        self._wait_for_transition(url_before, old_root, label="landing")
        results = SearchResultsPage(self.driver)
        results.url_before_search = url_before
        return results
