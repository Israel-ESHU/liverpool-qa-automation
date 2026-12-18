import datetime
import logging
import pathlib

import pytest
from selenium import webdriver
from selenium.common.exceptions import WebDriverException

from config import settings
from pages.cart_page import CartPage
from pages.home_page import HomePage
from utils.data import load_products

ROOT = pathlib.Path(__file__).resolve().parent
SCREENSHOTS = ROOT / "reports" / "screenshots"
log = logging.getLogger("liverpool.driver")

# El DEBUG interno de Selenium/urllib3 (cada request HTTP al driver) tapa los logs del proyecto.
for noisy in ("selenium", "urllib3"):
    logging.getLogger(noisy).setLevel(logging.WARNING)


# ============================ WebDriver ============================
def build_driver(use_profile: bool = True):
    if settings.BROWSER == "firefox":
        opts = webdriver.FirefoxOptions()
        if settings.HEADLESS:
            opts.add_argument("-headless")
        driver = webdriver.Firefox(options=opts)
        driver.set_window_size(1920, 1080)
    else:
        opts = webdriver.ChromeOptions()
        if settings.HEADLESS:
            opts.add_argument("--headless=new")
        opts.add_argument("--window-size=1920,1080")
        opts.add_argument("--lang=es-MX")
        opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})  # consola del navegador para la evidencia
        # Chrome se identifica como automatizado: no se ocultan las señales de automatización (ver R1).
        opts.add_experimental_option(
            "prefs",
            {
                "profile.default_content_setting_values.notifications": 2,
                "profile.default_content_setting_values.geolocation": 2,
            },
        )
        if use_profile and settings.CHROME_PROFILE_DIR:
            opts.add_argument(f"--user-data-dir={settings.CHROME_PROFILE_DIR}")
            if settings.CHROME_PROFILE_NAME:
                opts.add_argument(f"--profile-directory={settings.CHROME_PROFILE_NAME}")
            log.info("navegador: Chrome con perfil %s", settings.CHROME_PROFILE_DIR)
        elif use_profile:
            log.warning("navegador: CHROME_PROFILE_DIR vacío (¿.env sin guardar?); Chrome abre SIN sesión")
        else:
            log.info("navegador: Chrome limpio, sin perfil (prueba anónima)")
        driver = webdriver.Chrome(options=opts)  # Selenium Manager descarga el driver
    driver.set_page_load_timeout(settings.PAGE_LOAD_TIMEOUT)
    return driver


@pytest.fixture
def driver():
    d = build_driver(use_profile=True)
    yield d
    d.quit()


@pytest.fixture
def anon_driver():
    """Navegador limpio, SIN sesión (para pruebas de login negativas)."""
    d = build_driver(use_profile=False)
    yield d
    d.quit()


# ============================ Páginas / precondiciones ============================
@pytest.fixture
def home(driver):
    return HomePage(driver).open()


@pytest.fixture
def anon_home(anon_driver):
    return HomePage(anon_driver).open()


@pytest.fixture
def logged_home(home):
    """Precondición del examen: 'con una sesión iniciada'."""
    if home.is_logged_in():
        return home
    if not (settings.EMAIL and settings.PASSWORD):
        pytest.skip("Requiere sesión: define LIVERPOOL_EMAIL/LIVERPOOL_PASSWORD o CHROME_PROFILE_DIR en .env")
    login = home.go_to_login()
    login.login(settings.EMAIL, settings.PASSWORD)
    error = login.error_message(timeout=5)
    if error:
        pytest.fail(f"Login rechazado: {error}")
    home.open()
    if not home.is_logged_in(timeout=15):
        pytest.fail("No se pudo confirmar la sesión (posible captcha / verificación en dos pasos).")
    return home


@pytest.fixture
def clean_bag(logged_home):
    """Sesión iniciada + bolsa vacía, para que los conteos sean deterministas."""
    CartPage(logged_home.driver).open().empty()
    return logged_home.open()


@pytest.fixture(scope="session")
def products():
    return load_products()


# ============================ Evidencia en fallos ============================
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    drv = item.funcargs.get("driver") or item.funcargs.get("anon_driver")
    if drv is None:
        return
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = SCREENSHOTS / f"{item.name}_{stamp}.png"
    try:
        drv.save_screenshot(str(path))
        report.sections.append(("evidencia", f"Screenshot: {path}\nURL: {drv.current_url}"))
        html = item.config.pluginmanager.getplugin("html")
        if html is not None:
            extras = getattr(report, "extras", [])
            extras.append(html.extras.png(drv.get_screenshot_as_base64()))
            extras.append(html.extras.url(drv.current_url))
            report.extras = extras
    except WebDriverException as exc:
        report.sections.append(("evidencia", f"No se pudo capturar evidencia: {type(exc).__name__}: {exc.msg}"))
