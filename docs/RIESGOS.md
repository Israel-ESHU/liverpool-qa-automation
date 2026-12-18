# Análisis de riesgos

Escala: **A** alta · **M** media · **B** baja

| # | Riesgo | Prob. | Impacto | Mitigación en la suite |
|---|---|---|---|---|
| R1 | **Protección anti-bots / captcha** bloquea al navegador automatizado o pide verificación | A | A | Perfil de Chrome con sesión ya iniciada, sin headless y sin paralelismo. En CI sólo corren por defecto las pruebas unitarias; contra el sitio, sólo a mano. **No se ocultan** las señales de automatización: si el sitio bloquea, se documenta y la solución es un ambiente de QA o lista blanca de IPs, no evadir la protección |
| R2 | **Cambios del DOM** (rediseños, A/B tests, clases generadas) rompen selectores | A | M | Lista de localizadores con fallback por elemento; selectores por `id`, texto visible y URL `/pdp/`; todo centralizado en `pages/` |
| R3 | **Inventario variable**: el producto se agota o desaparece | A | M | No se usan SKUs fijos: se busca por palabras clave y se elige el primer producto que coincida; se detecta "Agotado" con mensaje claro. Si el listado enlaza a una ficha que ya no existe (DEF-04), se descarta con evidencia y se usa el siguiente resultado válido (máx. 3); CF09 reporta esos enlaces |
| R4 | **Producto incorrecto** (accesorio en vez de consola, funda en vez de laptop) | M | M | Filtros `debe_contener`, `alguna_de` y `excluir` sobre el nombre y el slug del listado, y otra vez sobre marca + nombre + URL de la ficha; Xbox exige además la categoría "Consolas" en el breadcrumb |
| R5 | **Compra real accidental** | B | A | El flujo termina al verificar el checkout; no existe código que toque formas de pago |
| R6 | **Bloqueo de cuenta** por intentos fallidos de login | M | A | Las pruebas negativas usan correos inexistentes generados al azar, nunca la cuenta real |
| R7 | **Credenciales expuestas** en el repositorio | M | A | `.env` en `.gitignore`; GitHub Secrets en CI; usar cuenta de prueba |
| R8 | **Estado sucio** de la bolsa entre ejecuciones (conteos no deterministas) | A | M | Fixture `clean_bag` vacía la bolsa antes de cada prueba que la usa |
| R9 | **Popups** (cookies, código postal, promociones) interceptan clicks | A | B | `dismiss_popups()` al cargar páginas. Si el clic sigue interceptado, clic por JavaScript como último recurso, registrado como WARNING con el elemento que tapa (no equivale a un usuario). Tras elegir talla en el panel lateral se espera a que "Agregar a mi bolsa" quede libre |
| R10 | **Flakiness por red / tiempos de carga** | M | M | Esperas explícitas con polling (sin `sleep` fijos); sin reintentos automáticos, para que los fallos intermitentes queden visibles; screenshots en fallos para diagnosticar |
| R11 | **Login de dos pasos / 2FA** cambia el flujo | M | M | `LoginPage.login()` soporta formulario de uno y dos pasos; opción de perfil con sesión |
| R12 | **Precios y promociones dinámicas** | A | B | Las pruebas no validan montos exactos |
| R13 | **Pruebas sobre producción** afectan analítica / métricas del negocio | M | M | Volumen bajo, ejecución manual; recomendado contar con un ambiente QA/staging y lista blanca de IP |
| R14 | **Diferencias entre navegadores** | B | M | Validado en Chrome. Firefox se puede elegir con `BROWSER=firefox`, pero la suite no se ha ejecutado con él |
| R15 | **Contenido patrocinado rotativo** en las primeras posiciones del listado (6 de 6 búsquedas el 18-dic-2026) vuelve no determinista el producto elegido y puede llevar a fichas rotas (DEF-01) | A | A | Selección sólo de resultados orgánicos; los anuncios se validan aparte en CF09 |
| R16 | **Búsquedas que redirigen a páginas de marca** (`/catst…`) sin grilla de resultados (p. ej. "xbox") | M | M | `BrandLandingPage` detecta la página (sin "Ordenar por") y entra a la sección indicada; Xbox llega a la consola por la búsqueda "xbox series s", elegida cuando su sección Consolas estaba vacía (DEF-03, corregido el 18-dic-2026); CE10 vigila que no vuelva a pasar |
| R17 | **Requerimientos ambiguos** del examen (¿calzado de niño cuenta como "de hombre"?, ¿"Xbox" = consolas?, ¿"navegar" es por menú o por buscador?, Xbox fuera de Electrónica) | M | M | Supuestos documentados en `CASOS_DE_PRUEBA.md` y configurables en `data/products.json`; pendientes de confirmar con negocio |
| R18 | **El menú de categorías cambia por campaña** (nombres o rutas de subcategorías) | M | M | Rutas en `data/products.json` (`menu.ruta`), localizadores por texto visible y no por posición; CF03 valida el título de cada listado y falla con la ruta que no encontró |

## Recomendaciones al equipo

1. Disponer de un **ambiente de QA** con datos controlados y pasarela de pago en modo prueba, para automatizar el pago completo.
2. Agregar atributos estables (`data-testid`) a botones clave: agregar a bolsa, comprar ahora, eliminar, contador de la bolsa.
3. Lista blanca de IPs / user agent de QA en la protección anti-bots para habilitar la ejecución en CI.
