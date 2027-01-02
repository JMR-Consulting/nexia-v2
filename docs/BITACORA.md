# Bitácora

## 2026-11-23 · Apertura del repositorio

- Repositorio creado por Pablo en JMR-Consulting, privado.
- Estructura inicial: README, plan, decisiones D-001 a D-010, reglas de trabajo (CLAUDE.md).
- Fase 0 iniciada. Primer barrido de la v31 (commit 989a319):
  - 42 módulos, 3 vacíos (`portal_web`, `portal_comercial`, `demo`).
  - 512 endpoints frente a 20 pantallas React (`page1` a `page9` sin nombre de negocio).
  - 147 tablas, 176 migraciones.
  - `tributario`: 9 tablas, 3 endpoints. `rrhh`: 10 tablas, 7 endpoints. `documentos_oficiales` y `sunat`: endpoints sin tablas propias.
  - 22 sentencias SQL escritas a mano en 9 archivos; 3 arman la consulta con texto variable (por revisar).
  - 867 pruebas en 191 archivos, aún no ejecutadas.
- Siguiente: ejecutar las pruebas de v31, seguir los 33 documentos hasta su asiento, uso real de cada tabla.

## 2026-11-23 · Fase 0: pruebas y esquema de la v31

- Alcance de la v2 registrado (D-011): administrativo + textil, confección y exportación, de la PO al packing list.
- Pruebas v31 ejecutadas con PostgreSQL 16 local (`uuidv7()` agregada; la v31 exige PostgreSQL 18): unitarias 619/619, integración 480/480, módulo 110 sin correr por modelo duplicado `diferencias_cambio`, arquitectura 10 fallas.
- Esquema: 4 modelos sin migración, 12 tablas sin uso, 1 tabla declarada dos veces.
- Motor contable: plantillas en código con códigos cortos, 9 de 16 sin uso; cierre de OP genera solo 21/71 y falla en silencio.
- Inventario en `docs/fase-0/INVENTARIO_V31.md`.
- Siguiente: seguir los 33 documentos hasta su asiento y su pantalla; cobertura del frontend; estructura de datos de clientes para la migración.

## 2026-11-23 · Correcciones entregadas para la v31

- Pablo aplica él mismo las correcciones a la v31 (los técnicos no intervienen). Se le entregó `v31-correcciones-fase0.patch` con instrucciones.
- Corrige: modelo duplicado `diferencias_cambio` (vuelven a correr 110 pruebas de auth) y cierre de OP sin asiento (ahora 422 si el asiento falla; cuentas 211101/711101).
- Suite v31 con el parche: 1,363 pasan, 0 errores, 11 fallas previas (10 de arquitectura y 1 dependiente del orden).
- Hallazgo nuevo: hay dos rutas para cerrar una OP sobre la misma tabla; `costos/lote_service.py` la cierra sin ningún asiento.

## 2026-11-23 · Propuesta de cambio en la v31 y decisión D-012

- Correcciones de la v31 subidas como propuesta de cambio #179 en `JMR-Consulting/nexia` (rama `fix/defectos-fase0`), para revisión de los técnicos y fusión por Pablo.
- D-012: procesos configurables como propio, tercero o mixto; módulos vendibles por separado (ej. solo confección para un taller).

## 2026-11-23 · Ediciones y orden de construcción

- D-014: cuatro ediciones (Confección, Textil, Manufactura, ERP Integral). D-015: núcleo y Manufactura primero.
- Plan reordenado: fase 0 cerrada; fase 1 = diseño del núcleo y de Manufactura.

## 2026-11-23 · Decisiones de minutos y costo de ventas

- D-016 minuto producido = costura + manual + inspección; D-017 manual e inspección a tasa del minuto propio; D-018 costo de ventas por embarque, proporcional, independiente del cierre de la OP.

## 2026-11-23 · Levantamiento de Manufactura en el ERP de referencia

- Recorrido de pantallas en la PC de Pablo, solo consulta: PO, OP, orden de corte y tela requerida, órdenes de confección, paquetes, operaciones, orden de compra, órdenes de acabado, calidad, kárdex.
- Documento: `docs/fase-1/LEVANTAMIENTO_MANUFACTURA.md`. Capturas fuera del repositorio.
- Hallazgos: partidas concatenadas como texto en la orden de corte; tela también comprada acabada; clasificación de segundas sin uso desde 2012.

## 2026-11-23 · Modelo de datos v0.1

- Borrador del núcleo, contabilidad (motor) y Manufactura en `docs/fase-1/MODELO_DATOS_v0.1.md`, con eventos y asientos.

## 2026-11-23 · Lista única de pendientes

- `docs/PENDIENTES.md` con 21 pendientes abiertos (procesos, certificaciones, reglas, entorno) y los resueltos del día. La regla de anotarlos quedó en CLAUDE.md.

## 2026-11-23 · Segundas y control interno

- P-01 resuelto: las segundas se ingresan en Control Calidad › Clasificación de segundas, pero no se registran desde 2012 por debilidad del control interno.
- D-027: registro de segundas obligatorio para cerrar la OP y descuento al taller. D-028: alertas de control interno (16) por balance de masa en tela, prendas, segundas y sobrecostos.

## 2026-11-23 · Cierre del diseño de la fase 1

- Pablo aprueba el diseño de la fase 1. Se prepara el paquete de revisión externa (`docs/fase-1/REVISION_EXTERNA.md` con la instrucción para la IA revisora; el paquete se genera uniendo reglas, plan, decisiones, levantamiento y modelo).
- Sigue: diccionario de datos detallado del núcleo (columnas, tipos, restricciones) mientras llega la revisión; la fase 2 empieza con las observaciones verificadas.

## 2026-11-23 · Flujo de saldos

- Pablo: Acabados hace un packing list de saldos; un botón los pasa al almacén de Logística (Sara) y de ahí a tienda. Registrado en el levantamiento, en `saldo_prenda`, en D-029 y como P-22 (ubicar la pantalla).

## 2026-11-23 · Revisión externa 1 y modelo v0.2

- Hecho: evaluadas las 140 observaciones (108 aceptadas, 16 parcialmente, 2 rechazadas, 14 pendientes de decisión del negocio) en `RESPUESTA_REVISION_1.md`. Emitidos `MODELO_DATOS_v0.2.md`, `ARQUITECTURA.md`, `CATALOGO_EVENTOS.md`, `MATRIZ_CONTABLE.md` y `DICCIONARIO_FASE2.md`. Decisiones D-030 a D-042 (propuestas, sujetas a aprobación de Pablo). Pendientes P-23 a P-34. D-011 duplicado consolidado.
- Verificado: el DDL del diccionario de la fase 2 corre sin errores en PostgreSQL 16 (38 tablas).
- Falló / corregido: la v0.1 tenía 691 (mercaderías) en vez de 692, sin IGV en la factura del taller, 621201 (PCGE: comisiones) y el parte diario duplicaba el pasivo de planilla.
- Sigue: aprobación de Pablo de la v0.2 y de D-030 a D-042; revisión externa 2; P-23 (plan de cuentas) antes de la fase 2. **No se inicia la fase 2 sin aprobación expresa de Pablo.**

## 2026-11-23 · Objeto de costo por módulo

- P-29 resuelto por Pablo (D-043): el grupo de producción contiene varias OP; partida, orden de servicio, OP y grupo son objetos de costo según el módulo. `objeto_costo` admite jerarquía (OP → grupo). Nuevo P-35: costos registrados directamente en el grupo y su base de reparto. DDL revalidado.

## 2026-11-23 · Diseño v0.3 (D-044)

- Hecho: Pablo aprueba la decisión de negocio D-044 (objeto de costo genérico; grupo, OP, partida y O.S.; acumulación, transferencia, distribución y consolidación sin duplicidades; producción propia, tercerizada o mixta; siete ediciones). Emitidos `MODELO_DATOS_v0.3.md`, y en versión v0.3 `ARQUITECTURA.md`, `CATALOGO_EVENTOS.md`, `MATRIZ_CONTABLE.md` y `DICCIONARIO_FASE2.md`. P-29 cerrado; nuevo P-36 (composición de módulos por edición).
- Verificado: `pruebas_diseno/simulacion_costos.py` cumple las invariantes I1–I6 en los seis escenarios pedidos y el control negativo detecta una duplicidad sembrada. El DDL corre en PostgreSQL 16 (39 tablas) y rechaza una salida con importe positivo y un movimiento de consolidación.
- Sigue: segunda revisión externa sobre la v0.3. **No se programa la fase 2 hasta aprobar la segunda revisión.**

## 2026-11-23 · Historial de versiones y revisiones

- Pedido de Pablo: renombrar para conservar el historial. Los documentos de diseño llevan versión en el nombre (`_v0.2`, `_v0.3`; la v0.2 recuperada de git). El material de revisiones va a `docs/fase-1/revisiones/` con el formato `R<ronda>_<fecha>_<contenido>_v<versión>.md`: paquete R1 (v0.1, reconstruido del commit entregado), informe del revisor R1, respuesta R1 y paquete R2 (v0.3). `armar_paquete.sh` genera el paquete de cada ronda sin sobrescribir los anteriores.

## 2026-11-23 · Revisión externa 2 y diseño v0.4

- Hecho: evaluadas las 49 observaciones parciales de R1 (incluida la 78, reconsiderada) y las 130 nuevas (141–270): 147 aceptadas y 32 parcialmente aceptadas, ninguna rechazada ni pendiente de negocio (`RESPUESTA_REVISION_2.md`). Emitidos los 12 entregables v0.4, la autoauditoría y `PAQUETE_REVISION_FASE1_R3_v0.4.md`. Decisiones D-045 a D-055 (propuestas, sujetas a aprobación de Pablo); P-25 pasa a confirmación de D-049; nuevos P-37 y P-38.
- Verificado en PostgreSQL 16.15: el DDL corre completo en base vacía (55 tablas, 30 triggers, 50 políticas, 47 tablas con RLS forzada); 55 de 55 pruebas pasan como `nexia_app`, cinco con dos sesiones concurrentes; el caso integral hilo → FOB cuadra en sus 15 conciliaciones y prueba una sola capitalización (clase 9 = 71 neto = acumulaciones de naturaleza = S/ 15,940); autoauditoría de 16 controles conforme.
- Falló y se corrigió durante el trabajo: la bandera por variable de sesión para "solo por función" se podía saltar con `set_config` (se reemplazó por funciones SECURITY DEFINER del rol `nexia_motor`); el contexto RLS se pierde con cada commit (las pruebas lo reponen como lo hará la aplicación); claves idempotentes cortas rechazadas por un CHECK demasiado estricto.
- Sigue: aprobación de Pablo de D-045 a D-055 (en especial D-049, que cambia la medición financiera de segundas y saldos) y revisión externa R3. **No se programa la fase 2 hasta aprobar la revisión.**


## 2026-11-23 · Revisión externa 3 y diseño v0.5

- Hecho (rama `fase1-v0.5`, sin merge): respuesta individual a 271–366: 82 A, 10 PA, 0 R, 4 PN; las 21 críticas aceptadas con evidencia ejecutada. DDL v0.5: sesión con token y contexto atado a proceso y transacción (D-056), rol `nexia_seguridad`, privilegios mínimos con `EXECUTE` revocado a `PUBLIC`, aprobaciones independientes ligadas al contenido (D-057), efectos obligatorios por tipo de documento (D-058), clave canónica y huella (D-059), promedio ítem × almacén (D-060), bloqueos en orden de UUID, máquina de estados publicada inmutable, eventos con `SKIP LOCKED`, `conciliacion()` y `cif_tasa()`. D-049 reformulada (D-061) aprobada tras R3.
- Verificado en PostgreSQL 16.15: 59 tablas, 41 triggers, 55 políticas, 49 tablas con RLS forzada; 95 de 95 pruebas (55 de regresión, 13 concurrentes) en tres corridas seguidas. Caso integral corregido de 26 pasos (noviembre 2026 a enero 2027) con conciliación por objeto, fuente y cuenta después de cada paso, 0 diferencias, e igual al oráculo independiente; absorbido por fuente S/ 15,940.00 = clase 9 = 71 neto. Autoauditoría v0.5: 19 controles conformes, matriz semántica y evidencia por invariante (12 completas, I5 e I6 parciales por Manufactura y Confección).
- Falló y se corrigió durante el trabajo: las funciones de invocador usadas por triggers (`_exigir_via`, `_asiento_validar`) quedaron sin `EXECUTE` al revocar `PUBLIC` (se conceden las de invocador, nunca las `SECURITY DEFINER` internas); el promedio por ítem rompía la regresión que valoriza por lote (la siembra separa hilo por identificación específica y avíos por promedio); el CIF no absorbido se registraba con 6924 / 713 y la 71 quedaba inflada en 240: pasó a 6924 / 79 con la identidad clase 9 + 6924 = 79.
- Diferencia con R3 a decidir: con D-061 la diferencia tardía de OP-001 se reparte en 1,500 prendas (costo de ventas 21.06, terminado 9.47, segundas 0.63, saldos 0.42) y no en 1,450 como calculó R3 (P-42).
- Sigue: Pablo revisa D-056 a D-064 y P-39 a P-43; revisión externa R4 con `PAQUETE_REVISION_FASE1_R4_v0.5.md`. **No se hace merge a `main` ni se inicia el desarrollo funcional de la fase 2 hasta la aprobación posterior a R4.**

## 2026-11-23 · Fase 2 autorizada: R4 cerrada y primera versión ejecutable

- Hecho (rama `fase2-desarrollo`, commits 910d449, c52503e y 0df1277, sin merge):
  - DDL v0.6 cierra las críticas R4 367, 368, 370, 371 y 377, más tres brechas encontradas al programar: consulta que registraba y extornaba, maestros sin permiso, y extorno entre empresas.
  - Backend FastAPI con Alembic igual al DDL: autenticación con selector de empresa, terceros, maestros, plan, periodos, asientos manuales idempotentes, extorno, libros, trazabilidad, kárdex, costos, conciliación y auditoría.
  - Interfaz React servida por la API.
  - Dockerfile, compose y CI.
  - Documentos de seguimiento en `docs/fase-2/`. Decisiones D-065 a D-072.
- Verificado:
  - Diseño: 105 de 105 (95 de regresión y 10 de R4, 2 concurrentes).
  - Caso integral v0.6: 26 pasos sin diferencias.
  - Backend: 87 de 87 en local y en GitHub Actions.
  - Recorrido en Chrome con datos registrados por la API (capturas 01–06).
- Falló y se corrigió:
  - SQLAlchemy 2.1 usa psycopg3 por defecto: se normaliza la URL.
  - Los decimales salían como float: ahora se devuelven como texto exacto.
  - Al revocar la escritura de periodos, la app perdió el FOR SHARE: se creó una función definer.
  - El balance fallaba por GROUP BY con parámetros: se reescribió con CTE.
- No hecho:
  - Docker no se ejecutó (sin demonio).
  - 16 de 29 endpoints sin prueba de integración.
  - Falta la API de roles, licencias, plantillas y documentos con efectos, y ME/TC.
  - 369–382 sin texto (P-44).
- Sigue:
  1. Pruebas de integración pendientes.
  2. Administración de roles y licencias.
  3. Alta de maestros.
  4. Plantillas y documentos para regenerar el caso integral desde la aplicación.

## 2026-11-24 · Verificación del cierre de R4 y observaciones 369–382 (DDL v0.7)

- Recibido: informe de verificación focalizada (críticas «parciales», sin regresiones; 369–382 transcritas). Archivado en `fase-1/revisiones/`. P-44 cerrado.
- Hecho:
  - DDL v0.7 con líneas económicas del documento (370, 374), llave de la obligación contable y NX028 (371), contabilización directa con permiso (377), sesión de 1 a 12 h (369), auditoría solo por trigger (372), huella canónica (373), cronología bajo bloqueo del ítem (375) e idempotencia con ON CONFLICT (376).
  - `ARQUITECTURA_v0.6.md` §4 (381). Diccionario v0.7 generado del catálogo. Decisiones D-073 a D-082; P-46.
  - Respuesta individual en `fase-2/RESPUESTA_VERIFICACION_R4.md`.
- Verificado:
  - Diseño: 117 de 117 en dos corridas (12 pruebas nuevas, 5 de ellas concurrentes).
  - Suite v0.6 sin cambios: 105 de 105. Caso integral v0.7 sin diferencias. Backend 87 de 87 con Alembic = v0.7.
- Falló y se corrigió durante el trabajo:
  - Con el INSERT revocado, la auditoría del motor chocaba con la política RLS en migraciones; la política admite sin contexto el origen no usuario.
  - La regla trataba un histórico sin confirmar como saldo inicial (T44 dependía de eso; se adaptó con justificación).
  - Activar con fecha pasada dejaba confirmados exigibles sin asiento (NX028).
  - Pruebas propias: fuente de costo repetida entre casos y un ítem promedio con movimientos de otras pruebas.
- Sigue:
  - Verificación técnica definitiva del revisor (instrucción en `REGISTRO_E_INSTRUCCIONES.md`).
  - Desarrollo de la fase 2: pruebas de integración pendientes, administración de roles y licencias, y plantillas para la obs. 382.
- Desarrollo (24/11): pruebas de integración de alta de cuentas, alta de periodos, libro diario y libro mayor (26 pruebas, estado exacto y cuerpo estricto; autenticación, permisos, aislamiento entre empresas, datos inválidos e inyección SQL). Backend: 113 de 113. Endpoints con prueba: 17 de 29.

## 2026-11-24 · Cierre definitivo de R4: observaciones 383 y 384 (DDL v0.8)

- Recibido: verificación técnica definitiva. Quedan 10 de 12 cerradas y 2 bloqueantes (383, 384); el diferimiento de 378–380 está aprobado y 382 sigue abierta para el cierre de la fase.
- Hecho:
  - DDL v0.8: forma de valorizar obligatoria en cada línea económica, material ajeno sin capitalizar y cero válido distinto de no informado (383).
  - Declaración de líneas solo por función, con módulo dueño, permiso, fuente única y usuario registrado (384).
  - T119 y T120. Decisiones D-083 y D-084. Diccionario v0.8.
- Verificado:
  - Diseño: 119 de 119 en dos corridas.
  - Suites v0.7 y v0.6 sin cambios: 117 de 117 y 105 de 105.
  - Caso integral v0.8 sin diferencias. Backend 113 de 113 con Alembic = v0.8.
- Falló y se corrigió:
  - Faltaba conceder la función a la aplicación.
  - La semilla de pruebas no habilitaba Almacenes en la empresa Enterprise.
  - T102 acumulaba con fuente aleatoria.
  - En la API, la declaración del total adelantaba el rechazo al asiento; se movió después del registro.
- Sigue: la autorización final de la fusión; la fase 2 funcional (roles, licencias, plantillas para 382).
- Desarrollo (24/11, tarde): administración de roles (2.2): listar, crear y otorgar permisos por las funciones de la base (permiso, sin ampliar el rol propio, aprobación para lo sensible); pantalla «Roles y permisos» (captura 07); 18 pruebas de integración. Base de demostración recreada en v0.8. Backend 131 de 131.

## 2026-11-24 · Observaciones 385 y 386 (DDL v0.9) y seguridad en la API

- Recibido: 383 aprobada; 384 condicionada a 385 y 386; continuidad de la fase 2. El texto llegó cortado en §4.4 (P-47).
- Hecho:
  - DDL v0.9: `operacion_fuente`, registrada solo por el rol del módulo dueño, con id de la base, única, inmutable y auditada; la función real de Contabilidad para el asiento manual (385).
  - Comparación conjunta tipo + id con IS DISTINCT FROM; la v0.8 comparaba solo el id (386).
  - T121 y T122. Andamiaje de módulos de prueba (`fuentes_v09.py`). Diccionario v0.9.
  - API y pantallas de catálogo de permisos, usuarios y asignación de roles. Prueba funcional automatizada de la interfaz.
- Verificado:
  - Diseño: 121 de 121 en dos corridas.
  - Suites v0.8 y v0.7 sin cambios. Caso integral v0.9 sin diferencias.
  - Backend: 145 de 145. Recorrido de 21 pantallas sin error.
- Falló y se corrigió:
  - Los roles de módulo se creaban antes de cargar el catálogo; se usa la lista fija y se verifica que estén todos.
  - La tabla de andamiaje sin RLS hacía fallar T61; ahora tiene RLS forzada.
  - El servidor de desarrollo no tomó las rutas nuevas hasta reiniciarlo.
  - La suite del backend cambia la clave de `nexia_app`, que es un rol global del clúster; en local hay que restaurarla para el servidor de desarrollo.
- Sigue:
  - La autorización de la fusión.
  - Obs. 382: motor de plantillas que regenere el caso integral desde la aplicación.
  - Licencias y maestros con alta.

## 2026-11-24 · R4 cerrada definitivamente; fusión a main

- Recibido: cierre definitivo de R4 (384, 385 y 386 cerradas; 0 bloqueantes) y autorización de fusión.
- Verificado antes de fusionar:
  - `main` es ancestro de `fase2-desarrollo` (15 commits por delante), sin cambios locales y CI en verde.
  - Barrido de credenciales sin claves reales. La clave de la base de pruebas local desechable (`pg_pruebas`) aparece en los guiones de diseño desde la fase 1.
- Hecho: fusión `--no-ff` a main sin reescribir el historial, etiqueta anotada `v0.9` y rama nueva `fase2-culminacion` para culminar la fase 2.
- Fusión: `main` = 25cd964 y CI de `main` en verde. La etiqueta anotada `v0.9` está creada localmente, pero GitHub no la recibió: la política del entorno rechazó el envío de etiquetas (403) y no se insistió. Rama nueva `fase2-culminacion` publicada; el CI se activa también para ella.
- Desarrollo:
  - T122 verifica además kárdex, lote, existencias, movimientos de costo y líneas del asiento sin efectos residuales.
  - Respaldo y restauración (`scripts/respaldo.py`, con prueba de igualdad de datos, objetos y seguridad).
  - Instalación en Windows documentada y `preparar_bd.ps1`, sin ejecutar en Windows.
  - Avance por componente en 5 dimensiones.
  - Backend: 146 de 146.
