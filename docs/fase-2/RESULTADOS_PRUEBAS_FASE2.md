# Resultados de pruebas · Fase 2

Ejecución real del 2026-11-25 14:59:43 en PostgreSQL 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1). Se reproducen con los comandos de `MANUAL_INSTALACION.md` §5 (diseño: `pruebas_ddl_v10.py`). El detalle de cada prueba va completo, sin recortar.

## Resumen

| Suite | Qué prueba | Resultado |
|---|---|---|
| Backend `backend/tests` (pytest) | Unitarias, de módulo (Alembic 0001 + 0002 = DDL v0.10) e integración por endpoint contra una base creada con Alembic | 171 de 171 pasan |
| DDL v0.10 `pruebas_ddl_v10.py` | Regresión T01–T122 y motor de plantillas de la observación 382 (T123–T128), como `nexia_app`, con sesiones concurrentes | 127 de 127 pasan (35.2 s) |
| DDL v0.9, v0.8, v0.7 y v0.6 | Las suites ya verificadas, sobre su propio DDL, sin cambios | 121/121, 119/119, 117/117 y 105/105 |
| Caso integral `caso_integral_v10.py` | 26 pasos hilo → FOB; los 21 asientos los genera el motor de plantillas desde los hechos de cada evento y se comparan automáticamente con el oráculo contable; conciliación por objeto, fuente y cuenta en cada paso; oráculo de cifras independiente | 0 diferencias con el oráculo contable; conciliación sin diferencias; oráculo de cifras coincide |
| Caso integral `caso_integral_v09.py` (regresión) | El mismo circuito con asientos escritos, sobre el DDL v0.9 | Sin diferencias |
| Interfaz | Compilación de producción y prueba funcional `frontend/pruebas_funcionales/recorrido.py` con Chrome sin interfaz | Compila; 24 pantallas sin error; alta de rol, rechazo de permiso sensible, documento por plantilla con su asiento y diferencia de cambio desde la pantalla |

## R4, su verificación, su cierre, 385–386 y el motor de plantillas 382 (T97–T128, detalle completo)

