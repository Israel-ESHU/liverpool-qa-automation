import re

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By

from config import settings
from pages.base_page import BasePage, log


class CartPage(BasePage):
    TITLE = [(By.XPATH, "//*[normalize-space(text())='Mi bolsa']")]
    # Un botón con el texto "Eliminar" por producto. El ícono de basura de cada producto hace lo mismo,
    # por eso no se cuenta por aria-label (contaría cada producto dos veces).
    REMOVE = [
        (By.XPATH, "//button[normalize-space()='Eliminar']"),
        (By.XPATH, "//*[self::a or self::span or self::p][normalize-space()='Eliminar']"),
    ]
    # Diálogo "Eliminar artículo": "¿Estás seguro de que quieres eliminar este artículo?" + botón "Aceptar" (RN17).
    REMOVE_DIALOG = [(By.XPATH, "//*[contains(normalize-space(text()),'Estás seguro de que quieres eliminar')]")]
    CONFIRM_REMOVE = [
        (By.XPATH, "//*[contains(normalize-space(text()),'Estás seguro de que quieres eliminar')]"
                   "/ancestor::*[.//button[normalize-space()='Aceptar']][1]//button[normalize-space()='Aceptar']"),
        (By.XPATH, "//button[normalize-space()='Aceptar']"),
    ]
    REMOVED_TOAST = [(By.XPATH, "//*[contains(normalize-space(text()),'Artículo eliminado correctamente')]")]
    ITEMS_RENDER_SECONDS = 5
    # Enlaces de los productos que están EN la bolsa (no los de "recomendados"):
    # el enlace /pdp/ más cercano a cada botón "Eliminar".
    ITEM_LINKS = [
        (By.XPATH, "//*[normalize-space()='Eliminar']/ancestor::*[.//a[contains(@href,'/pdp/')]][1]//a[contains(@href,'/pdp/')]"),
        (By.CSS_SELECTOR, "[class*='cart-item'] a[href*='/pdp/'], [class*='cartItem'] a[href*='/pdp/']"),
    ]
    # Bolsa vacía: "No hay artículos en la bolsa" + botón "Seguir comprando".
    EMPTY = [
        (By.XPATH, "//*[contains(normalize-space(text()),'No hay artículos en la bolsa')]"),
        (By.XPATH, "//*[contains(text(),'bolsa está vacía') or contains(text(),'olsa vacía')]"),
        (By.XPATH, "//*[contains(text(),'No tienes artículos') or contains(text(),'no tienes artículos') or contains(text(),'No tienes productos')]"),
    ]
    # "Comprar" del resumen compra toda la bolsa. Cada producto tiene además su propio "Comprar ahora"
    # (sólo ese producto), por eso no se usa aquí.
    CHECKOUT = [
        (By.XPATH, "//button[normalize-space()='Comprar'] | //a[normalize-space()='Comprar']"),
        (By.XPATH, "//button[contains(normalize-space(),'Continuar compra') or contains(normalize-space(),'Proceder al pago')]"),
    ]

    def open(self):
        self.driver.get(settings.CART_URL)
        self.wait_loaded()
        return self

    def wait_loaded(self):
        """Espera el título "Mi bolsa" y luego, hasta ITEMS_RENDER_SECONDS, a que se pinten los productos
        o el mensaje de bolsa vacía. Sin productos al terminar la espera = bolsa vacía."""
        self.wait_page_ready()
        self.find_any(self.TITLE)
        self.is_visible(self.REMOVE + self.EMPTY, timeout=self.ITEMS_RENDER_SECONDS)
        self.dismiss_popups()
        return self

    SUMMARY_UNITS = [(By.XPATH, "//*[contains(normalize-space(text()),'Subtotal (')]")]

    def units_in_summary(self) -> int:
        """Unidades según el resumen de la bolsa: "Subtotal (1 producto)"."""
        el = self._first_visible(self.SUMMARY_UNITS)
        match = re.search(r"\((\d+)\s+producto", el.text) if el is not None else None
        return int(match.group(1)) if match else 0

    def line_count(self) -> int:
        return len(self.find_all(self.REMOVE))

    def item_hrefs(self) -> set[str]:
        return {(e.get_attribute("href") or "").split("?")[0] for e in self.find_all(self.ITEM_LINKS)}

    def contains_product(self, slug: str) -> bool:
        return any(slug in href for href in self.item_hrefs())

    def is_empty(self) -> bool:
        # wait_loaded() ya esperó a que se pintaran los productos o el mensaje de bolsa vacía.
        return self.line_count() == 0 and self._first_visible(self.EMPTY) is not None

    def stable_line_count(self, timeout: float = 10) -> int:
        """Número de productos cuando la lista deja de cambiar (igual en dos lecturas seguidas).
        Tras eliminar, el sitio vuelve a dibujar la lista (RN25); antes de actuar se espera a que termine."""
        previous = {}

        def settled(_driver):
            count = self.line_count()
            if previous.get("count") == count:
                return True
            previous["count"] = count
            return False

        try:
            self.wait(timeout, poll=0.5).until(settled)
        except TimeoutException:
            raise AssertionError(f"La lista de la bolsa no se estabilizó en {timeout}s: {self.url}") from None
        return previous["count"]

    def remove_first(self):
        """Quita el primer producto y confirma el diálogo. Antes de actuar verifica el estado de la bolsa:
        - espera a que la lista esté estable;
        - si el diálogo de confirmación ya está abierto (un clic anterior sí llegó), lo confirma sin volver a
          dar clic en "Eliminar", para no quitar dos productos.
        Falla si el producto sigue en la bolsa."""
        before = self.stable_line_count()
        if before == 0:
            log.info("cart: la bolsa ya está vacía; no se elimina nada")
            return
        if self._first_visible(self.REMOVE_DIALOG):
            log.info("cart: el diálogo 'Eliminar artículo' ya estaba abierto; se confirma sin repetir el clic")
        else:
            self.click_any(self.REMOVE)
        if self.is_visible(self.REMOVE_DIALOG, timeout=5):
            self.click_any(self.CONFIRM_REMOVE)
        else:
            log.warning("cart: no apareció el diálogo 'Eliminar artículo' (RN17)")
        try:
            self.wait_until(lambda: self.line_count() < before, timeout=10)
        except TimeoutException:
            # Diagnóstico, no reintento: se guarda evidencia y se recarga sólo para saber si el sitio sí lo quitó
            # (la lista no se actualizó) o no lo quitó. La prueba falla en ambos casos.
            evidence = self.record_evidence("bolsa_no_se_actualizo")
            self.driver.refresh()
            self.wait_loaded()
            after_reload = self.stable_line_count()
            raise AssertionError(
                f"El producto no se quitó de la bolsa en 10 s ({before} líneas siguen ahí). Tras recargar: "
                f"{after_reload} líneas ({'el sitio sí lo quitó, la lista no se actualizó' if after_reload < before else 'el sitio no lo quitó'}). "
                f"Evidencia: {evidence}") from None
        confirmed = self.is_visible(self.REMOVED_TOAST, timeout=2)
        log.info("cart: producto quitado | aviso de confirmación=%s | había %d, quedan %d líneas",
                 confirmed, before, self.line_count())

    def empty(self, max_items: int = 10):
        """Vacía la bolsa (precondición para que las pruebas sean deterministas)."""
        initial = self.stable_line_count()
        log.info("cart: vaciando la bolsa | %d productos al inicio", initial)
        for _ in range(max_items):
            if self.stable_line_count() == 0:
                return self
            self.remove_first()
        remaining = self.stable_line_count()
        assert remaining == 0, f"La bolsa sigue con {remaining} productos tras {max_items} intentos"
        return self

    def is_checkout_available(self) -> bool:
        el = self._first_visible(self.CHECKOUT)
        return bool(el) and el.is_enabled()

    def proceed_to_checkout(self):
        from pages.checkout_page import CheckoutPage

        self.click_any(self.CHECKOUT)
        return CheckoutPage(self.driver)