- CI: la prueba de respaldo falló en GitHub porque el ejecutor trae pg_dump 17 y el servidor es 16 (`transaction_timeout`). Ahora `respaldo.py` exige el cliente de la misma versión mayor que el servidor y el CI instala el cliente 16 desde PGDG. CI en verde.
- Paquete de prueba para Windows: `INICIAR_NEXIA.bat` (entorno de Python y dependencias) y `iniciar_nexia.py`. El lanzador pide la clave de PostgreSQL, crea la base `nexia_demo`, migra, crea la empresa de prueba con claves elegidas por el usuario, genera una clave al azar para `nexia_app` y abre el navegador. `distribucion/armar_paquete_prueba.sh` arma el ZIP. Lanzador probado en Linux (primera vez y segundo arranque); el .bat no se ha ejecutado en Windows.


## 2026-11-24 · Prueba en Windows (equipo de Pablo)

- Hecho: Pablo instaló PostgreSQL 16.16 (EDB) y Python 3.14.5 (gestor de instalación de Python) y ejecutó `INICIAR_NEXIA.bat`. Base `nexia_demo` creada, migraciones aplicadas, empresa de prueba creada e ingreso a la pantalla de NEX.IA en `localhost:8000`.
- Falló y se corrigió en el lanzador:
  - `where python` encontraba el acceso directo de Microsoft Store: ahora prueba `py -3` y luego `python`, y verifica que respondan.
  - `getpass` en Windows dejaba pasar las teclas especiales (teclado numérico sin Bloq Num) dentro de la clave: lectura propia que las descarta o las convierte en dígitos; la clave rechazada se vuelve a pedir hasta 3 veces (el mensaje de PostgreSQL en español no lo podía leer psycopg2).
  - El archivo de error ya no guarda los datos de conexión.
  - Acceso desde el celular en la misma red Wi-Fi con código QR.
- Las 3.13 recientes de python.org solo traen código fuente: el instructivo pide 3.13 o 3.14. Las dependencias tienen ruedas para Windows con 3.14.
- Sigue: obs. 382.

## 2026-11-25 · Observación 382: motor de plantillas (DDL v0.10, migración 0002)

- Hecho:
  - `asiento_proyectar`: genera el asiento automático del evento con la plantilla vigente desde los hechos del evento (datos del documento publicados por el módulo, kárdex valorizado, libro de costos, reclasificaciones de cuenta del objeto, saldos en ME y cálculos de gastos y cuadre). DSL cerrado ampliado en `plantilla_linea`.
  - Cuenta contable del objeto de costo con historia (`objeto_costo_cuenta`) y reclasificación con evento; centro de costo del objeto; destino 9x por centro de costo; cuentas de compra y variación por rubro; variación de la producción por cuenta.
  - ME: reexpresión de cuentas 1x y 4x y cancelación por partidas FIFO al valor en libros.
  - Primera migración posterior a la fusión (0002); DDL v0.10 = v0.9 + 0002; diccionario v0.10; diferencia v0.9 → v0.10.
  - `caso_integral_v10.py`: ya no registra asientos; los 21 asientos de los 26 pasos los genera el motor y se comparan automáticamente con el oráculo contable.
- Verificado:
  - Caso v10: 0 diferencias con el oráculo contable, conciliación sin diferencias en cada paso, oráculo de cifras coincide. Prueba de mutación: cambiar una cuenta de una plantilla detiene el caso en el paso 7.
  - Diseño v0.10: 127 de 127 en dos corridas (T123–T128 nuevas). Suites v0.9, v0.8, v0.7 y v0.6 sobre su DDL: 121, 119, 117 y 105. Caso v09 sin diferencias.
  - Backend: 146 de 146 con la base creada por Alembic 0001 + 0002; equivalencia con el DDL v0.10.
- Falló y se corrigió:
  - Las líneas de un mismo hecho salían en orden distinto entre corridas (T125): los hechos se recorren en orden cronológico.
  - La reexpresión con documento en moneda funcional no se detectaba si no había hechos: se valida antes de proyectar (NX140).
- Pendiente: P-48 (criterios contables del motor, Pablo) y P-49 (control NX122 con asientos compuestos, fase 3).
- Sigue: invocar el motor desde la API al confirmar documentos (2.3) y API y pantalla de plantillas.

## 2026-11-25 · Criterios de moneda extranjera validados por Pablo (P-48)

- Recibido: reexpresión solo de cuentas monetarias según su saldo deudor o acreedor; la cancelación va al documento que señala el voucher y a su valor reexpresado (no FIFO); diferencia de cambio a gasto o ingreso financiero; en una nota de débito por pago fuera de fecha, intereses a gasto financiero y mora por penalidad a la cuenta de penalidades.
- Hecho (en la migración 0002, aún no fusionada a main): `cuenta.monetaria`; `asiento_linea.documento_referencia_id` (registro y extorno lo copian); reexpresión por anexo y documento a TC de compra (deudoras) o de venta (acreedoras) publicados en el evento de cierre; cancelación del `documento_cancelado` a su valor en libros, proporcional si es parcial (NX139, NX142). D-091 reescrita; D-093 para Compras.
- Interpretación aplicada: «saldos deudores o acreedores, respectivamente» se leyó como TC de compra para saldos deudores y TC de venta para acreedores. Se confirma con Pablo.
- Verificado: diseño v0.10 127/127 en dos corridas (T127 rehecha: deuda en US$ a TC de venta, cuenta no monetaria con US$ sin reexpresar, cobro parcial y excesivo, sin documento); caso v10 sin diferencias y la factura del embarque 1 queda en cero en soles y en dólares; backend 146/146.
- 25/11: las cuentas monetarias solo pueden ser de activo o pasivo (clases 1 a 4): CHECK `cuenta_monetaria_balance`, probado en T127 (Pablo).
- 25/11: Pablo confirma TC compra para activos y venta para pasivos (RLIR art. 34 inc. d; cierre SBS) y que el costo adicional de la factura tardía va al costo o inventario. P-48 resuelto; D-091 con la base normativa.

## 2026-11-25 · Contabilidad: documento por plantilla, diferencia de cambio y plantillas (API y pantallas)

- Hecho:
  - API: `GET/POST /api/contabilidad/plantillas`, `GET /plantillas/{id}`, `POST /api/contabilidad/documentos` (registra, confirma y genera el asiento con el motor; idempotente por `Idempotency-Key`). NX134 y NX137 → 404.
  - Configuración: tipo DP, plantillas iniciales (`contabilidad.reexpresion`, `contabilidad.servicio_por_pagar`) y cuentas monetarias del plan de referencia; `completar()` es idempotente y el lanzador la aplica a las empresas ya creadas.
  - Pantallas: «Documento por plantilla», «Diferencia de cambio», «Plantillas de asiento» (consulta y detalle con las reglas en lenguaje contable).
- Verificado: backend 171/171 (25 nuevas en 4 archivos de integración); recorrido funcional 24 pantallas sin fallas, con el documento por plantilla y la diferencia de cambio desde la pantalla, sobre una instalación de prueba creada con la versión anterior y actualizada por el lanzador (migración 0002 y configuración completada sin perder datos).
- Pendiente: versionado de plantillas (cerrar la vigencia de la versión publicada) y editor de plantillas en la pantalla; reporte de saldos en ME por documento.

## 2026-11-25 · Clientes y proveedores conectados con SUNAT (D-095)

- Pedido de Pablo: la creación de clientes y proveedores debe tener conexión con SUNAT. Fuente elegida (recomendación aceptada): padrón reducido del RUC que SUNAT publica cada día; la API privada para DNI queda como opción (P-51). Bloqueo de proveedores no activos o no habidos: sin respuesta; se asumió solo avisar en la fase 2 (P-50).
- Hecho:
  - Migración 0003 (DDL v0.11): `padron_sunat` y `padron_sunat_carga`, globales, solo lectura para nexia_app. Diccionario v0.11 (64 tablas) y diferencia v0.10 → v0.11.
  - `scripts/importar_padron_sunat.py`: descarga de SUNAT o archivo local, lectura por partes y COPY, reemplazo en una transacción (si falla, queda el padrón anterior). Un millón de filas en 7 s con 35 MB de memoria (≈ 2 minutos para el padrón completo). El lanzador lo ofrece si el padrón no es del día; si no hay internet, arranca igual.
  - API: `GET /api/sunat/ruc/{ruc}`; terceros con `sunat_estado` y `sunat_condicion` vigentes; el alta exige el dígito verificador del RUC.
  - Pantalla de terceros: consulta automática al escribir el RUC, completa la razón social, aviso en rojo si el RUC no está activo o el domicilio no es habido, columna SUNAT en la lista.
- Pruebas adaptadas (documentado): los RUC de prueba de terceros tenían dígito verificador inválido y se cambiaron por RUC válidos; los cuerpos de terceros incluyen los dos campos nuevos. No se quitó ninguna verificación.
- Verificado: backend 195 de 195 (24 nuevas: integración, unitarias del dígito verificador y del lector del padrón, módulo de la carga); equivalencia Alembic ≡ DDL v0.11; recorrido funcional 24 pantallas sin fallas con el alta de tercero desde el padrón y el rechazo de un RUC inválido.
- No verificado aquí: la descarga real desde www2.sunat.gob.pe (el entorno no llega a SUNAT); se verifica en la PC de Pablo al arrancar el lanzador.
- Sigue: P-50 y P-51 con Pablo; pendientes de §3.1.

## 2026-11-25 · P-50 resuelto y P-51 reformulado (Pablo)

- P-50: un RUC de baja o no habido se avisa siempre, sin bloquear. Hecho: `aviso_sunat` en cada tercero (lista, consulta, alta y cambio); `avisos` en la respuesta del documento por plantilla; aviso en rojo al elegir el tercero en «Documento por plantilla» y en el asiento generado; marca ⚠ en la lista desplegable.
- P-51: la consulta de RUC y DNI en línea la dan sin costo los proveedores de facturación electrónica. Falta saber cuál usará NEX.IA; se integra con Ventas (fase 3).
- Pruebas adaptadas: los cuerpos de terceros y del documento por plantilla incluyen los campos nuevos (`aviso_sunat`, `avisos`). Nuevas: 5 unitarias del mensaje y 1 de integración (documento con proveedor no habido). Backend 201 de 201; recorrido 24 pantallas sin fallas, con el aviso del proveedor no habido.

## 2026-11-27 · Despliegue en la nube listo para Railway

- Pablo aprobó la prueba en línea con la contabilidad de JMR Consulting y pidió el trámite de Railway (recomendado frente a Render: la base trae el usuario postgres completo, necesario para los roles y la RLS).
- Hecho: `scripts/arranque_nube.py` (migraciones, nexia_app, empresa inicial por variables, configuración contable, padrón SUNAT diario en segundo plano, API detrás del proxy con cabeceras reenviadas); `Dockerfile` arranca con él; `railway.json`; `.dockerignore`; trabajo `imagen` en la CI que construye la imagen y prueba arranque e ingreso; guía `docs/fase-2/DESPLIEGUE_RAILWAY.md`.
- Verificado aquí sin Docker: primer arranque en base vacía (migra, crea JMR, ingreso 200, interfaz servida), segundo arranque idempotente con otra clave de nexia_app, detención ordenada. La imagen se verifica en la CI. La descarga del padrón no se puede probar aquí (sin salida a SUNAT).
- Sigue: P-52 (cuenta de Railway, Pablo); luego configurar variables con él y cargar plan de cuentas, saldos iniciales y un mes de JMR.

## 2026-11-27 · Alcance en paralelo (D-096) y administración de usuarios (D-097)

- Pablo: en paralelo, primero lo de la fase 2 que necesita la prueba con JMR (usuarios, maestros, exportación) y luego Compras y Ventas (fase 3). Manufactura, Textil, Confección y Exportaciones siguen sin iniciar.
- Hecho: migración 0004 (DDL v0.12, diccionario v0.12) con `usuario_crear`; endpoints POST /api/seguridad/usuarios, DELETE /api/seguridad/usuarios/{u}/roles/{r}, DELETE /api/seguridad/roles/{r}/permisos/{p}; NX143 → 422. Pantallas: «Nuevo usuario», quitar rol y revocar permiso con un clic en el chip.
- Verificado: backend 223 de 223 (22 nuevas); recorrido de 24 pantallas sin fallas con alta de usuario, retiro de rol y revocación de permiso.
- Pendiente nuevo: P-53 (sumar a otra empresa un usuario existente).
- Sigue: maestros (alta y edición), exportación Excel/PDF; luego Compras y Ventas.

## 2026-11-27 · Maestros: alta y cambio (D-098)

- Hecho: POST y PUT de /api/maestros/centros_costo, /rubros (con cuentas) e /items; GET de maestros con las cuentas del centro y del rubro y el id del rubro del ítem. Pantallas con «Nuevo» y «Editar» (formulario genérico de maestros).
- Verificado: backend 263 de 263 (40 nuevas); recorrido sin fallas con rubro, ítem (alta y edición) y centro de costo creados desde la pantalla.
- Nota de entorno: el rol nexia_app es del clúster; el arranque de nube probado en otra base le cambió la clave y hubo que restaurarla para el recorrido (solo afecta a este entorno de pruebas).
- Sigue: exportación de diario, mayor y balance a Excel y PDF; luego Compras y Ventas.

## 2026-11-27 · Exportación a Excel y PDF (D-099)

- Hecho: `app/comun/exportar.py` (openpyxl y reportlab, agregados a requirements); parámetro `formato` en diario, mayor y balance; comprobante serie-número en diario y mayor; balance exportado con saldo deudor y acreedor como en pantalla; botones Excel y PDF; pantallas con Cargo y Abono.
- Pruebas adaptadas (documentado): los cuerpos del diario y del mayor incluyen `comprobante`. Nuevas: 8 de exportación (contenido exacto del Excel, texto del PDF, formato inválido, aislamiento entre empresas). Backend 271 de 271; recorrido con descarga de Excel y PDF sin fallas.
- Pendiente nuevo: P-54 (PLE de SUNAT).
- Sigue: Compras y Ventas (fase 3, D-096).

## 2026-11-27 · Contrato de Compras y Ventas v0.1 (D-100)

- Pablo eligió el alcance completo para la primera versión: emitir desde NEX.IA; comprobantes 01, 03, 07, 08, RH y DAM; detracciones, retenciones y percepciones; compras de bienes al kárdex.
- Hecho: docs/fase-3/CONTRATO_COMPRAS_VENTAS_v0.1.md con documentos y eventos, tasas como configuración (con fuentes), plantillas propuestas, diseño de la facturación electrónica y orden de construcción (3.1 a 3.8).
- Pendientes: P-51 reformulado (proveedor OSE/PSE, bloquea solo la emisión) y P-55 (validar tasas y plantillas).
- Sigue: bloque 3.1 (migración 0005: tasas, catálogos SUNAT, tablas de compras) mientras Pablo valida §3 y §4.

## 2026-11-27 · P-55 validado y bloque 3.1 (D-101)

- Pablo validó todas las tasas y plantillas del contrato v0.1 (P-55 resuelto). Archivos de usuarios, maestros y exportación copiados a su PC.
- Hecho: migración 0005 (DDL v0.13, diccionario v0.13: 68 tablas) con tasas tributarias, catálogos SUNAT, guarda de módulo, compra y compra_linea.
- Verificado: backend completo en verde con la migración; equivalencia Alembic ≡ DDL v0.13.
- Sigue (3.2): extender el motor con el hecho «línea» (cuenta por rubro de cada línea con su centro de costo), API y pantalla de registro de compras, plantillas de compras.

## 2026-11-27 · Motor: hecho «línea» (D-102)

- Hecho: migración 0006 (DDL v0.14) que extiende asiento_proyectar con las líneas del evento y amplía los CHECK del DSL; generado desde el texto de 0002 con reemplazos verificados (el resto de la función no cambia).
- Verificado: regresión 271 de 271 (incluye documento por plantilla y diferencia de cambio, que usan el motor); equivalencia Alembic ≡ DDL v0.14.
- Pendiente inmediato: pruebas del hecho «línea» con la API de compras (bloque 3.2). Diseño de datos por línea: `base` (cuenta de compra del rubro), `base_bien` (existencia y variación del rubro), `base_destino` (cuenta de destino del centro de costo contra 791101), `igv`.
- Sigue: cuentas nuevas del contrato en el plan de referencia, tipos de documento y plantillas de compras en `completar`, API POST /api/compras con cálculo de IGV, detracción, percepción y cuarta categoría desde tasa_tributaria, pantalla.

## 2026-11-27 · Contrato v0.2: registro contable en Contabilidad (D-103) y SIRE (D-104)

- Pablo: Contabilidad debe tener Compras y Ventas para trabajar; si se contrata el módulo completo se desactiva esa opción; todo desmontable con la misma política. Además, conexión con SUNAT SIRE para traer la información, generar asientos automáticos que queden para revisión y conciliar automáticamente.
- Hecho: CONTRATO_COMPRAS_VENTAS_v0.2.md (§8 y §9, bloques 3.8 a 3.10), D-103, D-104, P-56.
- No verificable aquí: el entorno de desarrollo no llega a SUNAT; la conexión real se prueba en Railway con las credenciales de JMR (P-56). El lector de archivos se prueba con muestras armadas según el formato de los manuales.
- Sigue: 3.2 (registro de compras con el motor por líneas), luego 3.8 y 3.9.

## 2026-11-27 · Registro de compras con asiento automático (D-105)

- Hecho: migración 0007 (DDL v0.15, diccionario v0.15); módulo app/compras (cálculo puro, repositorio, API); despachador de eventos y suscriptor de Contabilidad; cuentas, tipos y plantillas de compras en `completar`; pantallas «Comprobantes de compra» y «Registrar compra»; asiento con nombre del anexo y glosa del comprobante.
- Corregido en el camino: la guarda de módulo fallaba con «permission denied» (FOR SHARE sobre modulo_empresa); ahora corre como el motor, igual que la de Contabilidad.
- Pruebas adaptadas (documentado): configuración inicial con Compras y Ventas (sesión, roles, plantillas: 7 en lugar de 2) y líneas de asiento con `anexo`. Nuevas: 40 (registro, confirmación, consultas, catálogos y cálculo). Backend 311 de 311; recorrido sin fallas con una factura registrada desde la pantalla y su asiento.
- Pendientes nuevos: P-57 (redondeo de la detracción), P-58 (anexo en el asiento manual).
- Sigue: 3.9 SIRE (credenciales cifradas, descarga, conciliación, bandeja por revisar) y 3.5 Ventas.

## 2026-11-27 · Conexión con SUNAT SIRE para compras (D-106)

- Hecho: migración 0008 (DDL v0.16, diccionario v0.16); credenciales SIRE cifradas por empresa; descarga de la propuesta RCE/RVIE desde SUNAT y carga alternativa del archivo descargado del portal; conciliación de la propuesta con las compras registradas; bandeja «Conciliación SIRE» que crea borradores con sugerencia (ítem y centro de costo del último comprobante del proveedor) para revisión y confirmación; pantalla «Credenciales SIRE».
- Corregido en el camino: el borrador desde SIRE no pedía el permiso de registrar compras (un usuario de consulta podía crearlo); ahora `_registrar` exige el permiso siempre. La prueba de permiso de POST /api/compras se ajustó al código NX011 que ahora responde (documentado).
- Pruebas adaptadas (documentado): permisos del administrador con `nucleo.sire.administrar` (sesión y roles); equivalencia con DDL v0.16. Nuevas: 34 (credenciales, propuestas, archivo, conciliación, borrador, lector y conciliación pura). Backend 345 de 345; recorrido sin fallas con la propuesta subida como archivo, una factura conciliada y otra creada en borrador.
- No verificable aquí: la llamada real a SUNAT (P-59). En Railway se debe definir NEXIA_CLAVE_CIFRADO (mínimo 32 caracteres) antes de registrar credenciales.
- Sigue: 3.5 Ventas (alcance registro, plantillas §4.2) con su conciliación RVIE.

## 2026-11-27 · Registro de Ventas con asiento automático y conciliación RVIE (D-107)

- Pablo: «Procede con ventas».
- Hecho: migración 0009 (DDL v0.17, diccionario v0.17); módulo app/ventas (cálculo puro, repositorio, API); cuenta de venta del rubro y regla «rubro_venta» del motor; plantillas de ventas en `completar`; conciliación SIRE común en núcleo; pantallas «Comprobantes de venta», «Registrar venta» y «Conciliación SIRE» de ventas (la pantalla SIRE es una sola para ambos libros); campo «Cuenta de venta» en Rubros.
- Corregido en el camino: las pantallas tomaban la fecha en UTC; después de las 19:00 de Lima proponían el día siguiente (registro de compras y ventas, periodo por defecto, extorno). Ahora usan la fecha local.
- Pruebas adaptadas (documentado): rubros con `cuenta_venta` (alta y cambio), plantillas iniciales 11 en lugar de 7, lector SIRE con la exportación aparte del no gravado, conciliación movida a núcleo. Nuevas: 49 (registro, confirmación, consultas, catálogos, conciliación RVIE, borrador desde SIRE y cálculo). Backend 394 de 394; recorrido sin fallas con una factura de venta registrada desde la pantalla y su asiento (121201 / 401111 / 704101).
- Pendiente nuevo: P-60 (confirmar el mapeo de motivos de NC y ND a cuentas).
- Sigue: 3.7 tesorería mínima (cobros y pagos con detracción, retención y percepción; P-57) o 3.3 kárdex de compras y costo de ventas, según decida Pablo; 3.6 espera P-51.