| Prueba | Obs. | Descripción | Resultado | Detalle |
|---|---|---|---|---|
| T97 | 368 | Credenciales nulas, vacías o con hash vacío nunca autentican | PASA | 9 combinaciones nulas o inválidas rechazadas (NX004); la credencial válida abre sesión |
| T98 | 367 | La aplicación no escribe roles, permisos, asignaciones, licencias ni periodos de forma directa | PASA | 7 escrituras directas rechazadas por privilegio |
| T99 | 367 | Roles por función: permiso, sin autoasignación ni autoampliación, aprobación para lo sensible | PASA | sin permiso rechazado: NX011; ampliar su propio rol rechazado: NX012; asignarse un rol rechazado: NX012; permiso sensible sin aprobación rechazado: NX035; con aprobación de U3 pasa; asignar rol con permiso sensible sin aprobación rechazado: NX035; con aprobación pasa; 3 cambios auditados |
| T100 | 367 | Configuración sensible solo con su permiso; periodo cerrado se reabre solo con aprobación | PASA | rechazado: NX011; rechazado: NX011; rechazado: NX011; rechazado: NX011; rechazado: NX035; con aprobación de U3 el periodo se reabre |
| T101 | 367, 276 | Dos administradores asignan a la vez roles incompatibles al mismo usuario: una asignación se rechaza | PASA | una asignación pasa; la otra NX010 (la verificación se serializa por empresa) |
| T102 | 370 | Efectos obligatorios íntegros: evento del tipo declarado, efectos ligados al documento, kárdex y libro iguales a contabilidad | PASA | evento de otro tipo rechazado: NX120; kárdex sin evento rechazado: NX121; kárdex 100 vs 241101 90 rechazado: NX122; libro 7 vs 231201 8 rechazado: NX122; íntegro: confirma |
| T103 | 371 | Una sola regla de obligación contable: el histórico confirmado después de activar exige asiento con fecha ≥ corte | PASA | sin asiento rechazado: NX120 (la confirmación usa la misma regla que el asiento); asiento del 25/10 rechazado: NX111; asiento del 02/11 confirma; regla: exigible, fecha mínima 2026-11-01 |
| T104 | 377, 371 | Contabilidad suspendida: ninguna escritura contable, y la confirmación deja de exigir asiento (misma regla) | PASA | rechazado: NX130; rechazado: NX130; rechazado: NX130; rechazado: NX130; rechazado: NX130; el documento con efecto asiento confirma sin asiento porque la regla única lo declara no exigible |
| T105 | 377 | Suspensión concurrente con un registro contable: el registro espera y se rechaza; en el orden inverso la suspensión espera | PASA | suspensión primero → el registro espera la fila de licencia y se rechaza (NX130), 0 asientos; registro primero → la suspensión espera y llega después, 1 asiento |
| T106 | fase 2 (autorización contable) | Registrar a mano y extornar exigen su permiso, por función o por INSERT directo | PASA | usuario de consulta: registrar rechazado: NX011; INSERT directo rechazado: NX011; extornar rechazado: NX011; con permiso registra |
| T107 | 370, 374 | Integridad respecto del documento fuente: línea omitida en todos los subsistemas, importes concordantes entre sí pero distintos del documento, efectos sin línea; rechazo al commit sin efectos persistidos | PASA | dos líneas declaradas, la segunda omitida en kárdex, costo y contabilidad: rechazado: NX120 al commit, 0 filas y documento en borrador; kárdex 90 y 241101 90 concuerdan, el documento declara 100: rechazado: NX122 al commit, 0 filas y documento en borrador; cantidad 9 en kárdex, el documento declara 10: rechazado: NX122 al commit, 0 filas y documento en borrador; libro de costos 5 y 231201 5 concuerdan, el documento declara 7: rechazado: NX122 al commit, 0 filas y documento en borrador; contabiliza 107, el documento declara 120: rechazado: NX122 al commit, 0 filas y documento en borrador; kárdex con concepto no declarado rechazado: NX123 (al registrar); costo con concepto no declarado rechazado: NX123; documento íntegro confirma (3 líneas, kárdex, costo, asiento, transición); línea nueva tras confirmar rechazado: NX124; cambiar línea rechazado: permission denied; borrar línea rechazado: permission denied |
| T108 | 370 | Concurrencia: una línea declarada mientras otra sesión confirma. Línea primero: la confirmación espera y se rechaza; confirmación primero: la línea espera y se rechaza | PASA | línea primero → la confirmación espera el bloqueo del documento y al commit encuentra la línea 2 sin efecto (NX120); documento en borrador con 2 líneas. Confirmación primero → la línea espera y relee el documento ya confirmado (NX124); documento confirmado con 1 línea |
| T109 | 371 | Regla contable: frontera exacta del corte, histórico confirmado antes y después de activar, asiento antes de la confirmación, activación con confirmados sin asiento | PASA | activar con corte 01/11 habiendo un confirmado del 05/11 sin asiento rechazado: NX028; con vigencia desde 01/11 y corte 06/11 activa. Confirmados antes de activar (15/10 y 05/11): anterior al corte y en saldos iniciales, no exigibles. Fecha = corte (06/11): exigible, sin fecha mínima; sin asiento rechazado: NX120. Corte − 1 (05/11) confirmado después: exigible con fecha mínima 06/11; asiento automático del 05/11 rechazado: NX111; asiento automático del 06/11 registrado ANTES de confirmar pasa y confirma. Asiento automático para el del 15/10 (saldos iniciales) rechazado: NX111. Asiento manual del 06/11 para otro histórico confirma |
| T110 | 371 | Confirmación concurrente con la activación de Contabilidad: en ambos órdenes la obligación no cambia entre la verificación y el commit | PASA | confirmación primero (sin Contabilidad, no exigible) → la activación espera la llave y se rechaza (NX028): no queda un confirmado exigible sin asiento. Activación primero → la confirmación espera, ve la licencia activa y exige el asiento (NX120); documento en borrador |
| T111 | 377 | Contabilidad suspendida: matriz INSERT/UPDATE/DELETE de cabeceras, líneas, plan, cuentas por rubro, plantillas y periodos, y funciones de registro, contabilización, extorno, cierre, creación y reapertura; control positivo con Contabilidad activa | PASA | 30 escrituras: con Contabilidad activa 22 pasan y 8 no tienen privilegio; suspendida, 22 se rechazan por NX130 (todas las que pasaban) y 8 por privilegio; ninguna pasa. Contabilizar un borrador por UPDATE directo sin el permiso de registrar, con Contabilidad activa: rechazado: NX011. Detalle: asiento INSERT: activa pasa, suspendida NX130; asiento UPDATE glosa del borrador: activa pasa, suspendida NX130; asiento UPDATE contabilizar el borrador: activa pasa, suspendida NX130; asiento DELETE del borrador: activa pasa, suspendida NX130; asiento_linea INSERT: activa pasa, suspendida NX130; asiento_linea UPDATE: activa pasa, suspendida NX130; asiento_linea DELETE: activa pasa, suspendida NX130; cuenta INSERT: activa pasa, suspendida NX130; cuenta UPDATE: activa pasa, suspendida NX130; cuenta DELETE: activa privilegio, suspendida privilegio; rubro_cuenta INSERT: activa pasa, suspendida NX130; rubro_cuenta UPDATE: activa pasa, suspendida NX130; rubro_cuenta DELETE: activa privilegio, suspendida privilegio; plantilla_asiento INSERT: activa pasa, suspendida NX130; plantilla_asiento UPDATE: activa pasa, suspendida NX130; plantilla_asiento DELETE: activa privilegio, suspendida privilegio; plantilla_version INSERT: activa pasa, suspendida NX130; plantilla_version UPDATE: activa pasa, suspendida NX130; plantilla_version DELETE: activa privilegio, suspendida privilegio; plantilla_linea INSERT: activa pasa, suspendida NX130; plantilla_linea UPDATE: activa pasa, suspendida NX130; plantilla_linea DELETE: activa privilegio, suspendida privilegio; periodo_contable INSERT: activa privilegio, suspendida privilegio; periodo_contable UPDATE: activa privilegio, suspendida privilegio; periodo_contable DELETE: activa privilegio, suspendida privilegio; función asiento_registrar: activa pasa, suspendida NX130; función asiento_extornar: activa pasa, suspendida NX130; función periodo_cerrar: activa pasa, suspendida NX130; función periodo_crear: activa pasa, suspendida NX130; función periodo_reabrir: activa pasa, suspendida NX130 |
| T112 | 376 | Idempotencia concurrente: la misma clave en dos sesiones devuelve el mismo efecto; con otro contenido, NX042 y no una violación de unicidad | PASA | asiento: la segunda sesión llega mientras la primera no confirma, su lectura no la ve, el INSERT espera y devuelve el mismo asiento; con otra glosa NX042 (no 23505). Costo: igual (mismo id; con otro importe NX042). 1 asiento y 1 operación por clave |
| T113 | 375 | Dos ingresos concurrentes con fechas distintas: el de fecha anterior espera al bloqueo del ámbito y se rechaza por cronología | PASA | mismo lote (identificación específica): el ingreso del 15/11 espera al del 20/11, ve el movimiento posterior y se rechaza (NX094); promedio: otro lote del mismo ítem también (el ámbito es el ítem) |
| T114 | 373 | Huella canónica: dos contenidos distintos que concat_ws confundía (nulos en otra posición) ya no se toman por un reintento | PASA | concat_ws: origen y destino intercambiados daban la misma huella; _huella las distingue. Misma clave con origen en lugar de destino rechazado: NX042; el reintento idéntico con 3.000 y 30.00 (otra escala) devuelve el mismo movimiento |
| T115 | 372 | La aplicación no inserta auditoría directamente; los triggers siguen auditando con el usuario real | PASA | INSERT directo rechazado: permission denied; has_table_privilege(INSERT) = falso; un cambio de tercero deja 1 registro con el usuario real |
| T116 | 369 | La duración de la sesión está acotada por política (1 a 12 horas) | PASA | 13, 0, −1, nulo y 100000 horas, y 24 por la vía predeterminada: rechazados (NX009); 12 horas abre sesión de 12.00 h |
| T117 | 368 | Credenciales nulas por todas las vías de sesión: ninguna crea sesión ni fija contexto | PASA | 17 intentos nulos, vacíos o con token inválido rechazados (sesion_abrir, predeterminada, cambiar empresa, listar empresas, set_contexto); sesiones antes 13, después 13; contexto vacío |
| T118 | 367 | Privilegios efectivos: matriz completa tabla × operación, sin herencia de roles ni concesiones a PUBLIC; sin autoaprobación ni ampliación indirecta del propio rol | PASA | 19 tablas × 4 operaciones: 0 privilegios de escritura (has_table_privilege), 0 por columna; nexia_app no es miembro de ningún rol, sin superusuario, BYPASSRLS ni CREATEROLE; 0 concesiones a PUBLIC. 24 escrituras ejecutadas (8 tablas × INSERT/UPDATE/DELETE) rechazadas por privilegio. Usar su propia aprobación rechazado: NX035; otorgar a otro rol que él tiene (autorizador) rechazado: NX012; asignarse otro rol (operador) rechazado: NX012. El modelo no tiene roles anidados: un permiso solo llega por rol_permiso del rol asignado |
| T119 | 383 | Líneas económicas: cantidad e importe obligatorios según la forma de valorizar; cero válido frente a no informado; material del cliente sin capitalizar; diferencias y rollback completo | PASA | kárdex sin cantidad: rechazado al declarar (CHECK de documento_linea); declarada sin importe (no informado): rechazado al declarar (CHECK de documento_linea); motor con importe: rechazado al declarar (CHECK de documento_linea); costo sin importe ni motor (sin_valor): rechazado al declarar (CHECK de documento_linea); costo declarado sin importe: rechazado al declarar (CHECK de documento_linea); asiento calculado por el motor: rechazado al declarar (CHECK de documento_linea); asiento con importe cero: rechazado al declarar (CHECK de documento_linea); línea declarada con importe 0 y kárdex 4 (cero informado ≠ otro valor): rechazado: NX122; 0 filas, borrador; línea declarada con importe 0 y kárdex 0 (muestra sin costo): confirma; material del cliente declarado como valorizado, aun con importe 0: rechazado: NX126; 0 filas, borrador; lote propio declarado sin valor (escaparía de la valorización): rechazado: NX126; 0 filas, borrador; ingreso propio dejado al motor (un ingreso debe declarar su valor): rechazado: NX126; 0 filas, borrador; material del cliente sin valor: confirma con kárdex 0, existencia valorizada en 0 y ningún asiento; salida al motor: declara 4 kg y el kárdex mueve 3: rechazado: NX122; 0 filas, borrador; salida al motor de 4 kg: confirma con el valor calculado por el motor (40.00); acumulación de un servicio dejada al motor (su importe lo fija el documento): rechazado: NX126; 0 filas, borrador |
| T120 | 384 | Fuente económica autorizada: función, permiso, módulo dueño y habilitado, fuente del módulo, sin escrituras directas, sin duplicados ni suplantación, aislamiento y concurrencia | PASA | usuario con permiso de confirmar, módulo dueño y fuente propia: declara; queda registrado con su usuario y la fuente; usuario sin el permiso de confirmar: rechazado: NX011; módulo que no es dueño (contabilidad declara en un documento de almacenes): rechazado: NX125; módulo dueño con una fuente de otro módulo: rechazado: NX125; documento de otra empresa: rechazado: NX127; efecto que el tipo no declara: rechazado: NX125; INSERT directo: rechazado por privilegio; UPDATE directo: rechazado por privilegio; DELETE directo: rechazado por privilegio; la misma operación fuente en otro documento: rechazado: NX129 (v0.9: la operación es de otro documento); la misma línea declarada dos veces: rechazado: NX128; costo acumulado con una fuente distinta de la declarada: rechazado: NX128 al commit, 0 filas; módulo dueño suspendido (Contabilidad): rechazado: NX125; la misma operación fuente declarada a la vez en dos líneas: la segunda espera al índice único y se rechaza (NX128); una sola línea; declaración por función mientras otra sesión confirma: línea primero → la confirmación espera y se rechaza (NX120); confirmación primero → la declaración espera y se rechaza (NX124) |
| T121 | 385 | Fuente económica auténtica: registrada por el módulo dueño con su rol, existente, de la empresa y del documento, única, inmutable, con id de la base, usuario y auditoría; concurrencia | PASA | UUID inventado como fuente: rechazado: NX129; la aplicación inserta una fuente directamente: rechazado por privilegio; el rol de Compras registra una operación de Almacenes: rechazado: NX129; Contabilidad registra una operación sobre un documento de Almacenes: rechazado: NX129; registro inexistente en la tabla del módulo: rechazado: NX129; usuario sin permiso pide al módulo registrar: rechazado: NX011; el módulo intenta imponer el identificador: la base genera otro; la fuente queda con el usuario real, el módulo y el tipo; cada registro deja su fila de auditoría; el mismo registro del módulo dos veces: rechazado: NX128; UPDATE de una fuente: rechazado por privilegio; DELETE de una fuente: rechazado por privilegio; fuente registrada para otro documento: rechazado: NX129; fuente existente con otro tipo declarado: rechazado: NX129; la fuente de EA es invisible desde EB (RLS); EB no puede referenciarla; operación fuente para un documento ya confirmado: rechazado: NX124; el mismo registro del módulo a la vez en dos sesiones: la segunda espera al índice único y se rechaza (NX128); una sola fuente; Contabilidad: fuente de asiento manual para un documento que no es AS: rechazado: NX129; Contabilidad: usuario sin permiso de registrar asientos: rechazado: NX011; Contabilidad: la misma fuente dos veces: rechazado: NX128; Contabilidad: el asiento manual registra su fuente contabilidad.asiento_manual con su rol |
| T122 | 386 | Fuente de costos: mismo UUID con otro tipo de fuente se rechaza al commit con rollback completo; comparación conjunta y segura frente a NULL | PASA | comparación de fila: otro tipo → distinta; NULL frente a tipo → distinta; mismo tipo e id → igual; la línea declara la fuente compra:<id> y la acumulación registra conformidad:<el mismo id>: rechazado: NX128 al commit; rollback completo: 0 filas nuevas en documento, fuente, líneas, operación y movimientos de costo, kárdex, lote, asiento y líneas del asiento, transición; existencias (cantidad y costo) sin cambio; mismo tipo y mismo id: confirma |
| T123 | 382 | Cuenta contable del objeto: asignación, reclasificación solo con evento, cuenta válida, idempotencia, inmutabilidad, sin escritura directa, aislamiento | PASA | rechazado: NX136; rechazado: NX135; rechazado: NX134; rechazado: 42501; rechazado: 42501; dueño: NX133; reclasificación con evento: 2 filas (anterior 231101); la empresa B ve 0 |
| T124 | 382 | asiento_proyectar: sin plantilla o sin hechos no hay asiento; con datos del evento genera un asiento cuadrado con anexo y centro de costo; idempotente | PASA | sin plantilla: NULL; sin hechos: NULL; con datos: [('633301', '118.50', '0.00', None, 'COS'), ('421201', '0.00', '118.50', 'tercero', None)] (contabilizado/automatico/true); segunda proyección: el mismo asiento; asientos del evento: 1 |
| T125 | 382 | La cuenta del objeto es la vigente cuando ocurrió cada hecho: acumulación antes y después de reclasificar en el mismo evento | PASA | líneas [('231101', '100.00', '0.00'), ('231102', '30.00', '0.00'), ('713101', '0.00', '130.00'), ('231102', '100.00', '0.00'), ('231101', '0.00', '100.00')]; la acumulación previa va a 231101 y la posterior a 231102; el saldo reclasificado (100) pasa de 231101 a 231102; conciliación del objeto sin diferencias |
| T126 | 382, 205 | DSL cerrado: combinaciones inválidas de hecho, cuenta e importe se rechazan; una regla sin cuenta resoluble detiene la proyección sin asiento | PASA | 7 combinaciones inválidas rechazadas por CHECK; centro de costo sin cuenta de destino: rechazado: NX141 y 0 asientos |
| T127 | 382, 213–215 | ME: reexpresión de cuentas monetarias por documento a TC compra/venta; cancelación del documento del voucher a su valor reexpresado, parcial proporcional; sin documento o por más de lo pendiente se rechaza | PASA | PEN: rechazado: NX140; reexpresión al 10/11 (compra 3.75 / venta 3.76): [('121201', '5.00', '0.00', 'A'), ('421201', '0.00', '0.60', 'P'), ('676101', '0.60', '0.00', None), ('776101', '0.00', '5.00', None)]; cobro de 50 que señala B: [('104101', '195.00', '0.00', '50.00', None), ('121201', '0.00', '190.00', '50.00', 'B'), ('776101', '0.00', '5.00', 'None', None)]; cobro parcial de 40 que señala A (reexpresado): [('104101', '156.00', '0.00', '40.00', None), ('121201', '0.00', '150.00', '40.00', 'A'), ('776101', '0.00', '6.00', 'None', None)]; 70 más de A (quedan 60): rechazado: NX139; sin documento: rechazado: NX142; 702111 monetaria: rechazado (solo activo y pasivo) |
| T128 | 382, 182 | Otra empresa no proyecta ni ve los eventos, asientos y cuentas de objeto de la primera | PASA | empresa B sobre el evento de A: rechazado: NX137; filas de A visibles para B: 0 |

