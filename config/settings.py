"""Configuración central. Todo se lee de variables de entorno / archivo .env."""
import os

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "si", "sí")


BASE_URL = os.getenv("BASE_URL", "https://www.liverpool.com.mx/tienda/home")
CART_URL = os.getenv("CART_URL", "https://www.liverpool.com.mx/tienda/cart")

BROWSER = os.getenv("BROWSER", "chrome").lower()
HEADLESS = _bool("HEADLESS")
TIMEOUT = int(os.getenv("TIMEOUT", "20"))
PAGE_LOAD_TIMEOUT = int(os.getenv("PAGE_LOAD_TIMEOUT", "60"))

# Opción A: login automático con credenciales de una cuenta de PRUEBA
EMAIL = os.getenv("LIVERPOOL_EMAIL", "")
PASSWORD = os.getenv("LIVERPOOL_PASSWORD", "")

# Opción B: reutilizar un perfil de Chrome con la sesión ya iniciada
CHROME_PROFILE_DIR = os.getenv("CHROME_PROFILE_DIR", "")
CHROME_PROFILE_NAME = os.getenv("CHROME_PROFILE_NAME", "")