## 2026-11-28 · Kárdex, costos por orden y rediseño de pantallas (D-108, D-109, D-110)

- Pablo: «Vamos con el Kardex y el sistema de costos, comienza a programar y todas las actualizaciones al final cuando prenda mi pc, además necesito que la pantalla sea más ordenada y moderna».
- Hecho: migración 0010 (DDL v0.18, diccionario v0.18); módulos app/almacenes (consumidor de eventos, saldo inicial, vale de salida, existencias, kárdex 13.1 con Excel y PDF) y app/costos (órdenes y proyectos, libro por componente, cierre, consumidor de imputaciones); compras y ventas con almacén por línea; compras con orden o proyecto por línea; costo de ventas desde el kárdex; orden de despacho de eventos; almacenes en maestros con su ubicación general.
- Pantallas: menú por áreas con íconos, cabecera con migas, tablero con accesos directos, formularios por bloques, estilo nuevo; Existencias, Kárdex valorizado, Vale de salida, Inventario inicial, Órdenes y proyectos.
- Corregido en el camino: el vale de salida fallaba con un error técnico del motor (NX141) si el centro de costo de la orden no tenía cuenta de destino; ahora se avisa antes, en lenguaje del usuario.
- Pruebas adaptadas (documentado): permisos del contador y del administrador (almacenes.movimiento.registrar, costos.objeto.administrar), plantillas iniciales 12 (almacenes.salida; ventas con 2 líneas de costo de ventas), rubros con cuenta_costo_venta, equivalencia con DDL v0.18. Nuevas: 48. Backend 442 de 442; recorrido sin fallas con inventario inicial, orden de costo y vale de salida desde las pantallas.
- Pendientes nuevos: P-61 (devoluciones con kárdex), P-62 (cuentas de destino por defecto), P-63 (mano de obra, CIF y producción).
- Sigue: copiar a la PC de Pablo cuando la encienda; luego tesorería mínima o lo que Pablo decida.

## 2026-11-28 · Devoluciones con kárdex (D-111)

- Pablo: la NC con devolución de bienes afecta el costo, al mismo costo que ingresaron; P-62 se deja igual; P-63 correcto; P-60 lo configura él.
- Hecho: NC de compra por anulación o devolución compensa el ingreso a su costo histórico; NC de venta reingresa el bien al costo con que salió y extorna el costo de ventas. Pruebas adaptadas: plantilla de NC de ventas con 6 líneas (documentado). Nuevas: 2.

## 2026-11-28 · Fase 4: NEXIA Confección para talleres (D-112)

- Pablo: incidir en el sistema modular de confecciones, muy detallado y de alto beneficio para talleres de Lima, en especial del Cono Norte.
- Hecho: contrato funcional v0.1 (borrador) con cliente objetivo, dolores y beneficios, modalidades, flujo de la orden, mano de obra, costeo por minuto, contabilidad opcional, tablero, documentos y ocho bloques. Pendiente P-64 (decisiones C-1 a C-7).

- 28/11: Pablo validó C-1 (ambos, servicio primero), C-2 (destajo + jornal), C-3 (parte diario digitado) y C-6 (él coordina el taller piloto). Contrato v0.2 con la guía de levantamiento (§13).

## 2026-11-28 · Confección bloque 4.1: maestros del taller (D-113)

- Pablo: C-4 el taller no corta, recibe piezas en paquetes con avíos (hilo, botones, twill tapes); C-5 contabilidad opcional; C-7 detracción 10 %; «inicia».
- Hecho: migración 0011 (DDL v0.19, diccionario v0.19); app/confeccion; pantallas Modelos (con ruta de operaciones ordenable y totales de minutos y destajo por prenda), Operaciones de costura y Operarios y líneas; arranque local ofrece activar Confección en la empresa de prueba. Contrato v0.3.
- Pruebas adaptadas (documentado): permisos del administrador con confeccion.maestro.administrar; equivalencia con DDL v0.19. Nuevas: 49. Backend 493 de 493.
- Sigue: bloque 4.2 (orden de servicio con matriz talla × color, precio y entrega; cotizador con costo minuto).

## 2026-11-28 · Confección bloque 4.2: orden de servicio y cotizador (D-114)

- Pablo: «Servicio de confecciones es 10% del total en su detracción, y sigue con el 4.2».
- Hecho: migración 0012 (DDL v0.20, diccionario v0.20); parámetros del taller; orden de servicio OSC con matriz color × talla, objeto de costo propio y cotización congelada al registrar; cotizador (costo por prenda, precio mínimo, margen, IGV, total, detracción 10 %); pantallas Órdenes de servicio, Nueva orden, detalle y Parámetros del taller.
- Pruebas adaptadas (documentado): permisos del contador y de la sesión con confeccion.orden.registrar; equivalencia con DDL v0.20. Nuevas: 28. Backend 521 de 521; recorrido de pantalla sin errores (orden de 1,500 prendas, 2 colores × 4 tallas, cotización y registro).
- Sigue: bloque 4.3 (recepción de paquetes cortados con avíos, contra la orden).

## 2026-11-28 · Confección bloque 4.3: recorrido de la orden y recepción con la guía del cliente (D-115)

- Pablo: la ruta empieza con la recepción, con la GR del cliente, de los cortes de tela y avíos, y termina con la auditoría del cliente conforme, la GR de salida y la factura; más el control de la devolución de avíos (saldos de hilo y demás). También: documentos básicos de entrada, la OC del cliente y la hoja de especificaciones.
- Hecho: contrato v0.4 (§4 recorrido con estados, §9 documentos, §11 bloques replanteados, C-8, C-9); migración 0013 (DDL v0.21, diccionario v0.21); avíos por prenda del modelo; recepción RMC con paquetes y avíos; control de lo recibido; pantallas.
- Pruebas adaptadas (documentado): orden de las líneas de la orden por las tallas del modelo (test_post_confeccion_ordenes); equivalencia con DDL v0.21. Nuevas: 20. Backend 541 de 541; recorrido de pantalla sin errores (guía con 15 paquetes de 100 y 3 avíos).
- Pendiente nuevo: P-66 (muestra real de OC y hoja de especificaciones del taller piloto para el bloque 4.3b).
- Sigue: 4.3b cuando llegue la muestra; mientras, 4.4 (ticket del paquete y liquidación y devolución de avíos).

## 2026-11-28 · Confección bloque 4.4: cupones, sistemas de costura y destajo (D-116)

- Pablo: control con código de barras o manual, lo más simple posible para liquidar a cada costurero, que se sistematicen sin darse cuenta; dos formas de coser (una operación por costurero y prenda completa, que llaman modular). Decidió: cupones como método principal dejando abierto el parte diario (C-10), reparto del módulo por horas (C-11), sistema por orden (C-12).
- Hecho: contrato v0.5 (§5 reescrita); migración 0014 (DDL v0.22, diccionario v0.22); fichas, tramos, ticket PDF con cupones, registro por escaneo o tecleo, horas del día, destajo semanal con reparto y eficiencia; pantallas.
- Pruebas adaptadas (documentado): ficha en operarios y ficha y sistema en líneas (lineas y operarios GET/POST/PUT), sistema en la orden (test_post_confeccion_ordenes), equivalencia con DDL v0.22. Nuevas: 36. Backend 577 de 577. Recorrido de pantalla sin errores: tickets de 5 cupones por paquete, cupones escaneados con rechazo del repetido y del mal digitado, destajo de la semana.
- Sigue: 4.5 (liquidación y devolución de saldos de avíos; calidad interna); 4.3b espera P-66.

## 2026-11-28 · Confección bloque 4.5: avíos y calidad interna (D-117)

- Pablo: «Ok avancemos y además necesito un manual por módulo».
- Hecho: contrato v0.6; migración 0015 (DDL v0.23, diccionario v0.23); liquidación de avíos y devolución con guía del taller; defectos por cupón y reporte de calidad; pantallas. Corregido en el recorrido: un avío enviado incompleto daba una diferencia positiva engañosa; ahora muestra «falta» y la diferencia se mide contra cero.
- Pruebas adaptadas (documentado): equivalencia con DDL v0.23. Nuevas: 19. Backend 596 de 596.
- Pendiente nuevo: P-67 (descuento del destajo por reproceso o segunda).
- Sigue: manuales de usuario por módulo; luego 4.6 (planilla del destajo), según P-67.

## 2026-11-28 · Manuales de usuario por módulo

- Pablo: «necesito un manual por módulo».
- Hecho: 9 manuales .docx (acceso y configuración, maestros, compras, ventas, almacén, costos, contabilidad, control, taller) con pantallazos reales, pasos, reglas que controla el sistema y mensajes frecuentes; fuentes en docs/manuales (sin credenciales: el script de capturas las lee de variables de entorno).
- Corregido al redactar el manual del taller: la pantalla de registro de cupones no permitía indicar la cantidad de un paquete dividido (el backend sí); se agregó la casilla «Prendas (solo paquete dividido)».

## 2026-11-28 · Seguridad operativa y preparación del despliegue (D-118)

- Pablo: «1. Proponer el rol del taller 2. ¿Qué es? Recomienda, arranca seguridad y despliegue».
- Hecho: roles jefe_taller y digitador con el permiso nuevo de producción; límite de intentos de ingreso en la base (P-45 resuelto); registro técnico JSON por petición con id; cabeceras de seguridad; respaldo diario fuera del servidor con huella, retención y simulacro de restauración, más su imagen para el cron de Railway; la CI construye y prueba la imagen de respaldo y verifica las cabeceras. Guía de despliegue ampliada (§5 a §7).
- Hallazgo (fuente: soporte de Railway en su foro): el plan Hobby no tiene respaldos del volumen; el Pro sí. Decisión de Pablo: P-68.
- Pruebas adaptadas (documentado): la prueba unitaria del límite en memoria pasa a prueba de módulo contra la base, con las mismas exigencias y dos más (huella y privilegios); roles y permisos del contador en test_get_seguridad_roles y test_get_auth_sesion; equivalencia con DDL v0.24. Nuevas: 13. Backend 606 de 606.
- Sigue: P-52 y P-68 (Pablo) para publicar; luego 4.6 o lo que Pablo decida.

## 2026-11-28 · Costos: mano de obra directa y CIF (D-119)

- Pablo: «Costos falta mano de obra y CIF»; decidió: tarifa + % de cargas; base minutos estándar; CIF fijo a capacidad normal; CIF desde la contabilidad del mes. P-67: los descuentos del cliente por defectos se trasladan al costurero.
- Hecho: migración 0017 (DDL v0.25, diccionario v0.25); imputación de la mano de obra desde los cupones; CIF desde los asientos de los centros CIF (fijo por cuenta marcada); reparto por minutos con capacidad normal y no absorbido como gasto; pantalla Mano de obra y CIF; cargas en parámetros del taller; CIF en centros y plan de cuentas. Recorrido: 302.55 minutos, MO 63.29, CIF 2,450.00 (fijo 1,800 a 0.90 por minuto con capacidad de 2,000 minutos: 272.30 asignado y 1,527.70 no absorbido).
- Pruebas adaptadas (documentado): cargas en parámetros, cif_fijo en cuentas, cif en centros de costo, equivalencia con DDL v0.25. Nuevas: 22. Backend 629 de 629.
- Pendiente nuevo: P-69 (tratamiento contable del costeo por orden).

## 2026-11-28 · Confección bloque 4.6: planilla semanal del destajo (D-120)

- Pablo: «Sigamos desarrollando»; C-13: el reproceso y la segunda internos también se descuentan (además de los descuentos del cliente).
- Hecho: contrato v0.7; migración 0018 (DDL v0.26, diccionario v0.26); planilla con vista previa, cierre único, saldo negativo a la semana siguiente, módulos repartidos por horas netos de sus defectos; adelantos y descuentos; boletas en PDF; pantalla. Corregido en el recorrido: los descuentos en cero se mostraban como «S/ -0.00».
- Pruebas adaptadas (documentado): permiso nuevo del contador en test_get_seguridad_roles y test_get_auth_sesion; equivalencia con DDL v0.26. Nuevas: 26. Backend 655 de 655.
- Sigue: 4.7 (auditoría del cliente, guía de salida y factura con detracción; los descuentos del cliente pasarán solos a la planilla).

## 2026-11-28 · Confección bloque 4.3c: reposición de piezas (D-121)

- Pablo: los talleres no suelen tener las piezas completas y piden reposición; las prendas se aprueban con la auditoría del cliente y luego el cliente las recoge.
- Hecho: contrato v0.8; migración 0019 (DDL v0.27, diccionario v0.27); solicitud de reposición, llegada con guía, efecto en prendas útiles en todo el taller, PDF para el cliente, pantalla en el detalle de la orden.
- Pruebas adaptadas (documentado): el control de lo recibido trae faltantes y repuestas (test_post_confeccion_orden_recepciones); equivalencia con DDL v0.27. Nuevas: 17. Backend 672 de 672.
- Sigue: 4.7, pendiente de la respuesta de Pablo sobre Ventas en la edición Confección (P-36).

## 2026-11-28 · Confección bloque 4.7: auditoría del cliente, salida de prendas y factura (D-122)

- Pablo: «sigamos avanzando»; regla del 28/11: las prendas se aprueban con la auditoría del cliente y recién entonces el cliente las recoge.
- Hecho: contrato v0.9; migración 0020 (DDL v0.28, diccionario v0.28); auditoría del cliente con defectos por cupón a cargo de quien cosió (el descuento del cliente pasa a la planilla); salida de prendas GSC solo con la orden aprobada y sin pasar de las útiles; vínculo de la factura de Ventas (con su detracción) por prendas; estados aprobada/observada, despachada y facturada; pantalla en el detalle de la orden. La resolución de quién cosió el cupón se extrajo a una función común para calidad interna y auditoría.
- Hallazgo: en la siembra de P-36, Ventas es adicional en la edición Confección; sin Ventas el taller no puede vincular su factura. Pendiente nuevo P-70 (Pablo).
- Pruebas adaptadas (documentado): equivalencia con DDL v0.28. Nuevas: 20. Backend 692 de 692.
- Sigue: 4.8 (costeo real, cierre de la orden y tablero) con P-69; P-70.

## 2026-11-28 · Ventas en la edición Confección (D-123, resuelve P-70)

- Pablo: «Aprobado» (incluir Ventas con alcance registro en la edición Confección).
- Hecho: migración 0021 (DDL v0.29, diccionario v0.29); la configuración activa Ventas con alcance registro en las empresas nuevas y en las ya configuradas de la edición.
- Pruebas adaptadas (documentado): test_edicion_confeccion ahora espera Confección completo y Ventas registro como módulos activos; equivalencia con DDL v0.29. Nueva: el taller factura con detracción 025 y la orden queda facturada sin asientos. Backend 693 de 693.
- Sigue: 4.8 con P-69.

## 2026-11-28 · Destino contable del costo de las órdenes (D-124, resuelve P-69)

- Pablo: opción B; cuentas 923101 (MOD), 924101 (CIF absorbido) y 925101 nueva (CIF fijo no absorbido) contra 791101; MOD por lo imputado; destino mensual.
- Hecho: plantillas `confeccion.mano_obra` y `costos.distribucion` (hechos del libro de costos); la LMO se publica también a Contabilidad; la DCI publica su evento y deja el libro de costos ligado a él (`eventos.publicar(..., preparar=)`); 923101 y 924101 piden la orden como anexo; migración 0022 (DDL v0.30): un centro CIF no lleva cuenta de destino; el núcleo rechaza como destino de un centro una cuenta que pide la orden.
- Pruebas adaptadas (documentado): plantillas iniciales 12 → 14 (test_get/test_post_contabilidad_plantillas); test_post_costos_cif_distribuir y test_post_confeccion_mano_obra verifican además el asiento; equivalencia con DDL v0.30. Nueva: centros de costo. Backend 694 de 694.
- Sigue: cierre de la orden con su costeo final y el tablero del taller (resto de 4.8).

## 2026-11-28 · Confección bloque 4.8: cierre de la orden y tablero del taller (D-125)

- Hecho: contrato v1.0; migración 0023 (DDL v0.31, diccionario v0.31); cierre COC (orden facturada, MOD imputada, sin CIF por repartir, observación si quedan avíos) con el costeo final que devuelve Costos por evento; tablero del taller (órdenes en curso con avance contra plazo, producción 7 días por línea, destajo sin planilla, avíos por devolver, cerradas del mes con margen); pantallas: cierre y costeo en el detalle de la orden y Taller › Tablero del taller.
- Decisión técnica: el ingreso del costeo es prendas facturadas × precio de la orden (Confección no lee los comprobantes de Ventas, D-013).
- Pruebas adaptadas (documentado): test_edicion_confeccion cierra la orden con la edición sola; equivalencia con DDL v0.31. Nuevas: 16. Backend 710 de 710.
- Pendiente de documentación: el manual del taller debe decir que el centro de la planilla de producción no lleva cuenta de destino (D-124); se incluye al regenerar los manuales.
- Sigue: 4.3b (P-66), Tesorería mínima (P-57), piloto (P-65).

## 2026-11-28 · Revisión de pantallas de Confección y ajustes (D-126)

- Pablo pidió ver las pantallas: 12 capturas reales de una base de prueba aparte (edición Confección sola; no se versionan).
- Hallazgos y decisiones: el cierre exige observación si las útiles son menos que las pedidas (como avíos); calidad separa defectos internos y del auditor del cliente; el formulario de calidad cortaba el cupón (corregido).
- Pruebas adaptadas (documentado en D-126). Nuevas: 2. Backend 712 de 712.

## 2026-11-28 · Tesorería mínima (D-127, bloque 3.7)

- Pablo: «sigue avanzando, decide tú». Se tomó Tesorería mínima (contrato de Compras y Ventas v0.2, cuentas de §4.3 validadas en P-55).
- Hecho: migración 0024 (DDL v0.32, diccionario v0.32): cuentas de caja y bancos, cartera por evento (Ventas y Compras publican `cartera`), cobros y pagos con detracción, retención y diferencia de cambio; regla del motor `cuenta_dato`; plantillas de cobro, pago y pago de honorarios; pantallas Por cobrar, Por pagar, Caja y bancos.
- Hallazgo al revisar las pantallas: las tablas anchas ensanchaban la página; ahora se desplazan dentro de su marco (afecta a todas las tablas).
- P-57 sigue abierto: Tesorería acepta la detracción al céntimo o redondeada al entero.
- Pruebas adaptadas (documentado en D-127). Nuevas: 31. Backend 743 de 743.
- Sigue: planillas o emisión electrónica (P-51) según Pablo; regenerar manuales.

## 2026-11-29 · Planillas P.1 y P.2 (D-128)

- Pablo: régimen general y MYPE; planilla mensual completa; el destajo entra a la planilla; provisiones mensuales.
- Hecho: contrato de Planillas v0.1 (docs/fase-5); migración 0025 (DDL v0.33, diccionario v0.33); parámetros con vigencia y tasas AFP; contratos; novedades; cálculo puro (5.ª categoría, aportes, provisiones por régimen); cierre PLA con asiento por trabajador y centro; boletas PDF; pantallas Planilla del mes, Trabajadores, Parámetros.
- Valores legales verificados en la web: UIT 2026 (D. S. 301-2025-EF), RMV S/ 1,230 desde 01/10/2026 (D. S. 015-2026-TR), tasas AFP de la SBS (devengue 2026-08; Profuturo de fuente secundaria). P-71 para que Pablo confirme reglas y valores.
- Incidente de prueba: un cambio de clave de nexia_app para el servidor de pantallas, hecho mientras corría la suite, tumbó una prueba de concurrencia; repetida, pasa.
- Pruebas adaptadas (documentado en D-128). Nuevas: 54. Backend 797 de 797.
- Sigue: P.3 (destajo de Confección a la planilla y pago del neto desde Tesorería).

## 2026-11-29 · Planillas: respuestas de Pablo a P-71 (D-129)

- Pablo: asignación familiar no obligatoria en MYPE; EsSalud 9 % y SIS solo con las condiciones de la microempresa; la CTS de la pequeña suma 1/6 de la gratificación y es media remuneración; tasas AFP automáticas desde la SBS.
- Hecho: migración 0026 (DDL v0.34, diccionario v0.34): SIS por contrato en microempresa con aporte fijo del empleador (parámetro, S/ 15) y asiento 627101 / 403901; CTS de la pequeña corregida; lector de la página de la SBS y tarea mensual scripts/actualizar_tasas_afp.py (DESPLIEGUE_RAILWAY §8); boletas con SIS; contrato de Planillas v0.2.
- Pendiente: verificar la primera lectura automática de la SBS en el servidor (desde aquí la página no responde).
- Backend 803 de 803.
- Sigue: Planillas P.3 (destajo de Confección a la planilla y pago del neto desde Tesorería).

## 2026-11-29 · Planillas P.3: destajo de Confección, modalidades del mercado y pago al personal (D-130)