## Regresión de diseño T01–T96

| Prueba | Obs. | Resultado |
|---|---|---|
| T01 | 182, 183 | PASA |
| T02 | 183, 271 | PASA |
| T03 | 184, 272 | PASA |
| T04 | 256 (I11), 182 | PASA |
| T05 | 146, 200 | PASA |
| T06 | 154, 186 | PASA |
| T07 | 186 | PASA |
| T08 | 185, 257 (I12) | PASA |
| T10 | 142, 248, 252 (I7) | PASA |
| T11 | 252 (I7) | PASA |
| T12 | 141, 253 (I8) | PASA |
| T13 | I1, 158 | PASA |
| T14 | 259 (I14) | PASA |
| T15 | 153 | PASA |
| T16 | 160 | PASA |
| T17 | 258 (I13) | PASA |
| T18 | 160, 80 | PASA |
| T19 | 149, 255 (I10) | PASA |
| T20 | 149, I8 | PASA |
| T21 | 151, 152, 153 | PASA |
| T22 | I3, I4, 249 | PASA |
| T23 | 163, 164, 250 (I5) | PASA |
| T24 | 165, 166 | PASA |
| T25 | 167 | PASA |
| T26 | 162, 170 | PASA |
| T27 | 171, 254 (I9) | PASA |
| T28 | 171, I9 | PASA |
| T29 | 172 | PASA |
| T30 | 161, 169 | PASA |
| T31 | 179, 180, 181 | PASA |
| T32 | 175, 176, 177 | PASA |
| T33 | 128, 189, 190, 191 | PASA |
| T34 | 192, 194 | PASA |
| T35 | 193 | PASA |
| T36 | 198, 199, 200, 209, 210, 212 | PASA |
| T37 | 211, 217 | PASA |
| T38 | 206 | PASA |
| T39 | 216, 61 | PASA |
| T40 | 218, 219, 220 | PASA |
| T41 | 220 | PASA |
| T42 | 202, 203, 205, 207, 268 | PASA |
| T43 | 208 | PASA |
| T44 | 262, 371 | PASA |
| T45 | 263, 35 | PASA |
| T46 | 245, 260, 261 | PASA |
| T47 | 187, 188 | PASA |
| T48 | 141, 243 (I8) | PASA |
| T49 | 169, 243 | PASA |
| T50 | 152 | PASA |
| T51 | 128 | PASA |
| T52 | 213, 214, 215 | PASA |
| T53 | 269 | PASA |
| T54 | 160 | PASA |
| T55 | 174, 103 | PASA |
| T56 | 196, 197 | PASA |
| T57 | 271 | PASA |
| T58 | 272 | PASA |
| T59 | 285 | PASA |
| T60 | 273 | PASA |
| T61 | 274, 275, 363 | PASA |
| T62 | 277 | PASA |
| T63 | 278 | PASA |
| T64 | 279 | PASA |
| T65 | 282 | PASA |
| T66 | 283 | PASA |
| T67 | 289, 317 | PASA |
| T68 | 299 | PASA |
| T69 | 293 | PASA |
| T70 | 294, 296, 297 | PASA |
| T71 | 316, 210 | PASA |
| T72 | 318 | PASA |
| T73 | 303 | PASA |
| T74 | 304 | PASA |
| T75 | 306 | PASA |
| T76 | 288 | PASA |
| T77 | 276 | PASA |
| T78 | 308 | PASA |
| T79 | 309 | PASA |
| T80 | 311 | PASA |
| T81 | 312, 313, 162 | PASA |
| T82 | 315 | PASA |
| T83 | 319 | PASA |
| T84 | 300, 314 | PASA |
| T85 | 307 | PASA |
| T86 | 291, 292 | PASA |
| T87 | 344, D-048 | PASA |
| T88 | 310, I13 | PASA |
| T89 | 290 | PASA |
| T90 | 287 | PASA |
| T91 | 285, I11 | PASA |
| T92 | 286 | PASA |
| T93 | 295 | PASA |
| T94 | 298 | PASA |
| T95 | 301 | PASA |
| T96 | 305 | PASA |

