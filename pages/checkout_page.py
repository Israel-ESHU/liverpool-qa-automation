"""Página de checkout. IMPORTANTE: la suite sólo valida que se llegue aquí.
Nunca se selecciona forma de pago ni se confirma la compra (sitio productivo)."""
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class CheckoutPage(BasePage):
    MARKERS = [
        (By.XPATH, "//*[contains(text(),'Forma de entrega') or contains(text(),'Dirección de envío') or contains(text(),'Dirección de entrega')]"),
        (By.XPATH, "//*[contains(text(),'Forma de pago') or contains(text(),'Método de pago')]"),
        (By.XPATH, "//*[contains(text(),'Resumen de compra') or contains(text(),'Resumen de tu compra') or contains(text(),'Resumen del pedido')]"),
    ]

    def is_loaded(self, timeout: float | None = None) -> bool:
        try:
            self.wait_until(
                lambda: "checkout" in self.url.lower() or self._first_visible(self.MARKERS),
                timeout,
            )
            return True
        except TimeoutException:
            return False

    def redirected_to_login(self, timeout: float = 10) -> bool:
        try:
            self.wait_until(lambda: "login" in self.url.lower(), timeout)
            return True
        except TimeoutException:
            return False