- Pablo: lo semanal es adelanto y la planilla mensual toma el destajo del mes (computable del mes); defectos a 759901; «hay que controlar planillas por RH y gente por fuera con recibo simple, es el mercado». Eligió: RH con 424101 y retención de 8 % (considerando las particularidades del sector), recibo simple al costo con reparo, alerta de riesgo laboral, trabajo a domicilio como cuarta modalidad (porcentajes en P-72), taller con RUC ligado a la orden, 639101 para RH y recibo simple, RH registrado después del cierre.
- Hecho: migración 0027 (DDL y diccionario v0.35). Confección: modalidad, RUC y constancia de suspensión por operario; centro de costo del taller; la PLD publica confeccion.destajo (a Planillas por DNI, a Tesorería por trabajador, asiento del recibo simple); registro del RH (documento RHD) con retención de 4.ª; adelantos con documento ADC pagados por Tesorería; riesgo laboral. Planillas: contrato mensual, a destajo o a domicilio; consumidor del destajo (pla_destajo); cálculo con destajo, defectos, a cuenta y por retener; lo no retenido vuelve a Confección como descuento «planilla». Tesorería: cartera con una fila por trabajador (id propio y clase) y pagos de remuneración, destajo y recibo simple. Motor: el anexo trabajador toma el tercero del documento si la línea no lo trae.
- Pantallas: Operarios, Parámetros del taller, Planilla de destajo (recibos pendientes), Riesgo laboral del destajo, Trabajadores, Planilla del mes, Cartera por pagar.
- Investigado: suspensión de 4.ª 2026 (S/ 48,125 anuales, S/ 4,010 mensuales; RS 000390-2025/SUNAT), retención solo si el RH supera S/ 1,500, fabricación de bienes por encargo 10 % sobre S/ 700. No se pudo leer el texto oficial del trabajo a domicilio (arts. 87–96 del TUO del D. Leg. 728): sus porcentajes quedan en P-72.
- Falló y se corrigió: ON CONFLICT DO UPDATE en conf_suspension_cuarta pedía permiso UPDATE (respondía 403).
- Pendiente: P-72; vínculo del taller con RUC a la orden con control de prendas; las empresas existentes deben publicar la versión 2 de planillas.planilla.
- Backend 846 de 846.
- Sigue: control del taller externo contra la orden; luego P.4 (PLAME, T-Registro, liquidación, pago de gratificación y CTS).

## 2026-11-29 · Planillas: perfil laboral y contratos de trabajo (D-131)

- Pablo: aprobó el régimen por contrato filtrado por el perfil de la empresa y pidió un módulo que arme los contratos y avise antes del vencimiento.
- Investigado: Ley 31110 excluye al personal administrativo y de soporte; construcción civil solo en obras de más de 50 UIT; con REMYPE, quien ingresó antes sigue en el régimen general y no se le puede pasar al MYPE; plazos máximos por modalidad del TUO del D. Leg. 728.
- Hecho: migración 0028 (DDL y diccionario v0.36): pla_perfil, modalidad y condiciones del contrato, pla_prorroga. Validación del régimen MYPE contra el REMYPE, plazo máximo por modalidad, prórrogas, presentación a la AAT, contrato y prórroga en Word (python-docx), avisos. Pantallas: Perfil laboral, Trabajadores, Vencimientos de contratos.
- Pendiente: P-73 (texto de los modelos y cuatro consultas de régimen); cálculo de los regímenes agrario y de construcción civil.
- Backend 883 de 883.
- Sigue: regímenes por sector o lo que Pablo priorice (taller con RUC ligado a la orden, P.4).

## 2026-11-29 · Avisos de contratos por correo (D-132)

- Pablo: correo automático (cuenta central de NEX.IA); construcción civil semanal por obra con tabla editable por vigencia.
- Hecho: migración 0029 (DDL v0.37): correos del perfil y registro de avisos enviados; app/comun/correo.py (SMTP por variables de entorno); tarea diaria scripts/enviar_avisos_contratos.py; pantalla Perfil laboral con los correos.
- Pendiente: P-74 (cuenta de correo y tarea en Railway).
- Backend 885 de 885.
- Sigue: planilla semanal de construcción civil por obra (operario, oficial, peón).

## 2026-11-29 · Construcción civil: planilla semanal por obra (D-133)

- Hecho: migración 0030 (DDL v0.38): obras, tabla del convenio y tasas por vigencia, tareo, planilla semanal PCC con asiento y cartera; contrato de obrero por categoría y obra; pantalla Construcción civil; tabla 2026 sembrada al configurar empresas con Planillas.
- Fuentes: jornales 2026 (El Peruano, convenio 2026); BUC (LP Derecho); CTS 15 % (SUNAFIL vía El Peruano); Fondo de capacitación 0.45 % (El Peruano). Movilidad, vacaciones, gratificación y Conafovicer de fuentes secundarias: P-75.
- Pendiente: P-75; renta de 5.ª, asignación escolar, bonificaciones y boletas semanales.
- Backend 922 de 922.

## 2026-11-29 · Régimen laboral agrario (D-134)

- Hecho: migración 0031 (DDL v0.39): contrato agrario (área operativa, prorrateo), EsSalud agrario por vigencia, empresa agraria grande en el perfil, BETA y beneficios prorrateados en la planilla del mes; cuenta 622101; pantallas.
- Fuentes: Ley 31110 (texto consolidado del Congreso y El Peruano): gratificación 16.66 % y CTS 9.72 % de la RB, RD ÷ 30, BETA 30 % de la RMV no remunerativa, exclusión del personal administrativo y de soporte. EsSalud agrario 2026 de fuente secundaria: P-76.
- Pendiente: P-76; utilidades agrarias.
- Falló en CI y se corrigió: el orden de los datos de las plantillas dependía de la intercalación de la base ('grati_pagada' frente a 'gratificacion'); la consulta ordena ahora con COLLATE "C".
- Backend 926 de 926.
- Sigue: lo que Pablo priorice entre taller con RUC ligado a la orden (D-130), P.4 (PLAME, T-Registro, liquidación) y boletas semanales de construcción civil.

## 2026-11-29 · Confección: taller externo con RUC ligado a la orden (D-135)

- Pablo fijó el orden: taller externo, luego P.4 de Planillas, luego boletas de construcción civil.
- Hecho: migración 0032 (DDL v0.40): servicios por taller, envíos y recepciones, facturas recibidas de Compras por evento; Compras manda la cantidad en los datos de costo; control por taller con avisos; pantalla en el detalle de la orden.
- Falló y se corrigió: la consulta del servicio no agrupaba por la orden (error 500).
- Pendiente: restar las notas de crédito del taller; mostrar los avisos de talleres en el tablero.
- Backend 945 de 945.
- Sigue: P.4 de Planillas (PLAME, T-Registro, liquidación de beneficios, pago de gratificación y CTS).

## 2026-11-29 · Planillas P.4a: gratificaciones y depósito de CTS (D-136)

- Hecho: migración 0033 (DDL v0.41); cálculo semestral puro (app/planillas/beneficios.py); cierre con ajuste de la provisión y cartera en Tesorería; pagos 411401 y 415101; pantalla Gratificaciones y CTS; entidad y cuenta de la CTS en el contrato.
- Pendiente: P-77; liquidación de beneficios al cese; PLAME y T-Registro.
- Backend 958 de 958.
- Sigue: liquidación de beneficios sociales al cese (P.4b), luego PLAME y T-Registro (P.4c, con la estructura oficial de SUNAT).

## 2026-11-29 · Planillas P.4b: liquidación de beneficios sociales (D-137)

- Hecho: migración 0034 (DDL v0.42). Funciones puras de récord vacacional, último aniversario y semestres al cese. Endpoints de previa, registro y lista. Plantilla planillas.liquidacion (16 líneas) y tipo LBS. Pantalla Liquidaciones.
- CI de D-136 en verde.
- Pendiente: P-78 (retenciones sobre vacaciones, indemnizaciones, sexto de la CTS trunca, consumo de la provisión de vacaciones).
- Backend 971 de 971.
- Sigue: PLAME y T-Registro (P.4c). Requiere la estructura oficial de SUNAT de los archivos de importación.

## 2026-11-29 · Construcción civil: boletas semanales (D-138)

- Hecho: PDF de boletas por semana de la obra. Boleta mensual corregida para el régimen agrario (fallaba) y el destajo. Corregido el nombre de la AFP en la línea semanal.
- Bloqueado: PLAME y T-Registro (P.4c). La PC de Pablo no respondió y el proxy bloquea orientacion.sunat.gob.pe; faltan Anexo 3, tablas paramétricas y el modelo de ejemplos.
- Backend 975 de 975.
- Sigue: P.4c cuando estén los archivos; P-75, P-77 y P-78 esperan a Pablo.

## 2026-11-29 · Planillas: liquidación completa, variables y EPS (D-139)

- Hecho: retenciones sobre vacaciones con 5.ª definitiva al cese; indemnización vacacional y por despido; sexto de la CTS trunca según el art. 18; horas extra regulares en la computable; EPS al 6.75 %. Migración 0035 (DDL v0.43).
- Backend 980 de 980.
- Sigue: vacaciones gozadas (D-140) y construcción civil contra la tabla CAPECO-FTCCP 2026 (D-141).

## 2026-11-29 · Vacaciones gozadas y construcción civil 2026 (D-140, D-141)

- Hecho: novedad de vacaciones contra la provisión 411501. Construcción civil verificada contra la tabla CAPECO-FTCCP 2026: horas extra 60/100 %, gratificación 22.22 % con bonificación y 5.ª mensual retenida por semanas. Migraciones 0036 y 0037 (DDL v0.45).
- Backend en verde.
- Sigue: PLAME y T-Registro (P-79, faltan los archivos de SUNAT) y lo que queda de P-75.

## 2026-11-29 · Revisión visual de Planillas con cuatro empresas de prueba

- Empresas de prueba: régimen general textil, pequeña empresa REMYPE, agraria y constructora. Base local nx_rrhh, que no se sube.
- Corregido en pantalla:
  - Una respuesta tardía de una consulta anterior pisaba la actual (useDatos ahora atiende solo la última consulta).
  - La planilla cerrada mostraba el error de la previa.
  - La planilla del mes muestra solo las columnas con importes según los regímenes de la empresa: horas extra, vacaciones gozadas, agrario y destajo.
  - Gratificaciones y CTS muestra el promedio de horas extra.
  - Se actualizaron los textos de Liquidaciones y Construcción civil.

## 2026-11-29 · Crédito EPS y bonificaciones de obra (D-142)

- Hecho: crédito EPS en la planilla y en el asiento; altura, BAE, feriados y asfalto caliente en el tareo, el cálculo, el asiento, la boleta y la pantalla. Migración 0038 (DDL v0.46).
- Backend 987 de 987.
- Sigue: Costos, de la orden a producto terminado y costo de ventas (P-63); Confección, bloque 4.3b.

## 2026-11-29 · Confección 4.3b y revisión de Costos (D-143)

- Hecho: OC del cliente, medidas por talla con tolerancia, indicaciones, archivos del cliente con huella y hoja en PDF. Migración 0039 (DDL v0.47).
- Costos: lo que queda de P-63 pertenece a Manufactura (tipos de objeto 'op' y 'terminado'); no se programa sin abrir ese módulo.
- Corregido antes del commit: una constante nueva pisaba ABIERTA de la reposición; se renombró a EDITABLE.
- Backend 1002 de 1002.

## 2026-11-30 · Catálogo de módulos y alcance de Comercial y exportación (D-144)

- Hecho: Comercial y Exportación unidos en un módulo y en una edición; control tributario dentro de Contabilidad. Migración 0040 (DDL v0.48). Contrato de alcance de Comercial y exportación v0.1 en fase-6.
- Sigue: bloque C.1, pedido del cliente con su negociación.

## 2026-11-30 · Comercial y exportación C.1: pedido del cliente y su negociación (D-145)

- Hecho:
  - PO del cliente con Incoterm, puerto, moneda, embarque pactado y condiciones.
  - Líneas por estilo, color y talla.
  - Revisiones con motivo y foto de lo anterior; aceptación y anulación.
  - Migración 0041 (DDL v0.49). Pantalla Comercial y exportación › Pedidos de clientes, revisada con capturas en la base demo.
- Backend 1035 de 1035.
  - Una prueba de concurrencia de asientos falló una vez porque la demo cambió la clave del rol nexia_app a mitad de la corrida; sola pasa.
  - No se corre la demo en paralelo con la suite.
- Sigue: C.2, producción del pedido en planta propia o en un tercero.
  - Enlaza el pedido aceptado con las órdenes de Confección (o del taller tercero) por evento, sin leer sus tablas.

## 2026-11-30 · Control tributario T.1: expediente de sustento y paquete para SUNAT (D-146)

- Hecho:
  - Índice de comprobantes de Contabilidad armado con los eventos, con carga inicial de los ya registrados.
  - Sustentos por comprobante (PDF, imagen, XML, .eml, .msg) con huella; un archivo ampara varios comprobantes.
  - Búsqueda por número de comprobante, RUC, razón social o número de OC o guía; sustento exigido y faltantes.
  - Paquete ZIP por periodo o por lista de SUNAT, con INDICE.xlsx.
  - Migración 0042 (DDL v0.50). Pantalla Contabilidad › Expediente tributario, revisada con capturas en la base demo.
  - Contrato de alcance del control tributario v0.1 en fase-6.
- Backend 1082 de 1082.
- Pendiente con Pablo:
  - P-83: la factura de servicio no lleva guía del remitente; hoy la marca como faltante.
  - P-84: modelos de requerimiento y controles a priorizar.
- Sigue: Comercial y exportación C.2.

## 2026-11-30 · Comercial y exportación C.2: producción del pedido en planta o tercero (D-147)

- Actualización de la laptop de Pablo:
  - La instalación de prueba en Windows pasó de la migración 0008 a la 0042.
  - Se escribieron 188 archivos sin tocar .venv, .clave_cifrado ni la base nexia_demo.
  - Se ensayó antes la actualización sobre una base creada con la versión antigua.
  - El lanzador ofrece en una sola pregunta los módulos operativos que falten.
- Hecho C.2:
  - Envío a producción por estilo (planta o taller con RUC, servicio, precio y entrega).
  - Evento a Confección, que lo recibe como requerimiento («Pedidos por producir») y lo convierte en orden, con su subcontrato si va a tercero.
  - Eventos de vuelta (orden abierta y prendas despachadas) a «Producción del pedido».
  - Migración 0043 (DDL v0.51). Capturas revisadas en la base demo.
- Backend 1095 de 1095.
- Sigue: C.3 embarque y packing list (con la estructura del contrato; las muestras reales de P-80 ajustarán campos).

## 2026-11-30 · Comercial y exportación C.3: embarque, packing list y DAM (D-148)

- Hecho:
  - Embarques por pedido con packing list por rangos de cajas.
  - Control de prendas y cajas contra el pedido.
  - FOB por línea con flete y seguro prorrateados según el Incoterm.
  - DAM que deja embarcado el embarque y actualiza el pedido; anulación antes de la DAM.
  - PDF del packing list.
  - Migración 0044 (DDL v0.52). Revisado con capturas en la base demo.
- Backend 1124 de 1124.
- Pendiente con Pablo: P-85 (tolerancia de cantidad al embarcar).
- Sigue, con las muestras de P-80:
  - C.3b: comprobante de exportación en Ventas ligado al embarque.
  - C.4: notas de crédito ligadas a la DAM.
- C.5 (drawback) espera P-81.

## 2026-11-30 · Manufactura y Textil: alcance (D-149, D-150) y Textil X.1 y X.2 (D-151)

- Decisiones:
  - Manufactura con corazón genérico por OP para todos los sectores y submódulos Corte, Costura, Acabado y Calidad; Confección pasa a Costura.
  - Proceso textil descrito por Pablo (P-82 cerrado); tolerancias de merma en tabla, cobro sobre kilos recibidos, auditoría por defectos.
- Hecho:
  - Ingreso de hilo por lote con guía, en kilos.
  - Partidas con lotes de hilo del mismo dueño y especificación técnica; envío a tejer en planta o tercero.
  - Tabla de tolerancias de merma.
  - Migración 0045 (DDL v0.53). Revisado con capturas en la base demo. El lanzador ofrece activar Textil.
- Backend 1156 de 1156.
- Sigue: X.3 (rollos crudos con auditoría por defectos y merma de tejido) y X.4 (teñido y lavado).

## 2026-11-30 · Textil X.3: rollos crudos, auditoría por defectos y merma de tejido (D-152)

- Decisiones de Pablo:
  - Auditoría por defectos por rollo, con la tabla de defectos del auditor.
  - El rollo muy defectuoso se reclama al taller, que puede emitir nota de crédito con el descuento.
  - Si el rollo es propio, se repone con más hilo y crudo.
- Hecho:
  - Recepción de crudo por guía y rollo pesado. La última guía cierra el tejido de esa tejeduría.
  - Merma por tejeduría frente a la tolerancia, con el exceso en kilos.
  - Tabla de defectos por empresa.
  - Dictamen del auditor (conforme, observado, rechazado). El rechazado de tercero queda en reclamo y se atiende con la NC; el de planta se repone y el tejido se reabre.
  - Permiso textil.rollo.auditar.
  - Migración 0046 (DDL v0.54). Revisado con capturas en la base demo.
- Backend 1180 de 1180.
- Pendiente con Pablo: P-87 (exceso de merma cobrable, cruce de la NC con Compras, costo del rollo rechazado propio).
- Sigue: X.4 (teñido y lavado).

## 2026-11-30 · Textil X.4: teñido y lavado (D-153)

- Hecho:
  - Envío a teñir del crudo apto, con el color aprobado y la clase de merma.
  - Envío a lavar de la tela teñida (o del crudo apto si no se tiñe).
  - Recepción en kilos por guía; la última guía cierra el proceso en ese taller.
  - Merma por proceso y taller contra la tolerancia de su clase, exceso y kilos que cobra el taller (los que recibió).
  - Migración 0047 (DDL v0.55). Pruebas de X.2 y X.3 adaptadas por los campos nuevos, sin quitar casos.
  - Ruta libre: el envío sale del almacén o directo del taller anterior que devolvió la tela.
- Backend 1190 de 1190.
- Sigue: X.5 (liquidación de la partida) y X.6 (control de la factura del taller), luego Manufactura M.1.

## 2026-11-30 · Textil X.5 y X.6: liquidación de la partida y control de la factura del taller (D-154)

- Decisiones de Pablo: costo por kilo con hilo, servicios y costos de planta; toda la merma al costo; tela propia a la 24 y de la 24 a producción.
- Hecho:
  - Liquidación con rendimiento, merma por proceso, merma invisible y visible, metros por kilo y costo por kilo; la tela propia entra a la 24 por Almacenes con su asiento.
  - Precio pactado por kilo en el envío a tercero; factura del taller recibida por el evento de Compras y controlada por taller.
  - Almacenes resuelve el almacén por su código cuando otro módulo se lo envía en el evento.
  - Migración 0048 (DDL v0.56).
- Pendiente con Pablo: P-88 (contrapartida 711101 y tela del cliente).
- Backend 1202 de 1202.
- Textil queda completo (X.1 a X.6). Sigue Manufactura M.1.

## 2026-11-30 · Manufactura M.1: catálogo (D-155)

- Hecho: Manufactura como familia; Confección pasa a «Manufactura · Costura» sin cambiar código, tablas, permisos ni contratos. Migración 0049 (DDL v0.57).
- Sigue: M.2, núcleo por OP para todos los sectores. Necesita P-02 (documento de ingreso a producto terminado) y P-03 (parte diario de mano de obra).
- P-88 cerrado: Pablo confirmó 711101 como contrapartida del ingreso de la tela a la 24.
- P-02 y P-03 (M.2): Pablo consigue los modelos o, en la próxima sesión con su PC conectada, se buscan en el ERP Gestión (solo consulta: nunca presionar «Generar»).

## 2026-11-30 · Ajustes con las respuestas de Pablo: P-85, P-83, P-87 y parte de P-81 (D-156 a D-158)

- Hecho:
  - Tolerancia de embarque por cliente, hasta 5 %.
  - Guía del remitente según el rubro: los rubros de servicio no la exigen y en los demás su falta es alerta.
  - Reclamo de la mayor merma con el descuento acordado y el número de la NC; bloquea la liquidación mientras esté pendiente.
  - Migración 0050 (DDL v0.58).
- P-81 en parte: provisión en cuentas por cobrar diversas contra ingresos; faltan las cuentas de 6 dígitos y el momento.
- Backend 1218 de 1218.
- Tablero textil (D-159): partidas en proceso, liquidadas y talleres por rango de fechas.
- Backend 1220 de 1220. Mapa de NEX.IA republicado con Textil, Manufactura y los ajustes del 30/11.
- Tablero comercial (D-160): pedidos vigentes con avance y atraso, embarques con FOB y DAM.
- Backend 1222 de 1222. Capturas de los dos tableros revisadas en la base demo.

## 2026-12-01 · Manufactura M.2, primera parte: núcleo por OP (D-161)

- Actualización copiada a la PC conta10: migraciones 0048 a 0050, tableros y Manufactura · Costura.
- Gestión (Pedidos_c) no estaba abierto en conta10: P-02, P-03 y P-86 siguen sin modelo. Pablo pidió avanzar igual.
- Hecho:
  - Etapas de producción por empresa.
  - OP con ruta (planta o tercero), receta y objeto de costo.
  - Parte de avance por etapa (entra, sale, merma, segunda) con topes en cadena; anulación sin avance.
  - Manufactura pasa a ser un módulo contratable propio. Migración 0051 (DDL v0.59).
- Sigue: M.2b con P-02 y P-03 (ingreso a producto terminado, minutos y liquidación), apenas se tengan los modelos de Gestión.
- Backend 1245 de 1245.

## 2026-12-01 · Gestión revisado en conta10 y Manufactura M.3: orden de corte (D-162)

- Gestión (pedidos_c.exe) revisado solo en consulta: orden de corte con tela requerida, tendidos y mermas (P-86); minutos por colaborador (P-03); control de producción por grupo y estilo (P-02). En su kárdex no hay prendas.
- Pablo confirmó: la prenda terminada entra al kárdex como existencia valorizada (21) hasta el embarque; la falta en Gestión es una deficiencia.
- Hecho M.3:
  - Orden de corte por OP con tizado correlativo y tela por componente con su partida.
  - Vale de tela del almacén al corte: consumo en el kárdex cargado a la OP y asiento con la plantilla del vale de salida.
  - Tendidos con paños y piezas, mermas por tipo, merma invisible y cierre.
  - Migración 0052 (DDL v0.60). Pantalla Manufactura › Órdenes de corte.