Adaptaciones justificadas: T07, T40, T45, T56 y T64 (v0.6, permisos de 367); T69, T102 y T103 declaran líneas económicas (v0.7, 370 y 374); T44 prueba la frontera del corte bajo la regla única (v0.7, 371); declaración por función, fuente de T102, UPDATE de T107 y Almacenes en la semilla (v0.8, 384); fuentes registradas por el módulo, T120 y texto de T61 (v0.9, 385). La v0.10 no adapta ninguna prueba anterior: agrega T123–T128. Detalle en `RESPUESTA_VERIFICACION_R4.md`, `RESPUESTA_CIERRE_DEFINITIVO_R4.md` y `RESPUESTA_OBSERVACIONES_385_386.md`.

## Backend: pruebas por archivo

| Archivo | Prueba | Resultado |
|---|---|---|
| `integration/test_get_auth_empresas.py` | test_lista_las_empresas_del_usuario_y_marca_la_actual | PASA |
| `integration/test_get_auth_empresas.py` | test_no_lista_empresas_ajenas | PASA |
| `integration/test_get_auth_empresas.py` | test_sin_token_responde_401 | PASA |
| `integration/test_get_auth_sesion.py` | test_sesion_devuelve_usuario_empresa_menu_y_permisos | PASA |
| `integration/test_get_auth_sesion.py` | test_sesion_menu_refleja_modulo_suspendido | PASA |
| `integration/test_get_auth_sesion.py` | test_sesion_sin_token_responde_401 | PASA |
| `integration/test_get_auth_sesion.py` | test_sesion_con_token_mal_formado_responde_401 | PASA |
| `integration/test_get_auth_sesion.py` | test_sesion_de_usuario_que_perdio_el_acceso_responde_401 | PASA |
| `integration/test_get_contabilidad_balance.py` | test_balance_de_comprobacion_acumula_saldos_por_periodo | PASA |
| `integration/test_get_contabilidad_balance.py` | test_balance_por_nivel_dos | PASA |
| `integration/test_get_contabilidad_balance.py` | test_balance_no_incluye_otra_empresa | PASA |
| `integration/test_get_contabilidad_balance.py` | test_periodo_mal_formado_responde_422 | PASA |
| `integration/test_get_contabilidad_diario.py` | test_diario_del_periodo_en_orden_de_fecha_y_linea | PASA |
| `integration/test_get_contabilidad_diario.py` | test_el_asiento_extornado_y_su_extorno_aparecen | PASA |
| `integration/test_get_contabilidad_diario.py` | test_no_muestra_asientos_de_otra_empresa | PASA |
| `integration/test_get_contabilidad_diario.py` | test_falta_el_periodo_responde_422 | PASA |
| `integration/test_get_contabilidad_diario.py` | test_token_invalido_responde_401 | PASA |
| `integration/test_get_contabilidad_mayor.py` | test_mayor_con_saldo_inicial_y_movimientos_del_periodo | PASA |
| `integration/test_get_contabilidad_mayor.py` | test_mayor_de_una_cuenta_agrupadora_suma_sus_subcuentas | PASA |
| `integration/test_get_contabilidad_mayor.py` | test_no_incluye_otra_empresa | PASA |
| `integration/test_get_contabilidad_mayor.py` | test_cuenta_con_inyeccion_sql_responde_422 | PASA |
| `integration/test_get_contabilidad_mayor.py` | test_sin_token_responde_401 | PASA |
| `integration/test_get_contabilidad_plantilla.py` | test_detalle_con_sus_reglas | PASA |
| `integration/test_get_contabilidad_plantilla.py` | test_plantilla_de_otra_empresa_responde_404 | PASA |
| `integration/test_get_contabilidad_plantilla.py` | test_inexistente_responde_404 | PASA |
| `integration/test_get_contabilidad_plantilla.py` | test_identificador_mal_formado_responde_422 | PASA |
| `integration/test_get_contabilidad_plantilla.py` | test_token_invalido_responde_401 | PASA |
| `integration/test_get_contabilidad_plantillas.py` | test_lista_las_plantillas_iniciales_de_la_empresa | PASA |
| `integration/test_get_contabilidad_plantillas.py` | test_cada_empresa_ve_solo_sus_plantillas | PASA |
| `integration/test_get_contabilidad_plantillas.py` | test_sin_token_responde_401 | PASA |
| `integration/test_get_seguridad_permisos.py` | test_catalogo_completo_de_permisos_con_su_sensibilidad | PASA |
| `integration/test_get_seguridad_permisos.py` | test_sin_token_responde_401 | PASA |
| `integration/test_get_seguridad_roles.py` | test_lista_los_roles_de_la_empresa_con_permisos_y_usuarios | PASA |
| `integration/test_get_seguridad_roles.py` | test_no_muestra_roles_de_otra_empresa | PASA |
| `integration/test_get_seguridad_roles.py` | test_sin_token_responde_401 | PASA |
| `integration/test_get_seguridad_usuarios.py` | test_lista_los_usuarios_de_la_empresa_con_sus_roles | PASA |
| `integration/test_get_seguridad_usuarios.py` | test_no_lista_usuarios_de_otra_empresa | PASA |
| `integration/test_get_seguridad_usuarios.py` | test_sin_token_responde_401 | PASA |
| `integration/test_get_tercero.py` | test_ver_tercero_propio | PASA |
| `integration/test_get_tercero.py` | test_tercero_de_otra_empresa_no_existe_para_la_sesion | PASA |
| `integration/test_get_tercero.py` | test_id_que_no_es_uuid_responde_422 | PASA |
| `integration/test_get_terceros.py` | test_lista_solo_los_terceros_de_la_empresa_de_la_sesion | PASA |
| `integration/test_get_terceros.py` | test_busca_por_nombre_o_documento | PASA |
| `integration/test_get_terceros.py` | test_limite_fuera_de_rango_responde_422 | PASA |
| `integration/test_get_terceros.py` | test_busqueda_con_comodines_sql_no_rompe | PASA |
| `integration/test_post_auth_empresa.py` | test_cambiar_a_otra_empresa_del_usuario | PASA |
| `integration/test_post_auth_empresa.py` | test_cambiar_a_empresa_ajena_responde_403 | PASA |
| `integration/test_post_auth_empresa.py` | test_cambiar_empresa_sin_token_responde_401 | PASA |
| `integration/test_post_auth_empresa.py` | test_cambiar_empresa_con_token_inexistente_responde_401 | PASA |
| `integration/test_post_auth_empresa.py` | test_cambiar_empresa_ruc_mal_formado_responde_422 | PASA |
| `integration/test_post_auth_login.py` | test_login_correcto_devuelve_token_y_empresas | PASA |
| `integration/test_post_auth_login.py` | test_login_clave_errada_responde_401 | PASA |
| `integration/test_post_auth_login.py` | test_login_correo_inexistente_responde_401 | PASA |
| `integration/test_post_auth_login.py` | test_login_usuario_inactivo_responde_401 | PASA |
| `integration/test_post_auth_login.py` | test_login_sin_clave_responde_422 | PASA |
| `integration/test_post_auth_login.py` | test_login_clave_nula_responde_422 | PASA |
| `integration/test_post_auth_login.py` | test_login_propiedad_extra_responde_422 | PASA |
| `integration/test_post_auth_login.py` | test_login_clave_corta_responde_422 | PASA |
| `integration/test_post_auth_login.py` | test_login_inyeccion_sql_en_correo_no_autentica | PASA |
| `integration/test_post_auth_login.py` | test_login_limita_intentos_por_minuto | PASA |
| `integration/test_post_auth_logout.py` | test_logout_revoca_el_token | PASA |
| `integration/test_post_auth_logout.py` | test_logout_sin_token_responde_401 | PASA |
| `integration/test_post_contabilidad_asiento_extorno.py` | test_extorno_invierte_lineas_y_marca_el_original | PASA |
| `integration/test_post_contabilidad_asiento_extorno.py` | test_segundo_extorno_responde_409 | PASA |
| `integration/test_post_contabilidad_asiento_extorno.py` | test_extornar_sin_permiso_responde_403 | PASA |
| `integration/test_post_contabilidad_asiento_extorno.py` | test_extornar_asiento_de_otra_empresa_no_lo_toca | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_registra_contabiliza_y_confirma_su_documento | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_la_linea_economica_nace_de_la_operacion_fuente_de_contabilidad | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_descuadrado_responde_409_y_no_deja_rastro | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_cuenta_agrupadora_no_recibe_movimiento | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_cuenta_que_pide_anexo_sin_anexo_responde_409 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_periodo_cerrado_responde_409 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_usuario_sin_permiso_de_registro_responde_403 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_contabilidad_suspendida_no_admite_asientos | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_clave_de_idempotencia_repetida_devuelve_el_mismo_asiento | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_linea_con_cargo_y_abono_responde_422 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_una_sola_linea_responde_422 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_importe_con_tres_decimales_responde_422 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_dos_registros_simultaneos_numeran_sin_duplicar | PASA |
| `integration/test_post_contabilidad_cuentas.py` | test_crear_cuenta_con_padre_registrado | PASA |
| `integration/test_post_contabilidad_cuentas.py` | test_cuenta_que_pide_anexo_y_centro_de_costo | PASA |
| `integration/test_post_contabilidad_cuentas.py` | test_cuenta_duplicada_responde_409 | PASA |
| `integration/test_post_contabilidad_cuentas.py` | test_cuenta_sin_padre_registrado_responde_422 | PASA |
| `integration/test_post_contabilidad_cuentas.py` | test_codigo_con_letras_responde_422 | PASA |
| `integration/test_post_contabilidad_cuentas.py` | test_propiedad_extra_responde_422 | PASA |
| `integration/test_post_contabilidad_cuentas.py` | test_sin_token_responde_401 | PASA |
| `integration/test_post_contabilidad_cuentas.py` | test_usuario_sin_permiso_del_plan_responde_403_y_no_persiste | PASA |
| `integration/test_post_contabilidad_cuentas.py` | test_la_cuenta_queda_en_la_empresa_de_la_sesion | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_registra_confirma_y_genera_el_asiento_con_la_plantilla | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_misma_clave_de_idempotencia_devuelve_el_mismo_asiento | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_reexpresion_de_cuentas_monetarias_a_tc_de_compra | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_datos_que_no_generan_asiento_responden_409_sin_dejar_documento | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_reexpresion_sin_tc_de_venta_responde_409 | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_tipo_de_evento_sin_plantilla_responde_404 | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_sin_permiso_de_registrar_asientos_responde_403 | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_tercero_de_otra_empresa_se_rechaza | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_datos_invalidos_responden_422 | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_glosa_con_html_se_guarda_como_texto | PASA |
| `integration/test_post_contabilidad_documentos.py` | test_sin_token_responde_401 | PASA |
| `integration/test_post_contabilidad_periodo_cierre.py` | test_cerrar_periodo | PASA |
| `integration/test_post_contabilidad_periodo_cierre.py` | test_cerrar_sin_permiso_responde_403 | PASA |
| `integration/test_post_contabilidad_periodo_cierre.py` | test_cerrar_periodo_inexistente_responde_404 | PASA |
| `integration/test_post_contabilidad_periodo_cierre.py` | test_no_cierra_el_periodo_de_otra_empresa | PASA |
| `integration/test_post_contabilidad_periodos.py` | test_crear_periodo_lo_abre | PASA |
| `integration/test_post_contabilidad_periodos.py` | test_periodo_existente_responde_409_y_no_cambia | PASA |
| `integration/test_post_contabilidad_periodos.py` | test_mes_invalido_responde_422 | PASA |
| `integration/test_post_contabilidad_periodos.py` | test_falta_el_periodo_responde_422 | PASA |
| `integration/test_post_contabilidad_periodos.py` | test_sin_token_responde_401 | PASA |
| `integration/test_post_contabilidad_periodos.py` | test_usuario_sin_permiso_responde_403_y_no_persiste | PASA |
| `integration/test_post_contabilidad_periodos.py` | test_el_periodo_se_crea_solo_en_la_empresa_de_la_sesion | PASA |
| `integration/test_post_contabilidad_plantillas.py` | test_crea_y_publica_la_plantilla | PASA |
| `integration/test_post_contabilidad_plantillas.py` | test_tipo_de_evento_que_ya_tiene_plantilla_responde_409 | PASA |
| `integration/test_post_contabilidad_plantillas.py` | test_sin_permiso_de_plantillas_responde_403_y_no_crea_nada | PASA |
| `integration/test_post_contabilidad_plantillas.py` | test_regla_que_el_dsl_cerrado_no_admite_responde_422 | PASA |
| `integration/test_post_contabilidad_plantillas.py` | test_datos_invalidos_responden_422 | PASA |
| `integration/test_post_contabilidad_plantillas.py` | test_sin_token_responde_401 | PASA |
| `integration/test_post_seguridad_rol_permisos.py` | test_otorgar_un_permiso_a_un_rol_ajeno | PASA |
| `integration/test_post_seguridad_rol_permisos.py` | test_nadie_amplia_un_rol_que_tiene_asignado | PASA |
| `integration/test_post_seguridad_rol_permisos.py` | test_permiso_sensible_sin_aprobacion_responde_403 | PASA |
| `integration/test_post_seguridad_rol_permisos.py` | test_permiso_inexistente_responde_422 | PASA |
| `integration/test_post_seguridad_rol_permisos.py` | test_rol_de_otra_empresa_responde_404 | PASA |
| `integration/test_post_seguridad_rol_permisos.py` | test_identificador_de_rol_invalido_responde_422 | PASA |
| `integration/test_post_seguridad_rol_permisos.py` | test_usuario_sin_permiso_de_seguridad_responde_403 | PASA |
| `integration/test_post_seguridad_rol_permisos.py` | test_sin_token_responde_401 | PASA |
| `integration/test_post_seguridad_roles.py` | test_crear_rol_sin_permisos | PASA |
| `integration/test_post_seguridad_roles.py` | test_rol_duplicado_responde_409 | PASA |
| `integration/test_post_seguridad_roles.py` | test_codigo_con_mayusculas_o_tildes_responde_422 | PASA |
| `integration/test_post_seguridad_roles.py` | test_propiedad_extra_responde_422 | PASA |
| `integration/test_post_seguridad_roles.py` | test_usuario_sin_permiso_de_seguridad_responde_403_y_no_persiste | PASA |
| `integration/test_post_seguridad_roles.py` | test_sin_token_responde_401 | PASA |
| `integration/test_post_seguridad_roles.py` | test_el_rol_se_crea_en_la_empresa_de_la_sesion | PASA |
| `integration/test_post_seguridad_usuario_roles.py` | test_asignar_un_rol_sin_permisos_sensibles | PASA |
| `integration/test_post_seguridad_usuario_roles.py` | test_nadie_se_asigna_roles_a_si_mismo | PASA |
| `integration/test_post_seguridad_usuario_roles.py` | test_rol_con_permisos_sensibles_sin_aprobacion_responde_403 | PASA |
| `integration/test_post_seguridad_usuario_roles.py` | test_usuario_inexistente_responde_404 | PASA |
| `integration/test_post_seguridad_usuario_roles.py` | test_rol_de_otra_empresa_responde_404 | PASA |
| `integration/test_post_seguridad_usuario_roles.py` | test_rol_id_mal_formado_responde_422 | PASA |
| `integration/test_post_seguridad_usuario_roles.py` | test_usuario_sin_permiso_de_seguridad_responde_403 | PASA |
| `integration/test_post_seguridad_usuario_roles.py` | test_sin_token_responde_401 | PASA |
| `integration/test_post_terceros.py` | test_crear_tercero_persiste_en_la_empresa_de_la_sesion | PASA |
| `integration/test_post_terceros.py` | test_crear_tercero_duplicado_responde_409 | PASA |
| `integration/test_post_terceros.py` | test_el_mismo_documento_puede_existir_en_otra_empresa | PASA |
| `integration/test_post_terceros.py` | test_ruc_con_longitud_invalida_responde_422 | PASA |
| `integration/test_post_terceros.py` | test_tipo_de_documento_desconocido_responde_422 | PASA |
| `integration/test_post_terceros.py` | test_propiedad_extra_empresa_id_responde_422 | PASA |
| `integration/test_post_terceros.py` | test_texto_con_html_se_guarda_literal | PASA |
| `integration/test_post_terceros.py` | test_sin_token_responde_401 | PASA |
| `integration/test_post_terceros.py` | test_usuario_sin_permiso_de_maestros_responde_403_y_no_persiste | PASA |
| `integration/test_put_terceros.py` | test_actualizar_nombre_y_roles | PASA |
| `integration/test_put_terceros.py` | test_no_se_cambia_el_documento_de_identidad | PASA |
| `integration/test_put_terceros.py` | test_actualizar_tercero_de_otra_empresa_responde_404_y_no_lo_cambia | PASA |
| `modulos/test_migraciones_equivalencia.py` | test_ddl_de_la_migracion_es_el_ddl_aprobado | PASA |
| `modulos/test_migraciones_equivalencia.py` | test_base_migrada_equivale_a_base_creada_con_el_ddl | PASA |
| `modulos/test_respaldo_restauracion.py` | test_respaldo_y_restauracion_conservan_datos_objetos_y_seguridad | PASA |
| `unit/comun/test_errores.py` | test_credenciales_invalidas_es_401 | PASA |
| `unit/comun/test_errores.py` | test_falta_de_permiso_es_403 | PASA |
| `unit/comun/test_errores.py` | test_inexistente_es_404 | PASA |
| `unit/comun/test_errores.py` | test_regla_de_negocio_es_409 | PASA |
| `unit/comun/test_errores.py` | test_privilegio_y_rls_son_403 | PASA |
| `unit/comun/test_errores.py` | test_duplicado_es_409_y_error_desconocido_no_expone_detalle | PASA |
| `unit/comun/test_limite.py` | test_permite_hasta_el_maximo_y_luego_rechaza | PASA |
| `unit/comun/test_limite.py` | test_claves_distintas_no_se_afectan | PASA |
| `unit/comun/test_limite.py` | test_la_ventana_vence | PASA |
| `unit/contabilidad/test_esquemas.py` | test_linea_valida_con_cargo | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos0] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos1] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos2] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos3] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos4] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos5] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_asiento_exige_dos_lineas_y_glosa | PASA |
