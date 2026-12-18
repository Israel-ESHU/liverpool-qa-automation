"""BasePage: esperas, clicks robustos, popups y el header (bolsa / sesión) compartido por todas las páginas.

Cada elemento se define como una LISTA de localizadores (principal + fallbacks). Liverpool cambia su DOM
con frecuencia (Next.js, A/B tests), así que si el primero falla se intenta el siguiente.
"""
import datetime
import logging
import pathlib
import re
import time

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    ElementNotInteractableException,
    NoAlertPresentException,
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from config import settings

log = logging.getLogger("liverpool.pages")
EVIDENCE_DIR = pathlib.Path(__file__).resolve().parent.parent / "reports" / "evidencia"


class BasePage:
    # ---------- Popups frecuentes (cookies, newsletter, código postal, promociones) ----------
    POPUP_CLOSE = [
        (By.CSS_SELECTOR, "button[aria-label='Cerrar']"),
        (By.CSS_SELECTOR, "button[aria-label='Close']"),
        (By.CSS_SELECTOR, ".modal.show button.close"),
        (By.XPATH, "//button[normalize-space()='Aceptar' or normalize-space()='Entendido' or normalize-space()='Aceptar cookies']"),
    ]

    # ---------- Header ----------
    SEARCH_INPUT = [
        (By.ID, "mainSearchbar"),
        (By.CSS_SELECTOR, "input[placeholder*='Buscar']"),
        (By.CSS_SELECTOR, "header input[type='search']"),
        (By.CSS_SELECTOR, "header input[type='text']"),
    ]
    LOGIN_LINK = [
        (By.XPATH, "//header//*[self::a or self::button or self::span][contains(normalize-space(),'Iniciar sesión')]"),
        (By.XPATH, "//*[contains(normalize-space(text()),'Iniciar sesión')]"),
    ]
    # Con sesión, la home muestra "Hola, <nombre>" en el cuerpo de la página; se conservan las variantes del
    # header por si el diseño lo mueve ahí.
    GREETING = [
        (By.XPATH, "//*[starts-with(normalize-space(text()),'Hola,')]"),
        (By.XPATH, "//header//*[starts-with(normalize-space(text()),'Hola')]"),
        (By.XPATH, "//header//*[contains(normalize-space(text()),'Mi cuenta')]"),
    ]
    BAG_LINK = [
        (By.CSS_SELECTOR, ".a-header__bag"),
        (By.CSS_SELECTOR, "header a[href*='cart']"),
        (By.XPATH, "//header//a[contains(@href,'bolsa') or contains(@aria-label,'olsa')]"),
    ]
    BAG_COUNTER = [
        (By.CSS_SELECTOR, ".a-header__bag span"),
        (By.CSS_SELECTOR, "header a[href*='cart'] span"),
        (By.CSS_SELECTOR, "header [class*='bagCount'], header [class*='cart-count'], header [class*='badge']"),
    ]
    SERVER_ERROR = [
        (By.XPATH, "//*[contains(text(),'Internal Server Error') or contains(text(),'Error 500') or contains(text(),'Algo salió mal')]"),
    ]
    # Página de error genérica del sitio: aparece en fichas de producto retirado (DEF-01, DEF-04) y apareció
    # una vez en una búsqueda válida (DEF-02).
    PAGE_NOT_FOUND = [
        (By.XPATH, "//*[contains(text(),'Página no encontrada')]"),
        (By.XPATH, "//*[contains(text(),'ha sido actualizada o no existe')]"),
    ]
    SLOW_TRANSITION_SECONDS = 5
    # Bloqueo del firewall (Akamai): respuesta segura ante peticiones sospechosas, no un error del servidor.
    WAF_BLOCK = [(By.XPATH, "//h1[normalize-space()='Access Denied']")]

    def __init__(self, driver, timeout: int | None = None):
        self.driver = driver
        self.timeout = timeout or settings.TIMEOUT

    # ================= Utilidades de búsqueda de elementos =================
    @staticmethod
    def _displayed(el) -> bool:
        # Un elemento obsoleto (stale) ya no está en el DOM: para la pregunta "¿está visible?" la respuesta es no.
        # Cualquier otro error de WebDriver (sesión cerrada, navegador caído) se propaga.
        try:
            return el.is_displayed()
        except StaleElementReferenceException:
            return False

    def _first_visible(self, locators):
        for by, value in locators:
            for el in self.driver.find_elements(by, value):
                if self._displayed(el):
                    return el
        return None

    def wait(self, timeout: float | None = None, poll: float = 0.4) -> WebDriverWait:
        """WebDriverWait estándar del proyecto: tiempo limitado y re-evaluación si un elemento queda stale."""
        return WebDriverWait(
            self.driver,
            self.timeout if timeout is None else timeout,
            poll_frequency=poll,
            ignored_exceptions=(StaleElementReferenceException,),
        )

    def find_any(self, locators, timeout: float | None = None):
        """Devuelve el primer elemento visible de cualquiera de los localizadores (espera explícita)."""
        timeout = self.timeout if timeout is None else timeout
        try:
            return self.wait(timeout).until(lambda d: self._first_visible(locators))
        except TimeoutException:
            raise TimeoutException(f"Ningún localizador visible tras {timeout}s: {locators}") from None

    def find_all(self, locators) -> list:
        for i, (by, value) in enumerate(locators):
            els = [e for e in self.driver.find_elements(by, value) if self._displayed(e)]
            if els:
                log.debug("find_all: localizador #%d %r -> %d visibles", i, value, len(els))
                if i > 0:
                    log.warning("find_all: se usó el fallback #%d %r; los localizadores anteriores no encontraron nada", i, value)
                return els
        log.debug("find_all: ningún localizador encontró elementos visibles: %s", [v for _, v in locators])
        return []

    def _wait_for_transition(self, url_before: str, old_root, timeout: float | None = None, label: str = "search"):
        """Espera explícita: la URL cambió (navegación SPA, p. ej. /tienda?s=botas%20hombre)
        o el documento anterior fue reemplazado (navegación completa). Después, que termine de cargar."""
        started = time.monotonic()
        try:
            self.wait(timeout).until(
                lambda d: d.current_url != url_before or EC.staleness_of(old_root)(d),
                f"La navegación no salió de {url_before}",
            )
            self.wait().until(
                lambda d: d.execute_script("return document.readyState") == "complete",
                "La página nueva no terminó de cargar",
            )
        except TimeoutException:
            log.warning("%s: sin transición tras %.1fs | URL sigue en %s", label, time.monotonic() - started, self.url)
            raise
        elapsed = time.monotonic() - started
        log.info("%s: transición completa en %.2fs | URL=%s", label, elapsed, self.url)
        if elapsed > self.SLOW_TRANSITION_SECONDS:
            log.warning("%s: transición lenta (%.2fs > %ds) | URL=%s", label, elapsed, self.SLOW_TRANSITION_SECONDS, self.url)

    # ================= Estado y evidencia =================
    def is_page_not_found(self) -> bool:
        return self._first_visible(self.PAGE_NOT_FOUND) is not None

    def record_evidence(self, label: str) -> str:
        """Registra en el log el estado del navegador (URL, título, carga, sesión, página de error) y guarda una
        captura en reports/evidencia/. Devuelve la ruta de la captura."""
        login_visible = self._first_visible(self.LOGIN_LINK) is not None
        log.info("evidencia[%s]: URL=%s | título=%r | readyState=%s | 'Iniciar sesión' visible=%s | "
                 "página no encontrada=%s", label, self.url, self.title, self.ready_state(), login_visible,
                 self.is_page_not_found())
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        path = EVIDENCE_DIR / f"{stamp}_{re.sub(r'[^A-Za-z0-9_-]+', '_', label)}.png"
        self.driver.save_screenshot(str(path))
        log.info("evidencia[%s]: captura %s", label, path)
        for message in self.browser_errors()[:5]:
            # Errores de red del sitio (p. ej. 403 de la protección anti-bots en una llamada de la bolsa).
            log.warning("evidencia[%s]: consola del navegador: %s", label, message[:300])
        return str(path)

    def browser_errors(self) -> list[str]:
        """Errores (SEVERE) de la consola del navegador desde la última lectura. Sólo Chrome los expone."""
        try:
            return [e["message"] for e in self.driver.get_log("browser") if e.get("level") == "SEVERE"]
        except (WebDriverException, AttributeError, KeyError):
            return []

    # ================= Diagnóstico =================
    def ready_state(self) -> str:
        return self.driver.execute_script("return document.readyState")

    def log_locator_counts(self, locators, label: str):
        """Registra cuántos elementos encuentra CADA localizador (en DOM y visibles)."""
        for i, (by, value) in enumerate(locators):
            found = self.driver.find_elements(by, value)
            visible = sum(1 for e in found if self._displayed(e))
            log.info("[%s] #%d %r -> %d en DOM, %d visibles", label, i, value, len(found), visible)

    def is_visible(self, locators, timeout: float = 3) -> bool:
        try:
            self.find_any(locators, timeout)
            return True
        except TimeoutException:
            return False

    def scroll_to(self, el):
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)

    def click_any(self, locators, timeout: float | None = None):
        """Localiza y hace clic. Si la página redibuja el elemento entre localizarlo y el clic (stale),
        lo vuelve a localizar dentro de la misma espera explícita (tiempo limitado, sin reintentos fuera de ella)."""
        timeout = self.timeout if timeout is None else timeout
        clicked = {}

        def attempt(_driver):
            el = self._first_visible(locators)
            if el is None:
                return False
            try:
                self.scroll_to(el)
                try:
                    el.click()  # clic nativo: eventos reales de mouse sobre la posición del elemento
                except ElementClickInterceptedException as first:
                    # Algo tapa el elemento. Se cierran los popups y se repite el clic NATIVO.
                    log.info("click: %s tapado por %s; se cierran popups y se reintenta el clic nativo",
                             self._describe(el), self._blocker(first))
                    self.dismiss_popups()
                    try:
                        el.click()
                    except ElementClickInterceptedException as second:
                        # Último recurso: clic por JavaScript. NO equivale a un usuario (el usuario seguiría
                        # bloqueado), por eso queda como WARNING con el elemento que lo tapa, visible en el log.
                        log.warning("click: %s sigue tapado por %s tras cerrar popups; se usa clic por JavaScript",
                                    self._describe(el), self._blocker(second))
                        self.driver.execute_script("arguments[0].click();", el)
            except StaleElementReferenceException:
                clicked["stale"] = clicked.get("stale", 0) + 1
                log.info("click: el elemento se redibujó antes del clic (%d); se vuelve a localizar", clicked["stale"])
                return False
            clicked["el"] = el
            return True

        try:
            self.wait(timeout).until(attempt)
        except TimeoutException:
            raise TimeoutException(f"No se pudo hacer clic tras {timeout}s: {locators}") from None
        return clicked["el"]

    @staticmethod
    def _blocker(exc: Exception) -> str:
        """Elemento que recibiría el clic, según el mensaje de Selenium ("Other element would receive the click")."""
        found = re.search(r"other element would receive the click: (<[^>]*>)", str(exc), re.IGNORECASE)
        return found.group(1)[:200] if found else "(no indicado por el navegador)"

    @staticmethod
    def _describe(el) -> str:
        """Etiqueta corta del elemento para el log (texto visible o etiqueta HTML)."""
        try:
            text = " ".join((el.text or "").split())[:40]
            return f"<{el.tag_name}> {text!r}" if text else f"<{el.tag_name}>"
        except StaleElementReferenceException:
            return "(elemento redibujado)"

    def type_into(self, locators, text: str, submit: bool = False):
        el = self.find_any(locators)
        self.scroll_to(el)
        el.click()
        el.send_keys(Keys.CONTROL, "a")
        el.send_keys(Keys.DELETE)
        el.send_keys(text)
        if submit:
            el.send_keys(Keys.ENTER)
        return el

    def wait_until(self, condition, timeout: float | None = None, message: str = ""):
        return self.wait(timeout).until(lambda d: condition(), message)

    def wait_page_ready(self, timeout: float | None = None):
        self.wait_until(lambda: self.driver.execute_script("return document.readyState") == "complete", timeout)

    def dismiss_popups(self):
        for by, value in self.POPUP_CLOSE:
            for el in self.driver.find_elements(by, value):
                try:
                    if el.is_displayed():
                        el.click()
                except (StaleElementReferenceException, ElementNotInteractableException,
                        ElementClickInterceptedException) as exc:
                    # Cerrar popups es "best effort": se registra en lugar de ocultarlo.
                    log.debug("dismiss_popups: no se pudo cerrar %r (%s)", value, type(exc).__name__)

    # ================= Estado de la página =================
    @property
    def url(self) -> str:
        return self.driver.current_url

    @property
    def title(self) -> str:
        return self.driver.title

    def has_server_error(self) -> bool:
        return self._first_visible(self.SERVER_ERROR) is not None

    def is_waf_blocked(self) -> bool:
        return self._first_visible(self.WAF_BLOCK) is not None

    def is_liverpool_page(self, timeout: float = 10) -> bool:
        """La página es del sitio y está renderizada: dominio de Liverpool y buscador del header visible."""
        return "liverpool.com.mx" in self.url and self.is_visible(self.SEARCH_INPUT, timeout)

    def alert_present(self) -> bool:
        try:
            self.driver.switch_to.alert
            return True
        except NoAlertPresentException:
            return False

    # ================= Header: sesión y bolsa =================
    def is_logged_in(self, timeout: float = 5) -> bool:
        """Sesión iniciada = el saludo con el nombre está visible. No se infiere por la ausencia de
        "Iniciar sesión": en ventanas angostas ese enlace se oculta en el menú aunque no haya sesión."""
        logged = self.is_visible(self.GREETING, timeout)
        log.info("sesión: %s | URL=%s", "iniciada" if logged else "no detectada", self.url)
        return logged

    def bag_count(self) -> int:
        el = self._first_visible(self.BAG_COUNTER)
        if el is None:
            return 0
        digits = re.findall(r"\d+", el.text or "")
        return int(digits[0]) if digits else 0

    def wait_bag_count_at_least(self, expected: int, timeout: float | None = None) -> bool:
        try:
            self.wait_until(lambda: self.bag_count() >= expected, timeout)
            return True
        except TimeoutException:
            return False