- Abierto: P-89 (devoluciones de primera y segunda, retazos y puntas) y el consumo por talla de P-86.
- Sigue: M.2b (minutos por colaborador, ingreso a producto terminado a la 21, liquidación de la OP y costo de ventas).
- Backend 1270 de 1270.

## 2026-12-01 · Manufactura M.2b: minutos, control de producción y liquidación de la OP (D-163)

- Hecho:
  - Parte diario de minutos por colaborador (código, sin nombres), con totales por colaborador y por OP.
  - Control de producción por OP: a producir, en proceso, terminadas, segundas, merma, ingresadas y por ingresar.
  - Liquidación de la OP: costo real por componente y la prenda buena entra a la 21 en un lote con el número de la OP.
  - Costo de ventas proporcional al embarque: Almacenes descarga por lotes (identificación específica) con la OP como anexo en 692111 y 211101.
  - Migración 0053 (DDL v0.61).
- Hallazgo: el plan exige anexo de la OP en 211101 y 692111; la venta de prendas fallaba sin esto. Queda resuelto por lotes.
- Abierto: P-90 (segundas a la 211103, valorización de minutos, ingresos parciales). P-02 y P-63 cerrados; P-03 en parte.
- Pendiente técnico: la devolución de una venta descargada de varios lotes toma el primer movimiento; revisarla cuando se use con producto terminado.
- Backend 1283 de 1283.

## 2026-12-01 · P-89 respondido: devoluciones y desperdicio del corte (D-164)

- Pablo: la devolución de primera reingresa a la 24 y rebaja la OP; la de segunda queda sin valor; los retazos y las puntas son desperdicio vendible.
- Hecho: vale de devolución (DTL) al costo de la tela atendida y desperdicio (DSP) a la 222101 al valor por kilo registrado. Ambos rebajan la OP en el libro de costos y en la 92. Migración 0054 (DDL v0.62).
- Abierto en Manufactura: P-90 y P-86 (consumo por talla).
- Backend 1284 de 1284.

## 2026-12-01 · Manufactura M.5: acabado y empaque (D-165)

- Hecho: distribución de la OP por color y talla, empaque por rangos de cajas con el formato del packing list y saldos de primera (D-022).
- Tope: lo empacado más los saldos no pasa de lo programado por talla ni de lo terminado bueno. Migración 0055 (DDL v0.63). Pantalla en el detalle de la OP.
- Sigue: M.6 Calidad, la OP desde el pedido y el paso de las cajas al packing list.
- Backend 1298 de 1298.

## 2026-12-01 · Manufactura M.6 Calidad, OP desde el pedido y devolución por lotes (D-166, D-167)

- Hecho M.6: tabla de defectos de la empresa e inspección por etapa con reproceso, segunda o merma. Las segundas y la merma salen del proceso con un parte de avance ligado a la inspección. Migración 0056.
- Hecho D-167: Comercial manda la producción también a Manufactura como requerimiento. Desde ahí se abre la OP con la cantidad, la entrega y las tallas del pedido, y Comercial recibe la OP y lo empacado. Migración 0057 (DDL v0.65).
- Ajuste técnico: la nota de crédito de una venta que salió de varios lotes de OP devuelve a cada lote, con su costo y su OP, empezando por el último.
- Con esto, Manufactura tiene completos M.1 a M.6. Queda abierto: P-90, P-86 (consumo por talla) y P-53 (criterio de Pablo).
- Backend completo en verde.

## 2026-12-01 · Catálogo de submódulos y tablero de Manufactura (D-168, D-169)

- Hecho D-168: Corte, Acabado y Calidad están en el catálogo como submódulos contratables que exigen Manufactura. Cada uno valida su propio contrato en tablas y endpoints. Migración 0058 (DDL v0.66).
- Hecho D-169: tablero de Manufactura con OP vigentes y atrasos, proceso por etapa en planta y talleres, y liquidadas con su costo por prenda.
- En curso: las cajas que Acabado empaca pasan a Comercial para armar el packing list (D-170).
- Hecho D-170: Comercial recibe las cajas que Acabado empaca y las propone para el packing list, descontando lo ya embarcado (botón «Traer cajas empacadas en Manufactura»). Migración 0059 (DDL v0.67). Backend 1324 de 1324.

## 2026-12-01 · Pruebas de las consultas de la plataforma

- Hecho: pruebas de integración de documentos, trazabilidad, kárdex, balance de costos, conciliación, auditoría y tablero de inicio (14 pruebas, una por consulta).
- Hallazgo (P-91, para Pablo): el costo de las OP abiertas está en el libro de costos pero no en la 23; la conciliación lo marca como diferencia del objeto.
- Observación: el evento del inventario inicial queda pendiente para Contabilidad porque no tiene plantilla; la apertura se registra en Contabilidad.

## 2026-12-02 · P-91 respondido: productos en proceso en la 23 (D-171)

- Pablo: las OP abiertas están en proceso y quedan en la 23 porque ya usaron material; lo mismo cuando se exporta una parte.
- Hecho: cierre del mes que ajusta la 23 de cada OP (231201 en corte, 231202 después) al costo acumulado contra la 713101. La liquidación saca la OP de la 23. El motor de asientos toma de cada línea del evento su objeto y su cuenta. Migración 0060 (DDL v0.68). Pantalla: Productos en proceso.
- P-79: Pablo indica buscar PLAME y T-Registro al conectarse a conta10 (el entorno no llega a SUNAT).
- Backend 1342 de 1342.


## 2026-12-03 · P-90 respondido: costo minuto, segundas a costo cero e ingreso por partes (D-172)

- Copia a conta10: los 50 archivos de ejecución cambiados desde la copia de la 0051 (migraciones 0052 a 0060, Manufactura, Almacenes, Comercial, configuración y pantallas). Los 22 que ya existían en la PC se verificaron iguales a la versión del repositorio del 01/12 antes de reemplazarlos.
- Pablo (por voz): las segundas entran a costo cero; el costo minuto es la mano de obra directa del mes (básica más beneficios sociales) entre los minutos producidos; la parte exportada sale al costo proporcional y al terminar se toma el total con la diferencia.
- Hecho: valorización del mes (MOM) que imputa a cada OP sus minutos al costo minuto; ingreso por partes a la 21 al costo acumulado en proporción a lo programado; liquidación que descuenta lo ya ingresado y lleva las segundas a costo cero; el cierre de la 23 descuenta lo ingresado por partes. Migración 0061 (DDL v0.69). Pantallas: Costo minuto del mes y, en la OP, ingreso por partes y segundas.
- Regla nueva: la OP se liquida con la mano de obra de sus meses valorizada, y un mes valorizado no admite más minutos.
- Sigue: comparar el costo minuto con un mes real de Gestión.
- Backend 1358 de 1358.

## 2026-12-03 · Usuario en varias empresas y doble aviso de vencimiento (D-173)

- Pablo (por voz): un mismo usuario puede estar en varias empresas y el administrador lo asigna directo por su correo (P-53); el vencimiento se avisa faltando 3 días y, si no se atendió, el mismo día; los avisos salen de una cuenta nueva «alerta» de jmrconsulting.org; drawback provisionado con cargo a la 16 y abono a la 75; no hay trabajo a domicilio (P-72 postergado).
- Hecho: «Sumar un usuario que ya está en NEX.IA» en Usuarios (función usuario_sumar) y aviso «vence_hoy» con asunto ALERTA. Migración 0062 (DDL v0.70).
- PLAME: ubicados en orientacion.sunat.gob.pe (09. Anexos - Tablas Paramétricas) el Anexo 3 de estructuras (jul. 2023), sus ejemplos, el Anexo 2 de tablas paramétricas al 30/11/2026 y el Anexo 1. El navegador de la PC no guardó la descarga; se pide a Pablo bajarlos a Descargas.
- Backend 1364 de 1364.

## 2026-12-03 · Consulta en Gestión: costo minuto

- Control Gestión › Evolución Costo Minuto Confecciones: por año y semana, remuneración bruta + aportes + gastos de personal = total final (sem. 44 a 47 de 2026: 49,166.98; 51,082.09; 47,465.09; 50,172.90) y su reparto por grupo.
- NEX.IA valoriza por mes (decisión de Pablo); Gestión lo hace por semana. El monto del mes en NEX.IA es la suma de esas semanas del mes.
- Diferencia abierta (P-03): EFI-140 suma 1,581.27 en ese reporte y 1,094.15 de mano de obra en Costos x Grupo.
- Solo consulta; no se usó ningún botón de proceso ni «Generar» (la pantalla Costos › Cierres › Cierre Costos Confecciones Mensuales se cerró sin ejecutar).

## 2026-12-03 · Estructuras PLAME y T-Registro recibidas (P-79)

- Recibidos de Pablo: Anexo 3 (29 estructuras), ejemplos, Anexo 1 y Tabla 22 de conceptos; guardados en docs/fase-5/referencias_sunat_plame.
- Para la planilla mensual: .rem (E18: tipo y número de documento, código de concepto de la Tabla 22, devengado y pagado), .jor (E14: horas y minutos ordinarios y en sobretiempo) y .snl (E15: tipo de suspensión de la Tabla 21 y días). Para el T-Registro: .ide (E4), .tra (E5) y .per (E11). Nombre: 0601AAAAMMRUC.ext y RP_RUC.ext; campos separados por «|».
- Hoy NEX.IA no genera ninguno de estos archivos. Falta el Anexo 2 (tablas paramétricas) para los códigos de tipo de trabajador, régimen pensionario, suspensión y contrato.

## 2026-12-03 · PLAME: archivos .rem, .jor y .snl (D-174)

- Pablo entregó el Anexo 2 (Tablas Paramétricas al 30/11/2026); con él quedan completas las referencias de SUNAT.
- Hecho: los tres archivos de la PLAME desde la planilla mensual cerrada, más la gratificación, su bonificación y la CTS del mes. Comprobado con dos trabajadores (falta, tardanza, vacaciones, horas extra al 25 % y 35 %, AFP y adelanto) y con la gratificación de diciembre.
- Backend 1372 de 1372.
- Sigue: T-Registro (falta guardar nacimiento, sexo, dirección, celular y correo del trabajador), construcción civil y subsidios.

## 2026-12-03 · T-Registro y construcción civil en la PLAME (D-175, D-176)

- Pablo: agregar los datos del T-Registro y la planilla semanal de construcción civil.
- Hecho: ficha del trabajador y archivos RP_RUC.ide, .tra y .per; motivo del cese (tabla 17). Migración 0063 (DDL v0.71). Pantalla Planillas › T-Registro.
- Hecho: el .rem y el .jor del mes suman las semanas de construcción civil pagadas en el mes, con la AFP separada en sus tres conceptos. Comprobado con dos semanas de un operario (982.30 de básico, 163.72 de dominical, 314.34 de BUC, horas extra 35.72 y 22.33).
- Backend 1387 de 1387.
- Recibida la Prueba 2 de Melanie sobre la v31 publicada (Golden Spices). Para v2 quedan abiertos el bloqueo de caja en negativo (consultado a Pablo) y el control de la cartera contra las cuentas 42 y 12.
- Sigue: subsidios de EsSalud y validar la importación en el PDT.

## 2026-12-03 · Tesorería: sobregiro del banco y caja en negativo (D-177)

- Pablo: bancos con sobregiro por ahora; la caja chica no se bloquea, se alerta que cierra en negativo.
- Hecho: migración 0064 (DDL v0.72), control del saldo en el pago, sobregiro en la cuenta, aviso antes de pagar y alerta después. Backend 1394 de 1394.
- Sigue: control de la cartera de Tesorería contra las cuentas 42 y 12 (hallazgo 3 de la Prueba 2).
- Pablo pidió incluir a los agroexportadores, no solo el régimen agrario de Planillas. Se anota como P-91 con lo que falta para diseñar el módulo; no se programa hasta tener la empresa de referencia.
- Agroexportación: Pablo definió fruta fresca, pago al productor en cuenta o efectivo y costeo por lote de campo y por proceso. Contrato de alcance v0.1 propuesto (docs/fase-6/CONTRATO_AGROEXPORTACION_v0.1.md); se programa al aprobarlo.
- Gestión perdió la conexión con su servidor a las 15:49 (sesión abierta desde las 11:01); la revisión de los formatos a talleres queda para cuando Pablo vuelva a entrar. En la carpeta LIVES solo hay antecedentes de 2007 a 2025: contratos marco por servicio (confección, bordado, lavado, zurcido), requisitos de la factura del taller (OC y guías), estampado por estilo, stock de hilo teñido por tintorería y el bono a talleres por tipo de cambio.

## 2026-12-03 · Agroexportación A.1 y A.2 (D-178)

- Pablo aprobó empezar: páprika, ajo, pasas y fruta; acopio y terrenos alquilados; NIC 41; factura y liquidación de compra con detracción; precio por kilo neto, por calibre y categoría.
- Hecho: migración 0065 (DDL v0.73), módulo agro en el catálogo, fundos, lotes de campo, campañas, ficha del producto, defectos, ticket de recepción en balanza y calidad de recepción; tres pantallas. Backend 1444 de 1444.
- Sigue: A.3 liquidación al productor (factura o liquidación de compra con detracción, pago en cuenta o efectivo, ingreso al kárdex).
- Módulos contratados (D-179): el supervisor activa o suspende módulos desde Configuración; así se habilita Agroexportación en la empresa de prueba de la PC.
- Pablo para A.3: el descuento por calidad va al precio; detracción según los Apéndices del SPOT de SUNAT (032 páprika 10 %, 035 exonerados 1.5 %, 011 renuncia 10 %); cuentas de referencia. Consultados: monto mínimo de S/ 700 en bienes, tratamiento del IGV y de la renta en la liquidación de compra y base de la detracción.

## 2026-12-03 · Agroexportación A.3: liquidación al productor (D-180)

- Pablo: IGV de la liquidación de compra a la 401113 (la empresa se autodetrae); sin retención de renta; detracción sobre el total.
- Hecho: migración 0066 (DDL v0.74), detracción de bienes 011, 032 y 035, lista de precios, liquidación con vista previa, cartera, kárdex y asiento; pantalla Liquidación al productor.
- Sigue: A.4 proceso (packing) con costo por proceso.
- Pablo confirmó el mínimo de S/ 700 de la detracción para los bienes 011, 032 y 035. Los talleres trabajan con cuadernos: los formatos que se les envían salen de Gestión.

## 2026-12-03 · Levantamiento en Gestión: formatos que se envían a los talleres

- Revisado solo en consulta (sin Generar, Anular ni Autorizar), con el grupo de referencia EFI-140 y la O/P 25405.
- Orden de compra de servicio (formato LG-002-03, sale a Excel o Crystal): proveedor con RUC, clase "Servicios Manufactura" o "Compra Avíos/Tela", centro de costo (Corte, Costura, Producción Textil), proceso textil, condición de pago, lugar de entrega, grupo, ítem de servicio (p. ej. servicio de confección) con estilo del cliente, PO y cantidad, precio unitario en dólares (1.34 por prenda), descuento, valor venta, IGV y total; hojas anexas de ítem requerido por combinación, color y talla, tallas y procesos.
- Cláusulas impresas de la OC: guía y factura con el número de OC; adjuntar el reporte de calidad al despachar; confirmar fecha de despacho; tejido y teñido no despachan sin el visto bueno del inspector de calidad; pago a la razón social de la factura y de la OC; prendas faltantes se descuentan al precio FOB; manchas leves US$ 0.05 y de aceite o grasa US$ 0.08 por prenda; tolerancia de prendas falladas 1 %, el exceso se cobra según tabla de descuentos.
- Orden de confección: la O/P se divide en paquetes por talla (numeración inicial y final de prendas, fecha de habilitado) y cada paquete lleva la OC del taller y la partida de tela. Resumen por talla (XS 88, S 176, M 176, L 176, XL 88, 1X 88 = 792).
- Partida de tintorería: color, partida propia y partida del proveedor, O/P, kilos y unidades programados, kilos crudos enviados, kilos teñidos de primera y segunda, kilos devueltos, proveedor, OC y grupo.
- Brechas frente a NEX.IA: (1) el subcontrato de Confección no tiene la OC de servicio como documento con condiciones y cláusulas imprimibles; (2) no hay tabla de descuentos al taller (faltantes a FOB, manchas, exceso sobre la tolerancia de fallas); (3) el envío al taller no va por paquete ni por talla; (4) la partida textil no distingue teñido de primera y de segunda ni el visto bueno de calidad antes del despacho; (5) el precio del servicio está en soles y la OC de referencia lo pacta en dólares.
- No se pudo abrir "Posición Tejeduría - Órdenes de Servicio" (error 429 de ActiveX en Gestión). Los movimientos de almacén por guía no devolvieron datos con los filtros probados.
- Sigue: Pablo decide si se programan las brechas en Confección y Textil.

## 2026-12-03 · Manufactura: orden de servicio al taller y tabla de descuentos (D-181)

- Pablo: el descuento se aplica rebajando la factura del taller; la tabla de la OC es la genérica y hay otra con más tipos.
- Hecho: migración 0067 (DDL v0.75); orden de servicio por etapa con taller (moneda, precio, FOB, tolerancia, condiciones) e impresa en PDF con tallas, cláusulas y descuentos; tabla de descuentos genérica por prenda o al FOB, con o sin tolerancia; liquidación neta; la factura del taller llega de Compras por evento y se controla contra lo liquidado. Pantallas: Órdenes de servicio a talleres y Descuentos y cláusulas para talleres. Backend 1506 de 1506.
- Sigue (P-92): la otra tabla de descuentos de Pablo; envío al taller por paquete y talla; teñido de primera y segunda y visto bueno de calidad en Textil.

## 2026-12-04 · Paquetes al taller, calidad textil y proceso agro (D-182, D-183, D-184)

- Pablo: «empieza y no te detengas».
- D-182 (migración 0068): la OP se habilita en paquetes por color y talla con numeración corrida y partida; los paquetes van al taller de la orden de servicio con su guía y vuelven completos; el envío y la vuelta generan el parte de avance de la etapa; vale de envío impreso. El avance se refactorizó en una función que usan el parte directo y los paquetes.
- D-183 (migración 0069): la recepción del teñido trae sus kilos de segunda; el auditor da el visto bueno de calidad por partida, etapa y taller; la empresa decide si lo exige para recibir. P-93: cómo se valoriza la segunda.
- D-184 (migración 0070): Agroexportación A.4, orden de proceso con vale desde el kárdex, partes de cajas y descarte, cierre al costo real con el descarte a valor neto de realización y el resto a las cajas; pantallas Proceso y empaque y Presentaciones de caja.
- D-185 (migración 0071): Agroexportación A.6, pallets con trazabilidad hasta el productor o el lote de campo, despacho en contenedor con certificados y packing list; pantalla Pallets y despacho.
- D-186: Agroexportación A.7, tablero por periodo (recepción, rendimiento, costo por kilo y por caja, despachos); pantalla Tablero de agroexportación.
- Aprendido: los generadores del DDL y del diccionario recrean roles en PostgreSQL; correrlos mientras corre la suite la rompe. Se corren antes o después, nunca a la vez.
- Sigue: A.5 campo (costo por lote y campaña, NIC 41) espera a Pablo (P-94).

## 2026-12-05 · Cartera contra las cuentas 12 y 42 (D-187)

- Pablo: «avanza lo pendiente y status».
- Hecho: control de la cartera de Tesorería contra la 12 y la 42 por tercero, lado y moneda a una fecha de corte (hallazgo 3 de la Prueba 2); pantalla Tesorería › Cartera contra contabilidad. Sin migración. Backend 1582 de 1582.
- Subsidios de EsSalud: no se programan sin aprobación; la propuesta de reglas y la cuenta por cobrar a EsSalud quedan en P-95.

## 2026-12-07 · Subsidios de EsSalud (D-188) y A.5 campo (D-189)

