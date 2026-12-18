# Guion del video (≈ 6–8 minutos)

**1. Introducción (30 s)**
"Hola, soy ___. Presento la solución del examen de QA automation de Liverpool: una suite en Python con Selenium y pytest que certifica el flujo de navegar productos, agregarlos a la bolsa e ir a comprar ahora con sesión iniciada."

**2. Arquitectura (1.5 min)** — mostrar el árbol del proyecto en el IDE
- Page Object Model: un archivo por página en `pages/`.
- `BasePage`: localizadores con fallback, esperas explícitas, cierre de popups, header compartido.
- `data/products.json`: los 6 productos y sus palabras clave; los tests se parametrizan desde ahí.
- `conftest.py`: driver, precondición de sesión, bolsa limpia y screenshots en fallos.

**3. Manejo de la sesión (45 s)**
- Explicar las dos opciones del `.env` y por qué se recomienda el perfil (captcha / 2FA).

**4. Demo del flujo completo (2 min)**
```bash
pytest -m e2e
```
- Explicar los dos caminos: CF03 navega por el menú como dice el examen (Categorías > Zapatos > Hombre > Botas; Lenovo y Sony con filtro de marca) y CF05 usa el buscador. Cada camino se prueba una vez por producto.
- Narrar mientras corre: busca cada producto, elige talla en zapatos, agrega, valida la bolsa con 6 productos, da clic en comprar y valida el checkout.
- Recalcar: no se paga, se detiene en checkout.

**5. Negativos y edge cases (1.5 min)**
```bash
pytest -m "negative or edge"
```
- Mencionar 2–3 casos: login inválido, XSS en buscador, zapato sin talla, mismo producto dos veces.

**6. Reporte (30 s)**
- Abrir `reports/report.html`, mostrar resultados y un screenshot de evidencia.

**6b. Hallazgos durante la automatización (1.5 min)**
- La primera versión leía productos de la home: la espera se cumplía en 0.09 s. Mostrar el log y la corrección (transición + listado estable); 20/20 ejecuciones consecutivas de esa versión.
- Esas 20 ejecuciones tenían un falso positivo de producto: CF03 podía pasar con una bota de **niño** porque el primer resultado era un anuncio patrocinado. La sincronización estaba resuelta, la selección no. Ahora se usan resultados orgánicos, la ficha se valida con los mismos filtros y la regla "de hombre" quedó como supuesto para negocio.
- El panel de tallas de los mocasines tapaba "Agregar a mi bolsa" y el clic terminaba en el respaldo por JavaScript. Ahora la prueba espera a que el botón quede libre o falla indicando qué lo tapa.
- Reducción de la suite: de 47 pruebas y 28 min a 26 pruebas, sin perder alcance (casos fusionados, no eliminados; ver CASOS_DE_PRUEBA.md).
- DEF-01: un anuncio de perfume llevaba a "Página no encontrada" con precio de $395,000 (mostrar la captura).
- "xbox" redirigía a una página de marca cuya sección Consolas salía vacía, aunque la categoría del menú Videojuegos > Xbox > Consolas Xbox sí las listaba: DEF-03. CE10[xbox] lo vigilaba como falla esperada estricta; el sitio lo corrigió el 18-dic-2026 y la suite lo avisó (XPASS). Buen ejemplo de por qué el `xfail` debe ser estricto.
- Supuestos: el examen no define reglas de negocio; las obvias se toman de la interfaz (avisos del sitio) y las demás se documentan y son configurables.

**7. Riesgos y cierre (1 min)**
- Anti-bots, DOM cambiante, inventario variable, no comprar en producción.
- Recomendaciones: ambiente QA, `data-testid`, IP en lista blanca.
- "Gracias."
