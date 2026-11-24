# Resultados de pruebas · v0.5

Ejecución real, no simulada: 2026-11-23 22:51:53 · PostgreSQL 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1) on x86_64-pc-linux-gnu, compiled by gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, 64-bit · duración 11.8 s. Reemplaza a `RESULTADOS_PRUEBAS_v0.4.md` (historial).

Procedimiento: `pruebas_diseno/pruebas_ddl_v05.py` borra y crea la base aislada `nx05_pruebas`, ejecuta `DDL_FASE2_v0.5.sql` completo con `ON_ERROR_STOP`, habilita el ingreso de `nexia_app` con una clave de prueba (el DDL no trae contraseñas), siembra dos empresas (A: Enterprise; B: taller con solo Confección) con usuarios cuya clave se guarda con `crypt`, y corre cada prueba conectada como `nexia_app`: abre sesión con `sesion_abrir` y fija el contexto con el token al empezar cada transacción. Las aprobaciones las emite otro usuario en su propia conexión. Las pruebas concurrentes usan hilos con conexiones reales sincronizadas con una barrera.

## Ejecución del DDL

| Control | Resultado |
|---|---|
| DDL completo sobre base vacía de PostgreSQL 16 | Ejecuta sin errores |
| Objetos creados | 59 tablas, 41 triggers, 55 políticas RLS, 49 tablas con RLS forzada, 1 vista |
| Tablas con comentario de capa y módulo | 59 de 59 |

## Pruebas

**95 de 95 pasan.** Regresión T01–T56 (55, de v0.4, adaptadas a sesiones con token y aprobaciones); nuevas T57–T96 (40). Concurrentes con sesiones reales: 13 (T41, T48, T49, T50, T51, T71, T72, T73, T74, T75, T76, T77, T96). La suite se corrió tres veces seguidas con el mismo resultado.