- Pablo: «avanza con todo y mándame el status»: lo que esperaba su aprobación se programa con las reglas y cuentas propuestas, marcadas por confirmar en P-95 y P-94.
- D-188 (migración 0072): descansos médicos con su CITT; 20 primeros días de enfermedad del año a cargo del empleador y desde el 21, y en maternidad, subsidio pagado en la planilla y por cobrar a EsSalud (168901); PLAME .snl 20/21/22 y .rem 0916/0915; boleta con el subsidio; pantalla Planillas › Descansos médicos. Suite 1612 de 1612.
- D-189 (migración 0073): la campaña es un objeto de costo; la cosecha propia (ticket de origen propio aceptado) entra al kárdex a valor razonable menos costos de venta contra 762201 y pasa al proceso; cierre de campaña con costo real y resultado; pantalla Agroexportación › Campo y cosecha propia. Suite 1634 de 1634 (catálogo de Agro: 26 tablas).
- Pablo pidió el status por módulo (no por bloque): desde ahora el status va con una tabla por módulo.
- Falló: la campaña que pierde su objeto lo recreaba con el mismo código; ahora reutiliza el objeto de la campaña.
- Sigue: confirmación de Pablo en P-95, P-94, P-93, P-92 y P-91; validación con clientes al final.
- 14:44 Pablo confirmó las reglas de subsidios y planillas (P-95 cerrado). Se programó el requisito de aportes de la Ley 26790 (3 consecutivos o 4 en los 6 meses anteriores); sin él, los días subsidiados no se pagan. La fila antigua duplicada de P-91 queda cerrada.
- 15:02 Pablo aprobó las cuentas del sector agroexportador (P-91 b), la edición NEXIA Agro (P-91 c) y el descarte a precio de mercado; las muestras (P-91 a) siguen pendientes. Hecho D-190 (migración 0074): campaña en 231101 o 352101 contra 713101 al cierre de mes, cosecha propia a 241101 con la diferencia en 762201, fruta propia al proceso desde 241101, cada ticket como lote del kárdex, edición NEXIA Agro. P-94 cerrado. Suite 1645 de 1645.
- Falló: llevar cada ticket del acopio como lote del kárdex rompió el vale de salida de Almacén (sale del lote general y no encuentra existencia); se revirtió. Riesgo anotado: la fruta propia y la comprada del mismo ítem mezclan su costo promedio por kilo aunque salgan de 241101 y 241102; separar el costo por origen exige ítems distintos o salidas por lote en Almacén (otra fase).
- 16:12 Pablo: el mapa no mostraba los módulos. Causa: faltaba una coma en la lista de módulos desde que se agregó Agroexportación (commit e7ed0c2); el script del mapa fallaba y la página quedaba sin bloques. Corregido y verificado con Node: 14 bloques y las cifras.
- 16:17 Pablo: «cierra todo lo que tengas que cerrar y dame todos mis pendientes». Se le enviaron sus pendientes agrupados en 9 bloques. Cerrados 9 pendientes ya resueltos y 26 por decisión (D-191): ediciones con Contabilidad y Tesorería (migración 0075), tela de segunda a valor de realización (P-93), selector de anexo del asiento manual (P-58), cuentas de maquila y de NIC 8 en el plan de referencia. Claude corrigió dos propuestas suyas antes de programarlas: costo de servicios en la 694 (no 692) y servicios en proceso en la 235 (no 233); años anteriores en 591201 y 592201.
- Falló: incluir Contabilidad y Tesorería en NEXIA Confección rompía la edición del taller que opera sola (D-123); se dejó fuera y se anotó en D-191. Suite 1649 de 1649.
- Sigue: P-54 (libros electrónicos PLE 5.1 y 6.1) como bloque propio, con la estructura oficial de SUNAT.
- 16:54 Pablo entregó la estructura del PLE (Anexo 2) y los formatos 5.1 y 6.1. Hecho D-192: libros electrónicos 5.1, 5.3 y 6.1 en TXT con su nombre oficial; botones en Contabilidad › Libro diario. P-54 cerrado. Suite 1656 de 1656. Queda validarlos en el programa PLE con datos reales y enlazar el campo 20 con el RCE y el RVIE.
- 2026-12-08 06:06 Pablo pidió el plan de validación con clientes: entregado JMR-NEX-PV-001 (docs/validacion), 5 pilotos (JMR, Yataco, Gomero, taller del Cono Norte, textil exportadora), fases de 6 a 8 semanas, pruebas por módulo con su control y criterios de aceptación.
- 2026-12-08 06:16 Pablo aprobó los 6 pasos del plan de cuentas. Hecho D-193 (migración 0076): árbol del PCGE 2026 de su archivo (1,594 agrupadores) y sus 132 hojas en toda empresa, cuentas del sistema bajo su ancestro más largo, conflictos resueltos (211102/211103/211104, 469901/469905, 703201/703202, 693201), remuneración, EsSalud y CTS por área (621101/621102/621103, 627101/627102, 629101/629102), 169901, 352201, 706101, 755201. Suite: 6 fallas esperadas por nombres y cuentas nuevas, corregidas; 1657 pruebas.

## 2026-12-08 · Emisión electrónica y factura de exportación (D-194, D-195)

- Pablo pidió el avance en porcentajes por módulo: se publicó la página «NEX.IA v2 — Avance por módulo» (global 67 %, Contable 63 %; fórmula 70 % construcción, 10 % insumos de Pablo, 20 % validación con cliente). Luego preguntó qué se podía avanzar sin él y dijo «arranca» con los bloques 1 a 3.
- Hecho D-194 (migración 0077, DDL v0.85): XML UBL 2.1 de factura, boleta y notas, validado contra los esquemas de OASIS incluidos en el repositorio, firmado (XMLDSig, RSA-SHA1) con el certificado de la empresa guardado cifrado, y enviado por sendBill a SUNAT o a la OSE; estado y constancia por venta. Pantallas Ventas › Emisión electrónica y «Electrónico» en Comprobantes de venta.
- Hecho D-195: propuesta de factura de exportación desde el embarque y venta ligada al embarque (una por embarque, todo afectación 40), emitida como operación 0200.
- Bloque 3 (puesta en línea): al revisarlo, ya estaban la imagen que migra y arranca, el respaldo diario con simulacro de restauración y las cabeceras de seguridad, todo probado en la CI. El 50 % de construcción que se le puso en la página de avance subestimaba lo hecho. Se agregó al manual de despliegue la emisión electrónica (§10) y la lista para salir en línea (§11); lo que falta es contratar (P-52, P-68, P-74, P-51).
- Falló: los esquemas UBL no se pueden bajar desde el entorno (la red solo deja los registros de paquetes); se obtuvieron con la herramienta de lectura web y tres módulos pequeños se transcribieron de su texto. El esquema de firmas de UBL no se pudo bajar: se resuelve vacío porque ext:ExtensionContent es «lax», y la firma se verifica con signxml.
- Riesgo: nada se probó aún contra SUNAT ni una OSE reales (P-96).
- Sigue: con el certificado y el usuario SOL secundario, la prueba en el ambiente de pruebas de SUNAT; luego los bloques 4 a 9 (conciliación bancaria, inventario físico, campo 20 del PLE, P-53, costo agro por origen, bonificación nocturna).
- Suite: 2 fallas esperadas (listas de permisos del administrador con ventas.cpe.administrar), adaptadas; 1734 pruebas.

## 2026-12-08 (noche) · Bloques 4 a 9 (D-196 a D-199)

- Pablo: «sigue avanzando».
- D-196 (migración 0078): conciliación bancaria con el extracto del banco en CSV o Excel, cruce automático por número de operación o por importe y fecha, conciliación manual y resumen cuadrado entre banco y libros.
- D-197 (migración 0079): toma de inventario físico con ajuste en el kárdex y asiento; cuentas del faltante y sobrante por confirmar (P-97). 45 plantillas iniciales.
- D-198: el PLE 5.1 y 6.1 lleva el comprobante (tipo, serie, número, emisión) y el campo 20 en los asientos de compras y ventas.
- D-199: la ficha del T-Registro con trabajo nocturno exige la RMV más 35 %.
- Bloque 7 (P-53): ya estaba hecho desde el 03/12 (D-173); el mapa lo seguía mostrando como pendiente. Corregido.
- Bloque 8 (costo de la fruta propia y la comprada): no se programó. Bajo NIC 2 el costo promedio de bienes intercambiables es válido; separarlos es una decisión de gestión de Pablo, con el costo de llevar dos ítems o salidas por lote. Queda como pregunta.
- La bonificación nocturna y por contacto con agua de construcción civil siguen esperando la tabla del convenio (P-75).
- Suite completa: 1785 de 1785 en verde.
- 22:02 Pablo: «Separamos» (costo de la fruta propia y la comprada). Hecho D-200 (migración 0080): ítem de fruta propia por producto; la cosecha entra y sale al proceso con ese ítem. Una prueba cambió su cifra por la decisión: el vale de páprika comprada tras la cosecha sale a 11.10 y ya no al promedio mezclado de 10.30.
- Suite completa: 1794 de 1794 en verde.

## 2026-12-10 · Rectificación de la DAM, datos de la empresa y cargos del banco (D-201 a D-203)

- Pablo preguntó por el doble factor de GitHub: su cuenta lo tiene (app autenticadora); quedó en la recuperación de dos factores porque GitHub no está en su Microsoft Authenticator. La CI del commit 5a63a1c sigue sin correr por la facturación de GitHub (pago fallido o límite de gasto).
- Pablo: «avanza la recomendación» (bloques 1, 4 y 2 de lo que se avanza sin él).
- D-201 (migración 0081, DDL v0.89): las notas de crédito y débito de exportación pasan de Ventas a Comercial por evento; Comercial controla la rectificación de la DAM con plazo interno de 15 días (por confirmar, P-98). Pantalla y contador en el tablero.
- D-202: datos generales de la empresa en el núcleo; el domicilio y el representante salen del perfil laboral de Planillas (una tabla por concepto) y el contrato los lee de ahí.
- D-203: comisiones, ITF e intereses del banco se registran desde la línea del extracto con su asiento y quedan conciliados. Cuentas propuestas por confirmar (P-98). 47 plantillas iniciales.
- Falló: la primera prueba de la nota de exportación usó enero de 2027 y el periodo contable no existía; se pasó a diciembre. Al proponer la cuenta del ITF se vio que en el plan de referencia la 641101 es el ITAN bajo la 6411 (IGV); en el árbol de Pablo el ITAN es la 6413. Anotado en P-98, sin cambiarlo.
- Suite completa: 1814 de 1814 en verde (una prueba de la lista de plantillas adaptada a las 2 nuevas).
- Sigue: drawback (espera cuentas de P-81), confirmar P-98, y que Pablo recupere su cuenta de GitHub o un Owner corrija la facturación para que vuelva la CI.
- 21:02 Pablo confirmó las cuentas de los cargos del banco; la comisión está gravada con IGV y pidió corregir el ITAN. Hecho D-204: la comisión se separa en 639102 e IGV 401111 (se puede registrar sin IGV), redondeo en moneda extranjera a la diferencia de cambio; ITAN a 641301 bajo la 6413, con corrección de las empresas ya configuradas. Riesgo anotado en P-98 (4): el IGV de la comisión no pasa por el Registro de Compras.
- Suite completa: 1817 de 1817 en verde.
- 22:42 Pablo confirmó el plazo interno de rectificación de la DAM: hasta 15 días desde la nota. P-98 queda solo con el punto (4), el IGV de la comisión en el Registro de Compras.

## 2026-12-11 · Pedido de Pablo: contabilidad y costos por sector (transporte, minería, agro)

- Pablo compartió el índice y dos láminas de una guía de contabilidad de empresas de transporte (costo por kilómetro, flota, depreciación de unidades) y pidió que NEX.IA 2.0 lleve la contabilidad y los costos de empresas de transporte, agrícolas y mineras con buena referencia de cada sector.
- Hallazgo: NEX.IA v2 no tiene módulo de activo fijo (registro de bienes de la 33, depreciación contable y tributaria, mejoras, bajas y ventas). La flota de transporte, los equipos mineros y las plantaciones lo necesitan; es la base común de los tres sectores.
- Por regla de trabajo no se programa fuera de la fase en curso: queda la propuesta y la decisión de Pablo en P-99.

## 2026-12-11 · Activo fijo AF.1 (D-205)

- Pablo aclaró que el activo fijo ya existía (v31 y microapp de LIVES) y es la base de la depreciación por sector; ordenó: primero activo fijo y luego drawback.
- Hecho: migración 0082 (DDL v0.90), módulo activo_fijo con clases de referencia, registro de bienes con carga inicial, lecturas de uso, depreciación mensual por cuatro métodos con la tributaria y la diferencia temporal, asiento por plantilla con destino, anulación de la última y cuadro de depreciación. 13 archivos de integración y 6 pruebas unitarias del cálculo. Pantallas: registro y ficha del bien, depreciación del periodo, cuadro y clases.
- Falló: la primera versión del cuadro agrupaba por el id sin la empresa (error interno) y devolvía 0 sin decimales; corregido. Las pruebas que usaban 2025 chocaban con la vigencia del módulo desde 2026; se pasaron a 2026.
- Sigue: AF.2 (mejoras, bajas, ventas, traslados, carga desde Excel con los 1,096 bienes de LIVES), luego el drawback.
- Suite completa: 1857 de 1857 en verde (tres listas de permisos y módulos adaptadas al módulo nuevo).

## 2026-12-11 · Activo fijo AF.2 (D-206)

- Pablo: «ingresa y avanza».
- Hecho: migración 0083 (DDL v0.91). Movimientos del bien (mejora, traslado, baja, venta) con documento MAF y asiento de retiro (cargo 39 y 655141, abono 33); fecha de retiro y salida del cuadro; línea recta prospectiva (reparte lo que falta en los meses que restan); carga desde Excel o CSV, todo o nada, con la lista de filas con error. Pantallas: movimiento en la ficha del bien con su historial y carga desde Excel en el registro. 2 archivos de integración nuevos (10 pruebas) y 6 adaptados.
- Validación local con el registro de activo fijo de una empresa real (hoja de setiembre 2026; los datos no entran al repositorio): 866 filas, 852 cargadas (8 bajas anteriores, 2 notas de crédito negativas y 4 sin cuenta o sin tasa quedaron fuera). La carga bruta fue rechazada con 143 filas señaladas: 92 códigos repetidos para bienes distintos y 27 con alta anterior a la adquisición. Con esas filas normalizadas solo para la prueba, entraron 852 bienes, S/ 22,663,612.66 de costo y S/ 5,689,376.34 de depreciación acumulada al corte 2025-12.
- Depreciación enero a setiembre 2026: NEX.IA S/ 729,132.35 contra S/ 694,348.06 del registro (+5.0 %). 763 bienes cuadran al sol. Las 89 diferencias son: 8 bienes que el registro no deprecia aunque están en uso desde 2021–2025 (S/ 28,420; uno de S/ 161,209.91 coincide con una nota de crédito del mismo importe, posible bien anulado); 61 por la vida tomada de la tasa (leasing al 33 %: 36.36 meses contra 36; S/ 5,397); 4 al final de su vida que NEX.IA termina de depreciar (S/ 1,541); 16 con acumulada inicial que no cuadra con su fecha y tasa (−S/ 579).
- Falló: el archivo traía las fórmulas sin valores guardados (4,147 celdas); se recalculó con LibreOffice antes de comparar. Tres pruebas de plantillas esperaban 49 y ahora son 50; corregidas.
- Suite completa: 1867 de 1867.
- Sigue: P-100 (cuenta 655141), depuración del registro real (códigos repetidos, fechas, bienes sin depreciar) por la empresa, depreciación por sector y luego el drawback (P-81).

## 2026-12-11 · Transporte T.1, costo por kilómetro (D-207)

- Pablo: «dale» (seguir con costos de transporte sobre el activo fijo).
- Hecho: migración 0084 (DDL v0.92). Módulo `transporte` adicional con 10 endpoints y 3 pantallas (Viajes, Costo por kilómetro y Unidades de la flota).
  - Cada unidad lleva su propio centro CIF.
  - El viaje (VTR) nace con su objeto de costo; Compras y Almacén le cargan lo directo.
  - Al cerrar el viaje, Activo fijo suma los km a la lectura del bien de la misma placa (depreciación por km) por evento, sin leer tablas ajenas.
  - La liquidación del mes (LTR) reparte el pool de CIF de cada unidad a sus viajes por km. Lo no absorbido va a gasto, con asiento 924101/925101 contra 791101.
- Caso probado: tracto de S/ 450,000, residual 50,000, vida de 800,000 km, con dos viajes de 1,020 y 980 km. Depreciación de marzo: S/ 1,000.00. Reparto: 510.00 y 490.00; con 450.00 directos, costo por km 0.7250. Unidad sin recorrido: S/ 800.00 a gasto (925101).
- Falló: la traza del documento ahora incluye a Activo fijo entre los suscriptores de los eventos; se ajustó esa prueba. Suite completa: 1899 de 1899 (la prueba de trazabilidad se volvió a correr sola tras el ajuste).
- Sigue: P-101 (cuentas del costo del servicio y margen contra el flete facturado), datos reales de una transportista (P-99), drawback (P-81).

## 2026-12-11 · Comercial C.5: drawback (D-208)

- Pablo: «Avanza con todo y después me dices qué depende de mí».
- Hecho: migración 0085 (DDL v0.93), 7 endpoints y pantalla Comercial › Drawback.
  - Tasa por vigencia: 3 % del FOB en 2026.
  - Solicitud numerada con el tope del 50 % del costo de producción y de US$ 20 millones por subpartida al año, y plazo de 180 días hábiles desde el embarque.
  - Calendario de días hábiles con los 16 feriados nacionales de 2026 y el extraordinario del 13/08; verificado contra un cálculo independiente.
  - Provisión 169902/759903 y cuenta por cobrar a SUNAT en la cartera de Tesorería; el cobro abona la 169902.
  - Resolución por menos o rechazada extorna la diferencia.
- Caso probado: FOB US$ 3,360.00 × 3 % = US$ 100.80 × 3.75 = S/ 378.00. Aprobado US$ 90.00: ajuste de S/ 40.50; el cobro de S/ 337.50 cancela la 169902.
- Falló: las cuentas propuestas 759901 y 169901 ya eran de otro concepto en el plan; se usan 759903 y 169902. La 169902 necesita anexo y ser cuenta monetaria para que Tesorería la cancele.
- Suite completa: 1925 de 1925.
- Sigue: P-81 (confirmar cuentas, momento y moneda del abono), P-80 (muestras).

## 2026-12-11 · Contabilidad T.2: requerimientos de SUNAT con plazo (D-209)

- Hecho: migración 0086 (DDL v0.94), 6 endpoints y 2 pantallas (Requerimientos de SUNAT, Proveedores no habidos).
  - Vencimiento fijado por SUNAT o por plazo en días hábiles.
  - Semáforo, prórroga y atención con el número del escrito.
  - Lista de comprobantes cruzada con el expediente, con su paquete ZIP.
  - Alerta de compras a proveedores no habidos o con RUC no activo según el padrón.
- Caso probado: notificación del jueves 03/12/2026 con 4 días hábiles; vence el 11/12 (el 8 y el 9 son feriados).
- Suite completa: 1939 de 1939.
- No se hizo: asignación escolar y bonificaciones por agua y turno nocturno de construcción civil (P-75). Las fuentes públicas de 2026 no dan las tasas y falta saber cuándo se paga la asignación.
- Sigue: lo que depende de Pablo (P-81, P-84, P-75, P-99 a P-101).

## 2026-12-12 · Bancarización (D-210) y Transporte T.2 (D-211)

- Pablo: «Procede con lo que puedas avanzar».
- Hecho, bancarización: control en Tesorería con un endpoint y su pantalla. Lista los comprobantes desde S/ 2,000 o US$ 500, medidos sobre el total de la obligación, cancelados con efectivo de caja en el mes. Probado con una factura de 2,360.00 pagada en dos cuotas en efectivo: sale aunque cada cuota es menor que el umbral.
- Hecho, transporte: migración 0087 (DDL v0.95), 5 endpoints y 2 pantallas.
  - Tarifas por ruta, generales o del cliente, por viaje o por tonelada. El viaje sin flete toma la tarifa vigente: 28 t × 230.00 = 6,440.00, y con tarifa de cliente 6,200.00.
  - Mantenimiento preventivo por km o días contra el odómetro.
- Suite completa: 1953 de 1953.

## 2026-12-12 · Confirmaciones de Pablo (D-212)

- Pablo:
  - P-100 confirmado (655141).
  - P-81 correcto (169902/759903, provisión al numerar, soles al tipo de cambio de la solicitud).
  - P-101: costo del servicio a una cuenta 69.
  - Regla: todo es plan contable; siempre recomendar la cuenta exacta para que la confirme.
- Hecho: cuenta 693211 «Costo de ventas - servicios prestados - local - terceros (transporte de carga)», bajo la 69321. La liquidación del costo por km carga ahí el CIF absorbido contra 791101; al no pedir anexo, el asiento resume los viajes en una línea.
- Recomendado para confirmar (P-101): centro TRP con destino 693211 para los costos directos del viaje; 925101 para el CIF no absorbido; margen contra el flete facturado.
- Suite completa: 1953 de 1953.

## 2026-12-12 · Todos los asientos configurables (D-213) y confirmaciones P-97, P-98(4), P-101

- Pablo: «todos los asientos son configurables, si bien lo lanzamos con una plantilla se pueden cambiar. Cada contador tiene su propio estilo»; confirma P-101 (b), P-97 y el IGV de la comisión (P-98).
- Revisión de cuentas fijas en el código: solo Manufactura (231201/231202) y Agro (231101/352201) las fijaban. Ahora guardan etapa o clase de cultivo y la cuenta la pone la plantilla (migración 0088, DDL v0.96). Cuentas por defecto sin cambio; asientos de prueba iguales.
- Tesorería: la comisión tomada del extracto va entera a 639102; con factura del banco se registra en Compras. Pedir IGV desde el extracto devuelve 422 con esa indicación.
- Nota de despliegue: las empresas creadas antes de la 0088 deben recargar las plantillas manufactura.proceso, agro.campana_proceso, agro.cosecha, agro.ajuste_campana y tesoreria.cargo_banco (hoy solo hay empresas de prueba).
- Sigue: lo que depende de Pablo (P-96, P-56/P-59, P-51, Railway, P-80, P-84, P-86, P-99, P-75, P-23).

## 2026-12-12 · Expediente del drawback (D-214)

- Pablo: el expediente guarda DAM de exportación, factura de exportación, movimiento de almacén del insumo importado y la solicitud; la empresa importa el insumo con su propia DAM y paga ad valorem e IGV.
- Contra DESPA-PG.07 v5 y el D.S. 104-95-EF faltaba probar el origen importado: se agregó la DAM de importación del insumo (régimen 10, 36 meses antes del embarque, ad valorem pagado) y la factura del taller si hubo producción por encargo.
- Hecho: insumo por DAM, serie y vale de almacén en la solicitud; expediente por solicitud con lo que falta; adjuntar, descargar y quitar archivos; la resolución exige el expediente completo. Migración 0089 (DDL v0.97), 4 endpoints nuevos con su prueba, pantalla de drawback actualizada.
- El reconocedor de tipo de archivo pasó a app/comun.
- Sigue: muestras de PO y packing list (P-80).

## 2026-12-12 · Transporte: margen contra el flete facturado (D-215)

