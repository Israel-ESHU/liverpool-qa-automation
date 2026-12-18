from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By

from config import settings
from pages.base_page import BasePage, log


class HomePage(BasePage):
    def open(self):
        self.driver.get(settings.BASE_URL)
        self.wait_page_ready()
        self.dismiss_popups()
        return self

    # navigation: "required" -> si no hay transición, la prueba falla (TimeoutException).
    #             "optional" -> entradas raras (inyección, símbolos): el sitio puede no navegar; se espera
    #                           un tiempo corto y se registra en el log lo que pasó.
    #             "none"     -> no se espera navegación (búsqueda vacía o sin ENTER).
    OPTIONAL_NAVIGATION_TIMEOUT = 10

    def search(self, term: str, submit: bool = True, navigation: str | None = None):
        """Navega a productos usando el buscador del header.

        Con navigation="required" (por defecto si hay término y ENTER) NO regresa hasta que el navegador
        salió de la página anterior. Así nunca se leen productos de la home por error.
        """
        from pages.search_results_page import SearchResultsPage

        if navigation is None:
            navigation = "required" if submit and term.strip() else "none"
        assert navigation in ("required", "optional", "none"), navigation

        url_before = self.url
        old_root = self.driver.find_element(By.TAG_NAME, "html")
        log.info("search: término=%r | URL antes=%s | navegación=%s", term, url_before, navigation)
        self.type_into(self.SEARCH_INPUT, term, submit=submit)

        if navigation == "required":
            self._wait_for_transition(url_before, old_root)
        navigated = navigation == "required"
        if navigation == "optional":
            try:
                self._wait_for_transition(url_before, old_root, timeout=self.OPTIONAL_NAVIGATION_TIMEOUT)
                navigated = True
            except TimeoutException:
                log.info("search: el sitio no navegó con %r (permitido para esta prueba)", term)

        results = SearchResultsPage(self.driver)
        results.url_before_search = url_before
        results.navigated = navigated
        return results

    def browse(self, path: list[str], brand: str | None = None):
        """Navega por el menú de categorías (p. ej. ["Zapatos", "Hombre", "Botas"]) hasta el listado."""
        from pages.category_page import CategoryPage

        return CategoryPage(self.driver).browse(path, brand)

    def browse_to(self, product: dict):
        """Navega por el menú a la categoría de un registro de data/products.json."""
        menu = product["menu"]
        return self.browse(menu["ruta"], menu.get("marca"))

    def go_to_login(self):
        from pages.login_page import LoginPage

        self.click_any(self.LOGIN_LINK)
        return LoginPage(self.driver)

    def open_bag(self):
        from pages.cart_page import CartPage

        try:
            self.click_any(self.BAG_LINK, timeout=5)
        except TimeoutException:
            self.driver.get(settings.CART_URL)
        cart = CartPage(self.driver)
        cart.wait_loaded()
        return cart
