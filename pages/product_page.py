import re
import time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select

from pages.base_page import BasePage, log


# Primera opción de talla habilitada DESPUÉS de la etiqueta "Seleccione una opción", reconocida por su texto
# (25.5 cm, 100 ml, CH, M, G…). Se excluyen números solos: en la ficha también lo son los centavos del precio.
# Se devuelve el elemento más interno con ese texto (el clic llega al botón que lo envuelve).
_FIRST_SIZE_OPTION_JS = r"""
var label = arguments[0];
var re = /^(\d{1,3}(\.\d)?\s*(cm|ml|mm)|XXCH|XCH|CH|M|G|XG|XXG|XS|S|L|XL|XXL|UNITALLA)$/i;
var all = document.querySelectorAll('button, [role=button], li, label, span, div, a');
for (var i = 0; i < all.length; i++) {
  var el = all[i];
  if (label && !(label.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
  var t = (el.innerText || '').trim();
  if (!re.test(t)) continue;
  var r = el.getBoundingClientRect();
  if (!(r.width > 0 && r.height > 0)) continue;
  if (el.closest('[disabled], .disabled, [aria-disabled=true], header, footer, nav')) continue;
  var inner = false;
  for (var j = 0; j < el.children.length; j++) {
    if ((el.children[j].innerText || '').trim() === t) { inner = true; break; }
  }
  if (!inner) return el;
}
return null;
"""

# Qué elemento recibiría un clic en el centro del botón: null si es el botón (o algo dentro de él); si no,
# la etiqueta de apertura del elemento que lo tapa. Es la misma comprobación que hace el navegador antes de
# lanzar ElementClickInterceptedException.
_BLOCKER_AT_CENTER_JS = r"""
var el = arguments[0];
el.scrollIntoView({block: 'center'});
var r = el.getBoundingClientRect();
var hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
if (hit && (hit === el || el.contains(hit))) return null;
return hit ? hit.outerHTML.split('>')[0].slice(0, 150) + '>' : '(fuera de la ventana)';
"""


class ProductNotFoundError(AssertionError):
    """La URL del producto lleva a la página 'Página no encontrada' del sitio."""