- Ventas: objeto de costo opcional en la línea (selector «Viaje» con Transporte activo); el evento lleva la base en soles por objeto.
- Transporte: nuevo suscriptor que guarda lo facturado por viaje y comprobante (neto de notas de crédito); viaje y liquidación con facturado y margen sobre lo facturado.
- Migración 0090 (DDL v0.98).
- Sigue: depreciación por sector (minería y aves) en Activo fijo, que necesita las cuentas de Pablo.

## 2026-12-12 · Estudio contable E.1 (D-216)

- Pablo pidió que la edición Contable haga lo de la lámina Automatiza / Organiza / Controla.
- Hecho: módulo «estudio» en las ediciones Contable y Enterprise con clientes, cronograma de SUNAT 2026, panel de declaraciones, tareas, calendario y exportación CSV; 10 endpoints con su prueba; 4 pantallas en el menú «Estudio contable».
- Cronograma 2026 cargado del portal de SUNAT y verificado contra la nota de prensa y medios (todas las fechas en día de semana y en el mes siguiente).
- Pendiente: E.2 Buzón SOL y SUNAFIL (P-102), WhatsApp (P-103), cronograma 2027 (P-104); detracciones y cobranzas por cliente en el panel.

## 2026-12-12 · Clave SOL de los clientes del estudio (D-217)

- Pablo: P-102 sí, las claves SOL se guardan en Railway; P-103 pregunta si WhatsApp se compra por cliente o uno para todos (recomendado: uno de NEX.IA para todos).
- Hecho: claves SOL cifradas por cliente con permiso sensible propio; pantalla para registrarlas; función de descifrado lista para el lector del buzón. Migración 0092 (DDL v1.00).
- Sigue: lector del buzón SOL (necesita la clave de un cliente real para probarlo) y alertas por WhatsApp cuando se abra la cuenta.

## 2026-12-13 · Cobranzas y detracciones de los honorarios del estudio (D-218)

- Nuevo suscriptor del módulo Estudio: honorarios facturados (Ventas) y cobros con detracción (Tesorería) por cliente; tabla de cobranza en el panel.
- La prueba encontró un error de tipo en el importe con signo (texto por entero); corregido antes del commit.
- Sigue: lector del buzón SOL (clave de un cliente real) y WhatsApp (P-103).

## 2026-12-13 · Registros electrónicos, prórrogas y exportación (D-219)

- Estudio contable: obligación RVIE/RCE con el Anexo II 2026 (verificado: día de semana y nunca después del Anexo I); prórroga por cliente con base legal.
- «Exportar a Excel» en el componente de tabla: llega a todas las pantallas.
- P-75 (construcción civil): fuentes 2026 confirman la asignación escolar de 30 jornales básicos al año por hijo (ampliada a estudios técnicos o superiores hasta 24 años); el turno de noche y el contacto con agua solo aparecen con porcentajes de convenios antiguos (noche 20 %). Queda para confirmación de Pablo.

## 2026-12-13 · Activo fijo por sector y construcción civil (D-220, D-221)

- Pablo confirmó las cuentas de aves (351111, 398111, 685111) y minería (344201, 396101, 686141): clases AVE y MIN de referencia con unidades de producción.
- Construcción civil: turno nocturno 20 %, agua configurable y escolaridad (30 jornales al año por hijo) fraccionada cada mes o completa en un mes elegido. La Tabla 22 que Pablo entregó define nocturno y agua (0309, 0310) remunerativos y la escolaridad (0211) afecta solo a 5.ª: así se calculó.
- Cuenta nueva 622102 para la escolaridad; pantalla de tabla y tasas del régimen (antes no había cómo cambiar las tasas desde la pantalla).
- Migración 0095 (DDL v1.03).
- Sigue: P-75 (3) feriado laborado y (5) proporcionalidad de la escolaridad; tasa tributaria de AVE y MIN por confirmar.

## 2026-12-14 · CI público, feriado laborado y guías sin comprobante (D-222, D-223)

- El CI estaba detenido por facturación de GitHub; Pablo hizo público el repositorio y el CI volvió a verde (commit 22dde69). Desde ahora la bitácora, las decisiones y los pendientes no nombran empresas ni personas: se describen por sector.
- D-222: feriado laborado de construcción civil (descanso + sobretasa 100 % + 10 % BUC + 25 % BAE), PLAME 0107. Migración 0096.
- D-223: registro de guías de remisión emitidas y control de guías de venta sin comprobante, cruzado con el expediente de ventas. Migración 0097.
- Para pasar el 80 % hace falta un piloto operando; falta la carga inicial masiva (terceros, plan propio, cartera pendiente al corte): sigue D-224.
- D-224: carga inicial del piloto (terceros, plan propio, cartera al corte sin asiento; la apertura con el asiento manual). Pantalla Maestros › Carga inicial.
- Sigue: guía de puesta en marcha del piloto; Pablo: Railway, certificado digital y usuario SOL, y los datos de arranque de la empresa piloto.
- D-225: asiento de apertura pegado desde Excel, con anexo por RUC y origen saldo inicial.

## 2026-12-15 · Cronograma 2027 (D-226)

- La R. S. 281-2022 fija los vencimientos en días hábiles para 2023 y siguientes: cronograma 2027 calculado y validado contra 2026 (167 de 168; agosto difiere por un feriado extraordinario declarado después). Migración 0098.
- Manuales de la edición Contable regenerados con un entorno de prueba (empresa ficticia): MAN-NX-02 con la carga inicial, MAN-NX-07 con expediente, requerimientos, no habidos y guías; nuevos MAN-NX-10 Tesorería y MAN-NX-11 Estudio contable. Al tomar los pantallazos se corrigió el rótulo de los indicadores de Guías sin comprobante. La carga inicial de prueba cuadró: cartera contra contabilidad sin diferencias.

## 2026-12-17 · Prueba de volumen y redondeo en moneda extranjera (D-227)

- Hecho: un año de una empresa mediana cargado por los servicios del sistema en una base local: 12,000 ventas, 9,000 compras, 6,000 cobros, 3,000 pagos; 30,000 asientos. Informe en `fase-2/PRUEBA_VOLUMEN.md`; guiones en `fase-2/prueba_volumen/`.
- Falló: una de cada cuatro facturas en dólares con varias líneas se rechazaba por asiento descuadrado en un céntimo (redondeo de cada línea al convertir). Corregido en el motor (D-227, migración 0099, DDL v1.07): el céntimo va a la línea de ingreso o gasto mayor y, si tiene centro de costo, también a su destino. Una prueba nueva en ventas y otra en compras.
- Resultado: integridad completa (cargos = abonos; cartera contra contabilidad sin diferencias). Reportes de pantalla en menos de 0.25 s y pantallas en menos de 1.5 s. A vigilar: libro diario en PDF, 5.7 s por mes.
- Sigue: revisión de seguridad antes de salir a internet (opción 4).

## 2026-12-18 · Revisión de seguridad (D-228)

- Hecho: barrido de las 435 operaciones de la API con tres identidades hostiles, más revisión del código, las dependencias (0 vulnerabilidades conocidas) y el frontend. Sin fugas entre empresas ni escrituras sin permiso. Informe en `fase-2/REVISION_SEGURIDAD.md`.
- Falló y se corrigió: la ruta de la interfaz servía cualquier archivo del servidor (crítico); el tope de intentos de clave se esquivaba falseando la IP; inyección de fórmulas en los Excel exportados; el tiempo del ingreso revelaba qué correos existen (migración 0100, DDL v1.08); sin tope del tamaño de la petición.
- Sigue: decisiones de Pablo en P-105 (permiso para consultar) y P-106 (cambio de clave); luego empresa de demostración y manuales del resto de módulos.

## 2026-12-18 · Permiso para consultar y cambio de clave (D-229)

- Hecho: Planillas exige planillas.planilla.consultar; auditoría, nucleo.auditoria.consultar; usuarios y roles, seguridad.rol.administrar. El menú oculta lo que no se puede ver. «Cambiar clave» para cada usuario y «Restablecer clave» en Usuarios; ambos cierran las sesiones y quedan en la auditoría. Migración 0101, DDL v1.09.
- Falló: la primera versión del restablecimiento no veía, por RLS, que el usuario también entra a otra empresa; la prueba lo detectó y la verificación pasó al rol de seguridad. Tres pruebas antiguas que daban lectura de planillas al rol de consulta se ajustaron a la regla nueva.
- Sigue: empresa de demostración permanente y manuales del resto de módulos.

## 2026-12-19 · Contabilidad y Estudio contable (D-230)

- Hecho: se mantienen como módulos separados. La edición Contable activa Estudio contable solo si la empresa es un estudio (se puede activar después sin costo). Nueva pantalla «Mis vencimientos» en Contabilidad con el cronograma de SUNAT aplicado al RUC propio. La regla del cronograma pasó a un archivo común que usan ambos módulos.
- Falló: nada nuevo; las pruebas de Estudio ahora crean la empresa como estudio, y las de la sesión reflejan que la edición Contable ya no muestra Estudio por defecto.
- Sigue: empresa de demostración permanente; el enlace automático declaración-panel del estudio, con el piloto.

## 2026-12-19 · Empresa de demostración (D-231)

- Hecho: guion permanente que carga «Demostración Contable S.A.C.» por la API con tres meses de operación; documentado para Railway. Verificado: cargos = abonos, cartera contra contabilidad sin diferencias, cero eventos pendientes, panel del estudio con 6 declaraciones presentadas y 1 vencida de ejemplo.
- Falló: la cartera inicial dejaba su entrega a Contabilidad pendiente para siempre; corregido (solo va a Tesorería) con su prueba.
- Sigue: manuales del resto de módulos.

## 2026-12-19 · Pago de tributos (D-232)

- Hecho: «Pago de tributos» en Tesorería (PDT 621, PLAME, boleta 1662) con su salida del banco y su asiento por plantilla configurable. La demo paga el PDT 621 de cada mes cerrado el día de su vencimiento. Migración 0102, DDL v1.10.
- Falló: no había forma de pagar tributos; se detectó al pedir el pago del IGV en la demo. En la demo, las ventas de servicios iban a la 704101 «Subproductos»; pasan a la 703201.
- Sigue: Pablo confirma las cuentas (P-107); manuales del resto de módulos.

## 2026-12-19 · Redondeo del pago de tributos (D-233)

- Hecho: Pablo confirmó las cuentas del pago de tributos (P-107 cerrado). El pago se registra con los importes del libro y el sistema paga en soles enteros como SUNAT; la diferencia va a 659902 o 759904, subcuentas nuevas del plan. La demo paga octubre con IGV 7,797.38 y renta 779.23: S/ 8,576 pagados y S/ 0.61 a la 759904.
- Falló: nada.
- Sigue: manuales del resto de módulos.

## 2026-12-20 · Manuales de los módulos por sector

- Hecho: siete manuales nuevos con pantallazos reales: MAN-NX-12 Planillas, 13 Activo fijo, 14 Transporte, 15 Manufactura (con Corte, Calidad y Acabado), 16 Textil, 17 Comercial y exportación y 18 Agroexportación; MAN-NX-10 Tesorería pasa a la versión 1.1 con el pago de tributos y su redondeo (D-232, D-233). Los datos de los pantallazos salen de cinco bases de demostración cargadas por la API con los ayudantes de las pruebas, con nombres y RUC ficticios (docs/manuales/sectores). procesar.py recorta ahora también desde arriba («desde») para mostrar el detalle de pantallas largas.
- Falló: con el alcance «completo» de Compras y Ventas (Enterprise, Comercial y Export) no se puede registrar una compra ni una venta: el registro está desactivado y el flujo operativo no existe. Las bases de los manuales usan el alcance «registro». Queda en P-108 para Pablo.
- Sigue: decisión de Pablo sobre P-108.

## 2026-12-20 · Compras y ventas con el módulo completo (D-234)

- Hecho: Pablo aceptó la recomendación de P-108. Con el módulo completo de Compras o Ventas la pantalla registra el comprobante con origen «operación», con su asiento y cartera; en la edición Contable sigue con origen «registro». La base conserva la regla por origen. Las ediciones Enterprise y Comercial y Export ya registran compras, ventas y la factura de exportación.
- Falló: nada.
- Sigue: el flujo operativo propio (orden de compra → recepción → factura) cuando un piloto lo pida.

## 2026-12-20 · Compras operativo: orden de compra, recepción y factura contra la orden (D-235)

- Hecho: orden de compra (OCP) con su detalle de lo pedido, recibido, facturado y pendiente; recepción en el almacén (RCP) contra la orden, que entra al kárdex al precio de la orden y reconoce la deuda en 421101; factura ligada a la orden con control de tres vías, que salda la 421101 de lo recibido y lleva la diferencia de precio a la compra del rubro (plantilla compras.factura_orden). Cierre y anulación de la orden. Pantalla Compras › Órdenes de compra y factura de la orden desde Registrar compra. Migración 0103, DDL v1.11, 6 archivos de prueba nuevos y 5 casos en test_post_compras.
- Falló: agregar líneas a la plantilla compras.factura de las empresas existentes no es posible (versión publicada inmutable y sin versionado con cierre de vigencia): se usa una plantilla propia, compras.factura_orden, que completar() instala sola.
- Sigue: P-109 (cuentas), manual de Compras y la demo de la edición Enterprise.

## 2026-12-20 · Transferencia entre almacenes (D-236)

- Hecho: documento TAL y endpoint POST /api/almacenes/transferencias; el consumidor del kárdex registra el movimiento de transferencia con almacén de origen y de destino al costo del origen; pantalla en Almacén; 3 pruebas de integración (traslado al promedio sin asiento y existencias por almacén, existencia insuficiente y validaciones, permisos y datos).
- Falló: nada.
- Sigue: manual de Almacén con la transferencia; demo de la edición Enterprise.

## 2026-12-20 · P-109 verificado contra NIIF y normas tributarias (D-237)

- Hecho: revisión de la factura contra la orden con NIC 2, NIC 21, LIR (art. 20 y 61), Ley del IGV y PCGE 2019. La prueba en dólares mostró dos defectos de D-235: la 421101 quedaba con saldo en soles por la diferencia de cambio y la diferencia de precio no llegaba al inventario ni al kárdex. Migración 0104: movimientos de kárdex solo de valor (ajuste de precio y su parte a costo de ventas), función inv_ajustar_precio del motor, conciliación con el ajuste y referencia de la 421101 a la orden; plantilla compras.factura_orden con valor en libros, 20/61, 69/61 y diferencia de cambio. 6 pruebas nuevas o ampliadas.
- Falló: la plantilla de la factura contra la orden cambia de 11 a 21 líneas; como ninguna empresa en producción la tenía publicada, se redefine en la configuración inicial.
- Sigue: P-110 (nota de crédito por descuento con el mismo ajuste), manuales de Compras y Almacén, demo para prospectos. Certificado y piloto, en espera por decisión de Pablo.

## 2026-12-20 · Manuales de Compras y Almacén v1.1 y demostración para distribuidoras (D-238)

- Hecho: MAN-NX-03 Compras v1.1 (orden de compra, recepción, factura contra la orden con su tratamiento NIIF y tributario) y MAN-NX-05 Almacén v1.1 (transferencia, ajuste de precio en el kárdex), con pantallazos de un escenario nuevo (sectores/esc_compras.py). Demostración Enterprise de una distribuidora con su prueba de módulo (kárdex = 201111, cartera sin diferencias, 0 eventos pendientes) y guion de demostración.
- Falló: la demo dejó eventos pendientes (transferencia e inventario inicial) y una diferencia de cartera por la 421101: corregidos (D-238).
- Sigue: P-110; certificado y piloto cuando Pablo lo indique; cargar la demo en Railway cuando se despliegue.

## 2026-12-20 · Nota de crédito por descuento con ajuste de kárdex (D-239)

- Hecho: P-110 cerrado. La nota de crédito por descuento de un bien rebaja el valor del kárdex por lo que sigue en el almacén y el costo de ventas por lo ya vendido, ubicando el almacén por la factura que modifica o por la orden de compra; plantilla compras.nota_credito_precio; 3 pruebas nuevas (venta parcial, factura contra la orden, servicio sin kárdex).
- Falló: nada.
- Sigue: certificado y piloto cuando Pablo lo indique.

## 2026-12-20 · Confirmaciones de Pablo (D-240)

- Hecho: tasas de AVE 25 % y MIN 10 %; escolaridad de construcción civil a 622102 y proporcional a los días laborados en el mes (código y 1 prueba nueva; la prueba de la semana de cierre ahora trabaja el mes completo y conserva sus importes); criterio de la OSE y número único de WhatsApp registrados.
- Falló: nada.
- Sigue: contratar la OSE y abrir la cuenta de WhatsApp en Meta (Pablo); validar las demás cuentas de P-75.

## 2026-12-20 · Demos por sector y conciliación sin falsos positivos (D-241)

- Hecho: scripts/demo_sectores.py con cinco empresas (confección, textil, manufactura, comercial y exportación, agro); escenarios movidos a backend/scripts/demos, nuevo escenario del taller de confección; apertura del inventario inicial; httpx en producción; migración 0105 con el control de conciliación corregido; 2 pruebas de conciliación y 2 de módulo.
- Falló: el tablero de cuatro demos mostraba diferencias de conciliación que no eran errores (costos por naturaleza, OP antes del cierre, campaña NIC 41, rubros que comparten cuenta) y el destajo en modalidad planilla sin Planillas dejaba un evento pendiente (P-111).
- Sigue: P-111; cargar las demos en Railway cuando se despliegue.

## 2026-12-21 · Demostración en HTML (D-242)

- Hecho: grabación de las siete demos (142 a 167 respuestas cada una), capa de reproducción de solo lectura, portada y página publicada; cobertura completa de las 122 pantallas sin errores.
- Falló: la primera grabación abría solo el primer registro de cada lista (faltaba el detalle de otras órdenes); se amplió a cinco.
- Sigue: regenerar la demostración cuando cambien pantallas importantes (docs/demo_html/LEEME.md).

## 2026-12-21 · Destajo de planilla sin Planillas (D-243)

- Hecho: bloqueo SIN_PLANILLAS al cerrar la planilla de destajo; prueba nueva con persistencia (sin planilla, sin evento, sin cartera); utilidad de pruebas con_planillas.
- Falló: 11 pruebas cerraban destajo de planilla sin Planillas con Tesorería activa (justo el caso del bloqueo); ahora activan Planillas con contrato a destajo, sin bajar lo que verifican.
- Sigue: P-111 cerrado.

## 2026-12-23 · Validación de los libros PLE (D-244)

- Hecho: módulo app/contabilidad/ple_validacion.py (funciones puras), endpoint de validación, botón «Validar PLE» en el Libro diario; 8 pruebas unitarias y 7 de integración. Las siete demos cargadas en una base nueva pasan sin observaciones (24,207 registros).
- Corregido: el mapa mostraba P-49 como pendiente de la Plataforma; estaba cerrado desde D-191.
- Sigue: correr los TXT en el programa PLE de SUNAT con los datos del piloto.

## 2026-12-24 · Seguridad y volumen antes de Railway (D-245)

- Hecho: barrido de 445 operaciones con tres identidades hostiles sobre las siete demos (guion atacar_modulos.py), dependencias auditadas, prueba de volumen repetida en base nueva con medición ampliada (validación PLE, conciliación, vencimientos).
- Falló: nada en el sistema. En el guion de medición faltaba el año de «Mis vencimientos»; corregido.
- Sigue: contratar Railway (P-68) para pasar a producción; vigilar el libro diario en PDF y la corrección de Pillow.

## 2026-12-24 · Manuales y demostración al día (D-246)

- Hecho: MAN-NX-07 Contabilidad v1.2 y MAN-NX-09 Taller v1.1 (pantallazos nuevos solo de lo nuevo; los demás se reusan del manual anterior). Octava demo, transporte con activo fijo y planillas, con sus fletes facturados ligados al viaje; demostración HTML con las ocho empresas, 122 pantallas cada una sin consultas faltantes ni errores.
- Falló: la demo de transporte mostraba el margen contra lo facturado en negativo porque el escenario no facturaba los fletes; se agregaron las facturas. Al facturarlos apareció que NEX.IA no tiene la detracción 027 del transporte de carga: P-112.
- Sigue: P-112 con Pablo.

## 2026-12-24 · Detracción 027, PLE 13.1 y PLE 7.1 (D-247)

- Hecho: migración 0106 (027 al 4 % con mínimo S/ 400 y valor referencial; tipo de existencia del rubro; tipo 04 en el índice de comprobantes). 13.1 por periodo y 7.1 anual con sus validaciones según el Anexo 2 y las tablas del Anexo 3. Pantallas de Ventas, Rubros, Libro diario y Cuadro de depreciación. Las demos fijan el tipo de existencia de sus rubros y sus 13.1 salen sin observaciones.
- Falló: en las bases de demo ya cargadas el 13.1 observó compras sin sustento: las recepciones con OC no publicaban su guía y las liquidaciones de Agro no entraban al índice de comprobantes; el cierre de proceso de Agro se tomaba como compra cuando es entrada de producción. Corregido los tres; los datos cargados antes de este bloque conservan la observación de la guía.
- Sigue: P-113 (emisión UBL 1004 del 027), P-114 (7.1 contable o tributaria) y P-115 (establecimiento anexo del almacén) con Pablo; siguiente bloque propuesto: comunicación de baja de facturas.

## 2026-12-24 · Confirmaciones de D-247

- Hecho: Pablo confirmó las cuatro recomendaciones: 7.1 con depreciación contable (P-114 cerrado); campo 4 del 13.1 con «0000» mientras los almacenes estén en el domicilio fiscal (P-115 cerrado); emisión del 027 junto con la guía del transportista (P-113 pospuesto); el tipo de existencia se asigna a los rubros al cargar el piloto.
- Sigue: comunicación de baja de facturas.