| Prueba | Observaciones | Tipo | Qué verifica | Resultado | Detalle |
|---|---|---|---|---|---|
| T01 | 182, 183 | regresión | Sin contexto la aplicación no ve ni escribe filas | PASA | rechazado: row-level security |
| T02 | 183, 271 | regresión | Variables de sesión falsificadas (set_config, texto no UUID) no dan acceso | PASA | app.empresa_id falsificado con un UUID real y con texto: 0 filas |
| T03 | 184, 272 | regresión | No se abre sesión en una empresa ajena ni con clave errada | PASA | rechazado: NX001; rechazado: NX004 |
| T04 | 256 (I11), 182 | regresión | Usuario de A no ve datos de B ni escribe con empresa_id de B | PASA | rechazado: row-level security |
| T05 | 146, 200 | regresión | FK compuesta impide referenciar un almacén de otra empresa (aun como superusuario) | PASA | violación de FK compuesta |
| T06 | 154, 186 | regresión | Tipo de objeto de otra empresa no se ve ni se puede usar | PASA | NX050 y tipo invisible para A; 8 tipos globales visibles |
| T07 | 186 | regresión | La aplicación no crea tipos globales | PASA | rechazado: row-level security |
| T08 | 185, 257 (I12) | regresión | La aplicación no escribe directo en el libro de costos ni en existencias | PASA | rechazado: permission denied; rechazado: permission denied |
| T10 | 142, 248, 252 (I7) | regresión | Repetir la misma conformidad no genera un segundo efecto económico | PASA | misma operación; saldo 1,000 (no 2,000) |
| T11 | 252 (I7) | regresión | La misma fuente con otra clave no se reconoce dos veces | PASA | rechazado: operacion_costo_fuente_uq |
| T12 | 141, 253 (I8) | regresión | Transferencia mayor al saldo disponible se rechaza | PASA | rechazado: NX068 |
| T13 | I1, 158 | regresión | Transferencia de la composición por componente suma cero | PASA | partida 1,300 → OP 780 + OP 520; partida en 0; composición material/servicio conservada |
| T14 | 259 (I14) | regresión | Un componente no capitalizable (capacidad ociosa) no entra a un objeto de costo | PASA | rechazado: NX062 |
| T15 | 153 | regresión | El grupo de producción no recibe transferencias (solo consolida) | PASA | rechazado: NX063 |
| T16 | 160 | regresión | Un objeto cerrado no acepta costos | PASA | rechazado: NX061 |
| T17 | 258 (I13) | regresión | La O.S. transitoria no cierra con saldo; cierra en cero tras transferir | PASA | rechazado: NX052; luego cierra con saldo 0 |
| T18 | 160, 80 | regresión | Reapertura solo por función con autorizador distinto | PASA | rechazado: NX051; sin aprobación rechazado: NX053; motivo distinto al aprobado rechazado: NX053; con aprobación de U2 se reabre |
| T19 | 149, 255 (I10) | regresión | Compensación autorizada, exacta y una sola vez | PASA | rechazado: NX073; compensada a 0; rechazado: NX072 |
| T20 | 149, I8 | regresión | No se compensa una transferencia cuyo destino ya consumió el costo | PASA | rechazado: NX074 |
| T21 | 151, 152, 153 | regresión | Jerarquía: tipos válidos, sin ciclos y congelada al cierre del padre | PASA | rechazado: NX055; rechazado: NX057; rechazado: NX054 |
| T22 | I3, I4, 249 | regresión | Consolidado del grupo = suma de sus OP, calculado sin movimientos | PASA | consolidado 1,000 = 700 + 300; movimientos antes = después |
| T23 | 163, 164, 250 (I5) | regresión | Material ajeno: no se valoriza y exige propietario | PASA | rechazado: NX081; rechazado: lote_check; ingreso a valor 0 aceptado |
| T24 | 165, 166 | regresión | Ubicaciones coherentes con el tipo de movimiento | PASA | rechazado: movimiento_inventario_check; rechazado: movimiento_inventario_check |
| T25 | 167 | regresión | Conversión de unidad histórica por ítem | PASA | factores 0.5 y 0.6 según fecha; rechazado: NX080 |
| T26 | 162, 170 | regresión | Salida total sin residuo monetario; salida parcial conserva su costo histórico | PASA | salidas 33.33 + 66.67 = 100.00; existencia 0 kg y S/ 0.00 |
| T27 | 171, 254 (I9) | regresión | Un consumo valorizado sin su movimiento de costo no se confirma | PASA | rechazado: NX086 |
| T28 | 171, I9 | regresión | Un lote de producto en proceso se valoriza en el libro de costos, no en el kárdex | PASA | rechazado: NX087 |
| T29 | 172 | regresión | Compensación de un ingreso limitada a lo registrado | PASA | 6 + 4 compensados; rechazado: NX084 al intentar 6 + 5; existencia en S/ 0.00 |
| T30 | 161, 169 | regresión | Existencia insuficiente se rechaza | PASA | rechazado: NX082 |
| T31 | 179, 180, 181 | regresión | Secuencia transaccional, duplicado sin efecto, faltante detectado y efecto atómico con la marca | PASA | secuencias 1,2,3; rechazado: NX040; duplicado ignorado; tras fallar el efecto, la entrega sigue pendiente |
| T32 | 175, 176, 177 | regresión | Eventos y entregas no cruzan empresas (FK compuestas) | PASA | entrega y compensación hacia otra empresa rechazadas por FK compuesta |
| T33 | 128, 189, 190, 191 | regresión | Numeración, serie obligatoria, número positivo, moneda con TC y documento confirmado no editable | PASA | rechazado: NX036; números [1, 2]; rechazado: NX031; rechazado: NX030; nace confirmado rechazado: NX037; número 0 rechazado: documento_numero_check |
| T34 | 192, 194 | regresión | Transiciones solo por la máquina de estados, con permiso y autorizador distinto | PASA | rechazado: NX002; autoaprobación rechazado: NX035; rechazado: NX033; rechazado: NX034; anulación con aprobación de U2 aceptada |
| T35 | 193 | regresión | No se asignan permisos incompatibles a un mismo usuario | PASA | NX010: registrar y aprobar ajustes en el mismo usuario |
| T36 | 198, 199, 200, 209, 210, 212 | regresión | Validaciones al contabilizar: cuadre, mínimo de líneas, cuenta imputable, anexo y centro de costo | PASA | rechazado: NX103; rechazado: NX102; rechazado: NX104; rechazado: NX105; rechazado: NX106; rechazado: NX107 |
| T37 | 211, 217 | regresión | El asiento nace en borrador y contabilizado es inmutable | PASA | rechazado: NX110; rechazado: NX113; rechazado: NX112; rechazado: NX100 |
| T38 | 206 | regresión | La proyección contable es idempotente | PASA | misma clave → un solo asiento |
| T39 | 216, 61 | regresión | Extorno único, inverso y nunca de sí mismo | PASA | original extornado, neto 0 en 633301; rechazado: NX116 |
| T40 | 218, 219, 220 | regresión | Periodo válido, fecha dentro del periodo y periodo cerrado bloquea | PASA | rechazado: periodo_contable_periodo_check; rechazado: asiento_check; rechazado: NX101 |
| T41 | 220 | concurrente | Cierre de periodo concurrente con una contabilización: el cierre espera y luego bloquea | PASA | orden ['contabilizado', 'cerrado']; luego rechazado: NX101 |
| T42 | 202, 203, 205, 207, 268 | regresión | Plantillas: DSL cerrado, cuenta fija, vigencias, inmutabilidad y ambigüedad | PASA | rechazado: plantilla_linea_check; rechazado: plantilla_version_empresa_id_plantilla_id_vigencia_excl; rechazado: NX090; rechazado: NX093; DSL libre rechazado |
| T43 | 208 | regresión | Asiento automático exige evento y versión de plantilla | PASA | rechazado: asiento_check |
| T44 | 262 | regresión | Frontera de corte: no se proyecta un documento anterior a la activación de Contabilidad | PASA | rechazado: NX111 |
| T45 | 263, 35 | regresión | Un módulo con documentos abiertos no se suspende sin cierre forzado motivado | PASA | rechazado: NX020; rechazado: NX021 |
| T46 | 245, 260, 261 | regresión | Taller con solo Confección: opera sin Textil ni Contabilidad | PASA | derechos {'confeccion': True, 'textil': False, 'contabilidad': False, 'costos': True, 'inventario': True}; costo del servicio 4,000 sin asientos |
| T47 | 187, 188 | regresión | Auditoría con origen, transacción y solo anexar | PASA | origen usuario, usuario U1, transacción registrada; rechazado: permission denied |
| T48 | 141, 243 (I8) | concurrente | Dos transferencias simultáneas de 60 sobre un saldo de 100: una se rechaza | PASA | una pasa, otra NX068; saldo final 40 |
| T49 | 169, 243 | concurrente | Dos consumos simultáneos de 60 kg sobre 100 kg: uno se rechaza | PASA | uno pasa, otro NX082; quedan 40 kg |
| T50 | 152 | concurrente | Dos sesiones crean A→B y B→A al mismo tiempo: no se forma el ciclo | PASA | una pasa, la otra NX057 (bloqueo consultivo por empresa) |
| T51 | 128 | concurrente | Dos confirmaciones simultáneas obtienen números distintos y consecutivos | PASA | números [1, 2] |
| T52 | 213, 214, 215 | regresión | Moneda extranjera: importe ME y TC por línea; cuadre en moneda original | PASA | rechazado: NX108; rechazado: NX109 |
| T53 | 269 | regresión | Distribución exige base positiva por destino | PASA | rechazado: NX067 |
| T54 | 160 | regresión | Un periodo de costos cerrado no admite operaciones | PASA | rechazado: NX060 |
| T55 | 174, 103 | regresión | Evidencia y archivos solo se anexan; conteo físico registrable | PASA | rechazado: NX003; rechazado: sha256_check; conteo creado |
| T56 | 196, 197 | regresión | Jerarquía de cuentas: el padre es prefijo y de menor nivel; nivel = dígitos | PASA | rechazado: cuenta_check; nivel 6 calculado |
| T57 | 271 | nueva | El contexto no se falsifica: set_config, SET LOCAL ni escritura directa en contexto_transaccion | PASA | SET LOCAL sin efecto (app_empresa_id NULL, 0 filas); escritura directa rechazado: permission denied |
| T58 | 272 | nueva | Suplantación: token inválido, sesión cerrada y cambio de identidad dentro de la transacción | PASA | rechazado: NX005; sesión cerrada rechazado: NX00; A→B en la misma transacción rechazado: NX007 |
| T59 | 285 | nueva | Conexión reutilizada A-B-A, rollback y transacción sin contexto: no se filtra el contexto anterior | PASA | A ve A; B ve solo B; tras rollback y en transacción nueva sin token: 0 filas; A de nuevo ve solo A |
| T60 | 273 | nueva | La aplicación no lee el hash de las claves | PASA | lee 4 correos; clave_hash rechazado: permission denied |
| T61 | 274, 275, 363 | nueva | Matriz de privilegios efectivos por rol × tabla/función y RLS forzado | PASA | 20 privilegios de tabla y 9 de función según lo esperado; RLS forzado en 48 tablas con empresa_id (excluidas por diseño: sesion, contexto_transaccion); 0 SECURITY DEFINER sin search_path; 3 roles sin BYPASSRLS ni superusuario |
| T62 | 277 | nueva | Aprobaciones: autorizador sin permiso, objeto distinto, uso doble y vencida | PASA | operador sin permiso rechazado: NX035; otro objeto rechazado: otro objeto; segundo uso rechazado: ya se usó; vencida rechazado: venció |
| T63 | 278 | nueva | Sin Contabilidad habilitada no se registran asientos (taller con edición Confección) | PASA | rechazado: NX130 |
| T64 | 279 | nueva | Dependencias obligatorias: no se suspende Ventas con Exportación activa; no se activa Exportación sin Ventas | PASA | rechazado: NX022; rechazado: NX02 |
| T65 | 282 | nueva | Auditoría de operaciones sensibles: aprobación emitida y usada, cambio de estado del asiento | PASA | 4 usos de aprobación y 6 cambios de estado de asiento auditados |
| T66 | 283 | nueva | Evidencia: la huella se verifica contra los bytes reales del archivo | PASA | archivo íntegro: verdadero; un byte alterado: falso |
| T67 | 289, 317 | nueva | La misma clave con otro contenido se rechaza (costos, kárdex y asientos) | PASA | costo rechazado: NX042; kárdex rechazado: NX042; asiento rechazado: NX042 |
| T68 | 299 | nueva | Clave canónica concepto:documento:línea: dos documentos con el mismo concepto no colisionan | PASA | claves 3 distintas con documento; clave que nombra otro documento rechazado: operacion_costo_check |
| T69 | 293 | nueva | Confirmar exige sus efectos en la misma transacción; un fallo no deja efectos parciales | PASA | sin efectos rechazado: NX120; fallo inyectado tras kárdex + costo + evento/outbox + asiento + confirmación: 0 filas en las seis tablas y documento en borrador; con efectos completos confirma |
| T70 | 294, 296, 297 | nueva | Máquina de estados publicada es inmutable; el documento conserva su versión | PASA | agregar transición a v1 publicada: NX039; documento previo sigue en v1, nuevo en v2 |
| T71 | 316, 210 | concurrente | Líneas vs contabilización: ninguna línea entra mientras se contabiliza, ni la contabilización ignora una línea en curso | PASA | contabilización primero → la línea concurrente NX100 (asiento queda con 2 líneas); línea primero → la contabilización espera y la rechaza NX103 (descuadre visto) |
| T72 | 318 | concurrente | Dos extornos simultáneos del mismo asiento: uno pasa | PASA | un extorno; el otro NX116 |
| T73 | 303 | concurrente | Dos compensaciones simultáneas de la misma operación, cada una con su aprobación: una pasa | PASA | una compensación; la otra rechazada (duplicate key value violates unique cons); saldo 0, no −90 |
| T74 | 304 | concurrente | Cierre del periodo de costos concurrente con una acumulación: espera y luego bloquea | PASA | orden ['acumulado', 'cerrado']; luego rechazado: NX060 |
| T75 | 306 | concurrente | Transferencias cruzadas simultáneas P1→P2 y P2→P1: orden de bloqueo por UUID, sin interbloqueo | PASA | ambas pasan sin deadlock; saldos 100 y 100 |
| T76 | 288 | concurrente | Dos consumidores procesan el mismo evento a la vez: un solo efecto | PASA | el segundo consumidor salta la fila bloqueada (SKIP LOCKED); 1 efecto, intentos = 1 |
| T77 | 276 | concurrente | Dos sesiones asignan a la vez permisos incompatibles al mismo usuario por roles distintos: una se rechaza | PASA | una asignación pasa; la otra NX010 (bloqueo consultivo por empresa) |
| T78 | 308 | nueva | Distribución: los importes deben ser el reparto exacto de la base | PASA | importes invertidos rechazado: NX067; reparto 1:2 aceptado |
| T79 | 309 | nueva | Un componente solo recibe las fuentes que admite | PASA | fuente compra rechazado: NX062; fuente planilla aceptada |
| T80 | 311 | nueva | Transformación: no sale más de lo que entra | PASA | rechazado: NX089 |
| T81 | 312, 313, 162 | nueva | Promedio ponderado por ítem y almacén; la devolución vuelve al costo histórico | PASA | consumo de 10 und del lote barato a promedio S/ 15.00 (no 10.00); promedio queda 10 und / 15.00; devolución de 4 a S/ 6.00 (histórico, no el promedio nuevo) |
| T82 | 315 | nueva | Sin retroactividad: no se registra antes del último movimiento del lote | PASA | rechazado: NX094 |
| T83 | 319 | nueva | Moneda extranjera: importe en soles = importe ME × TC | PASA | rechazado: NX119 |
| T84 | 300, 314 | nueva | El costo de un consumo es material, de acumulación y del periodo de su fecha | PASA | componente servicio rechazado: NX088; periodo distinto a la fecha rechazado: NX088 |
| T85 | 307 | nueva | No se agrega un hijo a un padre cerrado | PASA | rechazado: NX059 |
| T86 | 291, 292 | nueva | Documento histórico confirmado después de activar Contabilidad: se contabiliza solo con fecha ≥ corte | PASA | con fecha 25/10 rechazado: NX111; con fecha 02/11 aceptado (no estaba en saldos iniciales) |
| T87 | 344, D-048 | nueva | Tasa de CIF fijos con capacidad normal: producción cero, normal y sobre la normal | PASA | producción 0 → absorbe 0 / no absorbido 10,000; 80 % → 8,000 / 2,000; 120 % → 10,000 / 0 (sin sobreabsorber); sin capacidad normal rechazado: NX131 |
| T88 | 310, I13 | nueva | No cierra el periodo de costos con una orden de servicio con saldo | PASA | rechazado: NX118 |
| T89 | 290 | nueva | Evento compensatorio: mismo agregado y de anulación o ajuste | PASA | otro agregado rechazado: NX043; tipo no compensatorio rechazado: NX043; anulación del mismo agregado aceptada |
| T90 | 287 | nueva | Descartar una entrega exige aprobación de otro usuario | PASA | sin aprobación rechazado: NX035; con aprobación de U2: descartado |
| T91 | 285, I11 | nueva | Un usuario de B no alcanza filas de A por ninguna función del motor | PASA | transferencia sobre objeto de A desde B: rechazado: foreign key; saldo y objeto invisibles (0) |
| T92 | 286 | nueva | Un evento sin entrega para el suscriptor no bloquea su secuencia | PASA | el evento 1 (solo para tesorería) no detiene al suscriptor costos en el evento 2 |
| T93 | 295 | nueva | Un tipo que no exige número se confirma sin serie; uno que lo exige no | PASA | PR confirmado sin número; NI sin serie rechazado: NX036 |
| T94 | 298 | nueva | Activar Contabilidad exige plan de cuentas, periodo abierto y plantillas publicadas | PASA | rechazado: NX025 |
| T95 | 301 | nueva | Las acumulaciones ligadas a un consumo no exceden su costo | PASA | rechazado: NX086 |
| T96 | 305 | concurrente | Cierre de un objeto concurrente con una transferencia entrante: la transferencia espera y se rechaza | PASA | el cierre toma el objeto primero; la transferencia espera el bloqueo, ve el objeto cerrado y se rechaza (NX061); saldos intactos |

Reproducir: `python pruebas_ddl_v05.py` desde `docs/fase-1/pruebas_diseno/` (PostgreSQL 16 local, psycopg2). Termina con código distinto de cero si una prueba falla.
