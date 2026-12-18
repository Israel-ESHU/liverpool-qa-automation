# Defectos encontrados

Cada defecto usa los campos de un ticket de Jira (tipo Bug), para copiarlo tal cual:

| Campo aquí | Campo de Jira |
| --- | --- |
| Resumen | Summary |
| Prioridad | Priority |
| Severidad | Severity (campo personalizado habitual) |
| Componente | Component/s |
| Etiquetas | Labels |
| Ambiente | Environment |
| Pasos, esperado, obtenido | Description |
| Evidencia | Attachments |
| Prueba relacionada | Link a la prueba (Xray: "tested by") |

Los enlaces rotos que encuentra la suite se escriben solos en `reports/enlaces_rotos.csv`, en el formato del importador CSV de Jira (Summary, Issue Type, Priority, Labels, Description). Ese archivo se genera en cada ejecución y no se sube al repositorio; los defectos confirmados se pasan aquí.

Ambiente común: producción, https://www.liverpool.com.mx · Chrome · Windows 11 · 18-dic-2026 (hora de Ciudad de México).

---

## DEF-01 · Un anuncio patrocinado de perfume lleva a "Página no encontrada"

| Campo | Valor |
| --- | --- |
| Resumen | Anuncio patrocinado en la búsqueda "perfume" abre una ficha inexistente y muestra un precio anómalo |
| Tipo | Bug |
| Estado | Abierto · no reproducible a voluntad (los anuncios rotan) |
| Prioridad | Alta: afecta un espacio pagado en la primera posición del listado |
| Severidad | Media: el cliente que da clic en el anuncio llega a una página de error |
| Componente | Búsqueda / Anuncios patrocinados |
| Etiquetas | `patrocinados`, `404`, `busqueda` |
| Ambiente | Común · 00:23 |
| Reproducibilidad | 1 de 2 ejecuciones. A las 00:31 el anuncio ya no apareció |
| Prueba relacionada | `test_cf09_enlaces_del_listado_llevan_a_ficha_valida` (detectado originalmente por CF03 cuando llegaba a los productos por el buscador; la prueba se llamaba `test_cf03_navegar_a_producto`) |

**Pasos para reproducir**
1. Abrir https://www.liverpool.com.mx/tienda/home.
2. Buscar `perfume`.
3. Dar clic en el primer resultado: "Patrocinado BURBERRY Eau de parfum para mujer".

**Resultado esperado:** se abre la ficha del producto anunciado.

**Resultado obtenido**
- `https://www.liverpool.com.mx/tienda/pdp/eau-de-parfum-para-mujer/1209259407` muestra "Página no encontrada. Lo sentimos, la página ha sido actualizada o no existe."
- La tarjeta del anuncio mostraba un precio regular de **$395,000.00**.

**Evidencia:** [docs/evidencia/DEF-01_anuncio_perfume_pagina_no_encontrada.png](evidencia/DEF-01_anuncio_perfume_pagina_no_encontrada.png) (captura automática del fallo, 00:23). El log de esa ejecución no se conserva.

**Seguimiento:** CF09 revisa en cada ejecución que ningún patrocinado del listado lleve a "Página no encontrada".

---

## DEF-02 (candidato) · Una búsqueda válida responde "Página no encontrada"

| Campo | Valor |
| --- | --- |
| Resumen | La búsqueda "mocasines hombre" respondió una vez "Página no encontrada" en vez del listado |
| Tipo | Bug |
| Estado | Por confirmar: ocurrió una sola vez |
| Prioridad | Media hasta reproducirlo |
| Severidad | Alta si se repite: el cliente no puede buscar |
| Componente | Búsqueda |
| Etiquetas | `busqueda`, `intermitente`, `404` |
| Ambiente | Común · 03:04:47 · sesión iniciada |
| Reproducibilidad | 1 vez. La misma búsqueda funcionó en otra prueba de la misma corrida y en todas las corridas posteriores |
| Prueba relacionada | `test_cf05_flujo_completo_seis_productos_y_comprar_ahora` (paso 2 de 6) |

**Pasos para reproducir**
1. Con sesión iniciada, agregar a la bolsa "CALIFORNIA Bota Vaqueras de piel para hombre" (talla 25.5 cm).
2. Abrir la home y buscar `mocasines hombre`.

**Resultado esperado:** listado de mocasines en `/tienda?s=mocasines%20hombre`.

**Resultado obtenido:** en esa misma URL, "Página no encontrada. Lo sentimos, la página ha sido actualizada o no existe." La navegación tardó 7.10 s (lo habitual es 2.4–3.1 s). La sesión seguía activa.

**Evidencia:** captura automática del fallo (03:04:47). No se publica porque muestra el nombre de la cuenta de prueba en el header.

**Seguimiento:** la suite distingue este caso de una búsqueda sin resultados y de un timeout, guarda evidencia en `reports/evidencia/` y advierte las transiciones de más de 5 s. No se reintenta: si se repite, la falla queda visible.

---

## DEF-03 · La sección "Consolas" de la página de marca Xbox aparece vacía (no reproducido en la última revisión)

