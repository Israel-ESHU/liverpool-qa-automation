# Liverpool México · Guía de casos de prueba

¿Puede un cliente con sesión iniciada encontrar los seis productos del examen, llevarlos juntos en la bolsa y llegar a la pantalla de compra? Esa es la pregunta principal. El recorrido termina antes de pagar o enviar el pedido.

Un **caso de prueba** describe una situación concreta y cómo decidir si ocurrió lo esperado. Por ejemplo, si intento agregar unas botas sin elegir talla, la bolsa debe seguir vacía. Ese caso se llama **CN07**. El código permite repetir la comprobación y el informe cuenta qué ocurrió al ejecutarla.

## Cómo leer un identificador

Las letras indican el tipo de pregunta. El número permite localizarla en la matriz, el código y los resultados. **CF05** se lee «caso funcional cinco». El 05 identifica el caso, sin indicar prioridad ni orden de ejecución. Se conservaron los números originales cuando se combinaron casos. Por ejemplo, CF04 comprobaba agregar un artículo y ahora CF05 lo comprueba seis veces.

| Grupo | Pregunta | Casos distintos | Pruebas web con sus variantes |
|---|---|---:|---:|
| CF · Caso funcional | ¿Puede el cliente hacer lo previsto? | 6 | 11 |
| CN · Caso negativo | ¿Qué ocurre si falta un dato o se intenta una acción inválida? | 6 | 7 |
| CE · Caso límite o especial | ¿Qué ocurre en una situación poco habitual? | 5 | 8 |
| Total | | 17 | 26 |

Un caso puede repetirse con datos distintos. CF03 genera seis resultados, uno por producto. CF05 genera uno solo porque exige que los seis convivan en la misma bolsa. Las pruebas unitarias verifican piezas del código sin abrir el navegador y se cuentan aparte.

## El ejercicio paso a paso

### CF02 · ¿El sitio reconoce al cliente?

Con una cuenta de prueba, abrir la página de inicio. Comprobar que el título identifica a Liverpool, que aparece el buscador, que no hay error de servidor y que el encabezado reconoce la sesión. Ver el buscador por sí solo sería insuficiente porque también lo ve un visitante.

### CF03 · ¿Se llega al producto correcto desde el menú?

Abrir cada ruta desde Categorías. Comprobar el nombre del listado, aplicar la marca cuando corresponda y abrir un resultado que cumpla los criterios sin ser anuncio. La **ficha** es la página de detalle de un artículo. Revisar allí la identidad del producto, comprobar que aparece «Agregar a mi bolsa» y volver atrás. Deben volver a verse resultados.

| Producto | Ruta o filtro del menú | Error que se busca detectar |
|---|---|---|
| Botas | Zapatos → Hombre → Botas | Elegir botas infantiles |
| Mocasines | Zapatos → Hombre → Mocasines de hombre | Abrir otro tipo de calzado |
| Perfume | Belleza → Perfumes → Ver todo | Abrir un artículo que no corresponde a una fragancia |
| Computadora Lenovo | Electrónica → Computación → Laptops → filtrar Lenovo | Mezclar marcas después de filtrar |
| Pantalla Sony | Electrónica → TV y Video → Pantallas → filtrar Sony | Abrir una pantalla de otra marca |
| Xbox | Videojuegos → Xbox → Consolas Xbox | Confundir un accesorio compatible con una consola |

CF03 comprueba la navegación. La prueba usa la página de inicio y no exige por sí misma una sesión activa. CF05 sí la exige y encuentra los artículos mediante el buscador.

### CF05 · ¿Llegan los seis artículos juntos al checkout?

**Antes de empezar** se necesita una cuenta de prueba con sesión iniciada y la bolsa vacía. El *checkout* es la pantalla donde se continúa la compra.

| Paso | Acción del cliente | Qué comprueba la prueba |
|---|---|---|
| 1 | Buscar botas, mocasines, perfume, computadora Lenovo, pantalla Sony y consola Xbox, uno por uno | Cada ficha corresponde al artículo solicitado. Para Xbox se revisa también que la categoría sea de consolas |
| 2 | Elegir talla cuando corresponda y agregar cada artículo | El botón queda libre al cerrar el panel de tallas y el sitio confirma cada adición |
| 3 | Abrir la bolsa | Hay exactamente seis renglones y aparece cada uno de los seis productos elegidos |
| 4 | Recargar la página | Continúan apareciendo seis renglones. En este paso se repite el conteo, sin volver a comparar las identidades |
| 5 | Pulsar el botón para comprar | Se carga el checkout. Aquí termina la prueba |

**¿Por qué revisar cantidad e identidad?** Imagina una bolsa con dos perfumes y ninguna consola. Podría tener seis renglones y aun así estar mal. Por eso, antes de recargar, la prueba busca cada producto elegido. Un séptimo renglón por una garantía que nadie pidió también haría fallar el caso.