class ProductPage(BasePage):
    _loaded_id: str = ""
    TITLE = [(By.CSS_SELECTOR, "h1")]
    # Página de error del sitio (evidencia: anuncio patrocinado que llevaba a un producto inexistente)
    NOT_FOUND = BasePage.PAGE_NOT_FOUND
    # La marca se muestra como enlace justo encima del título (p. ej. "LENOVO"); el h1 no la incluye.
    BRAND = [(By.XPATH, "//h1/preceding::a[1]")]
    # Ruta de categoría de la ficha (RN24), p. ej. "Home > Zapatos > Hombre > Botas" o "Microsoft > Consolas Xbox".
    BREADCRUMB = [
        (By.XPATH, "//*[contains(@class,'readcrumb') or contains(@aria-label,'readcrumb')]"),
        (By.XPATH, "//a[normalize-space()='Home']/ancestor::*[count(.//a) >= 2][1]"),
    ]
    PRODUCT_CODE = [(By.XPATH, "//*[contains(text(),'Código de producto')]")]
    # Mientras falta elegir una característica obligatoria (talla, tamaño), su etiqueta dice
    # "Tamaño: Seleccione una opción"; al elegirla muestra el valor ("Tamaño: 100 ml").
    # Variantes: "Seleccione una opción" (botas) y "Selecciona una opción" (mocasines). Se busca en
    # cualquier nodo de texto del elemento, porque "Tamaño:" suele ir en un nodo aparte.
    PENDING_OPTION = [(By.XPATH, "//*[text()[contains(normalize-space(.),'Seleccione una opción') "
                                 "or contains(normalize-space(.),'Selecciona una opción')]]")]
    # Algunas fichas muestran el selector de talla cerrado ("Tamaño: Selecciona una opción  >"); hay que abrirlo.
    OPTION_PANEL_CONFIRM = [(By.XPATH, "//button[normalize-space()='Aplicar' or normalize-space()='Confirmar' "
                                       "or normalize-space()='Listo' or normalize-space()='Guardar']")]
    SIZE_SELECT = [(By.CSS_SELECTOR, "select[id*='size'], select[name*='size'], select[name*='talla']")]
    ADD_TO_BAG = [
        (By.ID, "opc_pdp_addCartButton"),
        (By.XPATH, "//button[contains(normalize-space(),'Agregar a mi bolsa')]"),
        (By.XPATH, "//button[contains(normalize-space(),'Agregar a la bolsa')]"),
    ]
    BUY_NOW = [
        (By.ID, "opc_pdp_buyNowButton"),
        (By.XPATH, "//button[contains(normalize-space(),'Comprar ahora')]"),
    ]
    ADDED_CONFIRMATION = [
        (By.XPATH, "//*[contains(text(),'gregado a tu bolsa') or contains(text(),'gregaste') or contains(text(),'e agregó')]"),
        (By.CSS_SELECTOR, "[class*='addedToCart'], [class*='added-to-cart']"),
    ]
    SIZE_REQUIRED_MSG = [
        (By.XPATH, "//*[contains(text(),'Elige las características del artículo')]"),
        (By.XPATH, "//*[contains(text(),'elecciona una talla') or contains(text(),'lige una talla')]"),
    ]
    # Electrónicos: al agregar o comprar aparece "Protege tu compra" con +Garantía (garantía extendida de pago)
    # preseleccionada. El flujo del examen no la incluye: siempre se rechaza con "No, gracias" (RN27).
    WARRANTY_MODAL = [(By.XPATH, "//*[normalize-space(text())='Protege tu compra']")]
    WARRANTY_DECLINE = [(By.XPATH, "//button[normalize-space()='No, gracias']")]
    WARRANTY_MODAL_SECONDS = 4
    SIZE_PANEL_CLOSE_SECONDS = 5
    OUT_OF_STOCK = [
        (By.XPATH, "//*[contains(text(),'Agotado') or contains(text(),'No disponible') or contains(text(),'Sin existencia')]"),
        # Observado en fichas de consolas: aviso "No hay existencias" con los botones de compra visibles.
        (By.XPATH, "//*[contains(text(),'No hay existencias')]"),
    ]

    def wait_loaded(self):
        """Espera la ficha o la página de error. Si es la de error, falla con un mensaje explícito."""
        started = time.monotonic()
        self.wait_page_ready()
        self.find_any(self.TITLE + self.NOT_FOUND)
        if self._first_visible(self.NOT_FOUND):
            log.warning("product: la ficha no existe (404) | URL=%s", self.url)
            raise ProductNotFoundError(f"La ficha del producto no existe (Página no encontrada): {self.url}")
        self.dismiss_popups()
        self._loaded_id = self._id_from_url()
        log.info("product: ficha cargada en %.2fs | marca=%r | código=%r | categoría=%r | URL=%s",
                 time.monotonic() - started, self.brand, self.product_code, self.breadcrumb, self.url)
        return self

    def exists(self) -> bool:
        """Para validar enlaces: True si carga una ficha, False si carga 'Página no encontrada'."""
        try:
            self.wait_loaded()
            return True
        except ProductNotFoundError:
            return False

    @property
    def brand(self) -> str:
        el = self._first_visible(self.BRAND)
        return el.text.strip() if el is not None else ""

    @property
    def breadcrumb(self) -> str:
        """Texto de la ruta de categoría, con separadores normalizados a ">" ("" si no se encuentra)."""
        el = self._first_visible(self.BREADCRUMB)
        if el is None:
            return ""
        text = el.text.replace("chevron_right", ">")
        return " > ".join(part.strip() for part in re.split(r"[>\n›]+", text) if part.strip())

    @property
    def product_code(self) -> str:
        el = self._first_visible(self.PRODUCT_CODE)
        digits = re.findall(r"\d{5,}", el.text) if el is not None else []
        return digits[0] if digits else ""

    @property
    def name(self) -> str:
        return self.find_any(self.TITLE).text.strip()

    @property
    def description(self) -> str:
        """Marca + nombre + URL: lo que se usa para validar que la ficha corresponde a lo buscado."""
        return f"{self.brand} {self.name} {self.url}"

    @property
    def slug(self) -> str:
        """ID del producto (último segmento de /pdp/<slug>/<id>), tomado al cargar la ficha: después de ir
        a la bolsa la URL actual ya no es la del producto."""
        return self._loaded_id or self._id_from_url()

    def _id_from_url(self) -> str:
        return self.url.split("?")[0].rstrip("/").split("/")[-1]

    # ---------- Talla ----------
    def requires_size(self) -> bool:
        """True si alguna característica obligatoria sigue en "Seleccione una opción"."""
        return bool(self.find_all(self.PENDING_OPTION) or self.find_all(self.SIZE_SELECT))

    def select_first_available_size(self) -> str:
        """Elige la primera talla disponible y verifica que quedó seleccionada.
        Las opciones se reconocen por su texto (25.5 cm, 100 ml, CH, M, G, 28…), no por clases CSS."""
        selects = self.find_all(self.SIZE_SELECT)
        if selects:
            sel = Select(selects[0])
            for opt in sel.options:
                if opt.is_enabled() and opt.get_attribute("value"):
                    sel.select_by_value(opt.get_attribute("value"))
                    return opt.text
        label = self._first_visible(self.PENDING_OPTION)
        option = self.driver.execute_script(_FIRST_SIZE_OPTION_JS, label)
        opened_panel = False
        if option is None and label is not None:
            # Selector cerrado: se abre y se esperan las opciones (pueden aparecer en un panel lateral).
            log.info("product: el selector de talla está cerrado; se abre")
            self.scroll_to(label)
            label.click()
            opened_panel = True
            try:
                option = self.wait(5).until(lambda d: d.execute_script(_FIRST_SIZE_OPTION_JS, label))
            except TimeoutException:
                option = None
        if option is None:
            raise AssertionError(f"La ficha pide elegir una opción pero no se encontraron tallas disponibles: {self.url}")
        text = option.text.strip()
        self.scroll_to(option)
        option.click()
        if self._first_visible(self.PENDING_OPTION) and self._first_visible(self.OPTION_PANEL_CONFIRM):
            self.click_any(self.OPTION_PANEL_CONFIRM)
        try:
            self.wait_until(lambda: not self._first_visible(self.PENDING_OPTION), timeout=5)
        except TimeoutException:
            raise AssertionError(f"Se hizo clic en la talla {text!r} pero sigue 'Seleccione una opción': {self.url}") from None
        if opened_panel:
            # El panel lateral de tallas tarda en cerrarse y mientras tanto tapa "Agregar a mi bolsa" (sin esta
            # espera, el clic terminaba en el respaldo por JavaScript). No basta con que la opción se oculte:
            # se espera a que el botón vuelva a recibir el clic en su centro.
            seen = {}

            def button_clear(_driver):
                seen["blocker"] = self.add_to_bag_blocker()
                return seen["blocker"] is None

            try:
                self.wait(self.SIZE_PANEL_CLOSE_SECONDS).until(button_clear)
            except TimeoutException:
                raise AssertionError(f"Tras elegir la talla {text!r}, 'Agregar a mi bolsa' sigue tapado por "
                                     f"{seen.get('blocker')}: {self.url}") from None
        log.info("product: talla seleccionada %r", text)
        return text

    def add_to_bag_blocker(self) -> str | None:
        """None si un clic en el centro de "Agregar a mi bolsa" llegaría al botón; si no, el elemento que lo tapa."""
        button = self._first_visible(self.ADD_TO_BAG)
        if button is None:
            return "(botón 'Agregar a mi bolsa' no visible)"
        return self.driver.execute_script(_BLOCKER_AT_CENTER_JS, button)

    # ---------- Bolsa ----------
    def is_add_to_bag_enabled(self) -> bool:
        el = self.find_any(self.ADD_TO_BAG)
        return el.is_enabled() and "disabled" not in (el.get_attribute("class") or "")

    def add_to_bag(self, select_size: bool = True):
        if self.is_visible(self.OUT_OF_STOCK, timeout=1):
            raise AssertionError(f"Producto agotado, elegir otro: {self.url}")
        if select_size and self.requires_size():
            self.select_first_available_size()
        self.click_any(self.ADD_TO_BAG)
        self.decline_warranty_offer()
        return self

    def decline_warranty_offer(self) -> bool:
        """Si aparece el modal de garantía extendida, la rechaza. Devuelve True si apareció."""
        if not self.is_visible(self.WARRANTY_MODAL, timeout=self.WARRANTY_MODAL_SECONDS):
            return False
        self.click_any(self.WARRANTY_DECLINE)
        self.wait_until(lambda: not self._first_visible(self.WARRANTY_MODAL), timeout=10,
                        message="El modal 'Protege tu compra' no se cerró tras 'No, gracias'")
        log.info("product: oferta de garantía extendida rechazada (No, gracias)")
        return True

    def wait_added(self, previous_count: int, timeout: float | None = None) -> bool:
        """Confirma que se agregó: el contador de la bolsa subió o apareció el mensaje de confirmación."""
        try:
            self.wait_until(
                lambda: self.bag_count() > previous_count or self._first_visible(self.ADDED_CONFIRMATION),
                timeout,
            )
            return True
        except TimeoutException:
            return False

    def close_added_modal(self):
        self.dismiss_popups()
        self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)

    def size_required_message_visible(self) -> bool:
        return self.is_visible(self.SIZE_REQUIRED_MSG, timeout=3)

    # ---------- Comprar ahora ----------
    def buy_now(self, select_size: bool = True):
        from pages.checkout_page import CheckoutPage

        if select_size and self.requires_size():
            self.select_first_available_size()
        self.click_any(self.BUY_NOW)
        self.decline_warranty_offer()
        return CheckoutPage(self.driver)