## 2026-12-24 · Comunicación de baja (D-248)

- Hecho: migración 0107; comunicación VoidedDocuments firmada y revisada contra la guía de SUNAT; envío por sendSummary y consulta por getStatus; reversión por eventos con el documento BJV (asiento espejo configurable, reingreso al kárdex, cuenta por cobrar, flete); pantallas en Ventas.
- Falló: la reversión con la fecha de la venta chocó con la regla del kárdex que no admite reingresos con fecha anterior a movimientos posteriores; se fechó con la fecha de la comunicación (P-116). No hay XSD oficial de SUNAT para la baja en el repositorio: la estructura se valida con reglas propias de la guía.
- Sigue: P-116 con Pablo; probar el envío real con el usuario SOL secundario (P-96); siguiente bloque propuesto: Libro de Inventarios y Balances 3.x.

## 2026-12-25 · Libro de Inventarios y Balances y estados financieros (D-249)

- Hecho: migración 0108 (rubros de los estados financieros por empresa); Estado de Situación Financiera y Estado de Resultados a cualquier fecha; PLE 3.1, 3.3, 3.4, 3.5, 3.7, 3.11, 3.12, 3.13, 3.17 y 3.20 con su validación; pantallas en Contabilidad. Las demos cuadran y salen sin observaciones.
- Falló: el detalle de la 12 listaba la factura y su cobranza manual por separado (el asiento manual no lleva la referencia del comprobante); ahora el tercero sin saldo en la cuenta no se detalla. En las demos cargadas antes, el 3.11 y el 3.13 observan la AFP por pagar y las cuentas de construcción civil sin trabajador (P-117).
- Sigue: P-116 y P-117 con Pablo; resto del libro 3 (3.2, 3.6, 3.8, 3.9, 3.15, 3.16, 3.18, 3.19, 3.24, 3.25) cuando el piloto lo pida; siguiente bloque propuesto: guía de remisión electrónica.

## 2026-12-25 · Guía de remisión electrónica remitente (D-250)

- Hecho: migración 0109 (guías, sus líneas y las credenciales de API de SUNAT cifradas); XML DespatchAdvice UBL 2.1 firmado y validado con el XSD; envío y consulta de ticket por la API REST de la plataforma nueva GRE; aceptada, Contabilidad la registra para el cruce con las ventas; pantalla Ventas › Guías de remisión.
- Falló: el abridor global de urllib fija su contexto TLS en el primer pedido del proceso; el envío GRE crea ahora un contexto por pedido. El envío real a SUNAT no se probó: faltan las credenciales de API (P-118).
- Sigue: P-116, P-117 y P-118 con Pablo; guía del transportista (31) y factura con el código 1004 (P-113).

## 2026-12-25 · Guía de remisión transportista y factura 1004 (D-251)

- Hecho: migración 0110 (la guía admite el tipo 31, documentos relacionados y bienes sin ítem); guía del transportista con remitente, destinatario, pagador del flete, vehículo con TUCE, conductor, indicadores y documentos del catálogo 61, validada con el XSD y enviada por la misma plataforma GRE; factura 027 emitida con el tipo de operación 1004, los datos del servicio y la guía del transportista; pantallas en Guías de remisión y en el comprobante electrónico de la venta. P-113 cerrado.
- Falló: nada en las pruebas. La ruta del remitente en el anexo dice Delivery/DespatchParty; el esquema UBL solo admite DespatchParty dentro de Despatch, y así se emite (el XSD lo valida).
- Sigue: P-116, P-117 y P-118 con Pablo; vehículos y conductores secundarios y transporte subcontratado cuando el piloto transportista los pida (P-99).

## 2026-12-25 · Comprobante de retención electrónico (D-252)

- Hecho: migración 0111 (pagos con retención y comprobantes de retención); evento tesoreria.retencion_igv solo para Ventas, con suscripción por tipo de evento en la plataforma; comprobante UBL 2.0 Retention firmado y validado con el esquema de SUNAT, envío al servicio de otros comprobantes; pantalla Ventas › Comprobantes de retención.
- Falló: dos valores esperados de prueba mal calculados por mí (la retención se compara con el 3 % del pago sin descontarla); corregidos.
- Sigue: Libro de Inventarios y Balances restante (D-253); reversión del comprobante de retención y PDT 626 cuando un piloto agente de retención lo pida.

## 2026-12-25 · Libro de Inventarios y Balances complementario (D-253)

- Hecho: migración 0112 (cuentas de efectivo y rubros de flujo); 3.2, 3.18, 3.19, 3.24 y 3.25 con su validación; estados de flujos (directo e indirecto), cambios en el patrimonio y resultados integrales; endpoints de complementarios, cuentas de efectivo y rubros de flujo; pantallas; pruebas unitarias, de integración y de las demos.
- Falló: el indirecto no cuadraba con el directo hasta llevar el residuo a otros ajustes; un conteo esperado de rubros mal puesto en la prueba (48, no 55).
- Sigue: P-119 con Pablo (lectura del 3.19, rubros del flujo; 3.6, 3.8, 3.9, 3.15 y 3.16).

## 2026-12-25 · Libro de Inventarios y Balances completo (D-254)

- Hecho: estructuras de 3.6, 3.8, 3.9, 3.15 y 3.16 verificadas en el Anexo 2 (versión 3.0) y cruzadas con los formatos vigentes (correlativo después del CUO); migración 0113 (títulos, capital y accionistas); generación y validación de los cinco formatos; 3.9 desde Activo fijo con clases de intangibles (cuenta 34) fuera del 7.1; endpoints, pantalla y pruebas.
- Falló: Activo fijo no aceptaba clases de la cuenta 34 (el 3.9 habría salido vacío siempre); la cuenta de desvalorización salía como cuenta sin título; mi validador de comprobante pisaba otro del mismo nombre; el 3.15 sumaba en la 37 cualquier cuenta de la clase 3. Corregidos con prueba.
- Sigue: P-119 con Pablo; validar los formatos nuevos en el programa PLE con datos del piloto.

## 2026-12-25 · Comprobante de percepción y reversión (D-255)

- Hecho: migración 0114 (percepción en el cobro, tasa del 1 % de combustible, comprobantes de percepción, resúmenes de reversiones); cobro con percepción y asiento a 401132; evento tesoreria.percepcion_igv a Ventas; comprobante de percepción UBL 2.0 validado con el XSD de SUNAT; resumen de reversiones RR con el constructor de la baja generalizado; aplicación de la reversión que libera pagos y cobros; pantallas y pruebas.
- Falló: en mis utilidades de prueba el rubro SRV se repetía al usar los maestros de compras y de ventas en la misma empresa, y un parámetro chocaba con el del emisor; una expectativa unitaria omitía la segunda observación. Corregidos.
- Sigue: P-120 con Pablo; PDT 697 y PDT 626 cuando un piloto agente los pida.

## 2026-12-26 · Avisos del Estudio contable por correo y WhatsApp (D-256)

- Hecho: migración 0115 (configuración, números de los responsables y registro de avisos); cálculo de avisos sobre el mismo panel del estudio con la empresa explícita; envío por WhatsApp Cloud API con plantilla y por correo; tarea diaria; endpoints de configuración y vista previa; pantalla; manual MAN-NX-11 v1.1; despliegue §9.1 con la plantilla a registrar; pruebas con un servicio de prueba de Meta por HTTPS.
- Falló: dos expectativas mías de la tarea (Beta entra a «por vencer» el día 12, no el 16; la tarea recorre todos los estudios de la base) y el nombre de la obligación en el texto. Corregidas.
- Sigue: P-103 con Pablo (cuenta de Meta, número, plantilla y token); P-74 (cuenta de correo de alertas).

## 2026-12-26 · Manuales actualizados (D-257) y microapps en 2.1 (D-258)

- Hecho: empresa de demostración completada con extras_tributos.py (retención, percepción, guía, capital, intangible, avisos); 46 pantallazos nuevos; contenido de MAN-NX-04 v2.0, 07 v1.3, 10 v1.2, 11 v1.1 y 13 v1.1; los cinco .docx generados y revisados página por página. Página comercial de NEX.IA 2.1 con microapps.
- Falló: el intangible no se creaba porque su corte era anterior a la última depreciación registrada (corregido a 2026-11); la captura automática del panel electrónico de la venta no abría el panel (tomada aparte); procesar.py recorre todos los manuales, se filtró el contenido a los cinco del bloque.
- Sigue: edición de microapps en 2.1 (D-258): diseño de los módulos Caja del negocio y Cobranza de cuotas.
- Hecho (microapps): los cinco prototipos y sus tres manuales traídos a docs/microapps como referencia funcional de D-258, con los nombres reales reemplazados por genéricos; cargan sin errores.

## 2026-12-26 · Caja del negocio, primera microapp en 2.1 (D-259)

- Hecho: migración 0116 (edición NEXIA Microapps, módulo y cinco tablas cjn_*), repositorio y 13 endpoints, plantillas caja_negocio.venta y venta_anulada con 101101 / 104101 contra 701201 / 703203, cuenta 703203 en el plan de referencia, pantallas Caja del día y Configurar mi negocio (botones grandes para celular), manual MAN-NX-19 (docx y HTML), DDL v1.24 y diccionario.
- Falló: (1) las cuentas propuestas a Pablo (704101, 759901, 701111) no correspondían al plan del sistema; se corrigieron antes de programar y quedan por confirmar (P-121). (2) El evento de la venta llegaba a Transporte, que lee la clave «servicio» con otro sentido; el evento va ahora solo a Contabilidad. (3) Una prueba creaba dos veces el mismo concepto.
- Sigue: P-121 con Pablo; bloque Cobranza de cuotas (juntas de mercado y taxis) y auditoría preventiva del PLE en Contabilidad.

## 2026-12-26 · Cobranza de cuotas, segunda microapp (D-260)

- Hecho: CI de la Caja del negocio en verde (2,412 pruebas); migración 0117 (siete tablas cbc_*), 15 endpoints, plantillas del cobro y su anulación a 759101, pantallas Cobranza del día y Configurar la cobranza con recordatorio por WhatsApp, manual MAN-NX-20 (docx y HTML), DDL v1.25 y diccionario. Presentación comercial: arranca sola dentro del visor y muestra todo el contenido cuando el archivo se abre sin JavaScript (WhatsApp).
- Falló: en el celular la barra superior desbordaba la pantalla (el botón «Salir»), en todas las pantallas; se acomoda en dos líneas.
- Sigue: P-121 b y c con Pablo; auditoría preventiva del PLE en Contabilidad; revisión diaria de choferes de taxis.

## 2026-12-26 · Auditoría preventiva del PLE (D-261)

- Hecho: comparación del TXT presentado contra el libro de hoy (Diario y Mayor del sistema; Compras y Ventas desde el TXT del SIRE), con totales, cambios campo por campo, no anotadas, solo presentadas y líneas listas con indicador 9, 8 o 6/7; endpoint, pantalla en Contabilidad, manual MAN-NX-21 en HTML; probado con la empresa de demostración en escritorio y celular.
- Falló: en mis pruebas el asiento a 633101 exigía centro de costo; dos expectativas mías mal armadas (estructura de 42 campos de compras y orden de los avisos). Corregidas.
- Sigue: segunda parte del prototipo, «Analizar libros» (cuadre Diario–Mayor, bancarización, proveedores, notas de crédito de exportación, abonos bancarios); revisión diaria de choferes de taxis.

## 2026-12-26 · Auditoría preventiva: Analizar libros (D-262)

- Hecho: CI de D-261 en verde (2,469 pruebas). Análisis de riesgo de los libros del PLE y del extracto bancario con las seis revisiones del prototipo, semáforo y exposición estimada; pestaña «Analizar libros»; manual MAN-NX-21 v1.1; probado con el ejemplo del prototipo (cifras verificadas a mano: 1,852.50 + 2,280.00 + 3,421.61 = 7,554.11) en escritorio y celular.
- Falló: un dato de mis pruebas en dólares no llegaba al umbral de US$ 500; el código de error de la validación de datos es DATOS, no NX003; el foco verde salía ovalado por una clase de estilo que ya existía; los importes de los resúmenes salían sin separador de miles.
- Sigue: revisión diaria de choferes de taxis; probar la auditoría con libros reales de un piloto.

## 2026-12-26 · Revisión diaria del chofer y del auto (D-263)

- Hecho: CI de D-262 en verde (2,485 pruebas; la corrida tardó 53 minutos). Migración 0118 (cbc_revision), DDL v1.26 y diccionario; dos endpoints; bloque de revisión en Cobranza del día con Sí / No por chofer y auto; manual MAN-NX-20 v1.1 (docx, PDF y HTML); probado en el celular con la junta de ejemplo configurada un momento como empresa de taxis y devuelta a su configuración.
- Falló: la prueba del catálogo contaba 7 tablas cbc_; los botones «En orden ✕» se partían en dos líneas en el celular (quedaron «Sí» y «No» con el título en la columna).
- Sigue: con esto Cobranza de cuotas queda completa para juntas y taxis; P-121 b y c con Pablo; pilotos.

## 2026-12-27 · Mi Puesto (D-264)

- Hecho: CI de D-263 en verde (2,494 pruebas). Pablo aclaró que todo lo de microapps y NEX.IA 2.1 se programa aquí; reconocí que quedaban piezas de los prototipos sin programar (Mi Puesto, clientes de la barbería, recibo de taxis, fehaciencia e informe de la auditoría, guía del transportista). Mi Puesto completo: migración 0119, DDL v1.27, diccionario, 14 endpoints, plantillas mi_puesto.cierre y cierre_anulado, tipo de documento MPT, cuenta 702201, tres pantallas y manual MAN-NX-22; probado en el celular con una pollería de ejemplo en la base local.
- Falló: el DDL v1.27 quedó desfasado al ajustar los permisos y las concesiones de la migración (regenerado); la lista de permisos de roles se partía en varias líneas y mi primer reemplazo no la tocó.
- Observado (otra fase, no se programa): una empresa ya creada no recibe sola un módulo nuevo de su edición: hace falta la fila en modulo_empresa (activación de la licencia) y correr completar() para su tipo de documento y sus permisos. Para la puesta en línea, la activación de una microapp nueva en clientes existentes debe ser un paso del despliegue.
- Sigue: clientes que deben volver en la barbería; recibo por WhatsApp en taxis; fehaciencia e informe de la auditoría; guía del transportista.

- 27/12: Pablo confirmó 702201 para la venta de menú y juguería de Mi Puesto (P-122 cerrado). Plantilla sin cambios: ya estaba así.

## 2026-12-30 · Prueba en línea en Railway (P-52)

- Hecho: proyecto en Railway con el repositorio autorizado, PostgreSQL 18, servicio NEX.IA (migraciones, empresa 20608231359, ingreso de Pablo comprobado), dominio público y `NEXIA_ADMIN_CLAVE` borrada tras el primer ingreso. Bucket de Railway y servicio «respaldo» con horario diario 03:00 de Lima, variables solo por referencia (ninguna clave pasó por el chat).
- Falló: la primera vez la clave inicial se guardó vacía (Pablo la volvió a escribir); el dominio pedía el puerto 8080 explícito; el `railway.json` de la raíz se aplica a todos los servicios del repositorio y el respaldo se construyó con la imagen de NEX.IA. Se dejó `railway.json` solo con el constructor y cada servicio fija en el panel lo suyo (chequeo `/api/salud` en NEX.IA; Dockerfile por variable y horario en el respaldo).
- Comprobado: el respaldo se construye con `Dockerfile.respaldo` (postgres:18); primer respaldo 1.9 MB en 2.8 s; simulacro correcto con 304 tablas y 24.4 s de recuperación; comando devuelto a `respaldar`.
- Sigue: plan Hobby con tope de gasto (P-68); simulacro mensual; clientes que deben volver en la barbería.

## 2026-12-30 · Clientes que deben volver en la barbería (D-265)

- Hecho: migración 0120 (cjn_cliente y el cliente en la venta), DDL v1.28 y diccionario; cuatro endpoints; cálculo de cada cuánto viene cada cliente y mensaje de WhatsApp; campo de cliente con alta al vuelo en la caja, bloque «Clientes que ya deben volver» y tabla de clientes en la configuración; manual MAN-NX-19 v1.1; probado en el celular con la barbería de ejemplo local.
- Falló: el mensaje decía «1 días» (ahora singular); a quien le toca y no tiene WhatsApp la fila quedaba muda (ahora dice «Sin WhatsApp»); la clave local del rol de la aplicación se reinicia al correr las pruebas (restaurada).
- Sigue: recibo por WhatsApp en taxis; fehaciencia e informe de la auditoría; guía del transportista.

## 2026-12-30 · Hoja de control de taxis (D-266)

- Hecho: CI de D-265 en verde (2,561 pruebas) y desplegada en Railway. Hoja de control de la semana o el mes por chofer y día, con totales, texto para WhatsApp, Excel y PDF; pantalla y manual MAN-NX-20 v1.2; probado en celular y escritorio con un paradero de ejemplo en la base local (a la barbería local se le activó la cobranza solo para la prueba).
- Falló: tres expectativas mías mal sumadas (Luis pagaba también jueves a sábado; el 21 se cargó a todos; 22 cuotas, no 23); el domingo futuro y los domingos antes de la primera cuota salían como libres; los botones Semana y Mes se apilaban en escritorio.
- Sigue: expediente de fehaciencia e informe preliminar de la auditoría; guía del transportista.

## 2026-12-30 · Expediente de fehaciencia e informe preliminar (D-267)

- Hecho: CI de D-266 en verde (2,567 pruebas). Migración 0121, DDL v1.29 y diccionario; expediente por contribuyente y proveedor, informe preliminar con recomendaciones y firma; pestañas Expediente e Informe; manual MAN-NX-21 v1.2; probado en pantalla con los libros de ejemplo de las pruebas en la base local.
- Falló: una prueba admitía 404 o 422 (se fijó en 422); la primera captura marcó y desmarcó el mismo documento al repetirse (era el comportamiento correcto).
- Sigue: guía del transportista (vehículos y conductores secundarios, transporte subcontratado).

## 2026-12-30 · Guía del transportista completa (D-268)

- Hecho: CI de D-267 en verde (2,577 pruebas). Migración 0122, DDL v1.30 y diccionario; vehículos y conductores secundarios y transporte subcontratado en la guía del transportista, validados contra el XSD; pantalla; manual MAN-NX-04 v2.1.
- Hallazgo: la R.S. 000108-2026/SUNAT movió el TUC del vehículo a ApplicableTransportMeans/RegistrationNationalityID desde el 01/06/2026; D-251 lo ponía en ShipmentDocumentReference. Corregido.
- Sigue: lo que queda de construcción espera insumos de Pablo (clave SOL real para el lector del buzón y de la casilla SUNAFIL, orden de corte real P-86, modelo de reporte de guías P-84, correo P-74 y OSE P-51 para la puesta en línea).

## 2026-12-30 · Validación con los programas de SUNAT, preparación (D-269)

- Hecho: paquete de 103 archivos de las demos (PLAME de enero a diciembre, T-Registro, PLE 3.x, 5.1, 5.3, 6.1, 7.1 y 13.1) en la PC de Pablo; revisión del T-Registro contra el manual del PVS: el SCTR pensión ya no sale como 0; fichas del T-Registro y motivo de cese en la demo de transporte.
- Falló: el navegador del app no puede guardar descargas sin que Pablo las acepte, y la página del PLE en emprender.sunat.gob.pe pide una verificación anti-robots que no se toca; los instaladores los baja Pablo desde su Chrome.
- Sigue: instalar Adobe AIR, PDT PLAME 4.7.0, PLE y PVS; importar los archivos y corregir lo que rechacen.

## 2027-01-01 · Visitas de campo (D-270)

- Hecho: módulo visitas_campo con migración 0123 (5 tablas), 11 endpoints, rol visitador, pantallas para el celular y la PC con mapa OpenStreetMap, 14 archivos de prueba nuevos (integración, unitaria y catálogo), DDL y diccionario v1.31, manual MAN-NX-23. Probado en el navegador con GPS simulado: iniciar jornada, llegué, salí con nota, llegada fuera de ruta.
- Falló: en la nube de desarrollo no cargan los mosaicos de OpenStreetMap (red restringida); el mapa se ve sin calles en las capturas del manual. En la PC de Pablo y en Railway sí cargan.
- Sigue: (1) piloto con los 6 auditores de la confeccionista piloto cuando NEX.IA esté en línea con datos reales (P-123); (2) app Android para seguimiento con el celular bloqueado (P-124); (3) pedido de Pablo del 01/01: tener como opción los últimos cambios tributarios — tasa especial del IGV para restaurantes y hoteles MYPE (Ley 32219: 8 % en 2026, 12 % en 2027, más IPM) y la nueva división IGV/IPM de la Ley 32387; revisar también el D. Leg. 1714 (percepciones); (4) validación en el PDT PLAME, PLE y PVS cuando estén instalados.

## 2027-01-01 · Cambios tributarios del IGV como opción (D-271)

- Hecho: tasa especial del IGV de la MYPE de restaurantes, hoteles y alojamientos (10.5 % en 2026, 15 % desde hoy) como opción de la empresa, elegible por venta y marcable en la compra; IPM por año de la Ley 32387 y consulta de la composición del día; cada venta y compra guarda su tasa y el XML la declara; migración 0124, DDL v1.32; pruebas nuevas en tasas, datos de la empresa, ventas, compras y emisión electrónica.
- Revisado sin cambio: código de producto SUNAT (NEX.IA no lo envía) y D. Leg. 1714 (percepción en importación).
- Sigue: confirmar el alcance de la tasa especial (P-125); actualizar el manual de Ventas con la opción; validación en el PDT PLAME, PLE y PVS cuando estén instalados.