| Campo | Valor |
| --- | --- |
| Resumen | Buscar "xbox" lleva a la página de marca, cuya sección Consolas muestra "0 artículos" aunque hay consolas Xbox a la venta |
| Tipo | Bug (se reclasificaría como mejora de usabilidad si el negocio considera intencional la separación de categorías) |
| Estado | **No reproducido en la última revisión** · verificado el 18-dic-2026 a las 16:56 por CE10[xbox] (XPASS de la falla esperada estricta) y por una revisión manual |
| Prioridad | Media |
| Severidad | Media: el cliente que entra por la marca no encuentra consolas que sí se venden |
| Componente | Catálogo / Páginas de marca |
| Etiquetas | `xbox`, `categorias`, `pagina-de-marca` |
| Ambiente | Común · detectado entre 01:00 y 03:07, confirmado manualmente a las 13:05 y por el menú a las 14:15 |
| Reproducibilidad | Se observó en las primeras ejecuciones. No se confirmó la causa del cambio. |
| Prueba relacionada | `test_ce10_busqueda_de_marca_lleva_a_pagina_de_marca[xbox]`. Estuvo marcada como falla esperada estricta (`xfail`); al aparecer un producto pasó (XPASS), la suite lo avisó y se quitó la marca. Ahora es una prueba normal que vigila que el defecto no vuelva |

**Pasos para reproducir**
1. Buscar `xbox`. El sitio lleva a la página de marca `/tienda/xbox/catst91194541`.
2. Abrir la sección "Consolas".

**Resultado esperado:** la sección lista las consolas Xbox disponibles, como pasa con PlayStation (misma estructura).

**Resultado obtenido:** "0 artículos" en `/tienda/consolas/catst91194663`.

Al mismo tiempo hay consolas disponibles:
- Por el menú, Videojuegos > Xbox > Consolas Xbox (`/tienda/consolas-xbox/catst14539973`) muestra 4 artículos.
- La búsqueda `xbox series s` llevaba en ese momento a la "Consola Xbox Series S de 1 TB" (MICROSOFT, código 1163096729, $13,599), con "Agregar a mi bolsa" y categoría "Home > Videojuegos > Xbox > Consolas Xbox". Esa ficha no existió entre las 15:12 y las 15:15 (DEF-04) y a las 16:46 volvió a cargar.

El sitio tenía dos categorías de consolas Xbox y la página de marca usaba la que estaba vacía.

**Evidencia:** capturas de la revisión manual (13:05 y 13:08), no incluidas en el repositorio.

**Nueva comprobación (18-dic-2026, 16:56):** la sección Consolas de la página de marca muestra "1 artículos" (MICROSOFT Consola Xbox Series S de 512 GB). La sección ya no está vacía, que es lo que describe este defecto. Queda como observación que lista 1 consola, mientras que la categoría del menú tenía 4 cuando se detectó el defecto; no se volvió a contar la del menú. La captura automática no se publica porque muestra el nombre de la cuenta de prueba.

**Seguimiento:** CE10[xbox] vigila la página de marca; CF03[xbox] llega a la consola por el menú y CF05 por la búsqueda. CF05 sigue usando la búsqueda "xbox series s", elegida mientras la sección estaba vacía; no se cambió por el code freeze.

---

## DEF-04 · La búsqueda lista una consola Xbox cuya ficha no existe (intermitente)

| Campo | Valor |
| --- | --- |
| Resumen | En la búsqueda "xbox series s", la primera consola del listado lleva a "Página no encontrada" (HTTP 404) |
| Tipo | Bug |
| Estado | Intermitente, no reproducido en la última ejecución. A las 15:29 el producto ya no aparecía en la búsqueda (verificado en la suite y en un navegador sin automatizar a las 15:33). A las 16:46 volvió a aparecer como resultado de "xbox series s" y su ficha cargó normalmente (CF05 de la regresión final) |
| Prioridad | Alta: es el primer resultado orgánico de la consola y su ficha no carga |
| Severidad | Media: el cliente puede elegir otra consola, pero el primer resultado es un callejón sin salida |
| Componente | Búsqueda / Índice de productos |
| Etiquetas | `busqueda`, `404`, `xbox`, `indice` |
| Ambiente | Común · 15:12 |
| Reproducibilidad | Siempre entre las 15:12 y las 15:15, también en un navegador sin automatizar. A las 15:02 la ficha todavía cargaba, a las 15:29 el producto ya no estaba en el listado y a las 16:46 estaba de nuevo, con la ficha funcionando |
| Prueba relacionada | `test_cf09_enlaces_del_listado_llevan_a_ficha_valida` (falla mientras exista); CF05 y CF06 lo registran como candidato descartado |

**Pasos para reproducir**
1. Buscar `xbox series s`.
2. Abrir el primer resultado de consola: "MICROSOFT Consola Xbox Series S de 1 TB" ($13,599, 47 opiniones).

**Resultado esperado:** se abre la ficha de la consola, o el producto ya no aparece en la búsqueda.

**Resultado obtenido:** `https://www.liverpool.com.mx/tienda/pdp/consola-xbox-series-s-de-1-tb/1163096729` responde HTTP 404 con "Página no encontrada". El listado sigue mostrando el producto con precio y opiniones. Es probable que el índice de búsqueda no se haya actualizado al retirar el producto.

**Evidencia:** [docs/evidencia/DEF-04_consola_xbox_ficha_inexistente.png](evidencia/DEF-04_consola_xbox_ficha_inexistente.png) (captura automática de CF05, 15:12) · revisión en un navegador sin automatizar (15:15).

**Por qué se conserva:** la ficha de un producto que la búsqueda seguía listando dejó de existir durante al menos 3 minutos y después volvió. La causa no se conoce (retiro temporal, publicación o caché); puede repetirse con otros productos, por eso CF09 sigue revisando estos enlaces.

**Decisión en la suite:** ver "Fichas inexistentes en el listado" en el README.

---

## Observación (no defecto): relevancia de anuncios

En la búsqueda `botas hombre`, el primer y el noveno resultado son el mismo anuncio, "Patrocinado HUGO Bota de piel para niño". Queda como pregunta para negocio (S4 en `CASOS_DE_PRUEBA.md`): ¿es esperado mostrar calzado de niño como primer resultado de una búsqueda de hombre?
