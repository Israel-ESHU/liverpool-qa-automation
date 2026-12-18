# Liverpool · QA Automation con Selenium

Suite de pruebas automatizadas para [liverpool.com.mx](https://www.liverpool.com.mx/tienda/home) que certifica el flujo de compra con **sesión iniciada**:

1. **Navegar en productos**
   - Zapatos de hombre → Botas, Mocasines
   - Perfumes
   - Electrónicos → Computadora Lenovo, Pantalla Sony, Xbox
2. **Agregar los productos a la bolsa**
3. **Ir a "Comprar ahora"** (se valida la llegada al checkout; **nunca se paga**)

Incluye **casos funcionales, negativos, edge cases** y un **análisis de riesgos**.

📹 **Video de la solución:** `<pega aquí el enlace a tu video>`

### English summary

UI test automation for liverpool.com.mx with **Python 3.15, Selenium 4, pytest and the Page Object Model**. With a signed-in account, the suite navigates to the six products in the exam (men's boots and loafers, perfume, Lenovo computer, Sony TV, Xbox), adds them to the bag and reaches checkout without paying.

- **Coverage:** 26 browser tests (functional, negative, edge cases) and 55 unit tests that check the waiting, selection and validation logic without a browser.
- **Navigation:** each product is reached once through the category menu (CF03) and once through search (CF05). Menu paths and product filters live in `data/products.json`.
- **Reliability:** explicit waits only (no `time.sleep`), no automatic reruns, strict assertions on brand, name, product code and category.
- **Findings:** four defects documented in Jira format (`docs/DEFECTOS.md`). DEF-03 was tracked by a strict `xfail`; when the site fixed it, the suite reported it (XPASS) and the marker was removed. DEF-04 (search listed a product whose page was missing for a few minutes; intermittent) is detected by CF09; the purchase flow skips that page with evidence and uses the next valid result. Every broken link is written as a Jira-ready ticket to `reports/enlaces_rotos.csv`.
- **Last validation (18 Dec 2026, frozen version):** the exam flow (CF03 × 6 and CF05) passed 7 of 7 in 4 min 18 s. A wider regression (55 unit + 22 of 26 browser tests; CN01, CN02 and CN06 not selected) had 76 passed and 1 failure in 10 min 4 s: CE10[xbox] XPASS(strict), because the site fixed DEF-03; the `xfail` marker was then removed. No JavaScript click fallback was used against the site. All 26 browser tests have not been run together on the frozen version.

---

## Stack

| Herramienta | Uso |
|---|---|
| Python 3.15 (probado con 3.15.3) | Lenguaje |
| Selenium 4 | Automatización del navegador (Selenium Manager descarga el driver solo) |
| pytest | Runner, fixtures, parametrización y markers |
| pytest-html | Reporte HTML con screenshot en cada fallo |
| pytest-rerunfailures | Sólo para diagnóstico manual. La suite no usa reintentos: CI y las mediciones de estabilidad lo desactivan con `-p no:rerunfailures` |
| pytest-repeat | Ejecuciones consecutivas (`--count`) para medir estabilidad |
| python-dotenv | Configuración y credenciales fuera del código |

## Arquitectura: Page Object Model

```
liverpool-qa-automation/
├── config/settings.py          # URLs, timeouts, navegador, credenciales (desde .env)
├── data/products.json          # Datos de prueba: los 6 productos del examen
├── pages/                      # Page Objects
│   ├── base_page.py            # Esperas, clicks robustos, popups, header (sesión y bolsa)
│   ├── home_page.py
│   ├── login_page.py
│   ├── search_results_page.py
│   ├── product_page.py         # Talla, agregar a bolsa, comprar ahora
│   ├── cart_page.py            # Bolsa: líneas, eliminar, vaciar, ir a pagar
│   ├── category_page.py        # Menú de categorías: ruta, "Ver todo" y filtro de marca
│   ├── brand_landing_page.py   # Páginas de marca (/catst…): entra a la sección indicada
│   └── checkout_page.py        # Sólo verifica que se llegó; no paga
├── tests/
│   ├── test_functional.py      # CF02–CF09
│   ├── test_negative.py        # CN01–CN08
│   ├── test_edge_cases.py      # CE01–CE10
│   └── unit/                   # Pruebas unitarias sin navegador
├── utils/                      # Texto, datos, reporte de estabilidad y de enlaces rotos
├── docs/
│   ├── CASOS_DE_PRUEBA.md      # Matriz completa de casos
│   ├── RIESGOS.md              # Riesgos y mitigaciones
│   ├── DEFECTOS.md             # Defectos en formato de ticket de Jira
│   ├── jira/casos_xray.csv     # Casos para importar a Jira/Xray
│   └── GUION_VIDEO.md          # Guion para el video
├── conftest.py                 # Driver, sesión, bolsa limpia, screenshots en fallos
└── .github/workflows/tests.yml # CI: unitarias en cada push; contra el sitio, sólo a mano
```

### Decisiones de diseño

- **Localizadores con fallback.** Cada elemento es una lista de localizadores (principal + alternativos). El sitio es una SPA que cambia su DOM con frecuencia; si un selector deja de existir, se intenta el siguiente antes de fallar.
- **Fichas de producto por URL `/pdp/`.** Todos los productos enlazan a `/tienda/pdp/<slug>/<id>`; es el anclaje más estable para encontrar y verificar productos (también en la bolsa).
- **Dos caminos de navegación, cada uno una vez.** CF03 llega a cada producto por el menú de categorías, como lo describe el examen (Categorías > Zapatos > Hombre > Botas…), y filtra por marca a Lenovo y Sony. CF05 llega a los mismos productos por el buscador. La ruta de cada producto está en `data/products.json` (`menu.ruta` y `menu.marca`), así un cambio de menú se corrige en datos, no en código.
- **Validación del producto correcto.** Se elige el primer resultado cuyo nombre/slug contiene las palabras clave (ej. `xbox` + `consola`), para no agregar accesorios por error. La ficha abierta se valida con los mismos filtros (`debe_contener`, `alguna_de` y `excluir`) sobre marca + nombre + URL.
- **Precondiciones deterministas.** `clean_bag` inicia sesión y vacía la bolsa antes de cada prueba que la modifica.
- **Sin compra real.** El flujo termina al confirmar la página de checkout.
- **Evidencia automática.** Cada fallo guarda screenshot y URL en `reports/` y en el reporte HTML.

## Instalación

```bash
git clone https://github.com/<tu-usuario>/liverpool-qa-automation.git
cd liverpool-qa-automation
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
```

Requiere Google Chrome instalado (o Firefox con `BROWSER=firefox`).

## Sesión iniciada (precondición del examen)

**Opción B (recomendada): perfil de Chrome con sesión guardada.** Evita captchas y verificación en dos pasos.

1. Define `CHROME_PROFILE_DIR` en `.env` con una carpeta nueva (ej. `C:\Users\yo\selenium-liverpool-profile`).
2. Abre Chrome a mano con ese perfil, inicia sesión en liverpool.com.mx y cierra Chrome:
   - Windows: `"C:\Program Files\Google\Chrome\Application\chrome.exe" --user-data-dir="C:\Users\yo\selenium-liverpool-profile"`
   - macOS: `open -na "Google Chrome" --args --user-data-dir="/Users/yo/selenium-liverpool-profile"`
3. Todas las ejecuciones de pytest reutilizan esa sesión.

> Cierra cualquier otra ventana de Chrome que use ese mismo perfil antes de ejecutar.

**Opción A: login automático.** Llena `LIVERPOOL_EMAIL` y `LIVERPOOL_PASSWORD` con una **cuenta de prueba** (nunca personal). Si el sitio pide captcha, usa la opción B.

Si no hay sesión, las pruebas que la requieren se marcan como *skipped* con el motivo.

## Ejecución

```bash
pytest                                   # toda la suite
pytest -m smoke                          # disponibilidad rápida
pytest -m e2e                            # flujo completo del examen
pytest -m functional
pytest -m negative
pytest -m edge
pytest -k "xbox"                         # sólo casos de un producto
pytest -m unit                           # sincronización, sin navegador
HEADLESS=true pytest -m smoke            # sin ventana
```

Reporte: `reports/report.html` (con screenshots de los fallos). Logs de diagnóstico: `reports/diagnostico.log`.

## Sincronización de la búsqueda

Lección de CF03 (botas): la home tiene ~50 enlaces `/pdp/` en carruseles. Una espera de "cualquier producto visible" se cumplía sobre la home en 0.09 s y los enlaces quedaban *stale* al empezar la navegación. La suite ahora:

1. **Espera la transición** (`HomePage.search`): que cambie la URL (`/tienda?s=<término>`) o que el documento anterior quede obsoleto, y luego `readyState == complete`. Si no ocurre, la prueba falla con `TimeoutException`.
2. **Espera el render estable** (`SearchResultsPage.wait_for_results`): el listado se relee en cada sondeo de `WebDriverWait` y sólo se acepta cuando es idéntico en dos lecturas consecutivas.
3. **Relocaliza ante stale**: si un enlace queda obsoleto durante una lectura, se descarta esa lectura, se registra en el log y el siguiente sondeo localiza todo de nuevo, con tiempo limitado.
4. **Excluye secciones ajenas**: header, menú, footer, carruseles, recomendados y autocompletado.

Sin `time.sleep()` y sin excepciones genéricas silenciadas.

## Validar estabilidad (ejecuciones consecutivas)

```bash
pytest -m unit                                            # lógica de sincronización, sin navegador
pytest -k "cf03 and botas" --count=20 -p no:rerunfailures --junitxml=reports/estabilidad.xml
python -m utils.stability_report reports/diagnostico.log reports/estabilidad.xml
```

`-p no:rerunfailures` garantiza que ningún fallo quede oculto por un reintento. El resumen muestra la tasa de éxito y los tiempos de transición y render (mín/prom/máx), timeouts, relocalizaciones por stale y si algún producto abierto no era una bota. El criterio de aceptación sugerido es 20/20.

> No uses `--reruns` para medir estabilidad: un reintento convierte un fallo intermitente en un "pasó".

**Antecedente: las 20 ejecuciones (20/20) de `reports/estabilidad.xml` son de una versión anterior.** En esa versión CF03 llegaba a las botas por el buscador y todavía no omitía los anuncios patrocinados: podía abrir una bota de niño y pasar igual (falso positivo de producto; ver "Patrocinados primero" más abajo). Esa medición sirvió para validar la sincronización, no el producto elegido. Hoy CF03 navega por el menú, y el resumen sólo reporta los tiempos de transición de las búsquedas, así que con este comando esa línea sale "sin datos". La estabilidad de la versión actual no se ha medido.

## Ejecución en pipelines

26 pruebas contra el sitio (7 con sesión) y 55 unitarias. Empezó con 47 pruebas y 28 min; las reducciones y sus motivos están en [docs/CASOS_DE_PRUEBA.md](docs/CASOS_DE_PRUEBA.md#navegación-por-menú-y-segunda-reducción-18-dic-2026-tarde).

| Cuándo | Comando | Qué corre |
| --- | --- | --- |
| Cada cambio al código de pruebas (CI, en cada push) | `pytest -m unit` | 55 unitarias, sin navegador (~30 s) |
| Después de cada despliegue | `pytest -m "smoke or e2e" -p no:rerunfailures` | CF02 (home con sesión) y el flujo completo del examen (CF05) |
| Nocturno | `pytest -m "not unit" -p no:rerunfailures` | Las 26 pruebas contra el sitio |

### Última validación (versión congelada, 18-dic-2026)

Dos ejecuciones contra el sitio, sin reintentos:

| Ejecución | Alcance | Resultado |
| --- | --- | --- |
| Regresión parcial (16:42) | CF03 (6 productos) y CF05 | 7 de 7 pasaron en 4 min 18 s |
| Regresión amplia (16:54) | 55 unitarias + 22 de las 26 pruebas contra el sitio | 76 pasaron y 1 falló en 10 min 4 s. La falla fue CE10[xbox] con XPASS(strict): el sitio corrigió DEF-03 |

En la regresión amplia no se ejecutaron 4 pruebas: CN01, CN02 (login negativo) y CN06[xss], CN06[sql_injection] (inyección en el buscador). No hay en la versión congelada una ejecución de las 26 pruebas.

Después del XPASS se quitó la marca `xfail` de CE10[xbox] (cambio de una línea en la prueba, hecho tras confirmar la corrección con una revisión manual). Desde ese cambio, CE10[xbox] no se ha vuelto a ejecutar como prueba normal.

| Qué se observó (en ambas ejecuciones) | Resultado |
| --- | --- |
| Clic de respaldo por JavaScript en las pruebas contra el sitio | 0 veces |
| Panel de tallas (mocasines en CF05) | Se abrió 2 veces (una por ejecución) y no tapó "Agregar a mi bolsa" |
| Checkout | Se llegó con 6 productos en la bolsa, sin pagar |
| DEF-04 | No se reprodujo: la consola de ese defecto aparece en la búsqueda y su ficha carga (CF05, CF06; CF09 pasó) |

Recomendaciones: ejecutar contra un ambiente de QA cuando exista (el sitio productivo puede bloquear IPs de CI), no paralelizar contra producción (protección anti-bots) y no usar `--reruns` para que los fallos intermitentes queden visibles.

## Cobertura

| Tipo | IDs | Qué cubre |
|---|---|---|
| Funcionales | CF02, CF03, CF05–CF07, CF09 | Home con sesión; navegación por menú a los 6 productos (con filtro de marca y botón atrás); flujo completo por buscador: agregar los 6, recargar la bolsa y "Comprar"; compra directa con "Comprar ahora" desde la ficha; eliminar de la bolsa; enlaces del listado (patrocinados y orgánicos) que llevan a una ficha válida |
| Negativos | CN01, CN02, CN04, CN06–CN08 | Login con contraseña incorrecta y correo inválido; búsqueda sin resultados; XSS / SQL injection en buscador; zapato sin talla; checkout con bolsa vacía |
| Edge cases | CE01, CE02, CE04, CE07, CE10 | Mayúsculas/acentos/espacios; entradas límite (500 caracteres, símbolos con emoji, ñ); mismo producto dos veces; URL de producto inexistente; búsquedas que redirigen a páginas de marca y su sección Consolas (Xbox vigila que no vuelva DEF-03; PlayStation como control) |
| Unitarias | `-m unit` | Sin navegador: listado estable, stale, patrocinados, página de marca, ficha 404 y descarte de candidatos, marca y código, validación de la ficha (perfume, exclusiones de Xbox), ruta del menú, filtro de marca, clic tapado, panel de tallas que tapa el botón y CSV de Jira/Xray |

Detalle paso a paso, supuestos y preguntas abiertas en [docs/CASOS_DE_PRUEBA.md](docs/CASOS_DE_PRUEBA.md). Riesgos en [docs/RIESGOS.md](docs/RIESGOS.md). Defectos encontrados en [docs/DEFECTOS.md](docs/DEFECTOS.md).

### Hallazgos que cambiaron el diseño

- **Patrocinados primero.** En 6 de 6 búsquedas el primer resultado fue un anuncio. El flujo se certifica sólo con resultados orgánicos; los anuncios se prueban aparte (CF09). Uno llevaba a una página inexistente: [DEF-01](docs/DEFECTOS.md).
- **La marca va aparte del título.** En la ficha, "LENOVO" o "SONY" se muestran encima del `h1`. La validación usa marca + nombre + URL y compara el código de producto con el enlace elegido.
- **Páginas de marca.** "xbox", "playstation" y "nintendo" redirigen a `/tienda/<marca>/catst…`, sin grilla de resultados; `BrandLandingPage` entra a la sección indicada. La sección Consolas de la página de marca Xbox salía vacía, aunque la categoría del menú Videojuegos > Xbox > Consolas Xbox sí tenía consolas ([DEF-03](docs/DEFECTOS.md)). Por eso el buscador llega a la consola con "xbox series s", y en ambos caminos se valida su categoría ("Consolas Xbox") en la ficha. El sitio corrigió DEF-03 el 18-dic-2026: CE10[xbox], marcada como falla esperada estricta, pasó y avisó; ahora es una prueba normal.
- **Xbox no está en Electrónica.** El examen lo pone bajo "Electrónicos"; el sitio lo tiene en la categoría principal Videojuegos. Se navega por donde el sitio lo ofrece (supuesto S9).
- **Fichas inexistentes en el listado ([DEF-04](docs/DEFECTOS.md)).** La búsqueda puede listar un producto cuya ficha ya no existe. Al abrir un producto, si el sitio muestra "Página no encontrada", el flujo guarda captura, registra URL, ID y motivo, y abre el siguiente resultado que cumple los mismos filtros (máximo 3 candidatos; en Xbox, otra consola con categoría "Consolas Xbox"). Falla si ninguno existe. Sólo se descarta una ficha confirmada como inexistente: timeouts, bloqueos y errores inesperados no se recuperan. CF09 revisa esos mismos enlaces por separado y es la prueba que falla mientras el sitio enlace a fichas inexistentes. Cada enlace roto, venga de CF09 o de un descarte, queda como ticket de Jira en `reports/enlaces_rotos.csv` (resumen, pasos, esperado, obtenido y captura), listo para importar. Así CF05 y CF06 certifican el flujo de compra sin ocultar el defecto.
- **Panel de tallas que tapa "Agregar a mi bolsa".** En los mocasines la talla se elige en un panel lateral que tarda en cerrarse. En las 5 ejecuciones consecutivas de CF05 previas a este ajuste, el clic en "Agregar a mi bolsa" quedó tapado por ese panel y se completó con el respaldo por JavaScript (registrado como WARNING en el log). Ahora la talla se da por elegida sólo cuando un clic en el centro del botón llegaría al botón; si sigue tapado, la prueba falla con el elemento que lo tapa. El clic por JavaScript sigue como último recurso en `BasePage.click_any`, siempre con WARNING. El ajuste tiene pruebas unitarias y se validó 2 veces contra el sitio (CF05, 18-dic-2026): el panel se abrió, la talla quedó elegida y "Agregar a mi bolsa" recibió el clic nativo, sin usar el respaldo. Son 2 ejecuciones; su estabilidad no se ha medido con repeticiones.
- **Supuestos.** El examen no define las reglas de negocio: cada decisión está documentada en [docs/CASOS_DE_PRUEBA.md](docs/CASOS_DE_PRUEBA.md#supuestos-aplicados) y se cambia en `data/products.json`.

## Riesgos principales (resumen)

1. **Protección anti-bots / captcha** en el sitio productivo → perfil con sesión, sin headless y sin paralelismo; no se ocultan las señales de automatización. Si el sitio bloquea, se necesita un ambiente de QA o una IP en lista blanca.
2. **Cambios en el DOM** → localizadores con fallback centralizados en `pages/`.
3. **Inventario y precios variables** → selección por palabras clave, no por un SKU fijo; manejo de "Agotado".
4. **Compra accidental** → la suite nunca interactúa con pagos.
5. **Datos de la cuenta** → la bolsa se vacía antes de cada prueba; usar cuenta de prueba.

## Mantenimiento

- Si un elemento cambia, actualiza su lista de localizadores en el Page Object correspondiente (no en los tests).
- Para cambiar productos o palabras clave edita `data/products.json`; los tests parametrizados se ajustan solos.