Si una ficha indica «Página no encontrada», el recorrido registra evidencia y puede probar otro candidato, hasta tres en total. CF09 evalúa los enlaces por separado. Así se puede informar que el cliente llegó al checkout y que también hubo un enlace roto.

## Otras comprobaciones funcionales

| Caso | Situación y acción | Resultado esperado |
|---|---|---|
| CF06 · Compra directa | Con sesión iniciada, pulsar «Comprar ahora» en la ficha de Xbox | Se abre el checkout sin recorrer la bolsa de seis artículos |
| CF07 · Eliminar | Empezar con la bolsa vacía, agregar un perfume y eliminarlo desde la bolsa | La bolsa vuelve a quedar vacía |
| CF09 · Enlaces | Buscar perfume y Xbox Series S. Abrir una muestra de anuncios y resultados sin patrocinio | Ningún enlace revisado muestra «Página no encontrada». Un enlace roto hace fallar este caso |

## Casos negativos

Un caso negativo **aprueba** cuando el sitio responde correctamente a una acción inválida.

| Caso | Situación y acción | Resultado esperado |
|---|---|---|
| CN01 · Acceso rechazado | Sin sesión, intentar entrar con una cuenta ficticia y contraseña errónea | Aparece un error y el visitante sigue sin sesión |
| CN02 · Formato del correo | Escribir un correo sin arroba y completar la contraseña | El formulario indica el error y permanece en la pantalla de acceso |
| CN04 · Sin coincidencias | Buscar un texto aleatorio que no corresponde a ningún producto | Se indica que no hay resultados y no aparece un error del servidor |
| CN06 · Entradas no válidas | Dos variantes de entrada en el buscador, XSS y SQL, reservadas para un entorno autorizado | Se admite una respuesta normal o un bloqueo de protección, sin alerta de script ni error del servidor. El alcance es limitado |
| CN07 · Falta la talla | Con la bolsa vacía, abrir botas que requieran talla e intentar agregarlas sin elegirla | El sitio impide la adición y la bolsa sigue vacía. Si no hay selector, el caso se omite |
| CN08 · Bolsa vacía | Abrir la bolsa sin artículos | La opción para continuar al pago no está disponible |

## Casos límite o especiales

| Caso | Situación y acción | Resultado esperado |
|---|---|---|
| CE01 · Escritura distinta | Buscar «MOCASÍNES» con espacios alrededor | Aparecen resultados pese al acento, los espacios y las mayúsculas |
| CE02 · Entradas poco habituales | Probar por separado 500 caracteres, símbolos con emoji y «ñandú» | Sin error de servidor. Se acepta permanecer en el sitio o recibir un bloqueo de protección. No se exige encontrar productos |
| CE04 · Dos unidades | Desde una bolsa vacía, agregar dos veces el mismo perfume | El resumen indica dos unidades. Pueden aparecer juntas en un renglón o separadas en dos |
| CE07 · Ficha inexistente | Abrir una dirección de producto con un identificador ficticio | Aparece «Página no encontrada» en un máximo de 15 segundos. Ver solo el encabezado es insuficiente |
| CE10 · Página de marca | Buscar Xbox y PlayStation por separado y entrar en Consolas desde cada página de marca | La sección muestra productos para cada marca |

## Cómo comprobar lo que ocurrió

En GitHub, buscar el identificador con **Ctrl + F**. Para seguir CF05, abrir estos tres archivos en orden.

1. [Matriz de casos](https://github.com/Israel-ESHU/liverpool-qa-automation/blob/main/docs/CASOS_DE_PRUEBA.md#funcionales) · Qué se espera y en qué condiciones.
2. [Código de CF05](https://github.com/Israel-ESHU/liverpool-qa-automation/blob/main/tests/test_functional.py#L71-L101) · Cómo se comprueban los productos, la bolsa y la llegada al checkout. Cada `assert` expresa una condición que debe cumplirse.
3. [Resultados web](https://github.com/Israel-ESHU/liverpool-qa-automation/blob/main/docs/RESULTADOS_WEB.md) · Qué ocurrió durante la ejecución documentada del 18 de diciembre de 2026. Se aprobaron las seis variantes de CF03 y el recorrido CF05. Esas siete comprobaciones corresponden al ejercicio principal. El informe presenta la regresión y la repetición de CE10 por separado.

Para conocer qué podría afectar la prueba, consultar los [riesgos](https://github.com/Israel-ESHU/liverpool-qa-automation/blob/main/docs/RIESGOS.md). Los [defectos](https://github.com/Israel-ESHU/liverpool-qa-automation/blob/main/docs/DEFECTOS.md) describen problemas observados. Por ejemplo, un producto podría dejar de estar disponible por cambios de inventario. Para afirmar que un enlace concreto falló hace falta evidencia de lo sucedido al abrirlo.
