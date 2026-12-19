# Matriz de casos de prueba

## Trazabilidad del examen

Para seguir un caso, busca su identificador en esta tabla, en el código y en el [informe de ejecución](RESULTADOS_WEB.md). Por ejemplo, **CF05** significa *caso funcional 05*. El número identifica el caso aunque cambie el orden de ejecución. La [guía de casos](GUIA_DE_CASOS.md) explica los ejemplos sin necesidad de leer Python.

| Punto del examen | Caso y código | Condición y acción | Criterio para aprobar |
|---|---|---|---|
| Sesión iniciada | [CF02](../tests/test_functional.py#L21-L25) | Abrir el inicio con una cuenta de prueba | Se reconoce la sesión, aparece el buscador y la página carga sin error de servidor |
| 1 · Navegar por productos | [CF03](../tests/test_functional.py#L46-L64) | Recorrer el menú para botas y mocasines de hombre, perfume, computadora Lenovo, pantalla Sony y Xbox | En cada ruta se valida el listado, la marca cuando aplica, la ficha y el regreso al listado |
| 2 · Agregar a la bolsa | [CF05](../tests/test_functional.py#L71-L97) | Con sesión y bolsa vacía, buscar y agregar los seis productos | Cada incorporación se confirma. Hay seis líneas y están los seis productos elegidos. Tras recargar se vuelve a comprobar la cantidad de líneas |
| 3 · Ir a comprar | [CF05](../tests/test_functional.py#L99-L101) | Continuar desde la bolsa anterior | Carga el checkout. La prueba termina antes del pago |
| Variante del punto 3 | [CF06](../tests/test_functional.py#L105-L112) | Con sesión y bolsa vacía, pulsar «Comprar ahora» desde la ficha de Xbox | Carga el checkout desde la ficha |

**Alcance de la sesión.** CF03 usa el menú y no exige autenticación. CF05 sí exige sesión y utiliza el buscador. La evidencia cubre ambos recorridos por separado. Para demostrar toda la navegación por menú con autenticación obligatoria haría falta exigir la sesión también en CF03.

### Cobertura complementaria

Las condiciones siguientes amplían el ejercicio a partir del comportamiento de la tienda. La matriz detallada incluye el nombre de cada prueba para localizarla en pytest.

| Qué puede salir mal | Casos | Qué se comprueba |
|---|---|---|
| El cliente no puede corregir su bolsa o encuentra enlaces rotos | CF07, CF09 | Se elimina el artículo y se revisan enlaces de anuncios y resultados orgánicos en pruebas independientes |
| El sitio acepta datos o acciones inválidas | [CN01, CN02, CN04, CN06, CN07, CN08](../tests/test_negative.py) | Los casos negativos revisan acceso, buscador, talla y bolsa vacía |
| Una situación poco habitual cambia el resultado | [CE01, CE02, CE04, CE07, CE10](../tests/test_edge_cases.py) | Los casos límite cubren escritura, entradas extremas, duplicados, fichas inexistentes y páginas de marca |
| Cambia el catálogo, se elige otro producto o se genera un pedido real | [R3, R4, R5 y R8](RIESGOS.md) | Se comprueba la identidad, se controla la bolsa inicial y el recorrido se detiene antes del pago |

### Evidencia por caso

Resultados históricos del 18 de diciembre de 2026. Una variante es la misma prueba con otros datos. Por eso 17 identificadores producen 26 pruebas web.

| Informe local | Casos | Resultado observado |
|---|---|---|
| `validacion_final.html` | CF03 × 6 y CF05 | 7 de 7 aprobadas |
| `regresion_final.html` · Funcionales | CF02, CF03 × 6, CF05, CF06, CF07, CF09 | 11 aprobadas |
| Misma regresión · Negativos | CN04, CN07, CN08 | 3 aprobadas. CN01, CN02 y las dos variantes de CN06 quedaron fuera de la ejecución |
| Misma regresión · Límites | CE01, CE02 × 3, CE04, CE07, CE10 × 2 | 7 aprobadas. Xbox encontró producto y pytest lo marcó como fallo porque esperaba que fallara |
| `retest_ce10.html` | CE10 con Xbox y PlayStation | Ambas aprobaron después de retirar la expectativa de fallo |

Los informes se solapan. La regresión web tuvo 21 aprobaciones, un fallo y cuatro exclusiones. Los HTML locales pueden contener datos de sesión. La [evidencia compartida](RESULTADOS_WEB.md) resume los resultados sin publicar esos archivos.

## Condiciones de prueba

**Precondición general:** navegador Chrome actualizado, conexión estable, cuenta de prueba en liverpool.com.mx.
**Datos:** `data/products.json`.
**Precondición del listado:** los resultados pueden incluir productos patrocinados (etiqueta "Patrocinado") en cualquier posición, o ninguno. El flujo se certifica sólo con resultados **orgánicos**; los patrocinados tienen su propio caso (CF09).

## Funcionales

| ID | Caso | Precondición | Pasos | Resultado esperado | Test |
|---|---|---|---|---|---|
| CF02 | Home con sesión iniciada (incluye el antiguo CF01) | Credenciales o perfil | Abrir home | Título contiene "Liverpool", buscador visible, sin error de servidor y el header muestra el saludo | `test_cf02_home_con_sesion_iniciada` |
| CF03 | **Navegar por el menú** a cada producto (×6) | — | Categorías → ruta del examen (Zapatos > Hombre > Botas / Mocasines de hombre; Belleza > Perfumes > Ver todo; Electrónica > Computación > Laptops + marca LENOVO; Electrónica > TV y Video > Pantallas + marca SONY; Videojuegos > Xbox > Consolas Xbox) → abrir el primer resultado **orgánico** que coincide → atrás | El título del listado es la categoría esperada; con filtro de marca, todos los productos son de esa marca; la ficha corresponde (marca + nombre + URL con los mismos filtros del listado: `debe_contener`, `alguna_de` y `excluir`; botas y mocasines dicen "hombre"; Xbox con categoría "Consolas"); si la ficha muestra código, coincide con el enlace; se muestra "Agregar a mi bolsa"; al regresar se conserva el listado (antiguo CE06) | `test_cf03_navegar_por_menu_a_producto[*]` |
| CF05 | **Flujo completo del examen** | Sesión + bolsa vacía | Llegar por el **buscador** a botas, mocasines, perfume, Lenovo, Sony y Xbox → agregar cada uno → abrir bolsa → recargar → Comprar | Cada ficha corresponde al producto (como CF03); si la talla se elige en un panel lateral, "Agregar a mi bolsa" debe quedar libre antes del clic; si una ficha no existe, se descarta con evidencia y se usa el siguiente resultado válido, máximo 3 (DEF-04); la oferta de garantía extendida se rechaza (RN27); exactamente 6 líneas en la bolsa, también tras recargar (antiguo CE05); se llega al checkout (sin pagar) | `test_cf05_flujo_completo_seis_productos_y_comprar_ahora` |
| CF06 | Comprar ahora desde la ficha | Sesión + bolsa vacía | Ficha de Xbox → Comprar ahora | Se muestra checkout | `test_cf06_comprar_ahora_desde_ficha` |
| CF07 | Eliminar producto de la bolsa | Sesión + bolsa vacía | Agregar perfume → bolsa → Eliminar | Bolsa vacía | `test_cf07_eliminar_producto_de_bolsa` |
| CF09 | Los enlaces del listado llevan a una ficha válida (búsquedas "perfume" y "xbox series s") | — | En cada búsqueda, abrir hasta 3 patrocinados y los 3 primeros candidatos orgánicos que usa el flujo | Ninguno lleva a "Página no encontrada". Es la prueba independiente de enlaces rotos: falla mientras exista DEF-01 o DEF-04, con captura de cada enlace y su ticket en `reports/enlaces_rotos.csv` | `test_cf09_enlaces_del_listado_llevan_a_ficha_valida` |

## Negativos

CN01 y CN02 comienzan sin sesión. CN07 y CN08 requieren sesión y bolsa vacía. CN04 y CN06 parten del buscador.

| ID | Caso | Pasos | Resultado esperado | Test |
|---|---|---|---|---|
| CN01 | Contraseña incorrecta | Login con correo inexistente + contraseña errónea | Mensaje de error, sin sesión | `test_cn01_login_contrasena_incorrecta` |
| CN02 | Correo con formato inválido | Enviar "correo-sin-arroba" **con** contraseña (el login pide ambos en la misma pantalla, RN01) | El sitio indica el error y permanece en el login | `test_cn02_login_correo_formato_invalido` |
| CN04 | Búsqueda sin resultados | Buscar cadena aleatoria | Mensaje "sin resultados", sin error | `test_cn04_busqueda_sin_resultados` |
| CN06 | Inyección en buscador (×2: XSS, SQL) | Buscar los payloads | No se ejecuta JS (sin `alert`) y el sitio responde normal **o** el firewall bloquea la petición ("Access Denied", RN21); falla con un error 5xx real | `test_cn06_busqueda_con_inyeccion_es_segura[*]` |
| CN07 | Zapato sin talla | Ficha de botas con "Tamaño: Seleccione una opción" → Agregar sin talla | La bolsa sigue vacía. Se admite botón deshabilitado, aviso de talla o ausencia de confirmación de agregado. Sin selector, el caso se omite (RN12) | `test_cn07_zapato_sin_talla_no_se_agrega` |
| CN08 | Checkout con bolsa vacía | Abrir bolsa vacía | No hay botón de pago habilitado | `test_cn08_checkout_con_bolsa_vacia` |

## Edge cases

CE04 requiere sesión y bolsa vacía. Los demás parten de la página de inicio.

| ID | Caso | Pasos | Resultado esperado | Test |
|---|---|---|---|---|
| CE01 | Mayúsculas, espacios y acento | Buscar "   MOCASÍNES   " (minúsculas ya lo cubre CF05) | Devuelve productos | `test_ce01_busqueda_tolera_mayusculas_acentos_y_espacios` |
| CE02 | Entradas límite en el buscador (×3) | Buscar 500 caracteres, símbolos con emoji `#$%&/()😀` y ñ | Sin error de servidor. Se admite una página del sitio o un bloqueo de protección. RN06 describe lo observado en el buscador | `test_ce02_busqueda_entradas_limite[*]` |
| CE04 | Mismo producto dos veces | Agregar perfume 2 veces | El resumen de la bolsa muestra "Subtotal (2 productos)"; 1 línea con cantidad 2 o 2 líneas. No se exige un aviso de producto repetido: la bolsa muestra la cantidad y el checkout el desglose | `test_ce04_mismo_producto_dos_veces` |
| CE07 | URL de producto inexistente | Abrir /pdp/ con id falso | En ≤ 15 s se muestra "Página no encontrada", igual que con un producto retirado (DEF-01); ver solo el header no basta (RN16) | `test_ce07_url_de_producto_inexistente` |
| CE10 | Búsqueda con el nombre de una marca de consolas (×2: xbox, playstation) | Buscar la marca → abrir la sección "Consolas" | Se llega a la página de marca y su sección de consolas muestra productos. **Xbox vigila DEF-03**: estuvo marcada como falla esperada estricta (`xfail`) mientras la sección estaba vacía. El 18-dic-2026 apareció producto (XPASS) y se retiró la marca. La causa del cambio no se confirmó. PlayStation es el control | `test_ce10_busqueda_de_marca_lleva_a_pagina_de_marca[*]` |

## Navegación por menú y segunda reducción (18-dic-2026, tarde)

El examen dice "Navegar en productos: Zapatos de hombre > Botas…", que puede leerse como navegación por el menú de categorías. Se agregó ese camino y, al mismo tiempo, se fusionaron casos para que la suite quedara en **26 pruebas contra el sitio** (7 con sesión), contra 34 antes. Cada camino de navegación se prueba una vez por producto: el menú en CF03 y el buscador en CF05.

| Cambio | Motivo | Cobertura que la sustituye |
| --- | --- | --- |
| CF03 navega por el menú (antes, por el buscador) | Cubrir la lectura literal del paso 1 del examen | CF05 sigue llegando a los 6 productos por el buscador |
| CF01 dentro de CF02 | La home cargada es la precondición de la sesión | CF02 valida título, buscador, error de servidor y saludo |
| CF04 retirado (×2) | Agregar un producto es un paso de CF05 | CF05 agrega los 6, incluidos el de talla y la consola |
| CE05 dentro de CF05 | Recargar la bolsa no necesita su propio producto | CF05 recarga la bolsa y vuelve a contar las 6 líneas |
| CE06 dentro de CF03 | El botón atrás se prueba mejor sobre cada listado | CF03 regresa de cada ficha y exige el listado |
| CE01 de 2 a 1 entrada | Una entrada combina mayúsculas, acento y espacios | "   MOCASÍNES   " |
| CE02 de 4 a 3 entradas | El sitio trata igual símbolos y emoji (no navega) | `#$%&/()😀` en una sola entrada |
| CE10 sin Nintendo | PlayStation ya es el control de la página de marca | CE10[playstation] |

## Optimización de la suite (18-dic-2026, mañana)

Primera reducción. En ese momento CF03 llegaba a los productos por el buscador, no por el menú; las menciones a CF03 de esta tabla se refieren a esa versión.

La suite pasó de 47 a 33 pruebas contra el sitio (las que requieren sesión, de 14 a 10) sin reducir el alcance del examen. Después quedó en 34 al reactivar CE10[xbox]. Criterio: se retira una prueba sólo si otra ya ejercita el mismo camino o si su aserción no detecta fallas reales.

| Cambio | Motivo | Cobertura que la sustituye |
| --- | --- | --- |
| CF04 de 6 a 2 productos | Repetía la navegación de CF03 y el agregado de CF05 | CF05 agrega y verifica los 6; CF04 conserva talla (botas) y página de marca (xbox) |
| CF09 de 3 búsquedas a 1, máx. 3 anuncios | Los anuncios rotan; más búsquedas no dan más control | La regla se valida igual en cada ejecución |
| CN03 retirado (login con campos vacíos) | Sólo valida la validación nativa del navegador | CN02 cubre datos inválidos en el login |
| CN05 retirado (búsqueda vacía) | Su aserción casi nunca puede fallar | CN04 cubre la búsqueda sin resultados |
| CN06 de 3 a 2 payloads | Dos vectores de XSS no aportan más que uno | Un payload por tipo de ataque (XSS y SQL) |
| CE01 de 4 a 2 variantes | Minúsculas ya lo cubre CF03 | "   MOCASINES   " combina mayúsculas y espacios |
| CE02 + CE03 en un caso (×4) | "%" estaba dentro de "#$%&/()" y los números son entrada normal | 500 caracteres, símbolos, emoji, ñ |
| CE10 sin xbox (**revertido**) | Se había quitado porque CF03[xbox] pasaba por la página de marca | Al cambiar CF03 a la búsqueda "xbox series s", CE10[xbox] se volvió a agregar como falla esperada por DEF-03; si no, ninguna prueba lo detectaría |
| CF05 valida cada ficha | Antes sólo verificaba que se agregara | Misma validación que CF03 (marca, nombre, código) |

Además, la comprobación de "error del servidor" ya no espera 1 s cuando no hay error.

## Pruebas unitarias (sin navegador)

`tests/unit/test_candidatos.py` valida el descarte de fichas inexistentes (URL, ID, motivo, evidencia y ticket de Jira sin duplicados; máximo 3 candidatos; el sustituto cumple los mismos filtros; timeouts y errores inesperados no se recuperan). `tests/unit/test_category_menu.py` valida la navegación por el menú (orden de la ruta, panel del menú contra subcategorías, "Ver todo" en portadas, filtro de marca exacto y que cada producto tenga ruta). `tests/unit/test_search_sync.py` valida la lógica de sincronización y selección con un driver simulado y el listado real de "botas hombre": espera de transición, listado estable, relocalización ante stale, exclusión de carruseles, **omisión de patrocinados** (incluido el patrocinado repetido, que se cuenta una sola vez), detección de página de marca, ficha 404 y lectura de marca y código. `tests/unit/test_talla_y_ficha.py` valida que, al elegir la talla en el panel lateral, se espere a que "Agregar a mi bolsa" deje de estar tapado (y que falle con el elemento que lo tapa si no ocurre), y que la ficha se valide con `alguna_de` y `excluir` (un producto que no es perfume, o un control de Xbox, no pasa). Se ejecutan con `pytest -m unit`.

## Exportación a Jira/Xray

`docs/jira/casos_xray.csv` tiene los mismos casos que esta matriz, con un paso por fila (columnas `TCID`, `Summary`, `Priority`, `Labels`, `Description`, `Precondition`, `Action`, `Data`, `Expected Result`), en el formato que espera el importador CSV de pruebas manuales de Xray. **La importación no se ha probado**: en Jira hay que mapear las columnas al importar. La prueba unitaria `tests/unit/test_casos_xray.py` verifica que el CSV y las pruebas automatizadas tengan los mismos casos.

## Supuestos aplicados

El examen no define estas reglas de negocio y no hay a quién consultarlas. Cada fila indica la decisión tomada y dónde se cambia si la regla fuera otra.

| # | Pregunta | Decisión aplicada | Dónde se cambia |
| --- | --- | --- | --- |
| S1 | ¿"Zapatos de hombre" incluye calzado de niño? | No: botas y mocasines deben decir "hombre" en el nombre (criterio: el examen pide "Zapatos de hombre") | `debe_contener` en `data/products.json` |
| S2 | ¿"Electrónicos → Xbox" del examen se refiere a consolas? | Sí, solo consolas: por el menú, Videojuegos > Xbox > Consolas Xbox; por el buscador, "xbox series s" (elegida cuando la sección Consolas de la página de marca estaba vacía, RN30 y DEF-03, ya corregido). Se excluyen juegos, controles y accesorios, y la ficha debe tener la categoría "Consolas" en el breadcrumb | `menu`, `busqueda`, `excluir` y `categoria_esperada` en `data/products.json` |
| S3 | ¿Las búsquedas con el nombre de una marca de consolas redirigen siempre a su página de marca? | Observado con "xbox", "playstation" y "nintendo". CE10 lo verifica con Xbox (vigila DEF-03, ya corregido) y PlayStation (control); Nintendo se retiró en la segunda reducción | CE10 |
| S4 | ¿Es esperado que un anuncio de bota de niño aparezca primero en la búsqueda "botas hombre"? | Observación de relevancia de anuncios, no defecto | — |
| S5 | Buscar solo símbolos o un emoji no hace nada (ni navega ni avisa) | Se registra como observación de usabilidad, no como defecto: no rompe el sitio | CE02 |
| S6 | ¿La página técnica "Access Denied" del firewall ante XSS o SQL es aceptable? | Sí: el ataque se bloquea, que es lo importante | CN06 |
| S7 | ¿Es aceptable que la garantía extendida de pago venga preseleccionada? | Sí: el usuario debe elegir "No, gracias" o "Agregar protección" para continuar | CF05 (RN27) |
| S8 | El mismo anuncio patrocinado aparece dos veces en la página | Observación, no defecto | — |
| S9 | El examen pone Xbox dentro de "Electrónicos", pero el sitio lo tiene en la categoría principal Videojuegos | Se navega por Videojuegos > Xbox, que es donde el sitio lo ofrece | `menu.ruta` de xbox |
| S10 | "Computadora Lenovo" y "Pantalla Sony": ¿basta la categoría o hay que filtrar por marca? | Se filtra por marca con el filtro "Marcas" del listado, y se exige que todos los productos filtrados sean de esa marca | `menu.marca` en `data/products.json` |

## Casos identificados no automatizados (manuales / fuera de alcance)

| Caso | Motivo |
|---|---|
| Pago con tarjeta / confirmación de pedido | Sitio productivo: generaría compras reales |
| Cantidad máxima por producto | Límite de negocio no documentado; requiere confirmar regla |
| Sesión expirada durante el checkout | Requiere manipular cookies/tokens del servidor |
| Producto que se agota mientras está en la bolsa | No reproducible de forma controlada en producción |
| Vista móvil / responsive | Recomendado como siguiente fase (`set_window_size(390, 844)`) |
| Los patrocinados muestran la etiqueta "Patrocinado" | La suite identifica los anuncios por esa etiqueta; un anuncio sin etiqueta no se puede detectar automáticamente. Revisión visual |
| Flujo con un listado sin patrocinados | No se puede forzar en producción; el flujo ya no depende de que existan |
