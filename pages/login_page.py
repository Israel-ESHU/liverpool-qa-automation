"""Login de Liverpool. Soporta formulario de un paso (correo + contraseña) y de dos pasos
(correo -> Continuar -> contraseña)."""
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class LoginPage(BasePage):
    EMAIL = [
        (By.ID, "username"),
        (By.NAME, "username"),
        (By.CSS_SELECTOR, "input[type='email']"),
        (By.ID, "email"),
    ]
    PASSWORD = [
        (By.ID, "password"),
        (By.NAME, "password"),
        (By.CSS_SELECTOR, "input[type='password']"),
    ]
    SUBMIT = [
        (By.CSS_SELECTOR, "button[type='submit'][name='action']"),
        (By.CSS_SELECTOR, "button[type='submit']"),
        (By.XPATH, "//button[contains(normalize-space(),'Continuar') or contains(normalize-space(),'Iniciar sesión')]"),
    ]
    ERROR = [
        (By.CSS_SELECTOR, "#error-element-password"),
        (By.CSS_SELECTOR, "#error-element-username"),
        (By.CSS_SELECTOR, ".ulp-input-error-message"),
        (By.CSS_SELECTOR, "[role='alert']"),
        (By.XPATH, "//*[contains(text(),'incorrect') or contains(text(),'inválid') or contains(text(),'no es válido') or contains(text(),'Introduce')]"),
    ]

    def submit_email(self, email: str):
        self.type_into(self.EMAIL, email)
        self.click_any(self.SUBMIT)
        return self

    def login(self, email: str, password: str):
        self.type_into(self.EMAIL, email)
        if not self.is_visible(self.PASSWORD, timeout=2):  # flujo de dos pasos
            self.click_any(self.SUBMIT)
        self.type_into(self.PASSWORD, password)
        self.click_any(self.SUBMIT)
        return self

    def error_message(self, timeout: float = 10) -> str | None:
        try:
            return self.find_any(self.ERROR, timeout).text.strip() or "(error sin texto)"
        except TimeoutException:
            return None

    def html5_validation_message(self) -> str:
        """Mensaje de validación nativo del navegador (campos required / type=email)."""
        el = self.find_any(self.EMAIL)
        return self.driver.execute_script("return arguments[0].validationMessage;", el) or ""

    def is_password_step_visible(self, timeout: float = 3) -> bool:
        return self.is_visible(self.PASSWORD, timeout)

    def is_on_login(self) -> bool:
        return "login" in self.url.lower() or self.is_visible(self.EMAIL, timeout=2)
