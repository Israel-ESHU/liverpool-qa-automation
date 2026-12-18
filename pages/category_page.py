"""Navegación por el menú de categorías (botón "Categorías" del header).

Estructura del sitio en ventana de escritorio:
  * "Categorías" abre un panel lateral (role="dialog") con las categorías principales: Zapatos, Belleza,
    Electrónica, Videojuegos…  Cada una es un enlace a su página de categoría.
  * Las páginas de categoría muestran sus subcategorías como enlaces (barra lateral y tarjetas):
    Zapatos > Hombre > Botas / Mocasines de hombre;  Belleza > Perfumes;  Electrónica > Computación > Laptops;
    Electrónica > TV y Video > Pantallas;  Videojuegos > Xbox > Consolas Xbox.
  * Algunas categorías son una portada sin listado (Perfumes): el listado completo está en "Ver todo" (?showPLP).
  * Los listados tienen el filtro "Marcas" con un buscador ("Buscar marca") y casillas por marca.
  * El h1 del listado es el nombre de la categoría ("Botas", "Mocasines de hombre", "Laptops").

Cada clic espera la transición (URL nueva o documento nuevo) antes del siguiente paso, igual que la búsqueda.
"""
from selenium.webdriver.common.by import By

from pages.base_page import BasePage, log
from pages.brand_landing_page import BrandLandingPage

_LOWER = "translate(normalize-space(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÓÚ', 'abcdefghijklmnopqrstuvwxyzáéíóú')"


class CategoryPage(BasePage):
    MENU_BUTTON = [
        (By.XPATH, "//button[.//span[normalize-space()='Categorías']]"),
        (By.XPATH, "//*[normalize-space()='Categorías']/ancestor::button[1]"),
    ]
    SEE_ALL = [(By.XPATH, "//a[contains(@href,'showPLP')][normalize-space()='Ver todo']")]
    BRAND_SEARCH = [(By.XPATH, "//input[@placeholder='Buscar marca']")]
    HEADING = [(By.TAG_NAME, "h1")]
    LANDING_CHECK_SECONDS = 5  # en los listados "Ordenar por" aparece en ~1 s

    @staticmethod
    def menu_item(name: str):
        # Sólo dentro del panel del menú: "Hombre" también existe como subcategoría de Zapatos.
        return [(By.XPATH, f"//*[@role='dialog']//a[.//span[normalize-space()='{name}']]"),
                (By.XPATH, f"//*[@role='dialog']//a[normalize-space()='{name}']")]

    @staticmethod
    def subcategory(name: str):
        # Enlace a otra categoría (/cat… o /catst…), fuera del panel del menú.
        return [(By.XPATH, f"//a[contains(@href,'/cat')][normalize-space()='{name}'][not(ancestor::*[@role='dialog'])]"),
                (By.XPATH, f"//a[contains(@href,'/cat')][{_LOWER}='{name.lower()}'][not(ancestor::*[@role='dialog'])]")]

    @staticmethod
    def brand_option(name: str):
        return [(By.XPATH, f"//label[.//*[{_LOWER}='{name.lower()}']]")]

    def _click_and_wait(self, locators, label: str):
        url_before = self.url
        old_root = self.driver.find_element(By.TAG_NAME, "html")
        self.click_any(locators)
        self._wait_for_transition(url_before, old_root, label=label)
        self.wait_page_ready()

    def browse(self, path: list[str], brand: str | None = None):
        """Recorre el menú (p. ej. ["Zapatos", "Hombre", "Botas"]), abre el listado y, si se indica,
        filtra por marca. Devuelve el listado como SearchResultsPage (misma espera de render estable)."""
        from pages.search_results_page import SearchResultsPage

        assert path, "La ruta del menú está vacía"
        log.info("menú: ruta %s%s", " > ".join(path), f" | marca {brand}" if brand else "")
        self.click_any(self.MENU_BUTTON)
        self._click_and_wait(self.menu_item(path[0]), label=f"menú {path[0]}")
        for name in path[1:]:
            self._click_and_wait(self.subcategory(name), label=f"menú {name}")
        if not self.is_visible(BrandLandingPage.LISTING_MARKERS, timeout=self.LANDING_CHECK_SECONDS):
            log.info("menú: %s es una portada sin listado; se abre 'Ver todo'", path[-1])
            self._click_and_wait(self.SEE_ALL, label="menú Ver todo")
        self.category_name = self.heading()
        if brand:
            self.filter_brand(brand)
        listing = SearchResultsPage(self.driver)
        listing.category_name = self.category_name
        return listing

    def heading(self) -> str:
        return self.find_any(self.HEADING).text.strip()

    def filter_brand(self, brand: str):
        """Escribe la marca en "Buscar marca" y marca su casilla; el sitio recarga el listado con una URL nueva."""
        self.type_into(self.BRAND_SEARCH, brand)
        self._click_and_wait(self.brand_option(brand), label=f"filtro marca {brand}")
        log.info("menú: filtro de marca %s aplicado | URL=%s", brand, self.url)
