# Pruebas web de Liverpool

**18 de diciembre de 2026 · Chrome en Windows · Selenium y pytest**

El cliente con sesión iniciada llegó al checkout con los seis productos solicitados. La prueba terminó en la pantalla de confirmación, antes de elegir el pago o enviar el pedido.

| Ejecución local | Alcance | Resultado |
|---|---|---|
| Validación del ejercicio | Seis rutas por menú y una compra por buscador | 7 de 7 aprobadas en 4 min 18 s |
| Regresión, solo parte web | 22 de los 26 casos de navegador | 21 aprobados y 1 fallo por expectativa estricta |
| Nueva comprobación de CE10 | Xbox y PlayStation | 2 de 2 aprobadas en 38 s |

Los casos se repiten entre ejecuciones. Cada fila describe una corrida independiente. Los 55 casos unitarios que ejecuta GitHub Actions comprueban el código sin abrir el navegador y quedan fuera de estos resultados web.

## Recorrido de compra

CF03 recorrió el menú de categorías y comprobó las fichas. CF05 usó el buscador para agregar los seis artículos en una misma sesión. La tabla muestra las fichas que registró CF05 durante la regresión. Las horas son locales.

| Hora | Producto seleccionado | Código de catálogo |
|---|---|---|
| 16:59:38 | Botas de hombre California | 99987467803 |
| 16:59:55 | Mocasines de hombre JBE | 1187224321 |
| 17:00:13 | Perfume Ferrioni | 1137285114 |
| 17:00:28 | Computadora Lenovo All in One | 999687970427 |
| 17:00:45 | Pantalla Sony Bravia de 55 pulgadas | 1179252313 |
| 17:00:59 | Consola Xbox Series S de 1 TB | 1163096729 |

CF05 comprobó que la bolsa contenía exactamente seis líneas y que aparecía cada producto elegido. Tras recargar la página volvió a contar seis líneas. A las **17:01:08** el navegador registró la ruta `/tienda/oneCheckout` y el título *Checkout*. CF06 probó por separado el botón *Comprar ahora* de una ficha.

## Desglose de la regresión

| Grupo | Aprobados | Fallos | Fuera de la ejecución |
|---|---:|---:|---:|
| Funcionales | 11 | 0 | 0 |
| Negativos | 3 | 0 | 4 |
| Casos límite | 7 | 1 | 0 |
| **Total web** | **21** | **1** | **4** |

El informe original de pytest combina 55 unitarias y 22 web. De ahí salen los **76 aprobados y 1 fallo**. Se excluyeron en producción dos casos de acceso inválido (CN01 y CN02) y dos variantes de CN06 en el buscador. No se asignó un resultado a esos cuatro casos.

### Por qué CE10 apareció en rojo

En ejecuciones anteriores, la sección *Consolas* de la página de marca Xbox aparecía vacía (DEF-03). CE10 tenía la marca `xfail(strict=True)`. En la regresión encontró una consola, así que pytest registró una aprobación inesperada como fallo (`XPASS(strict)`).

La revisión manual también encontró producto. Tras retirar la marca y conservar la comprobación del listado, Xbox y PlayStation pasaron en una segunda ejecución. El síntoma dejó de reproducirse. No se confirmó si cambió el inventario o la aplicación.

## Ejecución manual en GitHub Actions · functional

En una ejecución posterior, después de configurar los GitHub Secrets, el filtro `functional` seleccionó 11 pruebas. Chrome se ejecutó sin interfaz gráfica en Ubuntu.

| Casos | Resultado | Evidencia |
|---|---|---|
| CF03 · Seis rutas de menú | 6 fallos | Las seis capturas del reporte muestran «Access Denied» en la página de inicio. El menú Categorías no estaba disponible y Selenium agotó los 20 segundos de espera. |
| CF02, CF05, CF06 y CF07 | 4 errores durante la preparación | La sesión no estaba activa. Las pruebas intentaron abrir el acceso, pero el enlace «Iniciar sesión» tampoco apareció. No se llegó a enviar el formulario. |
| CF09 · Enlaces de productos | 1 aprobada | La prueba pudo buscar productos y revisar enlaces. |

El resultado fue **1 aprobada, 6 fallidas y 4 con error de preparación**. Los errores de inicio de sesión muestran que el flujo pasó a intentar usar las credenciales configuradas. No demuestran que el correo y la contraseña sean correctos, porque no se alcanzó el formulario de acceso. Las capturas de CF03 muestran la denegación desde el runner de GitHub Actions. El reporte no identifica qué regla causó el bloqueo. El riesgo está documentado en [R1](RIESGOS.md). Para validar el recorrido autenticado en CI, se recomienda solicitar un entorno de QA autorizado al equipo del sitio.
## Cómo revisar la evidencia

| Informe HTML local | Qué buscar |
|---|---|
| `validacion_final.html` | Las seis variantes de CF03 y el recorrido CF05 |
| `regresion_final.html` | Las entradas de ficha de CF05, la llegada al checkout y el resultado original de Xbox |
| `retest_ce10.html` | Los dos casos de CE10 sin la expectativa de fallo |

Los informes originales quedan fuera del repositorio porque pueden incluir información de la sesión, rutas locales y capturas de la cuenta. Los códigos de catálogo sirven como evidencia histórica. Los resultados del buscador pueden cambiar.

[Casos de prueba](CASOS_DE_PRUEBA.md) · [Defectos](DEFECTOS.md) · [Riesgos](RIESGOS.md) · [Código de las pruebas funcionales](../tests/test_functional.py)
