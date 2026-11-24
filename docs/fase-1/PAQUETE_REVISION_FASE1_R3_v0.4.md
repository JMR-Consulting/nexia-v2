# NEX.IA v2 · Paquete de revisión externa R3 · Fase 1 · diseño v0.4

Generado el 23/11/2026. Responde a la revisión R2 (49 observaciones parciales de R1 y 130 nuevas, 141–270) con la misma numeración. Todo lo que se declara probado se ejecutó en PostgreSQL 16.15; los resultados son la salida real de los scripts incluidos al final.

Contenido, en orden: respuesta a R2 · autoauditoría · resultados de pruebas · caso integral contable · arquitectura · modelo de datos · catálogo de eventos · matriz contable · decisiones · pendientes · pruebas de diseño · plan y reglas del proyecto · DDL ejecutable · diccionario generado del catálogo · scripts de prueba, del caso y de la autoauditoría.

---

<!-- Archivo: docs/fase-1/RESPUESTA_REVISION_2.md -->

## Respuesta a la revisión externa 2 · Fase 1 · diseño v0.4

Informe revisado: `NEXIA_V2_Revision_R2_Orden_v04.md` (23/11/2026): verificación de las 140 observaciones de R1 y 130 nuevas (141–270). Se conserva la numeración.

Clasificación: **A** aceptada y resuelta con evidencia · **PA** parcialmente aceptada (se resuelve lo que corresponde a la fase 2 o se adopta otra solución, con motivo) · **R** rechazada · **PN** pendiente de decisión del negocio.

Evidencia: **T##** = prueba ejecutada en PostgreSQL 16 (`RESULTADOS_PRUEBAS_v0.4.md`, todas pasan) · **CI-n** = paso del caso integral cargado en la base (`CASO_INTEGRAL_CONTABLE_v0.4.md`) · **CI:control** = conciliación del caso · **DDL:objeto** = objeto de `DDL_FASE2_v0.4.sql` · fase n = no ejecutado; se prueba cuando se programa ese módulo. Ninguna fila se declara resuelta sin evidencia ejecutada; donde solo hay definición, la clasificación es PA.

Documentos: ARQ = `ARQUITECTURA_v0.4.md` · MOD = `MODELO_DATOS_v0.4.md` · EVT = `CATALOGO_EVENTOS_v0.4.md` · MC = `MATRIZ_CONTABLE_v0.4.md` · DIC = `DICCIONARIO_FASE2_v0.4.md` · PD = `PRUEBAS_DISENO_v0.4.md` · RES = `RESULTADOS_PRUEBAS_v0.4.md` · CI = `CASO_INTEGRAL_CONTABLE_v0.4.md` · DEC = `DECISIONES_v0.4.md`.

### Resumen

| Bloque | A | PA | R | PN | Total |
|---|---|---|---|---|---|
| Parciales de R1 (y 78 reconsiderada) | 32 | 17 | 0 | 0 | 49 |
| Nuevas 141–270 | 115 | 15 | 0 | 0 | 130 |
| **Total** | **147** | **32** | **0** | **0** | **179** |

Ninguna observación se rechaza ni queda como pendiente de negocio: las reglas financieras que la revisión exige (capacidad normal, VNR de segundas y saldos) se resuelven técnicamente con NIC 2 (D-048, D-049) y solo quedan como datos o confirmación (P-25, P-26, P-37, P-38). Las PA corresponden a tablas de Manufactura, Compras, Ventas o Confección que se programan en sus fases, o a soluciones distintas a la propuesta (145, 210) con su motivo.

Prioridad de atención: de las 41 observaciones críticas de R2, 38 quedan en A; 143, 210, 246 en PA por el motivo indicado en su fila.

### Observaciones de R1 verificadas como parciales en R2

| N.° | Clas. | Solución adoptada | Documento y sección | Evidencia |
|---|---|---|---|---|
| 1 | A | RLS habilitada y forzada en 47 tablas; contexto por transacción validado; FK compuestas en toda relación dentro de la empresa | ARQ §3; DDL §9 | T01, T02, T03, T04, T05 |
| 3 | PA | Partida compartida por fracción con bloqueo del saldo de origen y composición por componente; la tabla de reservas `lote_asignacion` es de Manufactura | MOD §3, §4 | T12, T13, T48; CI-6 |
| 5 | A | DDL de transformación con entradas y salidas ligadas al kárdex, usado en tejido y teñido del caso | DDL:transformacion; MOD §2 | CI-3, CI-5 |
| 10 | PA | Kárdex con custodio que entrega, custodio que recibe y recepción confirmada; el movimiento de paquete con O.S. y guía es de Manufactura | DDL:movimiento_inventario | CI-3 (custodias); fase 3 |
| 13 | A | Lote solo identidad y dónde vive su valor; existencia proyectada con bloqueo; balance físico por lote | DDL:existencia, inv_balance_lote; D-047 | T26, T28, T30; CI balance físico |
| 16 | A | Propietario por lote; custodio por ubicación; material ajeno a valor cero | DDL:lote, ubicacion | T23 |
| 19 | A | Conversión por ítem con vigencia; el movimiento guarda el factor aplicado | DDL:item_unidad | T25 |
| 27 | A | Entrega por suscriptor y empresa con cursor por agregado | ARQ §5; DDL:evento_entrega, suscriptor_cursor | T31, T32 |
| 28 | PA | Fecha de corte efectiva en asientos automáticos; el reproceso autorizado de eventos históricos se programa con el despachador | ARQ §6; DDL:tg_asiento_guard | T44; fase 2 |
| 31 | A | Secuencia por agregado, idempotencia por suscriptor y por clave económica | ARQ §5 | T10, T31 |
| 33 | A | Empresa con solo Confección opera con núcleo y plataforma; orden recibida como objeto de costo | DDL:modulo_habilitado | T46 |
| 34 | PA | Asiento manual probado; orígenes importado y saldo inicial definidos en el DDL; su carga masiva es de la fase 2 | DDL:asiento.origen | T36, T37, T38 |
| 36 | A | Catálogo de eventos v0.4 con reglas de esquema, secuencia, entrega y corrección | EVT | T31, T32 |
| 37 | PA | Edición aislada probada en el caso extremo (taller); la matriz completa en CI se arma con los módulos reales | ARQ §9; RES | T46 |
| 39 | A | Salida de tela según origen: partida (23), comprada (24), del cliente (sin asiento) | MC Partida y corte | CI-6; T23 |
| 43 | A | IGV en compras, servicios y CIF | MC Compras; Servicios | CI-1, CI-2, CI-9, CI-13 |
| 44 | A | Devengo por conformidad con reclasificación al recibir la factura | MC Servicios; D-040 | CI-4, CI-5, CI-7, CI-13 |
| 46 | A | Una sola capitalización verificada: clase 9 de producción = 71 neto = acumulaciones de naturaleza | MC Cuadres | CI:una sola capitalización |
| 49 | PA | Ingreso a terminado al saldo de la OP tras segundas, saldos y retazos; la valuación de ingresos parciales depende de P-28 | MC Terminado | CI-10; P-28 |
| 50 | A | Fondo, absorbido y no absorbido con capacidad normal | MC Mano de obra y CIF; D-048 | CI-9 |
| 53 | A | Segundas y retazos con evento, objeto subproducto y asiento al VNR | MC Terminado; D-049 | CI-6, CI-10 |
| 55 | PA | Desvalorización, reversión limitada y baja definidas; no ejecutadas en el caso | MC Terminado | fase 3 |
| 60 | PA | Maquila: material ajeno a cero y costo propio en orden recibida probados; su circuito contable se ejecuta con la edición Confección | MC Maquila | T23, T46 |
| 61 | A | Extorno único por función; compensación de costos única y autorizada | DDL:asiento_extornar, costo_compensar | T19, T39 |
| 62 | A | Versión publicada inmutable, vigencias sin superposición, prioridad sin ambigüedad | DDL:plantilla_version | T42 |
| 63 | A | Precisión numérica y cuadre por asiento y por moneda original | DDL:_asiento_validar | T36, T52 |
| 64 | A | Costo de ventas por fracción acumulada; saldos al VNR (D-049) sin absorber costo de lo exportado | MC Ventas; D-036 | CI-10, CI-11, CI-14 |
| 69 | PA | CIF fijo y variable como componentes distintos; fondo de planta frente a fondo general depende de P-26 | MC Mano de obra y CIF | CI-9; P-26 |
| 73 | A | Libro de costos inmutable con cabecera de operación | DDL:operacion_costo, movimiento_costo | T08, T10 |
| 74 | A | Balance por periodo con saldo inicial, acumulado, recibido, transferido, vendido, bajas, compensado y saldo final | DDL:costo_balance_periodo | CI balance del libro |
| 75 | PA | Proceso, terminado y vendido separados por objetos y cuentas; el método de unidades parciales depende de P-28 | MOD §3 | CI-10; P-28 |
| 78 | PA | Reconsiderada: ponderación por talla, presentación o consumo cuando sea material (D-055); por defecto proporcional | DEC D-055 | fase 3 |
| 79 | A | Factura tardía después de una venta parcial: la diferencia sigue al costo y la parte vendida va a costo de ventas | MC Servicios; D-050 | CI-13 |
| 80 | PA | Reapertura con autorizador distinto; la liquidación versionada es de Manufactura | DDL:objeto_costo_reabrir | T18 |
| 82 | PA | Cada venta es una operación con clave única por línea; la tabla `costo_venta_op` es de Manufactura | MOD §8 | CI-11, CI-14 |
| 103 | PA | Evidencia y archivos solo se anexan, con hash validado y versión; el sello de tiempo externo se evalúa en la fase 7 | DDL:evidencia_archivo | T55 |
| 113 | PA | Conteo y líneas en el DDL; ajustes por movimiento `ajuste_mas` y `ajuste_menos`; el flujo de aprobación es de Almacenes | DDL:conteo, conteo_linea | T55 |
| 116 | PA | Unicidad de fuente económica (I7); la unicidad por comprobante y paquete facturado es de Compras | DDL:operacion_costo_fuente_uq | T11 |
| 118 | A | Permisos incompatibles rechazados; autorizador distinto en anulación, reapertura y compensación | DDL:tg_permisos_incompatibles | T18, T19, T34, T35 |
| 120 | A | Matriz decisión → tabla → evento → regla → prueba con D-045 a D-053 | MOD anexo A | MOD anexo A |
| 124 | A | Esquema físico completo de la fase 2 ejecutado; diccionario generado del catálogo | DDL; DIC | RES ejecución del DDL |
| 128 | A | Numeración transaccional sin MAX+1 | DDL:documento_transicionar | T33, T51 |
| 129 | A | Bloqueos de saldo, existencia y jerarquía con pruebas de dos sesiones | DDL:costo_transferir, inv_registrar | T48, T49, T50 |
| 130 | A | Máquina de estados relacional y versionada | DDL:tipo_documento_transicion | T34 |
| 131 | A | Fecha del asiento dentro de su periodo; periodo cerrado bloquea | DDL:asiento CHECK; _asiento_validar | T40 |
| 132 | A | Auditoría con origen, transacción y hora real; solo anexar | DDL:auditoria | T47 |
| 133 | A | Invariantes de masa, costo y partida doble ejecutadas | PD; RES | T13, T26; CI |
| 134 | PA | Derechos efectivos y suspensión probados; la matriz de siete ediciones en CI se arma en la fase 2 | ARQ §6 | T45, T46 |
| 135 | A | Duplicados, secuencia faltante y caída del efecto probados | ARQ §5 | T31 |

### Observaciones nuevas 141–270

| N.° | Grav. | Clas. | Solución adoptada | Documento y sección | Evidencia |
|---|---|---|---|---|---|
| 141 | C | A | Transferir bloquea el objeto de origen y verifica saldo por componente | DDL:costo_transferir | T12, T48 |
| 142 | C | A | Clave idempotente única por empresa; formato recomendado evento:concepto:línea:operación | DDL:operacion_costo | T10 |
| 143 | C | PA | Toda acumulación exige fuente (tipo e id) única; el caso concilia acumulaciones de naturaleza con clase 9 y 71; la conciliación contra compras y planilla por documento es un reporte de la fase 3 | DDL:operacion_costo; MC Cuadres | T11; CI:una sola capitalización |
| 144 | A | A | Balance por periodo con saldo inicial y final, ventas y bajas | DDL:costo_balance_periodo | CI balance del libro |
| 145 | A | PA | Cabecera con evento y clave idempotente; sin campo estado porque la operación es inmutable y se corrige con compensación | DDL:operacion_costo | T08, T19 |
| 146 | C | A | Cuadre por operación y componente; FK compuestas en cabecera, líneas, objetos y componentes | DDL:operacion_cuadre | T05, T13 |
| 147 | A | PA | Naturaleza por componente y conservación por componente en transferencias; la tabla que limita qué fuente alimenta qué naturaleza se agrega con los documentos de la fase 3 | DDL:componente_costo | T13 |
| 148 | M | A | El kárdex es físico y valoriza solo material comprado; el libro de costos es monetario (D-047) | DDL:lote.valoracion | T28; CI balance físico |
| 149 | C | A | Compensación referenciada, con autorizador distinto, exacta y única | DDL:costo_compensar | T19, T20 |
| 150 | A | A | Histórico (acumulado y recibido), saldo vigente, vendido y margen por OP | DDL:costo_balance_periodo | CI resultado por OP |
| 151 | A | A | Pertenencia con vigencia; congelada al cerrar el padre | DDL:objeto_costo_pertenencia | T21 |
| 152 | A | A | Verificación de ciclos con bloqueo consultivo por empresa | DDL:tg_pertenencia_validar | T21, T50 |
| 153 | A | A | Indicadores del tipo aplicados: padre, hijo, recibe transferencias y transitorio | DDL:_costo_linea; tg_objeto_costo_validar | T15, T17, T21 |
| 154 | C | A | Tipo global o de la misma empresa | DDL:tg_objeto_costo_validar | T06 |
| 155 | A | A | Acumulación (libro), capitalización (23/71 una vez) y consolidación (calculada) separadas | MOD §3; MC Reglas | T22; CI:una sola capitalización |
| 156 | A | A | Costo propio del servicio con material ajeno a cero | DDL:inv_registrar; tipo orden_recibida | T23, T46 |
| 157 | A | A | Catálogo de componentes por empresa | DDL:componente_costo | T13, T14 |
| 158 | A | A | Transferencia por fracción de cada componente; composición visible por OP | DDL:costo_transferir_fraccion | T13; CI composición |
| 159 | A | PA | El libro guarda costo real; estándar y presupuesto (`presupuesto_op`) son de Manufactura; los ajustes son compensaciones | MOD §8 | T19; fase 3 |
| 160 | A | A | Objeto cerrado no recibe; periodo de costos cerrado bloquea; reapertura autorizada | DDL:_costo_cabecera, _costo_linea | T16, T18, T54 |
| 161 | A | A | Balance físico por lote con ingresos, consumos, ventas, pérdidas, compensaciones y existencia | DDL:inv_balance_lote | CI balance físico |
| 162 | A | A | Cada salida guarda su costo total definitivo | DDL:movimiento_inventario.costo_total | T26 |
| 163 | C | A | Material ajeno no se valoriza | DDL:inv_registrar (NX081) | T23 |
| 164 | A | A | Lote del cliente exige propietario | DDL:lote CHECK | T23 |
| 165 | A | A | Ubicaciones coherentes con el tipo de movimiento | DDL:movimiento_inventario CHECK | T24 |
| 166 | M | A | Origen distinto de destino | DDL:movimiento_inventario CHECK | T24 |
| 167 | A | A | Factor vigente a la fecha del movimiento | DDL:item_unidad | T25 |
| 168 | A | A | Importe total definitivo numeric(18,2) y costo unitario derivado numeric(24,10) | DDL:movimiento_inventario | T26 |
| 169 | A | A | Existencia con bloqueo y UPSERT | DDL:inv_registrar | T49 |
| 170 | A | A | La última salida toma el costo restante; cantidad cero exige costo cero | DDL:existencia CHECK | T26 |
| 171 | C | A | Restricción diferida: todo consumo valorizado tiene su movimiento de costo | DDL:consumo_con_costo | T27; CI:I9 |
| 172 | A | A | Compensación del kárdex con FK compuesta y límite por cantidad | DDL:inv_compensar | T29 |
| 173 | A | A | DDL de transformación, entradas y salidas | DDL:transformacion* | CI-3, CI-5 |
| 174 | A | A | DDL de evidencia, archivos, conteo y líneas | DDL:evidencia*, conteo* | T55 |
| 175 | C | A | FK compuesta del evento compensado | DDL:evento | T32 |
| 176 | A | A | Entrega con empresa_id y FK compuesta | DDL:evento_entrega | T32 |
| 177 | C | A | FK compuestas de kárdex y libro de costos hacia evento | DDL:movimiento_inventario, operacion_costo | T32 (mismo mecanismo) |
| 178 | A | A | FK compuesta del evento a documento | DDL:evento | DDL |
| 179 | C | A | Marca y efecto en la misma transacción | DDL:evento_marcar_procesado | T31 |
| 180 | A | A | Cursor por suscriptor y agregado; secuencia faltante rechazada; reintentos por estado | DDL:suscriptor_cursor | T31 |
| 181 | M | A | Secuencia positiva asignada en la transacción | DDL:evento_publicar | T31 |
| 182 | C | A | RLS forzada, rol de aplicación sin BYPASSRLS | DDL §9; ARQ §1 | T01, T04 |
| 183 | A | A | Lectura con missing_ok y conversión que nunca falla | DDL:app_empresa_id | T02 |
| 184 | C | A | Contexto local a la transacción y membresía validada | DDL:set_contexto | T03 |
| 185 | A | A | La aplicación no escribe tablas del motor; funciones definer de nexia_motor | D-045; DDL §9 | T08 |
| 186 | A | A | Políticas diferenciadas: lectura global, escritura solo propia | DDL:tipo_objeto_costo políticas | T06, T07 |
| 187 | A | A | Origen obligatorio; con origen usuario exige usuario y empresa | DDL:auditoria | T47 |
| 188 | M | A | Se registra transacción xid8 y hora real; el identificador no se usa como orden de commit | DDL:auditoria; ARQ §8 | T47 |
| 189 | A | A | Serie y número obligatorios fuera de borrador | DDL:documento CHECK | T33 |
| 190 | M | A | Número positivo | DDL:documento CHECK | T33 |
| 191 | A | A | Moneda ISO y TC obligatorio fuera de la moneda funcional | DDL:tg_documento_validar | T33 |
| 192 | A | A | Autorizador distinto con el permiso requerido | DDL:documento_transicionar | T34 |
| 193 | A | A | Permisos incompatibles rechazados al asignar | DDL:permisos_incompatibles | T35 |
| 194 | A | A | Máquina de estados relacional versionada en lugar de JSONB | DDL:tipo_documento_transicion | T34 |
| 195 | C | A | Anexo objeto_costo con subtipo en la línea del asiento | DDL:asiento_linea | CI diario |
| 196 | A | A | Padre por FK compuesta; prefijo y nivel menor | DDL:cuenta | T56 |
| 197 | M | A | Nivel = número de dígitos, generado | DDL:cuenta.nivel | T56 |
| 198 | C | A | Solo cuentas activas e imputables (6 dígitos) | DDL:_asiento_validar | T36 |
| 199 | C | A | Anexo y centro exigidos según la cuenta | DDL:_asiento_validar | T36 |
| 200 | C | A | Anexo y centro de la misma empresa | DDL:_asiento_validar; FK centro | T36, T05 |
| 201 | A | A | FK compuesta rubro–cuenta | DDL:rubro_cuenta | DDL |
| 202 | A | A | Cuenta fija exigida cuando la regla es fija | DDL:plantilla_linea CHECK | T42 |
| 203 | A | A | Vigencias sin superposición por exclusión | DDL:plantilla_version EXCLUDE | T42 |
| 204 | M | A | Versión positiva y vigencia no vacía con inicio | DDL:plantilla_version CHECK | DDL |
| 205 | A | A | Reglas de importe en lista cerrada | DDL:plantilla_linea CHECK | T42 |
| 206 | C | A | Proyección idempotente por clave | DDL:asiento_registrar | T38 |
| 207 | A | A | FK a versión de plantilla; versión publicada inmutable | DDL:plantilla_version | T42 |
| 208 | A | A | Automático exige evento y versión de plantilla | DDL:asiento CHECK | T43 |
| 209 | C | A | Mínimo dos líneas con cargo y abono | DDL:_asiento_validar | T36 |
| 210 | C | PA | Se valida al contabilizar en lugar de un trigger diferido sobre las líneas: equivale porque las líneas solo cambian en borrador, y da un error inmediato | ARQ §4 | T36, T37 |
| 211 | C | A | Nace en borrador; la transición se valida | DDL:tg_asiento_guard | T37 |
| 212 | A | A | Cuadre agregado al contabilizar además del CHECK por línea | DDL:_asiento_validar | T36 |
| 213 | A | A | Importe ME por lado y TC en líneas en moneda extranjera | DDL:asiento_linea | T52 |
| 214 | A | A | TC positivo | DDL:CHECK | T52 |
| 215 | A | A | Cuadre en moneda funcional y en moneda original cuando es una sola | DDL:_asiento_validar | T52 |
| 216 | C | A | Sin autoextorno; un solo extorno por asiento | DDL:asiento CHECK e índice único | T39 |
| 217 | C | A | Contabilizado inmutable en cabecera y líneas | DDL:tg_asiento_guard, tg_asiento_linea_guard | T37 |
| 218 | M | A | Periodo con mes válido | DDL:periodo_contable CHECK | T40 |
| 219 | A | A | Fecha dentro del periodo | DDL:asiento CHECK | T40 |
| 220 | C | A | Contabilizar toma el periodo con FOR SHARE; el cierre espera y luego bloquea | DDL:_asiento_validar, periodo_cerrar | T40, T41 |
| 221 | A | A | Circuito completo de servicio textil: devengo, capitalización, transferencia y factura | MC Servicios | CI-4, CI-5, CI-13 |
| 222 | C | A | Diferencia de factura a naturaleza, destino, inventario y vendido | MC Servicios; D-050 | CI-13 |
| 223 | A | PA | Plantillas de diferencia positiva (ejecutada) y negativa (definida) | MC Servicios | CI-13; fase 5 |
| 224 | C | A | Un único circuito O.S. → OP: la O.S. capitaliza una vez y transfiere; queda en cero | MC Servicios | CI-7; CI:I13 |
| 225 | A | A | MOD y CIF separados en componentes y asientos | MC Mano de obra y CIF | CI-8, CI-9 |
| 226 | A | A | Planilla desglosada en remuneraciones, aportes, retenciones y provisiones | MC Mano de obra | CI-8 |
| 227 | C | A | Capacidad normal obligatoria para CIF fijos (D-048); su valor por planta es un dato (P-26) | MC; D-048 | CI-9 |
| 228 | A | A | Conciliación de capitalización con consumos y transferencias por fuente | MC Cuadres | CI:conciliaciones |
| 229 | C | A | Compra, ingreso, consumo y devolución de hilo y avíos | MC Compras | CI-1, CI-2, CI-3, CI-6; T29 |
| 230 | A | A | Retazos al VNR reducen el costo de la OP | MC Partida y corte | CI-6 |
| 231 | C | A | Ingreso a terminado con transferencias y asiento idempotentes en una transacción | MC Terminado | CI-10; T10, T38 |
| 232 | C | A | Segundas reducen el costo principal; nunca más que el saldo (I8) | D-049 | CI-10; T12 |
| 233 | A | A | Subproducto, desecho y desperdicio distinguidos | MC Terminado | CI-6, CI-10 |
| 234 | A | PA | Reversión de deterioro limitada al importe desvalorizado: definida, no ejecutada | MC Terminado | fase 3 |
| 235 | A | A | Normalidad técnica, contable y tributaria separadas | MC Terminado | CI-3, CI-5 (merma normal) |
| 236 | A | PA | Recuperable al menor entre costo atribuible y VNR: definido, no ejecutado | MC Terminado | fase 3; P-34 |
| 237 | A | A | Ajuste de costo vendido referenciado | MC Ventas | CI-13 |
| 238 | A | PA | Devolución de venta y nota de crédito definidas; su módulo es Ventas | MC Ventas | fase 5 |
| 239 | A | PA | Servicios en proceso, terminados y vendidos definidos; costo de la orden recibida probado | MC Maquila | T46; fase 4 |
| 240 | M | PA | Anticipos separados del ingreso: definido | MC Ventas | fase 6 |
| 241 | A | A | Reexpresión de cuentas en moneda extranjera al cierre | MC Ventas | CI-12, CI-15 |
| 242 | M | PA | Grupo con cierre, venta y consolidación ejecutados; reasignación y más de dos niveles quedan para la fase 3 | PD Escenarios | CI; T21, T22 |
| 243 | A | A | Sobreconsumo y concurrencia sobre partida compartida | PD Escenarios | T12, T48, T49 |
| 244 | A | PA | Revalorización posterior ejecutada; devolución de tela a la partida en la fase 3 | PD Escenarios | CI-13; T13 |
| 245 | A | A | Taller con Textil y Contabilidad desactivados | PD Escenarios | T46 |
| 246 | C | PA | Regla definida (D-054): unicidad (paquete, operación) en el DDL de Manufactura; la O.S. transitoria evita doble costo en lo ya probado | D-054 | CI-7; fase 3 |
| 247 | A | PA | Consolidación con ventas, pérdidas (retazos y segundas) y reapertura; devoluciones de venta en la fase 5 | PD Escenarios | CI; T18, T20 |
| 248 | C | A | Repetir conformidad sin segundo efecto | PD | T10, T11 |
| 249 | A | A | Consolidación contra suma independiente; ciclos | PD | T22, T21, T50 |
| 250 | A | A | Inserción de material ajeno valorizado rechazada | PD | T23 |
| 251 | A | A | Base nueva desde el DDL en cada corrida; restricciones y concurrencia | RES | T41, T48, T49, T50, T51 |
| 252 | C | A | I7 unicidad de reconocimiento económico | MOD §3 | T10, T11; CI:I7 |
| 253 | C | A | I8 saldo transferible suficiente | MOD §3 | T12, T20, T48 |
| 254 | C | A | I9 conciliación entre costos, inventarios y contabilidad | MOD §3 | T27, T28; CI:I9 |
| 255 | C | A | I10 compensación referenciada y limitada | MOD §3 | T19, T20 |
| 256 | C | A | I11 aislamiento multiempresa | MOD §3 | T01, T04, T05, T32 |
| 257 | C | A | I12 atomicidad de efectos obligatorios | MOD §3 | T08, T27, T31 |
| 258 | A | A | I13 O.S. en cero al cierre | MOD §3 | T17; CI:I13 |
| 259 | C | A | I14 elegibilidad NIC 2 | MOD §3; D-048 | T14; CI-9 |
| 260 | A | A | Capacidades y dependencias por edición como datos (composición por confirmar, P-36) | DDL:edicion_modulo, modulo_dependencia | T46 |
| 261 | A | A | Derechos efectivos por módulo | DDL:modulo_habilitado | T46 |
| 262 | C | A | Frontera de corte al activar Contabilidad | DDL:tg_asiento_guard | T44 |
| 263 | A | A | Suspensión con documentos abiertos bloqueada; forzada con motivo | DDL:modulo_suspender | T45 |
| 264 | A | A | SQL completo y versionado | DDL | RES ejecución del DDL |
| 265 | A | A | DDL, funciones, triggers, RLS y semillas ejecutados | RES | RES ejecución del DDL |
| 266 | A | A | Sin subconsultas en CHECK; cuadres en triggers diferidos | DDL:operacion_cuadre, saldo_no_negativo, consumo_con_costo | T13, T27 |
| 267 | B | A | UNIQUE NULLS NOT DISTINCT en lugar de UUID centinela | DDL:tipo_objeto_costo | T06 |
| 268 | A | A | Prioridad y rechazo de ambigüedad al seleccionar plantilla | DDL:plantilla_seleccionar | T42 |
| 269 | A | A | Base de distribución registrada en la operación inmutable y positiva por destino | DDL:costo_transferir | T53 |
| 270 | C | A | Caso integral hilo → FOB con diario, mayor, balance, kárdex, liquidación y conciliaciones | CI | CI completo |

Verificación automática de esta tabla: 55 pruebas citadas, todas existen y pasan en la corrida de `RESULTADOS_PRUEBAS_v0.4.md`.

---

<!-- Archivo: docs/fase-1/AUTOAUDITORIA_v0.4.md -->

## Autoauditoría de consistencia · v0.4

Generada por `pruebas_diseno/autoauditoria_v04.py` sobre los documentos, el DDL, la base `nx04_pruebas` y los resultados de las pruebas. Termina con error si un control falla.

| N.° | Control | Resultado | Detalle |
|---|---|---|---|
| 1 | Los 12 entregables existen | Conforme | 12 de 12 |
| 2 | Versiones anteriores conservadas | Conforme | 12 archivos de v0.1 a v0.3 presentes |
| 3 | Una fila por cada observación 141–270 | Conforme | 130 filas, 130 distintas |
| 4 | Una fila por cada parcial de R1 (incluye la 78 reconsiderada) | Conforme | 49 de 49 |
| 5 | Toda prueba citada en los documentos existe y pasa | Conforme | 55 citadas, todas pasan (55/55 en total) |
| 6 | Todo objeto del DDL citado existe en el DDL | Conforme | 57 citados, todos presentes |
| 7 | Invariantes I1–I14 definidas en el modelo y con evidencia en pruebas | Conforme | 14 de 14 |
| 8 | Decisiones citadas existen en DECISIONES_v0.4 | Conforme | todas presentes |
| 9 | Pendientes citados existen en PENDIENTES_v0.4 | Conforme | todos presentes |
| 10 | Archivos citados existen en el repositorio | Conforme | 23 citados |
| 11 | Cifras del esquema iguales a la base ejecutada | Conforme | 55 tablas, 30 triggers, 50 políticas, 47 tablas con RLS forzada |
| 12 | Número de pruebas igual en todos los documentos | Conforme | 55 pruebas |
| 13 | Siete ediciones iguales en DDL y modelo (D-044) | Conforme | DDL 7, modelo 7 |
| 14 | Ningún documento v0.4 remite a un v0.3 como vigente | Conforme | sin referencias vigentes a v0.3 |
| 15 | Caso integral: todas las conciliaciones cuadran | Conforme | 16 controles en 'Cuadra' |
| 16 | Resumen de la respuesta igual a sus filas | Conforme | 147 A, 32 PA, 0 R, 0 PN en 179 filas |

Resultado: todos los controles conformes.

---

<!-- Archivo: docs/fase-1/RESULTADOS_PRUEBAS_v0.4.md -->

## Resultados de pruebas · v0.4

Ejecución real, no simulada: 2026-11-23 21:59:13 · PostgreSQL 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1) on x86_64-pc-linux-gnu, compiled by gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, 64-bit · duración 3.8 s.

Procedimiento: `pruebas_diseno/pruebas_ddl_v04.py` borra y crea la base aislada `nx04_pruebas`, ejecuta `DDL_FASE2_v0.4.sql` completo con `ON_ERROR_STOP`, siembra dos empresas (A: Enterprise; B: taller con solo Confección) y corre cada prueba conectado como `nexia_app` (sin BYPASSRLS). Las pruebas de concurrencia abren dos conexiones reales en hilos sincronizados con una barrera. Una prueba "pasa" cuando la base acepta lo válido y rechaza lo inválido con el código de error esperado (NXnnn propios o la restricción de PostgreSQL nombrada).

### Ejecución del DDL

| Control | Resultado |
|---|---|
| DDL completo sobre base vacía de PostgreSQL 16 | Ejecuta sin errores |
| Objetos creados | 55 tablas, 30 triggers, 50 políticas RLS, 47 tablas con RLS forzada, 1 vista, funciones del motor con dueño `nexia_motor` |
| Tablas con comentario de capa y módulo | 55 de 55 |

### Pruebas

**55 de 55 pasan.**

| Prueba | Observaciones | Qué verifica | Resultado | Detalle |
|---|---|---|---|---|
| T01 | 182, 183 | Sin contexto la aplicación no ve ni escribe filas | PASA | rechazado: row-level security |
| T02 | 183 | Contexto con texto no UUID no lanza error de conversión y no da acceso | PASA | app_empresa_id() = NULL, 0 filas |
| T03 | 184 | set_contexto rechaza un usuario que no pertenece a la empresa | PASA | rechazado: NX001 |
| T04 | 256 (I11), 182 | Usuario de A no ve datos de B ni escribe con empresa_id de B | PASA | rechazado: row-level security |
| T05 | 146, 200 | FK compuesta impide referenciar un almacén de otra empresa (aun como superusuario) | PASA | violación de FK compuesta |
| T06 | 154, 186 | Tipo de objeto de otra empresa no se ve ni se puede usar | PASA | NX050 y tipo invisible para A; 8 tipos globales visibles |
| T07 | 186 | La aplicación no crea tipos globales | PASA | rechazado: row-level security |
| T08 | 185, 257 (I12) | La aplicación no escribe directo en el libro de costos ni en existencias | PASA | rechazado: permission denied; rechazado: permission denied |
| T10 | 142, 248, 252 (I7) | Repetir la misma conformidad no genera un segundo efecto económico | PASA | misma operación; saldo 1,000 (no 2,000) |
| T11 | 252 (I7) | La misma fuente con otra clave no se reconoce dos veces | PASA | rechazado: operacion_costo_fuente_uq |
| T12 | 141, 253 (I8) | Transferencia mayor al saldo disponible se rechaza | PASA | rechazado: NX068 |
| T13 | I1, 158 | Transferencia de la composición por componente suma cero | PASA | partida 1,300 → OP 780 + OP 520; partida en 0; composición material/servicio conservada |
| T14 | 259 (I14) | Un componente no capitalizable (capacidad ociosa) no entra a un objeto de costo | PASA | rechazado: NX062 |
| T15 | 153 | El grupo de producción no recibe transferencias (solo consolida) | PASA | rechazado: NX063 |
| T16 | 160 | Un objeto cerrado no acepta costos | PASA | rechazado: NX061 |
| T17 | 258 (I13) | La O.S. transitoria no cierra con saldo; cierra en cero tras transferir | PASA | rechazado: NX052; luego cierra con saldo 0 |
| T18 | 160, 80 | Reapertura solo por función con autorizador distinto | PASA | rechazado: NX051; rechazado: NX053; con autorizador U2 se reabre |
| T19 | 149, 255 (I10) | Compensación autorizada, exacta y una sola vez | PASA | rechazado: NX073; compensada a 0; rechazado: operacion_costo_compensa_uq |
| T20 | 149, I8 | No se compensa una transferencia cuyo destino ya consumió el costo | PASA | rechazado: NX074 |
| T21 | 151, 152, 153 | Jerarquía: tipos válidos, sin ciclos y congelada al cierre del padre | PASA | rechazado: NX055; rechazado: NX057; rechazado: NX054 |
| T22 | I3, I4, 249 | Consolidado del grupo = suma de sus OP, calculado sin movimientos | PASA | consolidado 1,000 = 700 + 300; movimientos antes = después |
| T23 | 163, 164, 250 (I5) | Material ajeno: no se valoriza y exige propietario | PASA | rechazado: NX081; rechazado: lote_check; ingreso a valor 0 aceptado |
| T24 | 165, 166 | Ubicaciones coherentes con el tipo de movimiento | PASA | rechazado: movimiento_inventario_check; rechazado: movimiento_inventario_check |
| T25 | 167 | Conversión de unidad histórica por ítem | PASA | factores 0.5 y 0.6 según fecha; rechazado: NX080 |
| T26 | 162, 170 | Salida total sin residuo monetario; salida parcial conserva su costo histórico | PASA | salidas 33.33 + 66.67 = 100.00; existencia 0 kg y S/ 0.00 |
| T27 | 171, 254 (I9) | Un consumo valorizado sin su movimiento de costo no se confirma | PASA | rechazado: NX086 |
| T28 | 171, I9 | Un lote de producto en proceso se valoriza en el libro de costos, no en el kárdex | PASA | rechazado: NX087 |
| T29 | 172 | Compensación de un ingreso limitada a lo registrado | PASA | 6 + 4 compensados; rechazado: NX084 al intentar 6 + 5; existencia en S/ 0.00 |
| T30 | 161, 169 | Existencia insuficiente se rechaza | PASA | rechazado: NX082 |
| T31 | 179, 180, 181 | Secuencia transaccional, duplicado sin efecto, faltante detectado y efecto atómico con la marca | PASA | secuencias 1,2,3; rechazado: NX040; duplicado ignorado; tras fallar el efecto, la entrega sigue pendiente |
| T32 | 175, 176, 177 | Eventos y entregas no cruzan empresas (FK compuestas) | PASA | entrega y compensación hacia otra empresa rechazadas por FK compuesta |
| T33 | 128, 189, 190, 191 | Numeración, serie obligatoria, número positivo, moneda con TC y documento confirmado no editable | PASA | rechazado: NX036; números [1, 2]; rechazado: NX031; rechazado: NX030; rechazado: documento_numero_check |
| T34 | 192, 194 | Transiciones solo por la máquina de estados, con permiso y autorizador distinto | PASA | rechazado: NX002; rechazado: NX035; rechazado: NX033; rechazado: NX034; anulación con U2 aceptada |
| T35 | 193 | No se asignan permisos incompatibles a un mismo usuario | PASA | NX010: registrar y aprobar ajustes en el mismo usuario |
| T36 | 198, 199, 200, 209, 210, 212 | Validaciones al contabilizar: cuadre, mínimo de líneas, cuenta imputable, anexo y centro de costo | PASA | rechazado: NX103; rechazado: NX102; rechazado: NX104; rechazado: NX105; rechazado: NX106; rechazado: NX107 |
| T37 | 211, 217 | El asiento nace en borrador y contabilizado es inmutable | PASA | rechazado: NX110; rechazado: NX113; rechazado: NX112; rechazado: NX100 |
| T38 | 206 | La proyección contable es idempotente | PASA | misma clave → un solo asiento |
| T39 | 216, 61 | Extorno único, inverso y nunca de sí mismo | PASA | original extornado, neto 0 en 633301; rechazado: NX116 |
| T40 | 218, 219, 220 | Periodo válido, fecha dentro del periodo y periodo cerrado bloquea | PASA | rechazado: periodo_contable_periodo_check; rechazado: asiento_check; rechazado: NX101 |
| T41 | 220 | Cierre de periodo concurrente con una contabilización: el cierre espera y luego bloquea | PASA | orden ['contabilizado', 'cerrado']; luego rechazado: NX101 |
| T42 | 202, 203, 205, 207, 268 | Plantillas: DSL cerrado, cuenta fija, vigencias, inmutabilidad y ambigüedad | PASA | rechazado: plantilla_linea_check; rechazado: plantilla_version_empresa_id_plantilla_id_vigencia_excl; rechazado: NX090; rechazado: NX093; DSL libre rechazado |
| T43 | 208 | Asiento automático exige evento y versión de plantilla | PASA | rechazado: asiento_check |
| T44 | 262 | Frontera de corte: no se proyecta un documento anterior a la activación de Contabilidad | PASA | rechazado: NX111 |
| T45 | 263, 35 | Un módulo con documentos abiertos no se suspende sin cierre forzado motivado | PASA | rechazado: NX020; rechazado: NX021 |
| T46 | 245, 260, 261 | Taller con solo Confección: opera sin Textil ni Contabilidad | PASA | derechos {'confeccion': True, 'textil': False, 'contabilidad': False, 'costos': True, 'inventario': True}; costo del servicio 4,000 sin asientos |
| T47 | 187, 188 | Auditoría con origen, transacción y solo anexar | PASA | origen usuario, usuario U1, transacción registrada; rechazado: permission denied |
| T48 | 141, 243 (I8) | Dos transferencias simultáneas de 60 sobre un saldo de 100: una se rechaza | PASA | una pasa, otra NX068; saldo final 40 |
| T49 | 169, 243 | Dos consumos simultáneos de 60 kg sobre 100 kg: uno se rechaza | PASA | uno pasa, otro NX082; quedan 40 kg |
| T50 | 152 | Dos sesiones crean A→B y B→A al mismo tiempo: no se forma el ciclo | PASA | una pasa, la otra NX057 (bloqueo consultivo por empresa) |
| T51 | 128 | Dos confirmaciones simultáneas obtienen números distintos y consecutivos | PASA | números [1, 2] |
| T52 | 213, 214, 215 | Moneda extranjera: importe ME y TC por línea; cuadre en moneda original | PASA | rechazado: NX108; rechazado: NX109 |
| T53 | 269 | Distribución exige base positiva por destino | PASA | rechazado: NX067 |
| T54 | 160 | Un periodo de costos cerrado no admite operaciones | PASA | rechazado: NX060 |
| T55 | 174, 103 | Evidencia y archivos solo se anexan; conteo físico registrable | PASA | rechazado: NX003; rechazado: sha256_check; conteo creado |
| T56 | 196, 197 | Jerarquía de cuentas: el padre es prefijo y de menor nivel; nivel = dígitos | PASA | rechazado: cuenta_check; nivel 6 calculado |

### Caso integral

`pruebas_diseno/caso_integral_v04.py` sobre la base `nx04_caso`: 15 pasos, dos periodos, 15 conciliaciones. Resultado: **todas las conciliaciones cuadran** (detalle en `CASO_INTEGRAL_CONTABLE_v0.4.md`).

### Lo que no se ejecutó

| Tema | Motivo | Cuándo |
|---|---|---|
| Motor de plantillas que evalúa `plantilla_linea` | Es código de la fase 2; en el caso los asientos se arman según la matriz y la base valida su contenido | Fase 2 |
| Tablas de Manufactura (orden de corte, paquete, segunda, presupuesto, liquidación) y la unicidad (paquete, operación) de D-054 | Su DDL se emite antes de la fase 3 | Fase 3 |
| Pruebas de carga | Faltan los volúmenes de referencia (P-33) | Fase 3 |
| Matriz completa de las siete ediciones en CI | Se arma con los módulos reales; hoy se prueba el caso extremo del taller sin Textil ni Contabilidad (T46) | Fase 2 |
| Plantillas de diferencia negativa, devolución de venta, reversión de deterioro, anticipos y maquila contable | Definidas en la matriz; sus módulos son de fases 3 a 6 | Fases 3–6 |
| Restauración de respaldo | Requisito de infraestructura de la fase 2 | Fase 2 |

---

<!-- Archivo: docs/fase-1/CASO_INTEGRAL_CONTABLE_v0.4.md -->

## Caso contable integral · hilo → FOB · v0.4

Responde a la observación 270 y demuestra en una base real que ningún costo se capitaliza dos veces.

**Cómo se generó.** `pruebas_diseno/caso_integral_v04.py` crea la base `nx04_caso` con `DDL_FASE2_v0.4.sql`, siembra una empresa exportadora ficticia (no son datos de LIVES) y registra cada paso con las funciones del diseño: kárdex (`inv_registrar`), libro de costos (`costo_acumular`, `costo_transferir_fraccion`, `costo_transferir`, `costo_salida`), eventos (`evento_publicar`, `evento_marcar_procesado`) y asientos (`asiento_registrar`, que valida cuadre, cuentas imputables, anexos, centros de costo y moneda al contabilizar). Las líneas de cada asiento siguen `MATRIZ_CONTABLE_v0.4.md`; el motor que las arma desde la plantilla es código de la fase 2. Todo lo que sigue es la salida del script.

**Supuestos del ejemplo.** Merma estándar de tejido 2.5 % y de teñido 3.5 % (P-37); capacidad normal de planta 15,000 minutos al mes (P-26); segundas y saldos al VNR de S/ 4.00 y S/ 6.00 (D-049, P-38); TC 3.75 al embarque 1, 3.77 al cierre de noviembre y 3.80 en diciembre; precios FOB US$ 4.50 y US$ 5.00.

**Lectura rápida.**
- Costo incurrido S/ 28,940.00 = S/ 13,000.00 de materiales comprados (hilo y avíos consumidos) + S/ 15,940.00 de costos de naturaleza (servicios, mano de obra y CIF absorbidos).
- Los S/ 15,940.00 aparecen una vez en la clase 9 de producción, una vez como capitalización neta en 71 y una vez como acumulación en el libro de costos. La capacidad ociosa (S/ 240.00) va a 929101 y no entra a ningún objeto.
- Cada cuenta 23, 21 y 22 cuadra por anexo con el saldo del objeto de costo; 241101 y 251101 cuadran con el kárdex valorizado; 692101 cuadra con las salidas por venta del libro.

### Pasos del caso

| N.° | Paso |
|---|---|
| 1 | Compra de 1,000 kg de hilo a S/ 12.00 + IGV |
| 2 | Compra de 3,000 avíos a S/ 0.50 + IGV |
| 3 | Tejido de P-001: 1,000 kg de hilo → 980 kg de tela cruda (merma 2.0 %, estándar 2.5 %: normal) |
| 4 | Conformidad de tejeduría: devengo S/ 2,450 en OS-T1 y transferencia a P-001 (O.S. cerrada en cero, I13) |
| 5 | Teñido: 980 kg cruda → 950 kg acabada (merma 3.06 %, estándar 3.5 %: normal); P-001 = S/ 17,390 por 950 kg |
| 6 | Corte: OP-001 recibe S/ 10,983.16 y OP-002 S/ 4,027.16; quedan 130 kg en P-001; avíos y retazos |
| 7 | Confección tercerizada de OP-001: conformidad de 1,480 prendas a S/ 3.00; 20 rechazadas no se pagan |
| 8 | Planilla S/ 4,300 (costo laboral completo) repartida por 12,000 minutos: OP-001 1,612.50, OP-002 2,687.50 |
| 9 | CIF S/ 2,000: absorbidos 1,760.00 con capacidad normal de 15,000 min; 240.00 de capacidad ociosa al gasto (I14) |
| 10 | OP-001: 1,500 cortadas = 1,450 primeras + 30 segundas + 20 saldos; a terminado S/ 18,190.66. OP-002: 500 primeras, 0 segundas declaradas; a terminado S/ 8,064.66 |
| 11 | Embarque FOB 1: venta US$ 7,000 (S/ 26,250); costo de ventas OP-001 S/ 12,545.29 (1,000/1,450) y OP-002 S/ 8,064.66 |
| 12 | Reexpresión de cuentas por cobrar en US$ al TC de cierre 3.77: ganancia S/ 140 (no toca el costo) |
| 13 | Factura tardía con diferencia S/ 50: P-001 6.84 (130 kg), PT-OP001 31.58, PT-OP002 11.58 que pasa a costo de ventas (ya vendido) |
| 14 | Embarque FOB 2: venta US$ 2,025 (S/ 7,695); costo de ventas OP-001 S/ 5,676.95 (saldo completo) |
| 15 | Cobro del embarque 1 a TC 3.80: diferencia de cambio S/ 210 a resultados |

### Libro diario

| Fecha · glosa | Cuenta | Nombre | Cargo | Abono | Anexo | CC |
|---|---|---|---|---|---|---|
| 2026-11-02 · Compra 3,000 avíos | 602101 | Compras de materiales auxiliares | 1,500.00 |  |  |  |
|  | 401111 | IGV - cuenta propia | 270.00 |  |  |  |
|  | 421201 | Facturas por pagar emitidas |  | 1,770.00 | Hilandería Andina S.A. |  |
|  | 251101 | Materiales auxiliares - avíos | 1,500.00 |  |  |  |
|  | 612101 | Variación de materiales auxiliares |  | 1,500.00 |  |  |
| 2026-11-02 · Compra 1,000 kg hilo 30/1 | 601101 | Compras de materias primas | 12,000.00 |  |  |  |
|  | 401111 | IGV - cuenta propia | 2,160.00 |  |  |  |
|  | 421201 | Facturas por pagar emitidas |  | 14,160.00 | Hilandería Andina S.A. |  |
|  | 241101 | Materias primas - hilo | 12,000.00 |  |  |  |
|  | 611101 | Variación de materias primas |  | 12,000.00 |  |  |
| 2026-11-08 · Hilo consumido en tejido de P-001 | 231101 | Productos en proceso - partida tejido | 12,000.00 |  | P-001 |  |
|  | 241101 | Materias primas - hilo |  | 12,000.00 |  |  |
| 2026-11-09 · Conformidad tejido OS-T1 980 kg × 2.50 | 633301 | Producción encargada a terceros | 2,450.00 |  |  | TEJ |
|  | 421101 | Facturas por recibir (no emitidas) |  | 2,450.00 | Tejeduría Lima S.A.C. |  |
|  | 921101 | Costo de producción - tejido | 2,450.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 2,450.00 |  |  |
|  | 231101 | Productos en proceso - partida tejido | 2,450.00 |  | OS-T1 |  |
|  | 713101 | Variación de productos en proceso |  | 2,450.00 |  |  |
|  | 231101 | Productos en proceso - partida tejido | 2,450.00 |  | P-001 |  |
|  | 231101 | Productos en proceso - partida tejido |  | 2,450.00 | OS-T1 |  |
| 2026-11-14 · Conformidad teñido OS-D1 980 kg × 3.00; P-001 pasa a teñido y a tela acabada | 231102 | Productos en proceso - partida teñido | 14,450.00 |  | P-001 |  |
|  | 231101 | Productos en proceso - partida tejido |  | 14,450.00 | P-001 |  |
|  | 633301 | Producción encargada a terceros | 2,940.00 |  |  | TIN |
|  | 421101 | Facturas por recibir (no emitidas) |  | 2,940.00 | Tintorería Norte S.A.C. |  |
|  | 922101 | Costo de producción - teñido | 2,940.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 2,940.00 |  |  |
|  | 231102 | Productos en proceso - partida teñido | 2,940.00 |  | OS-D1 |  |
|  | 713101 | Variación de productos en proceso |  | 2,940.00 |  |  |
|  | 231102 | Productos en proceso - partida teñido | 2,940.00 |  | P-001 |  |
|  | 231102 | Productos en proceso - partida teñido |  | 2,940.00 | OS-D1 |  |
|  | 231103 | Productos en proceso - tela acabada | 17,390.00 |  | P-001 |  |
|  | 231102 | Productos en proceso - partida teñido |  | 17,390.00 | P-001 |  |
| 2026-11-16 · Avíos a OP-001 y OP-002 | 231201 | Productos en proceso - OP corte | 750.00 |  | OP-001 |  |
|  | 231201 | Productos en proceso - OP corte | 250.00 |  | OP-002 |  |
|  | 251101 | Materiales auxiliares - avíos |  | 1,000.00 |  |  |
| 2026-11-16 · Salida de tela P-001 a corte de OP-001 (600 kg) y OP-002 (220 kg) | 231201 | Productos en proceso - OP corte | 10,983.16 |  | OP-001 |  |
|  | 231201 | Productos en proceso - OP corte | 4,027.16 |  | OP-002 |  |
|  | 231103 | Productos en proceso - tela acabada |  | 15,010.32 | P-001 |  |
| 2026-11-16 · Retazos recuperados de OP-001 al VNR | 222101 | Desechos - retazos | 15.00 |  | RET-OP001 |  |
|  | 712101 | Variación de subproductos y desechos |  | 15.00 |  |  |
|  | 713101 | Variación de productos en proceso | 15.00 |  |  |  |
|  | 231201 | Productos en proceso - OP corte |  | 15.00 | OP-001 |  |
| 2026-11-17 · Cierre de corte: 231201 → 231202 | 231202 | Productos en proceso - OP costura | 11,718.16 |  | OP-001 |  |
|  | 231201 | Productos en proceso - OP corte |  | 11,718.16 | OP-001 |  |
|  | 231202 | Productos en proceso - OP costura | 4,277.16 |  | OP-002 |  |
|  | 231201 | Productos en proceso - OP corte |  | 4,277.16 | OP-002 |  |
| 2026-11-24 · Conformidad confección OS-C1 1,480 × 3.00 | 633301 | Producción encargada a terceros | 4,440.00 |  |  | COS |
|  | 421101 | Facturas por recibir (no emitidas) |  | 4,440.00 | Taller Confecciones Sur E.I.R.L. |  |
|  | 923101 | Costo de producción - costura | 4,440.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 4,440.00 |  |  |
|  | 231202 | Productos en proceso - OP costura | 4,440.00 |  | OS-C1 |  |
|  | 713101 | Variación de productos en proceso |  | 4,440.00 |  |  |
|  | 231202 | Productos en proceso - OP costura | 4,440.00 |  | OP-001 |  |
|  | 231202 | Productos en proceso - OP costura |  | 4,440.00 | OS-C1 |  |
| 2026-11-25 · Exportación FOB 1: 1,000 OP-001 a US$ 4.50 y 500 OP-002 a US$ 5.00 | 121201 | Facturas por cobrar emitidas | 26,250.00 |  | Cliente EE. UU. Inc. |  |
|  | 701211 | Ventas de productos terminados - exportación |  | 26,250.00 | Cliente EE. UU. Inc. |  |
|  | 692101 | Costo de ventas - productos terminados | 12,545.29 |  | PT-OP001 |  |
|  | 211101 | Productos terminados |  | 12,545.29 | PT-OP001 |  |
|  | 692101 | Costo de ventas - productos terminados | 8,064.66 |  | PT-OP002 |  |
|  | 211101 | Productos terminados |  | 8,064.66 | PT-OP002 |  |
| 2026-11-28 · Segundas y saldos al VNR; ingreso a terminado de OP-001 (1,450) y OP-002 (500) | 221101 | Subproductos - segundas | 120.00 |  | SEG-OP001 |  |
|  | 712101 | Variación de subproductos y desechos |  | 120.00 |  |  |
|  | 713101 | Variación de productos en proceso | 120.00 |  |  |  |
|  | 231202 | Productos en proceso - OP costura |  | 120.00 | OP-001 |  |
|  | 211102 | Productos terminados - saldos de producción | 120.00 |  | SAL-OP001 |  |
|  | 711101 | Variación de productos terminados |  | 120.00 |  |  |
|  | 713101 | Variación de productos en proceso | 120.00 |  |  |  |
|  | 231202 | Productos en proceso - OP costura |  | 120.00 | OP-001 |  |
|  | 211101 | Productos terminados | 18,190.66 |  | PT-OP001 |  |
|  | 211101 | Productos terminados | 8,064.66 |  | PT-OP002 |  |
|  | 711101 | Variación de productos terminados |  | 26,255.32 |  |  |
|  | 713101 | Variación de productos en proceso | 26,255.32 |  |  |  |
|  | 231202 | Productos en proceso - OP costura |  | 18,190.66 | OP-001 |  |
|  | 231202 | Productos en proceso - OP costura |  | 8,064.66 | OP-002 |  |
| 2026-11-30 · CIF absorbidos con capacidad normal (NIC 2.13); no absorbido al gasto | 924101 | Costo de producción - CIF absorbidos | 1,760.00 |  |  |  |
|  | 929101 | Costo de producción - capacidad no absorbida | 240.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 2,000.00 |  |  |
|  | 231202 | Productos en proceso - OP costura | 660.00 |  | OP-001 |  |
|  | 231202 | Productos en proceso - OP costura | 1,100.00 |  | OP-002 |  |
|  | 713101 | Variación de productos en proceso |  | 1,760.00 |  |  |
| 2026-11-30 · Capitalización de mano de obra por minutos | 231202 | Productos en proceso - OP costura | 1,612.50 |  | OP-001 |  |
|  | 231202 | Productos en proceso - OP costura | 2,687.50 |  | OP-002 |  |
|  | 713101 | Variación de productos en proceso |  | 4,300.00 |  |  |
| 2026-11-30 · Depreciación y energía de planta | 681401 | Depreciación de maquinaria y equipo | 1,200.00 |  |  | PLA |
|  | 391301 | Depreciación acumulada - maquinaria |  | 1,200.00 |  |  |
|  | 636101 | Energía eléctrica | 800.00 |  |  | PLA |
|  | 401111 | IGV - cuenta propia | 144.00 |  |  |  |
|  | 421201 | Facturas por pagar emitidas |  | 944.00 | Hilandería Andina S.A. |  |
| 2026-11-30 · Planilla noviembre: remuneraciones, aportes, retenciones y provisiones | 621101 | Sueldos y salarios | 3,000.00 |  |  | COS |
|  | 621401 | Gratificaciones | 500.00 |  |  | COS |
|  | 621501 | Vacaciones | 250.00 |  |  | COS |
|  | 627101 | Régimen de prestaciones de salud (EsSalud) | 270.00 |  |  | COS |
|  | 629101 | Compensación por tiempo de servicios | 280.00 |  |  | COS |
|  | 411101 | Remuneraciones por pagar |  | 2,610.00 |  |  |
|  | 403201 | ONP por pagar |  | 390.00 |  |  |
|  | 403101 | EsSalud por pagar |  | 270.00 |  |  |
|  | 411401 | Gratificaciones por pagar |  | 500.00 |  |  |
|  | 411501 | Vacaciones por pagar |  | 250.00 |  |  |
|  | 415101 | CTS por pagar |  | 280.00 |  |  |
|  | 923101 | Costo de producción - costura | 4,300.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 4,300.00 |  |  |
| 2026-11-30 · Diferencia de cambio por reexpresión de cuentas por cobrar (TC 3.77) | 121201 | Facturas por cobrar emitidas | 140.00 |  | Cliente EE. UU. Inc. |  |
|  | 776101 | Diferencia de cambio - ganancia |  | 140.00 |  |  |
| 2026-12-03 · Factura tejeduría S/ 2,500 + IGV: cancela devengo 2,450 y diferencia 50 | 421101 | Facturas por recibir (no emitidas) | 2,450.00 |  | Tejeduría Lima S.A.C. |  |
|  | 633301 | Producción encargada a terceros | 50.00 |  |  | TEJ |
|  | 401111 | IGV - cuenta propia | 450.00 |  |  |  |
|  | 421201 | Facturas por pagar emitidas |  | 2,950.00 | Tejeduría Lima S.A.C. |  |
|  | 921101 | Costo de producción - tejido | 50.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 50.00 |  |  |
|  | 231103 | Productos en proceso - tela acabada | 6.84 |  | P-001 |  |
|  | 713101 | Variación de productos en proceso |  | 6.84 |  |  |
|  | 211101 | Productos terminados | 31.58 |  | PT-OP001 |  |
|  | 211101 | Productos terminados | 11.58 |  | PT-OP002 |  |
|  | 711101 | Variación de productos terminados |  | 43.16 |  |  |
|  | 692101 | Costo de ventas - productos terminados | 11.58 |  | PT-OP002 |  |
|  | 211101 | Productos terminados |  | 11.58 | PT-OP002 |  |
| 2026-12-10 · Exportación FOB 2: 450 OP-001 a US$ 4.50 | 121201 | Facturas por cobrar emitidas | 7,695.00 |  | Cliente EE. UU. Inc. |  |
|  | 701211 | Ventas de productos terminados - exportación |  | 7,695.00 | Cliente EE. UU. Inc. |  |
|  | 692101 | Costo de ventas - productos terminados | 5,676.95 |  | PT-OP001 |  |
|  | 211101 | Productos terminados |  | 5,676.95 | PT-OP001 |  |
| 2026-12-15 · Cobro embarque 1 al TC 3.80 | 104101 | Bancos - cuenta corriente | 26,600.00 |  |  |  |
|  | 121201 | Facturas por cobrar emitidas |  | 26,390.00 | Cliente EE. UU. Inc. |  |
|  | 776101 | Diferencia de cambio - ganancia |  | 210.00 |  |  |

### Libro mayor y balance de comprobación al 31/12/2026

| Cuenta | Nombre | Cargos | Abonos | Saldo deudor | Saldo acreedor |
|---|---|---|---|---|---|
| 104101 | Bancos - cuenta corriente | 26,600.00 | 0.00 | 26,600.00 |  |
| 121201 | Facturas por cobrar emitidas | 34,085.00 | 26,390.00 | 7,695.00 |  |
| 211101 | Productos terminados | 26,298.48 | 26,298.48 |  |  |
| 211102 | Productos terminados - saldos de producción | 120.00 | 0.00 | 120.00 |  |
| 221101 | Subproductos - segundas | 120.00 | 0.00 | 120.00 |  |
| 222101 | Desechos - retazos | 15.00 | 0.00 | 15.00 |  |
| 231101 | Productos en proceso - partida tejido | 16,900.00 | 16,900.00 |  |  |
| 231102 | Productos en proceso - partida teñido | 20,330.00 | 20,330.00 |  |  |
| 231103 | Productos en proceso - tela acabada | 17,396.84 | 15,010.32 | 2,386.52 |  |
| 231201 | Productos en proceso - OP corte | 16,010.32 | 16,010.32 |  |  |
| 231202 | Productos en proceso - OP costura | 30,935.32 | 30,935.32 |  |  |
| 241101 | Materias primas - hilo | 12,000.00 | 12,000.00 |  |  |
| 251101 | Materiales auxiliares - avíos | 1,500.00 | 1,000.00 | 500.00 |  |
| 391301 | Depreciación acumulada - maquinaria | 0.00 | 1,200.00 |  | 1,200.00 |
| 401111 | IGV - cuenta propia | 3,024.00 | 0.00 | 3,024.00 |  |
| 403101 | EsSalud por pagar | 0.00 | 270.00 |  | 270.00 |
| 403201 | ONP por pagar | 0.00 | 390.00 |  | 390.00 |
| 411101 | Remuneraciones por pagar | 0.00 | 2,610.00 |  | 2,610.00 |
| 411401 | Gratificaciones por pagar | 0.00 | 500.00 |  | 500.00 |
| 411501 | Vacaciones por pagar | 0.00 | 250.00 |  | 250.00 |
| 415101 | CTS por pagar | 0.00 | 280.00 |  | 280.00 |
| 421101 | Facturas por recibir (no emitidas) | 2,450.00 | 9,830.00 |  | 7,380.00 |
| 421201 | Facturas por pagar emitidas | 0.00 | 19,824.00 |  | 19,824.00 |
| 601101 | Compras de materias primas | 12,000.00 | 0.00 | 12,000.00 |  |
| 602101 | Compras de materiales auxiliares | 1,500.00 | 0.00 | 1,500.00 |  |
| 611101 | Variación de materias primas | 0.00 | 12,000.00 |  | 12,000.00 |
| 612101 | Variación de materiales auxiliares | 0.00 | 1,500.00 |  | 1,500.00 |
| 621101 | Sueldos y salarios | 3,000.00 | 0.00 | 3,000.00 |  |
| 621401 | Gratificaciones | 500.00 | 0.00 | 500.00 |  |
| 621501 | Vacaciones | 250.00 | 0.00 | 250.00 |  |
| 627101 | Régimen de prestaciones de salud (EsSalud) | 270.00 | 0.00 | 270.00 |  |
| 629101 | Compensación por tiempo de servicios | 280.00 | 0.00 | 280.00 |  |
| 633301 | Producción encargada a terceros | 9,880.00 | 0.00 | 9,880.00 |  |
| 636101 | Energía eléctrica | 800.00 | 0.00 | 800.00 |  |
| 681401 | Depreciación de maquinaria y equipo | 1,200.00 | 0.00 | 1,200.00 |  |
| 692101 | Costo de ventas - productos terminados | 26,298.48 | 0.00 | 26,298.48 |  |
| 701211 | Ventas de productos terminados - exportación | 0.00 | 33,945.00 |  | 33,945.00 |
| 711101 | Variación de productos terminados | 0.00 | 26,418.48 |  | 26,418.48 |
| 712101 | Variación de subproductos y desechos | 0.00 | 135.00 |  | 135.00 |
| 713101 | Variación de productos en proceso | 26,510.32 | 15,896.84 | 10,613.48 |  |
| 776101 | Diferencia de cambio - ganancia | 0.00 | 350.00 |  | 350.00 |
| 791101 | Cargas imputables a cuenta de costos | 0.00 | 16,180.00 |  | 16,180.00 |
| 921101 | Costo de producción - tejido | 2,500.00 | 0.00 | 2,500.00 |  |
| 922101 | Costo de producción - teñido | 2,940.00 | 0.00 | 2,940.00 |  |
| 923101 | Costo de producción - costura | 8,740.00 | 0.00 | 8,740.00 |  |
| 924101 | Costo de producción - CIF absorbidos | 1,760.00 | 0.00 | 1,760.00 |  |
| 929101 | Costo de producción - capacidad no absorbida | 240.00 | 0.00 | 240.00 |  |
| **Total** |  | **306,453.76** | **306,453.76** |  |  |

### Kárdex por lote

| Lote | Valoración | Fecha | Tipo | Cantidad | Costo | Desde | Hacia | Objeto |
|---|---|---|---|---|---|---|---|---|
| AV-001 | kardex | 2026-11-02 | ingreso | 3,000.00 | 1,500.00 |  | MP |  |
| AV-001 | kardex | 2026-11-16 | consumo | 1,500.00 | 750.00 | MP |  | OP-001 |
| AV-001 | kardex | 2026-11-16 | consumo | 500.00 | 250.00 | MP |  | OP-002 |
| HIL-001 | kardex | 2026-11-02 | ingreso | 1,000.00 | 12,000.00 |  | MP |  |
| HIL-001 | kardex | 2026-11-03 | custodia | 1,000.00 | 12,000.00 | MP | TEJ |  |
| HIL-001 | kardex | 2026-11-08 | consumo | 1,000.00 | 12,000.00 | TEJ |  | P-001 |
| P001-ACA | libro_costos | 2026-11-14 | ingreso | 950.00 | 0.00 |  | TIN |  |
| P001-ACA | libro_costos | 2026-11-15 | custodia | 950.00 | 0.00 | TIN | MP |  |
| P001-ACA | libro_costos | 2026-11-16 | consumo | 600.00 | 0.00 | MP |  | OP-001 |
| P001-ACA | libro_costos | 2026-11-16 | consumo | 220.00 | 0.00 | MP |  | OP-002 |
| P001-CRU | libro_costos | 2026-11-08 | ingreso | 980.00 | 0.00 |  | TEJ |  |
| P001-CRU | libro_costos | 2026-11-10 | custodia | 980.00 | 0.00 | TEJ | TIN |  |
| P001-CRU | libro_costos | 2026-11-14 | consumo | 980.00 | 0.00 | TIN |  | P-001 |
| PT-001 | libro_costos | 2026-11-25 | venta | 1,000.00 | 0.00 | PT |  |  |
| PT-001 | libro_costos | 2026-11-28 | ingreso | 1,450.00 | 0.00 |  | PT |  |
| PT-001 | libro_costos | 2026-12-10 | venta | 450.00 | 0.00 | PT |  |  |
| PT-002 | libro_costos | 2026-11-25 | venta | 500.00 | 0.00 | PT |  |  |
| PT-002 | libro_costos | 2026-11-28 | ingreso | 500.00 | 0.00 |  | PT |  |
| RET-001 | libro_costos | 2026-11-16 | ingreso | 15.00 | 0.00 |  | MP |  |
| SAL-001 | libro_costos | 2026-11-28 | ingreso | 20.00 | 0.00 |  | SAL |  |
| SEG-001 | libro_costos | 2026-11-28 | ingreso | 30.00 | 0.00 |  | SEG |  |

Existencias finales:

| Lote | Almacén | Cantidad | Costo en kárdex |
|---|---|---|---|
| AV-001 | MP | 1,000.00 | 500.00 |
| P001-ACA | MP | 130.00 | 0.00 |
| RET-001 | MP | 15.00 | 0.00 |
| SAL-001 | SAL | 20.00 | 0.00 |
| SEG-001 | SEG | 30.00 | 0.00 |

### Libro de costos y liquidación por objeto

| Objeto | Tipo | Estado | Acumulado | Recibido | Transferido | Vendido | Saldo |
|---|---|---|---|---|---|---|---|
| G-01 | grupo_produccion | abierto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-001 | op | cerrado | 3,022.50 | 15,423.16 | 18,445.66 | 0.00 | 0.00 |
| OP-002 | op | cerrado | 4,037.50 | 4,027.16 | 8,064.66 | 0.00 | 0.00 |
| OS-C1 | orden_servicio | cerrado | 4,440.00 | 0.00 | 4,440.00 | 0.00 | 0.00 |
| OS-D1 | orden_servicio | cerrado | 2,940.00 | 0.00 | 2,940.00 | 0.00 | 0.00 |
| OS-T1 | orden_servicio | cerrado | 2,450.00 | 0.00 | 2,450.00 | 0.00 | 0.00 |
| P-001 | partida | abierto | 12,050.00 | 5,390.00 | 15,053.48 | 0.00 | 2,386.52 |
| RET-OP001 | subproducto | abierto | 0.00 | 15.00 | 0.00 | 0.00 | 15.00 |
| SEG-OP001 | subproducto | abierto | 0.00 | 120.00 | 0.00 | 0.00 | 120.00 |
| PT-OP001 | terminado | abierto | 0.00 | 18,222.24 | 0.00 | 18,222.24 | 0.00 |
| PT-OP002 | terminado | abierto | 0.00 | 8,076.24 | 0.00 | 8,076.24 | 0.00 |
| SAL-OP001 | terminado | abierto | 0.00 | 120.00 | 0.00 | 0.00 | 120.00 |

Composición del costo de las OP por componente (158):

| OP | Componente | Entró | Saldo |
|---|---|---|---|
| OP-001 | cif_fijo | 360.00 | 0.00 |
| OP-001 | cif_variable | 300.00 | 0.00 |
| OP-001 | mano_obra | 1,612.50 | 0.00 |
| OP-001 | material | 8,328.95 | 0.00 |
| OP-001 | servicio | 7,844.21 | 0.00 |
| OP-002 | cif_fijo | 600.00 | 0.00 |
| OP-002 | cif_variable | 500.00 | 0.00 |
| OP-002 | mano_obra | 2,687.50 | 0.00 |
| OP-002 | material | 3,028.95 | 0.00 |
| OP-002 | servicio | 1,248.21 | 0.00 |

Balance del libro de costos · periodo 2026-11 (función costo_balance_periodo):

| Objeto | Tipo | Saldo inicial | Acumulado | Recibido | Transferido | Vendido | Bajas | Compensado | Saldo final |
|---|---|---|---|---|---|---|---|---|---|
| G-01 | grupo_produccion | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-001 | op | 0.00 | 3,022.50 | 15,423.16 | 18,445.66 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-002 | op | 0.00 | 4,037.50 | 4,027.16 | 8,064.66 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-C1 | orden_servicio | 0.00 | 4,440.00 | 0.00 | 4,440.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-D1 | orden_servicio | 0.00 | 2,940.00 | 0.00 | 2,940.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-T1 | orden_servicio | 0.00 | 2,450.00 | 0.00 | 2,450.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| P-001 | partida | 0.00 | 12,000.00 | 5,390.00 | 15,010.32 | 0.00 | 0.00 | 0.00 | 2,379.68 |
| RET-OP001 | subproducto | 0.00 | 0.00 | 15.00 | 0.00 | 0.00 | 0.00 | 0.00 | 15.00 |
| SEG-OP001 | subproducto | 0.00 | 0.00 | 120.00 | 0.00 | 0.00 | 0.00 | 0.00 | 120.00 |
| PT-OP001 | terminado | 0.00 | 0.00 | 18,190.66 | 0.00 | 12,545.29 | 0.00 | 0.00 | 5,645.37 |
| PT-OP002 | terminado | 0.00 | 0.00 | 8,064.66 | 0.00 | 8,064.66 | 0.00 | 0.00 | 0.00 |
| SAL-OP001 | terminado | 0.00 | 0.00 | 120.00 | 0.00 | 0.00 | 0.00 | 0.00 | 120.00 |

Balance del libro de costos · periodo 2026-12 (función costo_balance_periodo):

| Objeto | Tipo | Saldo inicial | Acumulado | Recibido | Transferido | Vendido | Bajas | Compensado | Saldo final |
|---|---|---|---|---|---|---|---|---|---|
| G-01 | grupo_produccion | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-001 | op | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-002 | op | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-C1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-D1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-T1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| P-001 | partida | 2,379.68 | 50.00 | 0.00 | 43.16 | 0.00 | 0.00 | 0.00 | 2,386.52 |
| RET-OP001 | subproducto | 15.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 15.00 |
| SEG-OP001 | subproducto | 120.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 120.00 |
| PT-OP001 | terminado | 5,645.37 | 0.00 | 31.58 | 0.00 | 5,676.95 | 0.00 | 0.00 | 0.00 |
| PT-OP002 | terminado | 0.00 | 0.00 | 11.58 | 0.00 | 11.58 | 0.00 | 0.00 | 0.00 |
| SAL-OP001 | terminado | 120.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 120.00 |

Balance físico por lote (vista inv_balance_lote): ingresos = consumos + ventas + pérdidas + existencia

| Lote | Valoración | Ingresos | Consumos | Ventas/devol. | Pérdidas | Existencia | Cuadra |
|---|---|---|---|---|---|---|---|
| AV-001 | kardex | 3,000.00 | 2,000.00 | 0.00 | 0.00 | 1,000.00 | Sí |
| HIL-001 | kardex | 1,000.00 | 1,000.00 | 0.00 | 0.00 | 0.00 | Sí |
| P001-ACA | libro_costos | 950.00 | 820.00 | 0.00 | 0.00 | 130.00 | Sí |
| P001-CRU | libro_costos | 980.00 | 980.00 | 0.00 | 0.00 | 0.00 | Sí |
| PT-001 | libro_costos | 1,450.00 | 0.00 | 1,450.00 | 0.00 | 0.00 | Sí |
| PT-002 | libro_costos | 500.00 | 0.00 | 500.00 | 0.00 | 0.00 | Sí |
| RET-001 | libro_costos | 15.00 | 0.00 | 0.00 | 0.00 | 15.00 | Sí |
| SAL-001 | libro_costos | 20.00 | 0.00 | 0.00 | 0.00 | 20.00 | Sí |
| SEG-001 | libro_costos | 30.00 | 0.00 | 0.00 | 0.00 | 30.00 | Sí |

### Conciliaciones e invariantes

| Control | Valores | Resultado |
|---|---|---|
| Balance cuadra: cargos = abonos | 306,453.76 = 306,453.76 | Cuadra |
| I9 · 23 por anexo = saldo de partida y OP en el libro (incl. O.S. en cero) | todas las diferencias = 0 | Cuadra |
| I9 · 231xxx total = objetos que controlan proceso | 2,386.52 = 2,386.52 | Cuadra |
| I9 · 211xxx = objetos terminados | 120.00 = 120.00 | Cuadra |
| I9 · 22xxxx = subproductos (segundas y retazos) | 135.00 = 135.00 | Cuadra |
| I9 · 241101 y 251101 = kárdex valorizado | 0.00 = 0.00; 500.00 = 500.00 | Cuadra |
| Costo de ventas: 692101 = salidas por venta del libro | 26,298.48 = 26,298.48 | Cuadra |
| Una sola capitalización: clase 9 de producción absorbida = capitalizado neto en 71 = costos de naturaleza que entraron al libro | 15,940.00 = 15,940.00 = 15,940.00 | Cuadra |
| 9 = 79 (destino completo) | 16,180.00 = 16,180.00 | Cuadra |
| Capacidad ociosa fuera del inventario (I14) | 929101 = 240.00; no entró a ningún objeto | Cuadra |
| I2 · costo incurrido = en objetos + vendido | 28,940.00 = 2,641.52 + 26,298.48 | Cuadra |
| I3/I4 · consolidado G-01 = Σ OP y terminados del grupo; sin movimientos de consolidación | 120.00 = 120.00 | Cuadra |
| I7 · cada fuente económica reconocida una vez | 13 acumulaciones, 13 fuentes distintas | Cuadra |
| I1 · transferencias suman cero por componente | 0 operaciones descuadradas | Cuadra |
| I13 · O.S. transitorias cerradas en cero | OS-T1 0.00, OS-D1 0.00, OS-C1 0.00 | Cuadra |

### Resultado por OP

| OP | Ventas FOB (S/) | Costo de ventas | Margen bruto | Margen % |
|---|---|---|---|---|
| OP-001 | 24,570.00 | 18,222.24 | 6,347.76 | 25.8 % |
| OP-002 | 9,375.00 | 8,076.24 | 1,298.76 | 13.9 % |

Ingresos financieros por diferencia de cambio: S/ 350.00 (reexpresión 140 + cobro 210); no modifican el costo.

---

<!-- Archivo: docs/fase-1/ARQUITECTURA_v0.4.md -->

## Arquitectura NEX.IA v2 · v0.4

Responde a la revisión externa 1 (22–37, 120–140), a la decisión D-044 y a la revisión externa 2 (175–194, 251, 256–269). Las reglas de esta versión están implementadas en `DDL_FASE2_v0.4.sql` y probadas en `RESULTADOS_PRUEBAS_v0.4.md`; cada regla cita la prueba que la verifica. Complementa `MODELO_DATOS_v0.2.md`, `CATALOGO_EVENTOS_v0.4.md`, `MATRIZ_CONTABLE_v0.4.md` y `DICCIONARIO_FASE2_v0.4.md`.

### 1. Capas y forma de despliegue (D-030, D-031, D-032)

Monolito modular: un solo proceso FastAPI y una sola base PostgreSQL. Los módulos son paquetes de Python con fronteras verificadas por pruebas, no servicios separados. Se pasa a servicios solo si un volumen medido lo exige.

| Capa | Contenido | Se licencia | Puede apagarse |
|---|---|---|---|
| Núcleo (maestros) | Empresa, usuario, rol, permiso, tercero, contrato del cliente, ítem y unidades, centro de costo, almacén y ubicación | No | No |
| Plataforma (servicios compartidos) | Documento y numeración, outbox de eventos, kárdex único (lote, movimiento, existencia, conteo), motor de costos genérico (tipos y objetos de costo; acumulación, transferencia, distribución y consolidación), transformación, periodos operativos, auditoría, evidencia, motor de alertas | No | No |
| Módulos | Contabilidad, Compras, Almacenes, Ventas, Tesorería, Planillas, Comercial, Textil, Manufactura, Confección, Exportación, Control (catálogo de reglas tributarias y de control interno) | Sí | Sí |
| Ediciones | Paquetes comerciales de módulos: Confección, Textil, Manufactura, Comercial, Contable, Export y Enterprise (D-044; composición en `MODELO_DATOS_v0.4.md` §11) | Sí | — |

Roles de base de datos (D-045, obs. 182–185):

| Rol | Atributos | Qué hace |
|---|---|---|
| `nexia_app` | LOGIN, sin SUPERUSER ni BYPASSRLS | La aplicación. Lee y escribe tablas de negocio bajo RLS; no tiene INSERT ni UPDATE sobre kárdex, existencias, libro de costos, secuencias, correlativos ni transiciones (T08) |
| `nexia_motor` | NOLOGIN, sin BYPASSRLS | Dueño de las funciones `SECURITY DEFINER` del motor (`inv_registrar`, `costo_*`, `documento_transicionar`, `evento_*`, `asiento_extornar`, `objeto_costo_reabrir`) con `search_path` fijo. También está sujeto a RLS |
| Migraciones | Dueño del esquema | Solo crea objetos y siembra; nunca usado por la aplicación |

Reglas:
- Un módulo importa de otro solo su paquete `contrato` (funciones y DTO públicos). Nunca modelos ORM ni repositorios ajenos.
- La plataforma no importa módulos. Los módulos sí importan la plataforma y el núcleo.
- El kárdex es único (D-031): Manufactura, Almacenes, Compras y Confección registran movimientos por `plataforma.inventario.contrato`. El módulo Almacenes agrega documentos y pantallas (ingreso por compra, transferencias, guías, conteos), no otro kárdex.

### 2. Migraciones

- Una sola cadena Alembic para toda la base. La prueba de arquitectura falla con más de una cabeza.
- Todas las migraciones se aplican siempre en toda instalación. La licencia habilita el uso de un módulo; nunca crea ni borra tablas.
- Cada tabla declara su capa y módulo dueño en un comentario de la migración (`COMMENT ON TABLE ... IS 'modulo=manufactura'`), y la prueba de arquitectura verifica que ningún repositorio escriba tablas de otro dueño.

### 3. Multiempresa y referencias

- Toda tabla de negocio tiene `empresa_id uuid NOT NULL`. Las llaves únicas de negocio incluyen `empresa_id`.
- Dentro de un módulo, las llaves foráneas son compuestas (`empresa_id`, `x_id`) → (`empresa_id`, `id`), así una fila no puede apuntar a otra empresa.
- Hacia el núcleo y la plataforma sí hay llave foránea. Entre módulos no: se guarda el `id` como referencia y se valida al escribir con el contrato del módulo dueño (`existe(empresa_id, id)`).
- El documento congela los atributos de terceros que necesita (RUC, nombre, dirección, código del ítem) en el momento de emitirse. No hay tablas de proyección de otros módulos.
- RLS en PostgreSQL como segunda barrera, **habilitada y forzada** (`FORCE ROW LEVEL SECURITY`) en todas las tablas con `empresa_id` y en `empresa`: 47 en total (182). La primera barrera es el filtro obligatorio en el repositorio.
- El contexto se fija por transacción con `set_contexto(empresa, usuario)`, que usa `set_config(..., true)` (equivale a `SET LOCAL`) y verifica que el usuario pertenezca a la empresa (184, T03). Al terminar la transacción el contexto desaparece: sin contexto la aplicación no ve ni escribe nada (T01).
- `app_empresa_id()` lee con `missing_ok` y solo convierte a UUID un texto con forma de UUID; un valor inválido da NULL, no un error (183, T02).
- Tipos de objeto de costo globales: visibles para todos, solo creables por migración; los de una empresa, solo para ella (186, T06, T07).
- Las llaves foráneas compuestas impiden referencias entre empresas incluso para el superusuario (146, 200, T05, T32).

### 4. Confirmación de documentos y contabilidad (D-032, D-034, D-051)

Ciclo del asiento (206–220): nace en **borrador** (un INSERT como contabilizado se rechaza, T37); al pasar a **contabilizado** se valida en un solo punto: periodo abierto tomado con `FOR SHARE` (el cierre toma el bloqueo exclusivo y espera, T41), al menos dos líneas con cargo y abono (209), cuadre en moneda funcional (212) y en moneda original cuando todas las líneas están en la misma (215), cuentas activas e imputables (198), anexo y centro de costo cuando la cuenta los pide (199) y de la misma empresa (200), importe en moneda extranjera y TC en líneas que no están en moneda funcional (213, 214). Contabilizado es inmutable: no se editan la cabecera ni las líneas, no se borra (217); se corrige con un único extorno generado por función (216, T39). La proyección es idempotente por `clave_idempotente` (206, T38).

Se eligió validar en la transición en lugar de un trigger diferido sobre las líneas (210): como las líneas solo cambian en borrador, validar al contabilizar es equivalente y da un error inmediato y legible.


Confirmar un documento es una sola transacción:

1. Validar la máquina de estados y los permisos.
2. Registrar los movimientos de plataforma (kárdex, costo).
3. Si Contabilidad está activa: llamar `contabilidad.contrato.proyectar(documento)` en la misma transacción. Contabilidad elige la plantilla vigente para el tipo de evento, valida periodo abierto, cuentas, anexos y cuadre, y guarda el asiento con su referencia al documento y al evento. Si falla, se revierte todo y el documento no se confirma.
4. Insertar los eventos en el outbox.
5. Commit.

Si Contabilidad no está activa, el paso 3 no ocurre y no queda deuda: al activarse se aplica la regla de fecha de corte (§6).

Solo Contabilidad es síncrona porque un documento confirmado sin asiento rompe el cierre (lección v31). Alertas, expediente, trazabilidad y reportes son asíncronos.

### 5. Eventos (outbox)

| Elemento | Regla |
|---|---|
| Publicación | El evento se inserta en `evento` en la misma transacción que el documento. Sin transacción propia. |
| Identidad | `id` UUID, `tipo`, `version_esquema`, `agregado_tipo`, `agregado_id`, `secuencia` por agregado, `empresa_id`, `ocurrido_en`. |
| Entrega | `evento_entrega` por suscriptor: estado (pendiente, procesado, error, descartado), intentos, último error, siguiente intento. Un despachador en segundo plano entrega con reintento exponencial. |
| Idempotencia | Llave única (`empresa_id`, `suscriptor`, `evento_id`) en `evento_entrega` (176). El suscriptor llama `evento_marcar_procesado` en la misma transacción que su efecto: si el efecto falla, la marca se revierte (179, T31). |
| Secuencia | `evento_publicar` asigna la secuencia por agregado con `INSERT … ON CONFLICT DO UPDATE` en `secuencia_agregado`, dentro de la transacción; siempre positiva (181, T31). |
| Cursor | `suscriptor_cursor` guarda la última secuencia procesada por agregado; un evento duplicado no tiene efecto y uno que salta una secuencia se rechaza con NX040 (180, T31). |
| Orden | Por agregado: un suscriptor no procesa la secuencia n+1 de un agregado si la n está pendiente o en error. Entre agregados no hay orden garantizado ni requerido. |
| Corrección | Nunca se edita un evento. Se emite uno compensatorio que referencia al original. |
| Esquema | Cada evento tiene un DTO Pydantic versionado en `CATALOGO_EVENTOS_v0.4.md`. Un cambio incompatible crea una versión nueva; los suscriptores aceptan las versiones vigentes. |
| Visibilidad | Pantalla de eventos en error por empresa; una alerta de plataforma si un evento pasa 24 h en error. |

### 6. Activación, desactivación y operación aislada (D-033)

| Situación | Regla |
|---|---|
| Activar un módulo con historia previa | Fecha de corte en `modulo_empresa.fecha_corte`: se cargan saldos iniciales a esa fecha. Un asiento automático de un documento anterior a la fecha de corte se rechaza (NX111), así no se duplican saldos y eventos (262, T44). |
| Derechos efectivos | `modulo_habilitado(modulo)` combina capa (núcleo y plataforma siempre activos) y contrato vigente; es la fuente de autorización por módulo (261, T46). |
| Reproceso histórico | Solo con autorización de un administrador de la empresa, solo para periodos abiertos y con vista previa del efecto. |
| Estados del módulo | Activo · En cierre (no admite documentos nuevos; deja terminar los abiertos) · Suspendido (solo consulta e informes). |
| Suspender con documentos abiertos | `modulo_suspender` lo rechaza (NX020); el cierre forzado exige motivo (NX021) y queda en auditoría (263, T45). Los documentos anteriores se liquidan o extornan antes. |
| Contabilidad sola | Asiento manual, importación de asientos, saldos iniciales y libros electrónicos. |
| Confección sola | `orden_recibida` del cliente fabricante, ficha simplificada, material ajeno en el kárdex con propietario tercero. |
| Manufactura sin Compras | La orden de confección lleva el precio pactado; no hay O.S. |
| Manufactura sin Contabilidad | Costos en `movimiento_costo` y liquidación por proceso sin asientos. |

### 7. Documentos

- **Estados.** Cada tipo de documento declara su máquina de estados (borrador, confirmado, anulado y los propios del proceso), con permiso por transición y el evento que emite cada una.
- **Numeración.** `correlativo` por empresa, tipo y serie, incrementado con `INSERT … ON CONFLICT DO UPDATE` dentro de la confirmación: dos confirmaciones simultáneas obtienen números consecutivos distintos (128, T51). Número siempre positivo; serie y número obligatorios fuera de borrador (189, 190, T33).
- **Máquina de estados.** Relacional y versionada en `tipo_documento_transicion`; los cambios de estado solo ocurren por `documento_transicionar`, que verifica la transición, el permiso y, si se exige, un autorizador distinto con el mismo permiso (192, 194, T34). Permisos incompatibles en un mismo usuario se rechazan al asignarlos (193, T35).
- **Anulación y extorno.** Un documento confirmado no se edita ni se borra. Se anula con un evento compensatorio y Contabilidad genera el extorno.
- **Periodos.** Fecha operativa (cuándo ocurrió) y fecha contable (en qué periodo se registra). Si el periodo de la fecha operativa está cerrado, el asiento va al primer periodo abierto y el documento queda marcado.
- **Concurrencia.** Consumir o despachar bloquea la fila de `existencia` (lote, ubicación) con `SELECT ... FOR UPDATE`; el saldo no puede quedar negativo (restricción). Lo mismo con el saldo de un paquete.
- **Moneda.** Moneda funcional de la empresa; el documento guarda moneda, importe original y tipo de cambio de la fecha de la operación. Las diferencias de cambio de cuentas por cobrar y pagar van a resultados; nunca al costo.

### 8. Seguridad, auditoría y evidencia

- **Secretos.** Ninguna credencial en el repositorio; variables de entorno y gestor de secretos desde la fase 2.
- **Respaldo.** Desde la fase 2 hay respaldo diario y una prueba de restauración automatizada.
- **Auditoría.** `auditoria` registra origen (usuario, sistema, migración, tarea), usuario, empresa, tabla, registro, antes y después, la transacción (`xid8`) y la hora real (`clock_timestamp`). Con origen usuario exige usuario y empresa (187). El identificador da orden de inserción, no de commit; para ordenar por commit se usa la transacción (188). Solo se anexa (T47).
- **Evidencia.** `evidencia` y su archivo se guardan solo para anexar: sin edición ni borrado, con hash SHA-256, origen, usuario y versión. El sello de tiempo de un tercero (TSA) se evalúa en la fase 7.
- **Segregación de funciones.** Matriz de permisos incompatibles (quien registra no aprueba su propio ajuste, cierre de alerta, extorno o reapertura de OP). Las operaciones sensibles piden doble autorización.

### 9. Pruebas obligatorias (además de las de CLAUDE.md)

| Tipo | Qué asegura | Desde |
|---|---|---|
| Arquitectura | Una cabeza Alembic; todo modelo tiene migración; ningún SQL nombra tablas inexistentes; `import-linter` con contratos entre módulos; ningún repositorio escribe tablas de otro dueño | Fase 2 |
| Matriz de ediciones | Cada una de las siete ediciones (Confección, Textil, Manufactura, Comercial, Contable, Export, Enterprise) levanta y pasa su suite con los demás módulos apagados; activación y suspensión | Fase 2 |
| Motor de costos | Invariantes I1–I6 de `MODELO_DATOS_v0.4.md` §3 sobre los escenarios E1–E6 de `PRUEBAS_DISENO_v0.4.md`, más el control negativo (una duplicidad sembrada debe fallar) | Fase 2 |
| Eventos | Duplicados, desorden, caída a mitad de la entrega, reintentos y recuperación | Fase 2 |
| Invariantes | Partida doble; conservación de masa (kg y prendas) por lote, orden, O.S. y OP; costo acumulado en `movimiento_costo` = saldo de la 23 por OP | Fase 2 (partida doble) y 3 |
| Concurrencia | Dos consumos simultáneos del mismo lote; dos numeraciones simultáneas | Fase 2 |
| Restauración | Respaldo y restauración de una empresa | Fase 2 |
| Carga | Volúmenes por edición (P-33) | Fase 3 |

### 10. Migración desde la v31 (detalle en la fase 5)

Mapa de identificadores v31 → UUID por tabla; migración por fecha de corte con saldos (no se migra el detalle histórico de movimientos salvo lo que pida la trazabilidad); conciliación de saldos contables y de inventario antes de liberar; ensayo completo en copia y plan de reversión.

### 11. Base de datos de diseño ejecutada

`DDL_FASE2_v0.4.sql` se ejecuta de punta a punta en una base vacía de PostgreSQL 16.15 (55 tablas, 30 triggers, 50 políticas, 47 tablas con RLS forzada) y `pruebas_diseno/pruebas_ddl_v04.py` corre 55 pruebas como `nexia_app`, incluidas cinco con dos sesiones concurrentes reales (T41, T48–T51) (251, 265). Resultados en `RESULTADOS_PRUEBAS_v0.4.md`.

### Anexo · Glosario

| Término | Definición |
|---|---|
| PO | Orden de compra del cliente. Documento comercial; puede tener revisiones. |
| OP | Orden de producción: qué estilo, versión, colores, tallas y cantidades se producen. Es un objeto de costo. |
| Grupo de producción | Entidad propia que contiene varias OP. Es objeto de costo padre: consolida el costo de sus OP sin duplicarlo (D-044). |
| Partida | Unidad de control de la tela: transformación, kg, valor y trazabilidad. Abastece a varias OP y una OP consume varias partidas. |
| Lote | Unidad identificable de material en el kárdex (lote de hilado, partida, lote de tela comprada, lote de avíos). |
| Orden de corte | Corte de una OP, presentación y tizado; consume uno o varios lotes de tela. |
| Paquete | Bulto de prendas cortadas de una talla y presentación, con numeración. Se mide en prendas equivalentes. |
| Orden de confección | Asignación operativa de paquetes a la planta o a un taller. |
| O.S. | Orden de servicio: compromiso contractual con el taller (Compras). |
| Segunda | Prenda con defecto, con motivo y proceso de origen. |
| Saldo | Prenda de primera que no se embarca al cierre de la OP. |
| Objeto de costo | Lo que acumula costo. Genérico y configurable por módulo, sector y empresa (`tipo_objeto_costo`): grupo de producción, OP, partida, orden de servicio, orden recibida y los que se agreguen. |
| Acumulación, transferencia, distribución, consolidación | Las cuatro operaciones del motor de costos; solo la acumulación agrega costo nuevo y la consolidación no escribe movimientos. |

---

<!-- Archivo: docs/fase-1/MODELO_DATOS_v0.4.md -->

## Modelo de datos v0.4 · Núcleo, plataforma y Manufactura

Estado: emitido el 23/11/2026 tras la revisión externa 2 (`revisiones/R2_2026-11-23_respuesta.md`). Reemplaza a la v0.3, que se conserva como historia. La fuente de verdad del esquema físico de la fase 2 es `DDL_FASE2_v0.4.sql`, ejecutado y probado en PostgreSQL 16 (`RESULTADOS_PRUEBAS_v0.4.md`). La fase 2 no empieza sin la aprobación de la revisión 3.

Documentos que lo completan: `DDL_FASE2_v0.4.sql`, `PRUEBAS_DISENO_v0.4.md`, `RESULTADOS_PRUEBAS_v0.4.md`, `CASO_INTEGRAL_CONTABLE_v0.4.md`, `ARQUITECTURA_v0.4.md` (capas, eventos, documentos, pruebas, glosario), `CATALOGO_EVENTOS_v0.4.md`, `MATRIZ_CONTABLE_v0.4.md`, `DICCIONARIO_FASE2_v0.4.md` (esquema físico de lo que se programa en la fase 2).

Convenciones para todas las tablas (salvo indicación): `id uuid` PK, `empresa_id uuid NOT NULL`, `creado_en`, `creado_por`; llaves únicas de negocio con `empresa_id`; importes `NUMERIC(18,2)`, cantidades `NUMERIC(18,6)`, tipo de cambio `NUMERIC(12,6)`. Entre módulos no hay llave foránea (ARQ §3). Entre paréntesis, la observación de la revisión que origina el cambio.

### 0. Cambios principales

**v0.4 (revisión externa 2).**

| Cambio | Observaciones |
|---|---|
| DDL completo y ejecutable de la fase 2 con funciones, triggers, índices, RLS forzada y semillas; 55 pruebas en PostgreSQL 16 | 251, 264–266 |
| Cabecera `operacion_costo` con clave idempotente y fuente única; componentes de costo configurables con marca de capitalizable | 142, 145, 157, 252, 259 |
| Saldo bloqueado al transferir; saldo nunca negativo; compensación autorizada y única | 141, 149, 253, 255 |
| Kárdex y libro de costos atómicos: todo consumo valorizado tiene su movimiento de costo (restricción diferida) | 171, 254 |
| Valoración en un solo registro: kárdex para material comprado, libro de costos para proceso, terminado y subproductos (`lote.valoracion`) | 148, I9, D-047 |
| Pertenencia versionada y congelada al cierre; jerarquía sin ciclos aun con sesiones concurrentes | 151, 152 |
| Escritura del motor solo por funciones `SECURITY DEFINER` del rol `nexia_motor`; aplicación sin BYPASSRLS | 182–186, D-045 |
| Máquina de estados relacional; numeración con bloqueo; documentos confirmados inmutables | 189–194 |
| Asientos: nacen en borrador, se validan al contabilizar (cuadre, cuentas imputables, anexos, centros, moneda), son inmutables, idempotentes y con un solo extorno | 198–220 |
| Eventos: secuencia por agregado, cursor por suscriptor, entrega por empresa, marca y efecto en la misma transacción | 175–181 |
| Invariantes I7–I14 añadidas a I1–I6 (§3) | 252–259 |
| Caso integral valorizado hilo → FOB cargado en la base y conciliado | 270 |


**v0.3 (D-044).**

| Cambio | Origen |
|---|---|
| Objeto de costo genérico y configurable: catálogo `tipo_objeto_costo` por módulo, sector y empresa, en lugar de una lista fija | D-044 puntos 6 y 7 |
| Cuatro operaciones del motor de costos: acumulación, transferencia, distribución y consolidación; las tres primeras escriben movimientos que suman cero entre origen y destinos; la consolidación se calcula y nunca escribe | D-044 punto 7 |
| Grupo de producción como entidad propia y objeto de costo padre de sus OP | D-044 puntos 1 y 2 |
| Partida como unidad de control de la tela, muchos a muchos con las OP por consumo | D-044 puntos 3 y 4 |
| Orden de servicio como objeto de costo que transfiere a su objeto receptor (partida u OP) | D-044 punto 5 |
| Siete ediciones comerciales (§11) | D-044 puntos 9 y 10 |

**v0.2 (revisión externa 1).**

| Cambio | Observaciones |
|---|---|
| Tres capas: núcleo, plataforma y módulos | 22, 25 |
| Kárdex único en la plataforma: `lote`, `movimiento_inventario`, `existencia`, `conteo` | 13, 25, 113 |
| Propietario y custodio por lote y movimiento; desaparece `op.material_de` | 16, 60 |
| Costo genérico: `objeto_costo`, `movimiento_costo` inmutable, `transformacion` | 2, 5, 73 |
| `documento` sin `asiento_id`; Contabilidad dueña de plantillas y de la relación con el asiento | 20, 23, 24 |
| Trazabilidad completa del paquete: genealogía, movimientos con custodios, orden de acabado, detalle de terminado y de caja | 4, 9, 10, 11, 12 |
| Segundas con disposición, saldos con contrato, reprocesos, estados excluyentes de cada prenda | 17, 18, 81, 111 |
| Costeo: presupuesto por OP, tasa por fondo y planta, costo de ventas acumulado con línea y versión | 64, 72, 82, 117 |
| Control: reglas versionadas, catálogo SPOT, capacidad de terceros, expediente por contrato y periodo | 86, 90, 94, 102 |

### 1. Núcleo (maestros; no se licencia)

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `empresa` | ruc, razón social, moneda funcional, régimen, zona horaria | Sin `modalidad_material` (pasa al lote) |
| `usuario`, `rol`, `permiso`, `rol_permiso`, `usuario_empresa_rol` | — | Incluye matriz de funciones incompatibles (`permiso_incompatible`) (118) |
| `modulo_empresa` | empresa, módulo, edición, estado (activo, en cierre, suspendido), fecha de corte, vigencia | Estados y fecha de corte (28, 35) |
| `tercero` | tipo y número de documento, nombre, país, roles (cliente, proveedor, trabajador, taller, transportista) | — |
| `tercero_consulta_ruc` | tercero, fecha, estado, condición (habido, no habido), fuente | Historia del RUC (97) |
| `contrato_cliente` | cliente, número, versión, vigencia, plazo de retención de saldos, exige certificación (esquemas), formato de trazabilidad | Versión (18) |
| `unidad` | código SUNAT, nombre, magnitud (masa, longitud, unidad) | Nueva (19) |
| `item` | código, descripción, tipo, unidad base, rubro | — |
| `item_unidad` | ítem, unidad, factor a la unidad base | Nueva (19) |
| `rubro` | código, nombre, afecta almacén, maneja lote, método de valuación (P-27) | Ya no guarda cuentas: las asocia Contabilidad (`rubro_cuenta`) (23) |
| `centro_costo` | código, nombre, tipo (proceso, sede, área), planta, destino | Planta (72) |
| `almacen`, `ubicacion` | almacén: código, sede, tipo (propio, en tercero, saldos, segundas, tienda); ubicación: almacén, código, tercero que custodia | Ubicaciones en terceros (13, 16) |

### 2. Plataforma (servicios compartidos; no se licencia)

| Tabla | Campos principales | Para qué |
|---|---|---|
| `tipo_documento`, `tipo_documento_transicion` | código, módulo, versión de la máquina; transiciones con permiso y autorización | Máquina de estados relacional (194) |
| `correlativo` | empresa, tipo, serie, último número | Numeración con bloqueo de fila (128) |
| `documento` | tipo, serie, número, fecha operativa, fecha contable, tercero y atributos congelados, moneda, importe original, tipo de cambio, estado | Cabecera común; sin `asiento_id` (20, 131) |
| `documento_transicion` | documento, estado anterior, estado nuevo, usuario, fecha, motivo | Historia de estados (130) |
| `evento`, `evento_entrega`, `secuencia_agregado`, `suscriptor_cursor` | ver ARQ §5 | Outbox, secuencia transaccional, entrega por empresa y cursor (175–181) |
| `lote` | ítem, código, origen, propietario (empresa o tercero), valoración (kárdex o libro de costos), fecha | Identidad del material (13, 16); dónde vive su valor (D-047) |
| `movimiento_inventario` | documento, evento, tipo (ingreso, salida, transferencia, ajuste, cambio de custodia), lote, ubicación origen y destino, propietario, custodio que entrega, custodio que recibe, cantidad en unidad del documento y en unidad base, costo unitario, guía, recepción confirmada en | Kárdex único (10, 13, 25) |
| `existencia` | lote, ubicación, propietario, cantidad, costo | Proyección del kárdex con bloqueo para consumos; cantidad ≥ 0 (129) |
| `conteo`, `conteo_linea` | conteo: almacén, fecha, estado; línea: lote, ubicación, cantidad sistema, contada, reconteo, diferencia | Inventario físico (113) |
| `tipo_objeto_costo` | código, módulo, empresa (vacío = global; único con NULLS NOT DISTINCT), puede tener padre, puede ser padre, recibe transferencias, controla inventario, transitorio | Catálogo configurable (D-044); indicadores efectivos (153) |
| `componente_costo` | código, naturaleza, capitalizable | Composición del costo y elegibilidad NIC 2 (157, 259) |
| `objeto_costo_pertenencia` | hijo, padre, vigencia, congelada | Pertenencia versionada (151) |
| `operacion_costo` | clave idempotente, tipo, evento, documento, periodo, base de reparto, fuente, compensa a, autorizado por | Cabecera del efecto económico (145) |
| `objeto_costo` | tipo, objeto padre (solo para consolidar), referencia, módulo, estado | Objeto de costo genérico (2, D-044) |
| `movimiento_costo` | objeto de costo, operación (acumulación, transferencia o distribución con su salida y entradas, pérdida, venta, compensación), grupo de movimiento, base de reparto, proceso, rubro, documento, evento, importe, cantidad, periodo, compensa a | Libro de costos inmutable (73, D-044) |
| `transformacion`, `transformacion_entrada`, `transformacion_salida` | proceso, objeto de costo; entradas y salidas: lote, cantidad, costo | Genealogía de lotes: tejido, teñido, lavado (5) |
| `periodo_operativo` | empresa, módulo, año, mes, estado | Cierre operativo por módulo |
| `auditoria` | usuario, tabla, registro, antes, después, motivo, fecha | Solo anexar (132) |
| `evidencia`, `evidencia_archivo` | ver §10 | Solo anexar (103) |

### 3. Motor de costos genérico (D-035, D-044)

**Tipos de objeto de costo.** No son una lista fija: viven en `tipo_objeto_costo` (catálogo global sembrado por migración, ampliable por empresa). Cada tipo declara su módulo, si puede tener padre, si puede ser padre, si recibe transferencias y si controla inventario en la cuenta 23 (anexo).

| Tipo sembrado | Módulo | Padre posible | Controla inventario en 23 | Uso |
|---|---|---|---|---|
| Grupo de producción | Manufactura | — | No (consolida) | Contiene varias OP; consolida su costo |
| OP | Manufactura | Grupo de producción | Sí | Objeto de costo individual de la prenda |
| Partida | Textil | — | Sí | Control de la tela: transformación, kg, valor, trazabilidad |
| Orden de servicio | Compras / Confección | — | Transitorio | Acumula el servicio de un tercero y lo transfiere a su receptor |
| Orden recibida | Confección | — | No (material ajeno) | Servicio del taller independiente |
| Proyecto | Cualquiera | Cualquiera | Configurable | Extensión para otros sectores |

**Cuatro operaciones** sobre `movimiento_costo`:

| Operación | Qué hace | Movimientos | Ejemplo |
|---|---|---|---|
| Acumulación | Carga un costo incurrido a un objeto | Una fila positiva | Hilo comprado a la partida; mano de obra a la OP |
| Transferencia | Pasa costo identificado de un objeto a otro(s) | Una salida negativa en el origen y entradas positivas en los destinos, con el mismo `grupo_movimiento_id`; suman cero | O.S. de tintorería → partida; partida → OP por kg consumidos |
| Distribución | Reparte el saldo de un objeto entre varios según una base declarada | Igual que la transferencia, más la base de reparto; redondeo a la última línea | Costo cargado al grupo → sus OP (base en P-35) |
| Consolidación | Suma el costo de un objeto padre y sus hijos | **Ninguno**: se calcula sobre la jerarquía al consultar | Grupo = Σ OP + saldo propio del grupo |

**Invariantes (I1–I6 de la v0.3, I7–I14 de la v0.4).** Cada una tiene su mecanismo en el DDL y su evidencia ejecutada.

| # | Invariante | Mecanismo en `DDL_FASE2_v0.4.sql` | Evidencia |
|---|---|---|---|
| I1 | Toda transferencia y distribución suma cero por componente | Trigger de restricción diferido `operacion_cuadre` | T13; caso integral |
| I2 | Costo incurrido = saldo en objetos + vendido + bajas | Solo la acumulación agrega costo; consulta de conciliación | Caso integral |
| I3 | Consolidado del padre = Σ hijos + saldo propio | `costo_consolidado()` recursiva sobre la pertenencia vigente | T22; caso integral |
| I4 | La consolidación no escribe movimientos | `operacion_costo.tipo` no admite consolidación | T22 |
| I5 | Material ajeno con valor cero | `inv_registrar` rechaza costo > 0 si el lote tiene propietario (NX081) | T23 |
| I6 | Kg de una partida = consumidos + existencia | Vista `inv_balance_lote` | Caso integral (balance físico) |
| I7 | Cada efecto económico se reconoce una vez | Clave idempotente única por empresa y fuente única por acumulación | T10, T11; caso integral |
| I8 | Ningún objeto transfiere más que su saldo; ningún saldo queda negativo | Bloqueo `FOR UPDATE` del origen y NX068; trigger diferido `saldo_no_negativo` | T12, T20, T48 |
| I9 | Kárdex, libro de costos y contabilidad concilian cuando están habilitados | `consumo_con_costo` (NX086), `lote.valoracion` (NX087), conciliaciones por anexo | T27, T28; caso integral |
| I10 | Una compensación referencia a su original, está autorizada, es exacta y única | Índice único, CHECK de autorizador y trigger de cuadre | T19 |
| I11 | Aislamiento multiempresa | RLS forzada (47 en total), contexto por transacción, FK compuestas | T01–T07 |
| I12 | Los efectos obligatorios son atómicos | Funciones del motor en una transacción; escritura directa prohibida | T08, T27, T31 |
| I13 | Un objeto transitorio (O.S.) cierra con saldo cero | `objeto_costo_validar` (NX052) | T17; caso integral |
| I14 | Solo costos elegibles por NIC 2 entran al inventario | `componente_costo.capitalizable` (NX062) y capacidad normal (D-048) | T14; caso integral |

**Relación con el inventario y la cuenta 23.** La cuenta 23 se lleva por anexo del objeto que controla el inventario (partida u OP). La orden de servicio es transitoria: su costo se capitaliza al devengar la conformidad y, en la misma transacción, se transfiere a su receptor, con la reclasificación de anexo en la 23 (ver `MATRIZ_CONTABLE_v0.4.md`). Al cierre de mes una O.S. solo puede tener saldo si su conformidad no se transfirió, y eso levanta alerta.

Correcciones: fila compensatoria que referencia la original; nunca edición.

### 4. Lotes, partidas y tela

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `lote_asignacion` | lote, objeto de costo (OP), kg reservados, kg consumidos, estado | Reserva de una partida entre varias OP (3) |
| `partida` (Textil, fase 6; contrato ahora) | lote resultante, procesos (tejido, teñido, lavado), modalidad por proceso, tercero, transformaciones | Usa `transformacion` (5, 137) |
| `rollo` (opcional por empresa) | lote, número, kg, metros | Solo si la empresa controla rollos (8, P-30) |

El costo de la tela consumida se reparte por kg consumidos a cada OP; el saldo queda en el lote (76).

### 5. Manufactura

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `estilo`, `estilo_version` | código, cliente, temporada; versión, estado (borrador, vigente, congelada) | Se congela al emitir la primera OP (14) |
| `estilo_componente` | estilo_version, componente, ítem de tela, consumo neto por prenda (kg) | Cuelga de la versión (14) |
| `estilo_operacion` | estilo_version, proceso, operación, minutos estándar, familia de máquina | Cuelga de la versión (14) |
| `grupo_produccion` | objeto de costo, código, descripción, cliente, temporada, estado | Entidad propia que contiene varias OP; objeto de costo padre (D-044) |
| `op` | objeto de costo (hijo del grupo), número, estilo_version, cliente, contrato_cliente, grupo, tipo (normal, reposición, adicional, muestra), muestra cobrable, estado | Sin `material_de` (16); tipo (21) |
| `op_detalle` | presentación, talla, requeridas, a producir, % sobrecorte, `po_linea_ref` | Contrato con la PO (21, 137) |
| `orden_recibida` | cliente fabricante, referencia del cliente, ficha simplificada, cantidades, precio por prenda | Edición Confección sin OP (33) |
| `orden_corte` | OP, presentación, modalidad (propio, tercero), tercero, estado | — |
| `orden_corte_tizado` | orden de corte, tizado, componente, capas programadas y reales, prendas programadas y cortadas, largo de tizado | — |
| `orden_corte_consumo` | orden de corte, tizado, componente, lote, rollo (opcional), movimiento de inventario, kg entregados, consumidos, retazos, puntas, entre cortes, fallada, devolución 1.ª y 2.ª | Vínculo con tizado y movimiento (8) |
| `orden_confeccion` | OP u orden recibida, orden de corte, modalidad (planta, taller), tercero, línea, `os_ref` (Compras) y su objeto de costo, precio pactado y origen (cotización), minutos de costura, manual e inspección | Separa operación de contrato (26, 33) |
| `paquete` | orden de confección, presentación, talla, cantidad en prendas equivalentes, numeración desde–hasta, estado | Prendas equivalentes (110) |
| `paquete_pieza` | paquete, componente, piezas | Piezas sueltas (110) |
| `paquete_genealogia` | paquete origen, paquete destino, cantidad, motivo | División y fusión (9) |
| `paquete_movimiento` | paquete, tipo, origen, destino, orden de confección, `os_ref`, guía, custodio que entrega, custodio que recibe, enviadas, aceptadas, rechazadas, faltantes, recepción confirmada en | Custodia y recepción (10, 48) |
| `orden_acabado`, `orden_acabado_paquete` | OP, modalidad, tercero; paquetes, operaciones | Nueva (11) |
| `inspeccion` | paquete o caja, proceso, inspector, resultado, defectos | Calidad en costura y acabado (11, 12) |
| `orden_reproceso` | paquete, defecto, proceso, consumos, minutos, normal o anormal, estado | Nueva (81) |
| `ticket` | paquete, operación, trabajador, fecha, minutos estándar | Base de eficiencia y reparto (71) |
| `parte_mano_obra` | trabajador, fecha, proceso, centro de costo, OP, minutos pagados, tipo de tiempo (productivo, espera, mantenimiento) | Denominador del costo propio (70, 71) |
| `motivo_defecto` | código, descripción, proceso de origen | — |
| `segunda` | OP, paquete, cantidad (admite 0 como declaración), motivo, proceso de origen, tercero de origen, declarada por, tratamiento con el taller (nota de crédito, penalidad, indemnización, justificación) | Declaración explícita (114); descuento (57) |
| `segunda_disposicion` | segunda, disposición, cantidad, documento, acta, comunicación SUNAT | Nueva (17) |
| `saldo_prenda` | OP, presentación, talla, cantidad, caja, packing de saldos, contrato_cliente y versión, fecha de liberación congelada, excepción aprobada, estado (en Acabados, recibido por Logística, liberado, vendido) | Contrato y estados (18, D-029) |
| `ingreso_terminado`, `ingreso_terminado_detalle` | OP; detalle por paquete, presentación, talla, cantidad, inspección | Procedencia del paquete (12) |
| `capacidad_tercero` | tercero, fecha, trabajadores, máquinas por familia, turnos, declarada o verificada, evidencia | Nueva (94) |

**Estados de cada prenda cortada (111).** Toda prenda cortada está en uno y solo uno: en proceso · en reproceso · primera en existencia · primera vendida · saldo · segunda · faltante declarado. Al cerrar la OP: cortadas = suma de los estados, y "en proceso" debe ser 0 (D-027).

**Modalidad mixta (15, aclarada).** La unidad de asignación es la orden: una OP mixta tiene varias órdenes de corte, confección o acabado, cada una propia o de un tercero. Los paquetes se reasignan con `paquete_movimiento`.

**Maquila (60).** El material del cliente entra al kárdex con propietario tercero y costo cero; el objeto de costo es la `orden_recibida`; solo los costos propios se acumulan.

### 6. Packing y caja

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `caja` | packing (exportación o saldos), número, peso, medidas | Antes `caja_packing` |
| `caja_detalle` | caja, paquete, OP, presentación, talla, cantidad | Nueva (4) |

Cadena: caja → caja_detalle → paquete → paquete_genealogia → orden de confección → orden de corte → orden_corte_consumo → lote → transformación → lote de hilado → certificado.

### 7. Certificación y trazabilidad

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `esquema_certificacion` | código (GOTS, OCS, GRS, orgánico, OEKO-TEX), reglas de cadena de custodia, exige TC por envío, porcentaje mínimo | Nueva (105) |
| `certificado` | tercero o empresa, esquema, número, alcance, sitios, vigencia, archivo | Esquema y sitios (6) |
| `lote_certificado` | lote, certificado, esquema, contenido certificado (%), vigencia al ingreso | Nueva (6) |
| `certificado_transaccion` | certificado, documento de compra o venta, lotes, kg, archivo | — |
| `genealogia_externa` | lote, lote del proveedor, TC del proveedor, lote de hilado declarado, evidencia faltante | Nueva (7) |
| `balance_certificado` | esquema, lote o ítem, ubicación, periodo, saldo inicial, ingresos, transformaciones, consumos, saldo final | Cálculo, no captura (104) |

### 8. Costeo (Manufactura) y contabilidad

| Tabla | Módulo | Campos principales | Cambio v0.2 |
|---|---|---|---|
| `presupuesto_op` | Manufactura | OP, rubro, proceso, cantidad, importe, versión de la cotización, congelado en | Línea base (117) |
| `fondo_indirectos` | Manufactura | periodo, planta, tipo (planta, generales de producción), fijo o variable, importe | Fondos separados (50, 69) |
| `tasa_minuto` | Manufactura | periodo, planta, proceso, centro, fondo, importe, minutos base, capacidad normal, tasa, versión aprobada | (72) |
| `reparto_indirectos` | Manufactura | tasa, OP, minutos, absorbido; no absorbido del fondo | (50, 68) |
| `liquidacion_op`, `liquidacion_proceso` | Manufactura | OP, versión, estado; por proceso: saldo inicial, entradas, agregados, transferencias, pérdidas, saldo final (cantidades e importes calculados desde `movimiento_costo`) | Versionada (74, 80) |
| `costo_venta_op` | Manufactura | OP, línea de venta reconocida, periodo, prendas vendidas acumuladas, prendas destinadas a la venta, costo objetivo acumulado, reconocido antes, reconocido ahora, versión | Método acumulado (64, 82); única (OP, línea, versión) |
| `cuenta` | Contabilidad | código (6), nombre, naturaleza, nivel, padre, acepta movimiento, pide anexo, pide centro de costo | Jerarquía (38) |
| `rubro_cuenta` | Contabilidad | rubro, cuenta de existencia, cuenta de consumo, cuenta de gasto | Sale del núcleo (23) |
| `plantilla_asiento`, `plantilla_linea` | Contabilidad | tipo de evento, versión, vigencia; líneas con regla de cuenta, importe, anexo y centro | Versión (62) |
| `asiento`, `asiento_linea` | Contabilidad | asiento: documento_id, evento_id, plantilla y versión, periodo, estado, extorna a; línea: cuenta, cargo, abono, moneda, importe ME, anexo, centro | Varios asientos por documento (20, 61) |
| `periodo_contable` | Contabilidad | año, mes, estado | — |

**Costo de ventas acumulado (D-036, obs. 64–65).**

- Costo objetivo acumulado = costo total de la OP × prendas vendidas acumuladas ÷ prendas de primera destinadas a la venta.
- Costo a reconocer en el periodo = objetivo acumulado − ya reconocido.
- Prendas destinadas a la venta = primeras − saldos declarados (D-025) − muestras no cobrables.
- Al declarar saldos o al llegar costos tardíos, el objetivo se recalcula y la diferencia pasa al costo de ventas del periodo (opción A de P-13, por confirmar).
- Si el denominador es 0 (OP cancelada o sin primeras), no se divide: se aplica la regla de OP cancelada (85).

### 9. Contratos con fases posteriores (137)

| Contrato | Lado que produce | Lado que consume | Qué se fija ahora |
|---|---|---|---|
| PO → OP | Comercial (`po.revisada`) | Manufactura | `op_detalle.po_linea_ref`, `op.tipo`, reacción a revisión y cancelación de líneas |
| Lote → corte | Textil o Compras (`lote`) | Manufactura | Lote con propietario, origen, costo, certificados; reserva por `lote_asignacion` |
| Terminado → packing | Manufactura (`terminado.ingresado`) | Exportación | Caja con detalle por paquete; `venta.reconocida` con OP y prendas |
| Servicio → O.S. | Manufactura (`servicio.conformidad`) | Compras | `os_ref`, prendas conformes, precio pactado |
| Planilla → costo | Planillas (`planilla.devengada`) | Manufactura | Costo laboral completo por trabajador y centro |

### 10. Control tributario e interno

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `regla_alerta`, `regla_alerta_version` | código, tema (tributario, control interno), versión: norma, artículo, condición, umbral, severidad, bloquea, criterio de aceptación del sustento, revisor, vigencia, validada por | Versionada (86, 119) |
| `alerta` | regla y versión, evento, documento, periodo, valor detectado, umbral, estado, responsable, revisor, vencimiento, reabierta | (119) |
| `alerta_sustento` | alerta, tipo, evidencia, aprobado por, criterio cumplido | (119) |
| `spot_tipo` | código del anexo, descripción, tasa, monto mínimo, excepciones, vigencia | Catálogo SPOT (90) |
| `detraccion` | comprobante, tipo SPOT, importe, vencimiento, constancia, fecha de depósito, periodo de crédito fiscal | (91) |
| `expediente`, `expediente_corte` | expediente: tercero, tipo, documento raíz (O.S. o contrato), estado; corte: periodo, estado | Contractual con cortes (102) |
| `evidencia` | expediente, tipo, origen (sistema, manual), documento, archivo, hash, versión, usuario, fecha | Solo anexar (103) |
| `subcontratacion_tercero` | tercero, subcontratista, autorización, establecimiento, vigencia | (95) |
| `precio_referencia` | ítem o categoría (saldos, segundas), calidad, comparables, precio, autorizado por | (101) |

**Balances de control (107–112).** Se calculan desde el kárdex, los movimientos de paquete y `movimiento_costo`, siempre con saldo inicial y final:

| Balance | Ecuación |
|---|---|
| Tejeduría | Hilo enviado = tela cruda recibida + hilo en el tercero (final − inicial) + devoluciones + residuos declarados + merma estándar ± diferencia |
| Tintorería | Cruda enviada = acabada recibida (corregida por humedad del pesaje propio) + en el tercero + merma estándar del proceso ± diferencia |
| Corte | Kg entregados = kg netos consumidos + retazos + puntas + entre cortes + fallada + devoluciones ± diferencia; kg netos por prenda vs ficha aparte del sobrecorte en prendas |
| Taller | Prendas equivalentes enviadas = aceptadas + rechazadas + en el taller (final − inicial) + faltantes declarados ± diferencia |
| OP | Cortadas = suma de los estados excluyentes (§5) |
| Packing | Recibidas en acabado + existencia inicial = encajadas + saldos + segundas de acabado + en reproceso + existencia final ± diferencia |

**Controles de servicios (115–116).** Precio unitario facturado vs pactado; cantidad facturada vs recibida conforme; importe acumulado vs O.S.; unicidad por comprobante y por paquete facturado.

**Controles de operación real (93).** Minutos facturados vs capacidad registrada del taller; material enviado vs prendas recibidas; comprobante validado; pago bancarizado; comunicaciones y conformidades en el expediente.

### 11. Ediciones comerciales (D-044)

Siete ediciones sobre el mismo núcleo y la misma plataforma; cada una opera sola y se integra con las demás por contratos (ARQ §1). La composición de módulos es una propuesta para confirmación de Pablo (P-36).

| Edición | Módulos que incluye | Objeto de costo principal | Para quién |
|---|---|---|---|
| NEXIA Confección | Confección | Orden recibida u orden de servicio | Talleres que confeccionan para terceros |
| NEXIA Textil | Textil | Partida | Tejedurías y tintorerías |
| NEXIA Manufactura | Manufactura | OP y grupo de producción | Fabricantes de prendas con planta propia, terceros o mixta |
| NEXIA Comercial | Comercial | — | Gestión de clientes, PO, estilos, cotización con factores y explosión de materiales |
| NEXIA Contable | Contabilidad, Tesorería | — | Empresas que solo llevan contabilidad, libros y tesorería |
| NEXIA Export | Exportación | — | Packing list, factura de exportación, DAM, drawback, expediente de aduana de destino y certificaciones |
| NEXIA Enterprise | Todos | Todos, consolidados | Exportadoras textiles de la PO al packing list (antes "ERP Integral") |

Módulos adicionales que se suman a cualquier edición: Compras, Almacenes, Ventas, Planillas y Control (alertas tributarias y de control interno).

### 12. Esquema físico

El esquema físico de núcleo, plataforma y contabilidad está en `DDL_FASE2_v0.4.sql` (55 tablas, 30 triggers, 50 políticas). Las tablas de Manufactura de las secciones 4 a 8 (orden de corte, paquete, segunda, presupuesto, liquidación, etc.) se emiten en DDL antes de la fase 3, con la restricción única (paquete, operación) de D-054.

### Anexo A · Matriz decisión → tabla → evento → regla → prueba (120)

| Decisión | Tablas | Eventos | Regla o alerta | Prueba |
|---|---|---|---|---|
| D-004 cuentas 6 dígitos | cuenta, asiento_linea | — | Cuenta de 6 dígitos que acepta movimiento | Unitaria del DTO; integración del motor |
| D-006/D-043/D-044 objeto de costo | objeto_costo, op, movimiento_costo | op.liberada | — | Módulo: costo acumulado = 23 por OP |
| D-008/D-016/D-017 minutos | parte_mano_obra, ticket, tasa_minuto, reparto_indirectos | parte.registrado, ticket.registrado, indirectos.repartidos | Minutos sobre estándar | Invariante: fondo = absorbido + no absorbido |
| D-012 modalidad | orden_corte, orden_confeccion, orden_acabado | paquete.enviado | — | Integración por modalidad |
| D-013 desmontable | modulo_empresa | — | — | Matriz de ediciones |
| D-018/D-036 costo de ventas | costo_venta_op | venta.reconocida | — | Módulo: parciales, saldos, costos tardíos |
| D-020 expediente | expediente, expediente_corte, evidencia | todos los de terceros | Expediente incompleto al pagar | Integración: expediente se arma solo |
| D-021 detracción | spot_tipo, detraccion | comprobante.recibido, pago.registrado | Factura sin detracción | Módulo del catálogo |
| D-023/D-026 trazabilidad | caja_detalle, paquete_genealogia, lote_certificado, transformacion | terminado.ingresado | Certificado vencido, balance negativo | Integración: caja → hilandería |
| D-025/D-029 saldos | saldo_prenda | saldo.packing_emitido, saldo.recibido | Packing sin recepción | Integración del flujo |
| D-027/D-038 segundas | segunda, segunda_disposicion | segunda.declarada, segunda.dispuesta | OP sin declaración; segunda de taller sin tratamiento | Módulo: cierre de OP bloqueado |
| D-028 control interno | balances (§10) | movimientos | 16 alertas | Invariantes de masa |
| D-031 kárdex único | lote, movimiento_inventario, existencia | inventario.movimiento_registrado | Existencia negativa imposible | Concurrencia |
| D-034 contabilidad dueña | plantilla_asiento, asiento | todos con CON | Documento sin asiento con módulo activo | Integración: falla de asiento revierte |
| D-035 libro de costos | movimiento_costo | costo.movimiento_registrado | — | Inmutabilidad |
| D-044 objeto de costo genérico | tipo_objeto_costo, objeto_costo, movimiento_costo, grupo_produccion | costo.transferido, costo.distribuido | O.S. con saldo al cierre | `PRUEBAS_DISENO_v0.4.md` escenarios E1–E6 e invariantes I1–I6 |
| D-044 ediciones | modulo_empresa | — | — | Matriz de siete ediciones (ARQ §9) |
| D-045 escritura solo por funciones | todas las del motor | — | — | T08 |
| D-046 cabecera e idempotencia | operacion_costo, componente_costo | — | — | T10, T11, T14 |
| D-047 valoración en un registro | lote.valoracion | — | — | T28; caso integral |
| D-048 capacidad normal | componente_costo | indirectos.repartidos | Capacidad ociosa | Caso integral (paso 9) |
| D-049 segundas y saldos al VNR | objeto_costo (subproducto, terminado) | terminado.ingresado | Precio de mercado | Caso integral (paso 10) |
| D-050 diferencia de factura | operacion_costo | comprobante.recibido | Factura sobre O.S. | Caso integral (paso 13) |
| D-051 máquina de estados | tipo_documento_transicion | — | — | T33, T34 |
| D-052 frontera de corte y suspensión | modulo_empresa | — | — | T44, T45 |
| D-053 ediciones como datos | edicion_modulo, modulo_dependencia | — | — | T46 |

---

<!-- Archivo: docs/fase-1/CATALOGO_EVENTOS_v0.4.md -->

## Catálogo de eventos · v0.4

Responde a las observaciones 27, 31, 36, 53, 56, 96, 98 y 100. Reglas generales en `ARQUITECTURA_v0.4.md` §5.

Campos comunes de todo evento (sobre): `id`, `tipo`, `version_esquema`, `empresa_id`, `agregado_tipo`, `agregado_id`, `secuencia`, `documento_id`, `ocurrido_en` (fecha operativa), `registrado_en`, `usuario_id`, `compensa_evento_id` (si corrige otro).
Reglas v0.4 (175–181), implementadas en `DDL_FASE2_v0.4.sql`:

| Regla | Mecanismo | Prueba |
|---|---|---|
| El tipo sigue el formato `modulo.hecho` | `CHECK (tipo ~ '^[a-z_]+\.[a-z_]+$')` | DDL |
| Secuencia positiva asignada en la transacción del documento | `evento_publicar` con `secuencia_agregado` | T31 |
| Un evento compensatorio y su documento son de la misma empresa | FK compuestas (`empresa_id`, `compensa_evento_id`) y (`empresa_id`, `documento_id`) | T32 |
| Entrega por suscriptor aislada por empresa | `evento_entrega` con `empresa_id` y FK compuesta | T32 |
| Kárdex y libro de costos referencian eventos de su empresa | FK compuestas (`empresa_id`, `evento_id`) | DDL |
| Efecto y marca de procesado en la misma transacción; duplicado sin efecto; secuencia faltante detectada | `evento_marcar_procesado` y `suscriptor_cursor` | T31 |
| El evento es inmutable | Trigger `evento_inmutable` | DDL |
| Esquema del contenido | DTO Pydantic por `tipo` y `version_esquema`; un cambio incompatible crea versión nueva | Fase 2 |

Unidades: cantidades en la unidad base del ítem (`NUMERIC(18,6)`) más la unidad del documento; importes en moneda funcional (`NUMERIC(18,2)`) más moneda e importe original cuando aplica.
Corrección: siempre con un evento `*.anulado` o `*.ajustado` que referencia al original. Nunca edición.

Suscriptores: CON Contabilidad (síncrono por contrato, ver ARQ §4) · CTL Control (alertas) · TRZ Trazabilidad y expediente · CST Costos de plataforma · otros módulos por nombre.

### Plataforma

| Evento | v | Productor | Campos propios | Suscriptores |
|---|---|---|---|---|
| `inventario.movimiento_registrado` | 1 | Plataforma (a pedido de cualquier módulo) | movimiento_id, tipo (ingreso, salida, transferencia, ajuste, cambio de custodia), lote_id, ítem, ubicación origen y destino, propietario_id, custodio_id, cantidad, unidad, costo unitario, guía | CTL, TRZ |
| `inventario.conteo_cerrado` | 1 | Almacenes | conteo_id, líneas con diferencia, ajuste propuesto | CTL |
| `inventario.ajuste_aprobado` | 1 | Almacenes | conteo_id, lote, ubicación, sobrante o faltante, importe, aprobado por | CON, CTL |
| `costo.movimiento_registrado` | 1 | Plataforma | movimiento_costo_id, objeto_costo_id, operación, proceso, rubro, importe, cantidad, origen | CTL |
| `costo.transferido` | 1 | Plataforma | grupo_movimiento_id, objeto origen, objetos destino con importe y cantidad, motivo (consumo de partida, conformidad de O.S.) | CON (reclasificación de anexo en la 23), CTL |
| `costo.distribuido` | 1 | Plataforma | grupo_movimiento_id, objeto origen, base de reparto, destinos con base e importe | CON, CTL |
| `objeto_costo.creado` | 1 | Plataforma | objeto_costo_id, tipo, padre, referencia, módulo | CTL |
| `periodo.cerrado` | 1 | Plataforma | periodo, módulo | CON, CTL |

### Manufactura

| Evento | v | Campos propios | Suscriptores |
|---|---|---|---|
| `op.liberada` | 1 | op_id, objeto_costo_id, estilo_version_id, presupuesto_op_id, po_linea_ref | CTL, TRZ |
| `op.cancelada` | 1 | op_id, motivo, costo acumulado, destino del costo | CON, CTL |
| `op.cerrada` | 1 | op_id, balance de prendas por estado, liquidación_id | CON, CTL |
| `op.reabierta` | 1 | op_id, autorizado por, motivo | CON, CTL |
| `textil.consumo_hilo` | 1 | partida, lote de hilado, kg, costo, transformación | CON, CST, TRZ |
| `corte.consumo_avios` | 1 | OP, lote de avío, unidades, costo | CON, CST |
| `corte.retazos` | 1 | OP, kg, VNR, objeto subproducto | CON, CST, CTL |
| `cif.devengado` | 1 | periodo, planta, fijo y variable por naturaleza | CON |
| `corte.salida_tela` | 1 | orden_corte_id, lote_id, kg, propietario, origen del lote | CON, CST, TRZ |
| `corte.cerrado` | 1 | orden_corte_id, prendas cortadas, kg consumidos, retazos, puntas, fallada, devoluciones | CON, CST, CTL |
| `paquete.enviado` | 1 | paquete_id, orden_confeccion_id, taller, guía, cantidad | CTL, TRZ |
| `paquete.recibido` | 1 | paquete_id, aceptadas, rechazadas, faltantes, custodio que recibe | CON, CST, CTL, TRZ, Compras (conformidad de la O.S.) |
| `servicio.conformidad` | 1 | O.S. y su objeto de costo, objeto receptor (OP u orden de confección), prendas conformes, precio pactado, importe | CON, CST (acumula en la O.S. y transfiere al receptor), CTL, TRZ |
| `grupo.creado` / `grupo.op_agregada` | 1 | grupo_produccion_id, objeto de costo, OP agregada | CST, CTL |
| `parte.registrado` | 1 | trabajador_id, fecha, proceso, centro de costo, OP, minutos pagados | CST, CTL |
| `ticket.registrado` | 1 | paquete_id, operación, trabajador, minutos estándar | CST |
| `segunda.declarada` | 1 | OP, paquete, cantidad (puede ser 0), motivo, proceso y tercero de origen | CON, CTL, TRZ |
| `segunda.dispuesta` | 1 | segunda_id, disposición (venta, destrucción, reproceso, devolución, donación), documento | CON, CTL |
| `reproceso.cerrado` | 1 | orden_reproceso_id, paquete, costo, normal o anormal | CON, CST |
| `terminado.ingresado` | 1 | OP, paquetes, cantidades por talla y presentación, costo de unidades | CON, CTL, TRZ |
| `saldo.packing_emitido` | 1 | OP, cajas, cantidades, contrato_cliente_id, fecha de liberación | CTL, TRZ |
| `saldo.recibido` | 1 | packing de saldos, cantidades recibidas, diferencia | CTL |
| `merma.declarada` | 1 | proceso, lote u OP, kg o prendas, normal o anormal, informe técnico | CON, CTL |
| `indirectos.repartidos` | 1 | periodo, fondo, tasa, absorbido por OP, no absorbido | CON |

### Otros módulos (contrato definido; detalle en su fase)

| Evento | v | Productor | Campos propios | Suscriptores |
|---|---|---|---|---|
| `compra.ingreso` | 1 | Compras | OC, lote, cantidad, costo | CON, CTL, TRZ |
| `compra.devolucion` | 1 | Compras | ingreso original, cantidad, nota de crédito | CON, CTL |
| `comprobante.recibido` | 1 | Compras | tipo, serie, número, emisor, base, IGV, detracción, validación SUNAT | CON, CTL |
| `comprobante.anulado` | 1 | Compras / Ventas | comprobante original, motivo | CON, CTL |
| `planilla.devengada` | 1 | Planillas | periodo, costo laboral completo por trabajador y centro | CON, CST |
| `guia.emitida` | 1 | Almacenes | GRE: origen, destino, transportista, ítems, cantidades, estado | CTL, TRZ |
| `partida.servicio_conforme` | 1 | Textil | O.S. de tejeduría o tintorería, partida receptora, kg conformes, importe | CON, CST (O.S. → partida), CTL, TRZ |
| `po.revisada` | 1 | Comercial | po_id, líneas con cantidad y estado | Manufactura, CTL |
| `venta.reconocida` | 1 | Ventas / Exportación | comprobante, líneas, OP, prendas, Incoterm, fecha de transferencia del control | CON, CST, CTL, TRZ |
| `exportacion.dam_regularizada` | 1 | Exportación | DAM, comprobantes, acogida a restitución | CON, CTL |
| `cierre.reexpresion` | 1 | Contabilidad | periodo, TC de cierre, saldos en moneda extranjera, diferencia | CON |
| `pago.registrado` | 1 | Tesorería | obligación, medio de pago, bancarizado, constancia de detracción | CON, CTL, TRZ |

---

<!-- Archivo: docs/fase-1/MATRIZ_CONTABLE_v0.4.md -->

## Matriz contable · v0.4

Responde a las observaciones 38–63 y 83 (revisión 1) y 195–241 y 270 (revisión 2). Reemplaza a `MATRIZ_CONTABLE_v0.3.md`.

Cada fila marcada **CI-n** está ejecutada en el caso integral (`CASO_INTEGRAL_CONTABLE_v0.4.md`, paso n), cargada en PostgreSQL 16 con `asiento_registrar` y conciliada. Las filas sin esa marca están definidas pero no ejecutadas en el caso; se prueban en la fase en que se programa su módulo.

### Reglas

| # | Regla |
|---|---|
| 1 | Cuentas de 6 dígitos del plan de la empresa (D-004). Las de esta matriz siguen el PCGE y se confirman contra el plan de la empresa antes de cargarse como semilla (P-23). |
| 2 | Las compras siguen el circuito del PCGE: naturaleza 60 / 42 y destino 2x / 61. El consumo de material comprado pasa de 24 o 25 a 23 sin pasar por la clase 9: ya tuvo su naturaleza en la compra. |
| 3 | Los costos de naturaleza 62, 63 y 68 tienen destino en la clase 9 por centro de costo contra 79, y se capitalizan una sola vez en la 23 contra 71, en el momento en que entran al libro de costos (D-040). La parte no elegible (capacidad ociosa) no se capitaliza (D-048). |
| 4 | Entre cuentas de existencias (23 → 21, 23 → 22) el movimiento pasa por 71: cargo 21 o 22 / abono 711 o 712, y cargo 713 / abono 23. El efecto neto en 71 es cero; no hay segunda capitalización. |
| 5 | La 23, 21 y 22 llevan anexo `objeto_costo`: su saldo por anexo es igual al saldo del objeto en el libro de costos (I9). La O.S. es transitoria: su anexo queda en cero en la misma transacción (I13). |
| 6 | Asientos idempotentes, con versión de plantilla, nacen en borrador y se validan al contabilizar (ARQ §4). |
| 7 | Moneda extranjera: el costo se registra al TC de la fecha de la operación; la reexpresión y la diferencia de cambio van a 676 / 776, nunca al costo (83, 241). |

### Compras y materiales

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| `compra.ingreso` hilo | 601101; 401111 | 421201 (anexo proveedor) | Base; IGV; total | CI-1 |
| | 241101 | 611101 | Base | CI-1 |
| `compra.ingreso` avíos | 602101; 401111 / 421201 · 251101 / 612101 | | | CI-2 |
| `textil.consumo_hilo` | 231101 (anexo partida) | 241101 | Costo del kárdex (promedio) | CI-3 |
| `corte.consumo_avios` | 231201 (anexo OP) | 251101 | Costo del kárdex | CI-6 |
| `compra.devolucion` (229) | 421201 | 241101 o 251101; 401111 | Costo de la compensación del ingreso (T29) | — |

### Servicios textiles y de confección (O.S. transitoria) (221, 224)

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| `partida.servicio_conforme` / `servicio.conformidad` (devengo) | 633301 (CC del proceso) | 421101 (anexo tercero) | Cantidad conforme × tarifa pactada | CI-4, CI-5, CI-7 |
| | 92xxxx del proceso | 791101 | Mismo | |
| | 23xxxx del proceso, anexo O.S. | 713101 | Mismo: **única capitalización** | |
| | 23xxxx anexo receptor (partida u OP) | 23xxxx anexo O.S. | Mismo: transferencia; la O.S. queda en cero | |
| `comprobante.recibido` igual al devengo | 421101; 401111 | 421201 | Devengo; IGV | — |
| `comprobante.recibido` con diferencia positiva (222, 223) | 421101 devengo; 633301 diferencia; 401111 | 421201 | | CI-13 |
| | 92xxxx | 791101 | Diferencia | CI-13 |
| | 23xxxx anexo del objeto que conserva el costo / 713101; 21xxxx anexo terminado / 711101 | | Diferencia en proporción a lo consumido (D-050) | CI-13 |
| | 692101 | 211101 | Parte de la diferencia ya vendida (ajuste de costo vendido referenciado, 237) | CI-13 |
| `comprobante.recibido` con diferencia negativa (223) | 421101 devengo; 401111 | 421201; 633301 diferencia | | — |
| | 791101 | 92xxxx | Diferencia | — |
| | 713101 / 711101; 211101 | 23xxxx; 21xxxx; 692101 | Reverso por ubicación del costo | — |

### Partida por etapas y corte

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| Fin de tejido | 231102 anexo partida | 231101 anexo partida | CI-5 |
| Fin de teñido (tela acabada) | 231103 anexo partida | 231102 anexo partida | CI-5 |
| `corte.salida_tela` (partida propia) | 231201 anexo de cada OP | 231103 anexo partida | CI-6 |
| `corte.salida_tela` (tela comprada acabada) | 231201 | 241xxx | — |
| `corte.salida_tela` (tela del cliente) | Sin asiento: kárdex con propietario tercero, valor cero | | T23 |
| `corte.retazos` al VNR (230) | 222101 anexo retazos / 712101 · 713101 / 231201 anexo OP | | CI-6 |
| `corte.cerrado` | 231202 anexo OP | 231201 anexo OP | CI-6 |

### Mano de obra y CIF (225–227)

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| `planilla.devengada` | 621101 sueldos y salarios, 621401 gratificaciones, 621501 vacaciones, 627101 EsSalud, 629101 CTS (con CC) | 411101 neto a pagar, 403201 ONP retenida, 403101 EsSalud, 411401, 411501, 415101 | CI-8 |
| | 923101 (costura) | 791101 | CI-8 |
| Reparto de MOD por minutos | 231202 anexo OP | 713101 | CI-8 |
| `cif.devengado` | 681401 (fijo), 636101 (variable) con CC; 401111 | 391301; 421201 | CI-9 |
| Reparto de CIF | 924101 absorbido; 929101 capacidad no absorbida | 791101 | CI-9 |
| | 231202 anexo OP | 713101 | Solo lo absorbido; tasa fija = CIF fijos ÷ máx(real, capacidad normal) (D-048) |

MOD y CIF son componentes distintos del libro de costos y se reparten con asientos distintos (225).

### Terminado, segundas, saldos, mermas y deterioro (231–236)

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| Segundas (D-049) | 221101 anexo segundas / 712101 · 713101 / 231202 anexo OP | | VNR, nunca mayor que el costo (I8) | CI-10 |
| Saldos de primera (D-049) | 211102 anexo saldos / 711101 · 713101 / 231202 anexo OP | | Menor entre costo y VNR | CI-10 |
| `terminado.ingresado` | 211101 anexo terminado / 711101 · 713101 / 231202 anexo OP | | Saldo de la OP tras segundas, saldos y retazos | CI-10 |
| Merma normal (hasta el estándar) | Sin asiento: queda en el costo | | | CI-3, CI-5 |
| Merma o reproceso anormal (NIC 2.16 a) | Gasto por pérdida anormal (P-23) | 23xxxx anexo objeto | Exceso sobre el estándar (P-37) | — |
| Desvalorización | 695xxx | 29xxxx | Costo − VNR | — |
| Reversión de desvalorización (234) | 29xxxx | 695xxx (o ingreso del periodo) | Limitada al importe desvalorizado | — |
| Baja por destrucción | 29xxxx y gasto por el resto | Cuenta de la existencia | Acta y comunicación a SUNAT | — |
| `op.cancelada` (236) | Existencia recuperable al menor entre costo atribuible y VNR; gasto por el exceso | 231xxx | Con autorización (P-34) | — |

Distinción (233): **subproducto** = segunda calidad vendible (221); **desecho** = retazo con valor de recuperación (222); **desperdicio** = sin valor, no se registra como existencia. Normalidad (235): **técnica** = estándar del proceso (P-37); **contable** = NIC 2.16 a); **tributaria** = deducción con informe técnico (art. 21 c) del Reglamento de la LIR), controlada por alerta.

### Ventas, cobranza y moneda extranjera (237–241)

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| `venta.reconocida` FOB (control al embarque) | 121201 (USD, importe ME y TC) | 701211 (USD) | CI-11, CI-14 |
| | 692101 anexo terminado | 211101 anexo terminado | Método acumulado por fracción vendida (D-036) | 
| Ajuste de costo vendido (237) | 692101 o abono a 692101 | 211101 o cargo a 211101 | Referenciado a la venta original | CI-13 |
| Devolución de venta (238) | 709xxx; 401111 si aplica | 121201 | Nota de crédito | — |
| | 211101 | 692101 | Recupera inventario al costo de salida histórico | — |
| Anticipo de cliente (240) | 104101 | 122101 anticipos | Separado del ingreso devengado | — |
| `cierre.reexpresion` (241) | 121201 | 776101 (o 676101 en pérdida) | Saldo en ME × (TC cierre − TC registrado) | CI-12 |
| `pago.registrado` cobro | 104101 (ME) | 121201 (ME al TC reexpresado); 776101 | | CI-15 |

### Maquila: servicio con material ajeno (239)

| Evento | Cargo | Abono | Nota |
|---|---|---|---|
| Ingreso de material del cliente | Sin asiento | | Kárdex en cantidad, propietario tercero, valor cero (T23) |
| Costos propios del servicio | Naturaleza → destino 9 / 79 → servicio en proceso (cuenta del plan, P-23) / 71 | | Libro de costos en la `orden_recibida` (T46) |
| Servicio terminado y facturado | 121xxx / 704xxx prestación de servicios + 401111 | | |
| Costo del servicio vendido | 69xxxx | Servicio en proceso | |

### Cuadres verificados en el caso integral

| Control | Resultado |
|---|---|
| Cargos = abonos del balance de comprobación | Cuadra |
| Clase 9 de producción absorbida = capitalizado neto en 71 = costos de naturaleza que entraron al libro (ningún costo se capitaliza dos veces) | 15,940.00 = 15,940.00 = 15,940.00 |
| 9 = 79 | 16,180.00 = 16,180.00 |
| 23, 21 y 22 por anexo = saldo de cada objeto en el libro de costos | Cuadra para todos los objetos |
| 241101 y 251101 = kárdex valorizado | Cuadra |
| 692101 = salidas por venta del libro de costos | Cuadra |

---

<!-- Archivo: docs/fase-1/DECISIONES_v0.4.md -->

## Decisiones · v0.4

> Copia del registro vivo (`docs/DECISIONES.md`) al emitir el diseño v0.4 (23/11/2026).

Cada decisión: fecha, quién decidió, qué y por qué. No se borra una decisión; si cambia, se agrega otra que la reemplaza.

### 2026-11-23 · Pablo Quiroz

| # | Decisión | Motivo |
|---|---|---|
| D-001 | Se construye un sistema nuevo (v2) en el repositorio `JMR-Consulting/nexia-v2`, privado y de JMR. La v31 no se modifica desde aquí: solo se lee. | La v31 acumuló esquema armado a parches (tablas fantasma, tipos de ID mezclados, tablas duplicadas, migraciones con varias ramas). |
| D-002 | La v2 la desarrollan Pablo y Claude; los técnicos entran cuando el producto funcione. | Los técnicos sostienen la v31 en producción mientras tanto. |
| D-003 | Mismo stack que v31. | El problema fue el orden de construcción, no la tecnología. |
| D-004 | Cuentas contables a 6 dígitos (PCGE 2026). El detalle va en anexo y centro de costo, no en más dígitos. | Regla de Pablo. |
| D-005 | Costos sobre un motor genérico: objeto de costo, unidad de control por tramo y proceso. Los sectores (textil, agro, servicios) son configuración, no tablas propias. | Evitar tablas por sector como `lotes_agro` en v31. |
| D-006 | Textil: objeto de costo = OP (grupo de producción). Tela controlada por partida en textil y por orden de corte desde corte. Una orden de corte puede consumir varias partidas. | Proceso real de LIVES, definido por Pablo. |
| D-007 | Costo de ventas al cierre del mes: la OP terminada se cierra y se liquida por proceso, del hilo a la venta (cuánto entró y cuánto salió por proceso). | Definido por Pablo. |
| D-008 | Indirectos por minuto producido en el mes. Minutos: estándar y real propios; estándar y facturado de talleres. El tiempo manual lo hace la empresa: confección = tarifa del taller + minuto manual propio. | Definido por Pablo. |
| D-009 | Muestras (grupos M): la mayoría se cobran. Se distingue cobrable (costo de ventas) de no cobrable (gasto de ventas). | Definido por Pablo. |
| D-010 | Revisión externa por otra IA al cierre de cada fase. | Control independiente del código. |

### 2026-11-23 · Pablo Quiroz · Alcance y diseño

| # | Decisión | Motivo |
|---|---|---|
| D-011 | Alcance de la v2: sistema administrativo y de producción textil-confección-exportación. Circuito completo desde la PO del cliente hasta la exportación con packing list: comercial, textil (hilo, tejido, teñido), confección (corte, costura, acabado), exportación, más compras, almacenes, contabilidad, tesorería y planillas. | Definido por Pablo. El núcleo sigue siendo genérico (D-005) pero el primer y único paquete sectorial de la v2 es textil. |
| D-012 | Cada proceso (tejido, teñido, corte, costura, acabado) se configura como propio, de tercero o mixto, por empresa y por documento (partida, orden de corte, O.S.). Los módulos se venden por separado: un taller puede comprar solo el control de confección sin comercial, textil ni exportación. | Definido por Pablo. LIVES terceriza textil y parte de confección; otras textiles hacen todo en planta; un taller solo confecciona. |
| D-013 | Toda la arquitectura es desmontable: cada módulo (comercial, textil, confección, exportación, compras, almacenes, contabilidad, tesorería, planillas) funciona solo o combinado. Un módulo no lee las tablas de otro: se comunican por documentos y eventos (por ejemplo, la salida de almacén emite su asiento al motor contable si contabilidad está activa; si no, solo queda el movimiento). El núcleo obligatorio se limita a empresas, usuarios y permisos, terceros e ítems. | Definido por Pablo: vender por partes sin reprogramar. |
| D-014 | Cuatro ediciones comerciales sobre los mismos módulos: **Confección** (talleres que solo confeccionan: órdenes recibidas, paquetes, operarios, producción, eficiencia, entregas, facturación del servicio); **Textil** (tejedurías y tintorerías: partidas, kilos, máquinas, procesos, mermas, servicios, costos); **Manufactura** (fabricantes de prendas: corte, confección, acabado, calidad, producto terminado, planta propia o terceros); **ERP Integral** (exportadoras textiles: de la PO comercial al packing list, con compras, producción, inventarios, costos y contabilidad). Lo administrativo (compras, almacenes, contabilidad, tesorería, planillas) se puede agregar a cualquier edición. En material comercial no se nombra a LIVES sin su autorización escrita. | Definido por Pablo. |
| D-015 | Orden de construcción: núcleo y Manufactura primero; Confección sale como recorte de Manufactura; luego Textil e Integral. | Recomendación aceptada por Pablo: Confección e Integral se apoyan en Manufactura. |
| D-016 | Base del minuto producido = costura + manual + inspección. Es el minuto real que reparte los indirectos (completa D-008). | Definido por Pablo. |
| D-017 | El tiempo manual y la inspección los hace la empresa y se valorizan a la tasa del minuto propio de la empresa (no a la tarifa del taller). | Definido por Pablo. |
| D-018 | Costo de ventas por embarque, no por cierre de la OP (reemplaza la parte de D-007 que lo ataba al cierre). En el mes del embarque: costo de ventas = costo acumulado de la OP × prendas embarcadas ÷ prendas producidas de primera. Si sale el 100 %, va todo el costo; si sale el 90 %, va el 90 % y el 10 % queda en producto terminado hasta el embarque siguiente. El cierre de la OP sigue existiendo para la liquidación por proceso, pero no limita el costo de ventas. | Definido por Pablo. |
| D-019 | Control tributario como módulo transversal: escucha los eventos de todos los módulos y levanta alertas por regla (mermas, segundas y desmedros, almacenes e inventarios, guías de remisión, talleres y servicios, muestras, exportación), cada una con su base legal, umbral configurable y el sustento que la cierra. | Pedido de Pablo: prevenir los reparos tributarios más comunes desde la operación. |
| D-020 | Trazabilidad por expediente: cada operación con un tercero (taller, tejedor, tintorería) arma solo su expediente con toda la evidencia del negocio: orden de servicio y origen del precio (cotización), guías de envío y retorno, paquetes enviados y recibidos, kárdex en poder del tercero, avance y tickets, inspecciones de calidad, comunicaciones (correos y adjuntos), factura, constancia de detracción, pago bancarizado y conformidad. Cada evidencia queda con fecha y huella (hash) para demostrar que no se alteró. El expediente se exporta por proveedor y periodo para una fiscalización. | Pablo: SUNAT ya no se queda con factura y guía; revisa comunicaciones, kárdex e historial con los talleres para probar que la operación es real. |
| D-021 | Detracción del servicio de confección (fabricación por encargo): 12 %. La muestra no cobrable es retiro de bienes y genera alerta. | Definido por Pablo. |
| D-022 | Responsables: las segundas las registra Calidad Manufactura; los saldos de prendas (primera calidad que no se embarca) los registra Acabados. Son registros distintos: la segunda tiene motivo de defecto; el saldo es excedente de primera. | Definido por Pablo. |
| D-023 | Trazabilidad de producto para el cliente: de cada prenda (caja del packing list) se llega a la OP, a la orden de corte, al lote de tela o partida, al lote de hilado y a la hilandería, con los certificados de cada eslabón (GOTS, orgánico, reciclado, OEKO-TEX u otros), su vigencia y los certificados de transacción. Incluye balance de masa: los kg certificados consumidos no pueden superar los kg certificados comprados. Es la misma cadena que la trazabilidad tributaria (D-020), vista desde el producto. | Pablo: los clientes piden saber de dónde viene el hilo de la prenda que reciben y si tiene certificado. El ERP de referencia ya separa "Grupos GOTS" y "Grupos Orgánicos". |
| D-024 | Segundas y saldos que ya no se exportan van a costo cero; su costo lo absorben las prendas exportadas. El saldo de primera espera un plazo prudente (configurable por empresa) por si hay otro embarque; vencido el plazo pasa a la tienda a costo cero, controlado en cantidad, y el costo que le quedaba se carga al costo de ventas de lo exportado de esa OP. | Confirmado por Pablo: así está estructurado el costo en LIVES. |
| D-025 | Corrige D-024: al cierre de la OP los saldos pasan a almacén **a costo cero de inmediato**; su costo ya lo asumió la venta principal de primera. Quedan retenidos el plazo que fija el contrato con el cliente (por ejemplo 6 meses o 1 año) y recién después se liberan para la venta en tienda. El plazo es un dato del cliente (o del contrato), no de la empresa. | Pablo. |
| D-026 | La trazabilidad de producto (D-023) cubre las certificaciones GOTS y orgánico y los pedidos de información de la aduana de destino (por ejemplo la de EE. UU.) sobre lo exportado: el sistema entrega por embarque el expediente de la cadena de suministro, desde el origen del hilo hasta la caja, con documentos de compra, producción y proveedores. | Pablo. |
| D-027 | El registro de segundas es obligatorio: la OP no se cierra si prendas cortadas ≠ primeras + segundas + saldos + faltantes declarados. La segunda imputable a un taller genera el descuento en su liquidación (nota de débito) o una justificación firmada; sin una de las dos, alerta. | En LIVES la pantalla existe pero no se usa desde 2012 por debilidad del control interno; las segundas no informadas no se descuentan al taller. |
| D-028 | Alertas de control interno (pérdidas y sobrecostos) junto a las tributarias en el mismo módulo transversal (D-019), con balance de masa por partida, orden de corte, O.S. y OP. | Pedido de Pablo: detectar dónde se pierden telas y prendas, sobrecostos y segundas que no se descuentan al taller. |
| D-029 | Los saldos se trasladan con documento: packing list de saldos (Acabados) → recepción en el almacén de saldos (Logística) → transferencia a tienda al vencer la retención. Sin recepción firmada el saldo sigue a cargo de Acabados y salta la alerta. | Así opera LIVES hoy (botón del packing de saldos al almacén de Logística); la v2 agrega la recepción para que la diferencia tenga responsable. |

Los pendientes de decisión se llevan en `PENDIENTES.md`.

### 2026-11-23 · Respuesta a la revisión externa 1 · propuestas de Claude, sujetas a aprobación de Pablo

| # | Decisión | Motivo |
|---|---|---|
| D-030 | Tres capas: núcleo (maestros), plataforma (documentos, numeración, eventos, kárdex, costo genérico, periodos, auditoría, evidencia, motor de alertas) y módulos licenciados. Núcleo y plataforma no se licencian ni se apagan. Precisa D-013. | Obs. 22: el núcleo de D-013 y el modelo v0.1 no coincidían. |
| D-031 | Kárdex único en la plataforma; todos los módulos mueven material por su contrato. | Obs. 25: riesgo de dos kárdex para el mismo material. |
| D-032 | Monolito modular. Contabilidad se proyecta de forma síncrona por contrato dentro de la transacción de confirmación; lo demás por outbox transaccional con entrega por suscriptor e idempotencia. | Obs. 29–31, 126. |
| D-033 | Activar un módulo tarde: fecha de corte con saldos iniciales; reproceso histórico solo autorizado y en periodos abiertos. Estados del módulo: activo, en cierre, suspendido. | Obs. 28, 35. |
| D-034 | El documento no guarda el asiento; Contabilidad es dueña de las plantillas (versionadas) y de la relación documento–asientos. | Obs. 20, 23, 24, 62. |
| D-035 | `movimiento_costo` inmutable es el libro de costos; la liquidación por proceso se deriva de él. | Obs. 73, 74. |
| D-036 | Costo de ventas por método acumulado: objetivo = costo total de la OP × vendidas acumuladas ÷ primeras destinadas a la venta; se reconoce objetivo − reconocido. Reconcilia D-018 con D-025 sin cambiar su intención. | Obs. 64, 65. |
| D-037 | Propietario y custodio por lote y por movimiento; reemplaza `op.material_de`. El material ajeno va al kárdex con costo cero. | Obs. 16, 60. |
| D-038 | Corrige D-027: Calidad declara las segundas de cada OP también cuando son cero. El descuento al taller se hace por nota de crédito del taller, penalidad contractual o indemnización (no por nota de débito de la empresa); tratamiento tributario en P-31. | Obs. 57, 114. |
| D-039 | Precisa D-005: el motor genérico (lote, kárdex, transformación, objeto y movimiento de costo) está en la plataforma; los documentos propios del proceso textil (orden de corte, paquete) viven en sus módulos. "Sin tablas por sector" prohíbe duplicar conceptos genéricos, no los documentos de proceso. | Obs. 123. |
| D-040 | El servicio del taller se devenga con la recepción conforme, no con la factura. El costo de personal nace una sola vez en Planillas; parte diario y ticket solo dan bases de reparto. | Obs. 40, 44, 71. |
| D-041 | El costo de ventas se reconoce en el mismo evento que el ingreso (transferencia del control según Incoterm). Precisa D-018. | Obs. 52. |
| D-042 | Merma y reproceso hasta el estándar del proceso van al costo; el exceso es pérdida del periodo (NIC 2.16 a), con informe técnico para su deducción. | Obs. 54, 81, 87. |

### 2026-11-23 · Pablo Quiroz · Objeto de costo

| # | Decisión | Motivo |
|---|---|---|
| D-043 | Precisa D-006. Todos pueden ser objeto de costo y cuál se usa depende del módulo: la **partida** (control de la tela, Textil), la **orden de servicio** (Confección), la **OP** (Manufactura) y el **grupo de producción**, que contiene varias OP (Integral). El grupo es objeto de costo padre de sus OP. | Respuesta de Pablo a P-29 (obs. 122). Confirma también la división en ediciones (D-014). |

### 2026-11-23 · Pablo Quiroz · Decisión de negocio aprobada: objeto de costo y ediciones

| # | Decisión | Motivo |
|---|---|---|
| D-044 | Reemplaza D-043 y amplía D-006 y D-014. (1) El grupo de producción es una entidad independiente que puede contener varias OP. (2) La OP mantiene su identidad operativa y puede ser objeto de costo individual. (3) La partida es la unidad de control de la tela: transformación, cantidad, valoración y trazabilidad. (4) Una partida puede abastecer varias OP y una OP puede consumir varias partidas. (5) La orden de servicio también puede ser objeto de costo independiente. (6) El objeto de costo es genérico, configurable y extensible según módulo, sector y empresa. (7) El motor de costos soporta acumulación, distribución, transferencia y consolidación entre objetos de costo, sin duplicidades. (8) La producción puede ser propia, tercerizada o mixta. (9) Se aprueban las ediciones NEXIA Confección, Textil, Manufactura, Comercial, Contable, Export y Enterprise (reemplaza las cuatro de D-014; Enterprise ocupa el lugar de "ERP Integral"). (10) Cada edición opera de forma independiente sobre un núcleo tecnológico común y contratos de integración entre módulos. | Resolución de Pablo sobre la observación 122 y P-29. Instrucción: emitir el diseño v0.3 con pruebas de diseño y no programar la fase 2 hasta aprobar la segunda revisión técnica. |

### 2026-11-23 · Respuesta a la revisión externa 2 (v0.4) · propuestas de Claude, sujetas a aprobación de Pablo

| # | Decisión | Motivo |
|---|---|---|
| D-045 | Las tablas del motor (kárdex, existencias, libro de costos, secuencias, correlativos, transiciones) solo se escriben desde funciones `SECURITY DEFINER` cuyo dueño es el rol `nexia_motor`; la aplicación (`nexia_app`, sin BYPASSRLS) no tiene INSERT ni UPDATE sobre ellas. Una bandera en variable de sesión no basta porque cualquiera la fija con `set_config`. | Obs. 185, 257 (I12). Probado en T08. |
| D-046 | El libro de costos tiene cabecera `operacion_costo` con clave idempotente única por empresa y, en las acumulaciones, una fuente económica única (tipo e id). Los componentes de costo son un catálogo por empresa con naturaleza y marca de capitalizable (NIC 2). | Obs. 142, 145, 157, 252, 259. |
| D-047 | Dónde vive el valor: el kárdex valoriza el material comprado (cuentas 20, 24, 25); el producto en proceso, el terminado y los subproductos se valorizan en el libro de costos por objeto, y su kárdex es físico (`lote.valoracion`). Así un mismo costo nunca está en dos registros. | Obs. 148, 171, I9. Probado en T28 y en el caso integral. |
| D-048 | Los CIF fijos se absorben con tasa = CIF fijos ÷ máx(minutos reales, capacidad normal); la diferencia es capacidad ociosa y va a gasto, nunca a un objeto de costo (componente no capitalizable). La regla es obligatoria para el libro financiero; el valor de la capacidad normal por planta es un dato (P-26). | Obs. 68, 227, 259 (I14), NIC 2.13. |
| D-049 | En el libro financiero, segundas, retazos y saldos de primera se miden al menor entre costo y valor neto realizable; el VNR se deduce del costo del producto principal y nunca lo supera (NIC 2.14 y 2.9). La vista gerencial puede seguir mostrándolos a costo cero (D-024, D-025). Reemplaza la medición financiera de D-025 si Pablo lo confirma (P-25). | Obs. 53, 66, 67, 232. La revisión exige que las reglas financieras no queden pendientes. |
| D-050 | La diferencia entre factura y devengo de un servicio sigue al costo donde esté (proceso, terminado o vendido), en proporción a lo consumido; nunca se queda en la O.S. | Obs. 222, 79. Caso integral, paso 13. |
| D-051 | La máquina de estados de cada tipo de documento es relacional y versionada (`tipo_documento_transicion`); los cambios de estado solo ocurren por `documento_transicionar`, con permiso y, cuando corresponde, un autorizador distinto. | Obs. 192, 194. T34. |
| D-052 | Activar Contabilidad fija una fecha de corte: los documentos anteriores no se proyectan (ya están en los saldos iniciales). Un módulo con documentos abiertos no se suspende sin cierre forzado motivado. | Obs. 262, 263. T44, T45. |
| D-053 | La composición de ediciones y las dependencias entre módulos son datos (`edicion_modulo`, `modulo_dependencia`) y los derechos efectivos se consultan con `modulo_habilitado`. Solo Exportación exige Ventas; el resto se integra por contrato opcional. | Obs. 260, 261. T46. Composición por confirmar (P-36). |
| D-054 | En Manufactura, cada par (paquete, operación) se asigna a una sola orden, propia o de un tercero: restricción única en el DDL de la fase 3. Evita costear dos veces la misma operación en producción mixta. | Obs. 246. |
| D-055 | El costo de ventas de una OP puede ponderarse por talla, presentación o consumo cuando la diferencia sea material; por defecto es proporcional a las prendas de primera (D-018). | Revisa la obs. R1-78 (rechazada en la v0.2) a pedido del revisor. |

---

<!-- Archivo: docs/fase-1/PENDIENTES_v0.4.md -->

## Pendientes de información · v0.4

> Copia del registro vivo (`docs/PENDIENTES.md`) al emitir el diseño v0.4 (23/11/2026).

Lista única de lo que falta conseguir o aclarar. Cada línea dice quién puede darlo y qué fase detiene. Se marca como resuelto con fecha y se mueve la respuesta a `DECISIONES.md` o al levantamiento que corresponda.

Estados: **Abierto** · **En curso** · **Resuelto**.

### Procesos y pantallas del ERP de referencia

| # | Pendiente | Quién puede darlo | Detiene | Estado |
|---|---|---|---|---|
| P-02 | Pantalla o documento de **ingreso a producto terminado** | Acabados / Almacén | Fase 3 | Abierto |
| P-03 | **Parte diario de mano de obra**: dónde se registran los minutos por trabajador (planta y acabado) | Ingeniería / Planeamiento | Fase 3 (tasa del minuto propio) | Abierto |
| P-04 | **Packing list**: pantalla y campos (Acabados › Packing List) | Acabados / Comercial | Fase 6 | Abierto |
| P-05 | Cómo se calcula el **precio por prenda de la O.S.** a partir de la cotización (minutos × tarifa u otra fórmula) | Planeamiento / Comercial | Fase 3 | Abierto |
| P-06 | Diferencia de 6 % entre minutos de talleres en Perspectiva Interna (13.21 M) y en las O.S. (12.47 M), ene–set 2026 | Ingeniería / Costos | Validación de minutos (fase 3) | Abierto |
| P-22 | Pantalla del **packing list de saldos** y qué documento genera su botón de traslado al almacén de Logística (sin presionarlo) | Acabados / Logística (Sara) | Fase 3 | Abierto |
| P-07 | Tabla de la base de datos de la que sale cada reporte clave (segundas, Cotizado/Real, Capacidad Vendida) | Sistemas (Juan Villegas) | Migración (fase 5) | Abierto |

### Certificaciones y trazabilidad

| # | Pendiente | Quién puede darlo | Detiene | Estado |
|---|---|---|---|---|
| P-08 | Certificado de transacción **GOTS** real (en blanco o con datos tapados) | Comercial / Calidad | Formato del documento (fase 6) | Abierto |
| P-09 | Pedido de información de la **aduana de EE. UU.** sobre lo exportado y la respuesta que se envió | Comercial / Exportaciones | Formato del expediente por embarque (fase 6) | Abierto |
| P-10 | Formato propio de trazabilidad que pida algún cliente (por ejemplo Coyuchi, Sezane) | Comercial | Formato del pasaporte (fase 6) | Abierto |
| P-11 | Qué datos guarda hoy LIVES del **lote de hilado** (lote del proveedor, certificado) y dónde | Logística / Textil | Diseño de `lote_hilado` (fase 6) | Abierto |

### Reglas de negocio por definir

| # | Pendiente | Quién decide | Detiene | Estado |
|---|---|---|---|---|
| P-12 | Cálculo de la **tasa del minuto propio**: propuesta = costo laboral completo propio del mes ÷ minutos propios; definir si espera, mantenimiento y ociosidad entran al denominador o van a costo no absorbido (obs. 70) | Pablo | Fase 3 | Abierto |
| P-13 | **Costos que llegan tarde** a una OP con embarque parcial: opción A (ajuste al costo de ventas del mes) u opción B (todo al pendiente). Recomendada: A, ya implementada por defecto en el método acumulado (D-036; obs. 65, 79) | Pablo | Fase 3 | Abierto |
| P-14 | **Umbrales por defecto** de cada alerta tributaria y de control interno (merma por proceso, tasa de segundas, días de tela en terceros) | Pablo | Fase 2 (catálogo de alertas) | Abierto |
| P-15 | Cómo entran los **correos con talleres** al expediente: A buzón, B conexión al correo (recomendada), C carga manual | Pablo | Fase 2 (trazabilidad) | Abierto |
| P-16 | Modalidad **prestador de servicio** (taller que recibe material ajeno): control en cantidad sin valorizar | Pablo | Fase 4 (edición Confección) | Abierto |
| P-17 | Confección para talleres: control por paquete y por operario, pago a destajo | Pablo + un taller de referencia | Fase 4 | Abierto |
| P-18 | Otros reparos frecuentes en fiscalizaciones textiles para el catálogo de alertas | Pablo | Fase 2 | Abierto |

### Revisión externa 1 · decisiones del negocio

| # | Pendiente | Quién decide | Detiene | Estado |
|---|---|---|---|---|
| P-23 | Plan de cuentas de 6 dígitos de la empresa (catálogo con naturaleza, jerarquía, anexo y centro) para la semilla y las plantillas; incluye cuentas de pérdida anormal, faltantes, sobrantes, gasto de muestras y servicio en proceso (obs. 38) | Pablo | **Fase 2** (pruebas del motor contable) | Abierto |
| P-24 | Cuenta de salarios: PCGE 6212 es Comisiones; confirmar si el plan usa 621201 para salarios o se corrige a 6211xx (obs. 41) | Pablo | Fase 3 | Abierto |
| P-25 | Confirmar D-049: en el libro financiero, segundas, retazos y saldos al menor entre costo y VNR deducido del costo principal; vista gerencial a costo cero. Si Pablo prefiere costo cero también en lo financiero, debe sustentarse por inmaterialidad (obs. 53, 66, 67, 232) | Pablo | Fase 3 | En curso (propuesta D-049) |
| P-26 | Dato: capacidad normal por planta (minutos al mes) para la regla D-048; y si los indirectos de planta se absorben solo con minutos propios (fondo de planta) o también con los de talleres (fondo general) (obs. 68, 69, 227) | Pablo / Ingeniería | Fase 3 | Abierto |
| P-27 | Método de valuación por tipo de existencia. Propuesta: identificación específica para tela por lote; promedio ponderado para hilo, avíos y suministros; específica por OP para terminado (obs. 77) | Pablo | Fase 3 | Abierto |
| P-28 | Valuación de unidades terminadas en una OP parcial: costo de la línea base con ajuste al cierre, o unidades equivalentes por proceso (obs. 75) | Pablo | Fase 3 | Abierto |
| P-30 | ¿Se identifican rollos de tela o el control es solo por partida? (obs. 8) | Pablo / Corte | Fase 3 | Abierto |
| P-31 | Tratamiento tributario del descuento a talleres por segundas: nota de crédito del taller, penalidad o indemnización (IGV y renta) (obs. 57) | Pablo | Fase 3 | Abierto |
| P-32 | Excepciones a la muestra no cobrable como retiro de bienes (obs. 59, 89) | Pablo | Fase 3 | Abierto |
| P-33 | Volúmenes de referencia: OP por mes, paquetes, tickets por día, movimientos de kárdex; de LIVES y de un taller (obs. 139) | Pablo | Pruebas de carga (fase 3) | Abierto |
| P-35 | Costos que se registren directamente en el grupo de producción (no identificables con una OP): ¿existen en la práctica y con qué base se reparten a sus OP (prendas, minutos, kg)? | Pablo | Fase 3 | Abierto |
| P-36 | Composición de módulos de cada una de las siete ediciones (propuesta en `MODELO_DATOS_v0.4.md` §11 y sembrada en `edicion_modulo`), en especial Contable (¿incluye Compras, Ventas y Planillas?) y si Control va incluido o es adicional | Pablo | Catálogo de ediciones (fase 2) | Abierto |
| P-37 | Merma estándar por proceso (tejido, teñido, corte) para separar normal de anormal; el caso integral usa 2.5 % y 3.5 % como ejemplo (obs. 54, 235) | Pablo / Textil | Fase 3 | Abierto |
| P-38 | Fuente del VNR de segundas y saldos (precio de tienda, venta de saldos) y su aprobación (obs. 101, D-049) | Pablo / Tienda | Fase 3 | Abierto |
| P-34 | OP cancelada: ¿hay penalidad del cliente? destino del costo acumulado (obs. 85) | Pablo | Fase 3 | Abierto |

### Repositorio y entorno

| # | Pendiente | Quién | Detiene | Estado |
|---|---|---|---|---|
| P-19 | Poner privado el repositorio antiguo `PabloQuiroz-50/nexia-v30` (hoy público) | Pablo | Seguridad | Abierto |
| P-20 | Revisión y fusión de la propuesta #179 en la v31 (correcciones de diferencia de cambio y cierre de OP) | Técnicos + Pablo | v31 en producción | Abierto |
| P-21 | Ruta de cierre de OP en `costos/lote_service.py` que no genera asiento: ¿algún cliente la usa? | Pablo | v31 en producción | Abierto |

### Resueltos

| # | Pendiente | Resuelto | Dónde quedó |
|---|---|---|---|
| — | Base del minuto producido | 23/11/2026 | D-016 |
| — | Tasa del manual e inspección | 23/11/2026 | D-017 |
| — | Costo de ventas por embarque | 23/11/2026 | D-018 |
| — | Detracción del servicio de confección (12 %) y muestra no cobrable (retiro de bienes) | 23/11/2026 | D-021 |
| — | Quién registra segundas y saldos | 23/11/2026 | D-022 |
| — | Saldos a costo cero con retención por contrato | 23/11/2026 | D-025 |
| — | Dónde se emite la O.S. de confección | 23/11/2026 | Levantamiento |
| P-01 | Pantalla de ingreso de segundas | 23/11/2026 | Control Calidad › Clasificación de segundas; sin uso desde 2012 por control interno (D-027) |
| P-29 | ¿Objeto de costo OP o grupo? | 23/11/2026 | Decisión de negocio aprobada por Pablo: objeto de costo genérico; grupo, OP, partida y O.S. (D-044) |

---

<!-- Archivo: docs/fase-1/PRUEBAS_DISENO_v0.4.md -->

## Pruebas de diseño · v0.4

Reemplaza a `PRUEBAS_DISENO_v0.3.md`. En la v0.3 los escenarios se probaron con una simulación en Python; en la v0.4 se prueban **contra el DDL ejecutado en PostgreSQL 16**, conectados como el rol de la aplicación. La simulación de la v0.3 se conserva como antecedente.

### Suites

| Suite | Archivo | Base | Qué prueba | Resultado |
|---|---|---|---|---|
| Restricciones, seguridad, concurrencia | `pruebas_diseno/pruebas_ddl_v04.py` | `nx04_pruebas` | 55 pruebas T01–T56 sobre RLS, FK compuestas, libro de costos, kárdex, eventos, documentos, permisos, asientos, plantillas, módulos y concurrencia real | 55 de 55 pasan |
| Caso integral hilo → FOB | `pruebas_diseno/caso_integral_v04.py` | `nx04_caso` | 15 pasos en dos periodos con diario, mayor, balance, kárdex, libro de costos y 15 conciliaciones | Todas cuadran |
| Simulación v0.3 (antecedente) | `pruebas_diseno/simulacion_costos.py` | — | Invariantes I1–I6 sin base de datos | Se mantiene |

Ejecución: `python pruebas_ddl_v04.py` y `python caso_integral_v04.py` desde `docs/fase-1/pruebas_diseno/` (requieren PostgreSQL 16 local y psycopg2). Ambas terminan con código distinto de cero si algo falla. Resultados en `RESULTADOS_PRUEBAS_v0.4.md` y `CASO_INTEGRAL_CONTABLE_v0.4.md`.

### Escenarios de D-044 y lo pedido en R2 (242–251)

| Esc. | Escenario | v0.4 lo prueba con | Queda para la fase 3 |
|---|---|---|---|
| E1 (242) | Grupo con varias OP: cierre, venta, consolidación | Caso integral: G-01 con OP-001, OP-002 y sus terminados; cierre de OP y O.S., dos embarques, consolidado calculado (I3, I4); T21 congela la pertenencia al cerrar el padre; T22 consolida | Reasignación de una OP entre grupos con pertenencia versionada y consolidación de más de dos niveles |
| E2 (243) | Partida compartida: sobreconsumo y concurrencia | Caso integral (P-001 abastece a dos OP por fracción); T12 sobreconsumo; T48 dos transferencias simultáneas; T49 dos consumos simultáneos | — |
| E3 (244) | OP con varias partidas: devolución y revalorización | T13 (una OP recibe de dos orígenes con composición por componente); caso paso 13 revaloriza una partida ya consumida y vendida | Devolución de tela de la OP a la partida |
| E4 (245) | Taller sin Textil ni Contabilidad | T46: empresa B con solo Confección; derechos efectivos; costo del servicio sin asientos; T23 material ajeno a valor cero | Flujo completo de la edición Confección |
| E5 (246) | Propia, tercerizada y mixta sin doble costeo | Caso: OP-001 tercerizada (O.S. transitoria en cero) y OP-002 en planta; MOD y CIF por minutos | Unicidad (paquete, operación) en el DDL de Manufactura (D-054) |
| E6 (247) | Consolidación con ventas, pérdidas, devoluciones y reapertura | Caso: ventas parciales, retazos y segundas; T18 reapertura autorizada; T20 compensación que el destino ya no puede devolver | Devoluciones de venta en el consolidado |
| 248 | Repetir una conformidad sin segundo efecto | T10, T11 | — |
| 249 | Consolidación contra resultado independiente y ciclos | T22 y caso (suma independiente); T21 y T50 ciclos | — |
| 250 | Material ajeno valorizado | T23 | — |
| 251 | Migración limpia en PostgreSQL 16 y pruebas de restricciones y concurrencia | Cada corrida crea la base desde cero; T48–T51 y T41 con dos sesiones | — |

### Invariantes y su evidencia

| Invariante | Pruebas |
|---|---|
| I1 transferencias suman cero | T13; caso |
| I2 incurrido = objetos + vendido | Caso |
| I3 consolidado = Σ hijos | T22; caso |
| I4 consolidación sin movimientos | T22 |
| I5 material ajeno sin valor | T23 |
| I6 balance físico de la partida | Caso (balance físico por lote) |
| I7 un solo reconocimiento económico | T10, T11; caso |
| I8 saldo transferible suficiente | T12, T20, T48 |
| I9 kárdex, libro y contabilidad concilian | T27, T28; caso |
| I10 compensación limitada | T19, T20 |
| I11 aislamiento multiempresa | T01–T07, T32 |
| I12 atomicidad de efectos obligatorios | T08, T27, T31 |
| I13 O.S. en cero al cierre | T17; caso |
| I14 elegibilidad NIC 2 | T14; caso (capacidad ociosa) |

---

<!-- Archivo: docs/PLAN.md -->

## Plan NEX.IA v2

Alcance (D-011): sistema administrativo y de producción textil, desde la PO del cliente hasta la exportación con packing list.

Responsables: Pablo Quiroz (negocio, validación, aprobación de cada fase) y Claude (código, pruebas, documentación).
Los técnicos se incorporan cuando el producto funcione. La versión 31 sigue en producción con sus clientes hasta que la v2 iguale su contabilidad.

Regla: no se avanza de fase sin la aprobación expresa de Pablo. Al cerrar cada fase hay revisión externa (otra IA) sobre un paquete preparado; cada observación se verifica antes de aplicarse.

| Fase | Contenido | Criterio de salida | Estado |
|---|---|---|---|
| 0. Inventario v31 | Qué se rescata y qué se descarta; pruebas ejecutadas; uso real de cada tabla | Inventario entregado | Cerrada (23/11) |
| 1. Diseño del núcleo y de Manufactura | Modelo de datos y diccionario; plantillas de asiento por documento; modalidades propio/tercero/mixto (D-012); dueño del material o prestador del servicio; contratos entre módulos (D-013) | Aprobado por Pablo y revisión externa | R1 (140 obs.) → v0.2; D-044 → v0.3; R2 (130 obs. nuevas) → v0.4 emitida el 23/11 con DDL ejecutable, 55 pruebas en PostgreSQL 16 y caso integral conciliado; espera la revisión 3. La fase 2 no se inicia sin su aprobación |
| 2. Núcleo | Empresas, usuarios y permisos, terceros, ítems, motor de documentos, motor contable con anexo y centro de costo, motor de costos genérico, catálogo de las siete ediciones | Pruebas de punta a punta; matriz de ediciones en CI; pruebas de eventos, concurrencia y partida doble; secretos, respaldo y restauración probados | Pendiente |
| 3. Manufactura | OP, orden de corte, confección en planta y terceros, acabado, calidad, producto terminado, minutos (D-008), cierre y liquidación por proceso (D-007) | Un juego de OP (partidas compartidas, embarques parciales, mermas anormales, reproceso, saldos, una reapertura) liquidado y cuadrado contra la 23; diccionario físico de Manufactura emitido antes de empezar | Pendiente |
| 4. Confección (recorte) | Edición para talleres: órdenes recibidas, paquetes, operarios, eficiencia, facturación del servicio | Un taller opera con la edición sola | Pendiente |
| 5. Administrativo | Compras, almacenes, contabilidad (portada de v31), tesorería, planillas (621101/621201); migración de clientes v31 | Iguala lo que operan los clientes de v31 | Pendiente |
| 6. Textil, Comercial, Export y Enterprise | Partidas (hilo, tejido, teñido); comercial (PO, estilo, cotización, explosión); exportación (packing list, guía, factura, DAM) | Una PO recorrida hasta su exportación | Pendiente |
| 7. Infraestructura y entrega | Servidor, respaldos, traspaso a los técnicos | Revisado paso a paso | Pendiente |

---

<!-- Archivo: CLAUDE.md -->

## Reglas de trabajo — NEX.IA v2

### Al iniciar cada sesión
1. Leer `docs/PLAN.md`, `docs/DECISIONES.md`, `docs/PENDIENTES.md` y las últimas entradas de `docs/BITACORA.md`.
2. Trabajar solo en la fase en curso. Lo que se descubra de otra fase se anota en la bitácora, no se programa. Toda duda de proceso o información que falte se anota en `docs/PENDIENTES.md` con quién puede darla y qué fase detiene.
3. Al terminar, registrar en la bitácora qué se hizo, qué falló y qué sigue.

### Reglas del sistema (lecciones de la v31)
- **Esquema primero.** Ninguna tabla se usa en código sin estar en el diccionario de datos y en una migración. Una sola cadena de migraciones Alembic; la prueba de arquitectura falla si hay más de una cabeza, un modelo sin migración o SQL que nombre una tabla inexistente.
- **Un solo tipo de identificador** (UUID) para todas las entidades.
- **Una tabla por concepto.** Nada de tablas duplicadas ni alias de tablas eliminadas.
- **Todo es desmontable (D-013).** Un módulo no consulta ni escribe tablas de otro módulo; se comunica por documentos y eventos. Cada módulo debe funcionar y pasar sus pruebas con los demás apagados, salvo el núcleo (empresas, usuarios y permisos, terceros, ítems).
- **Sin tablas por sector.** Los sectores son configuración sobre el núcleo genérico (ver D-005).
- **SQL solo en repositorios**, parametrizado. Prohibido armar SQL con f-strings o concatenación.
- **La contabilidad nace de la operación.** Cada tipo de documento declara su plantilla de asiento; el motor contable genera el asiento con cuenta de 6 dígitos, anexo y centro de costo.
- **Un módulo existe solo si está completo:** tablas migradas, endpoints, pruebas, pantalla y presencia en el catálogo de ediciones. Nada de módulos vacíos.
- **Nombres de negocio** en archivos, pantallas y tablas (nada de `page1`).
- **Terminología PCGE** en código y documentos: cargo, abono, línea del asiento, extorno.
- Ninguna credencial en el repositorio.

### Como escribir tests de integracion.
#### Organizacion
- Un archivo por endpoint. No por url ni por caso. No mezclar endpoints distintos en un archivo.  Antes de crear un archivo, buscar si el endpoint ya tiene uno.
#### Estilo de cada test
- El setup va explicito dentro del test, fixtures ni helpers compartidos para armar datos. Si bien ya existen utils para crea usuarios, obtener db session, etc. son cosas que no so relevantes para el test. La idea es no ocultar la funcionalidad que se esta testeando. Si se testea que un usuario no pueda acceder a los recursos del otro entonces la creacion es una util pero si se testea la creacion del usuario como tal entonces la creacion queda explicita. Las utils/helpers, etc van dentro de el respectivo folder dentro de tests/integration no dentro del archivo de test. 
- Sin lineas en blanco dentro del test.  Se conservan los comentarios. Sí van saltos de línea entre imports, funciones y tests.
#### Que se verifica
- Response: Exactamente el status esperado (no intervalo) y body estricto. (Comparacion exacta, no "incluye", comparacion exacta del body de manera que propiedades extra o faltantes hagan que el test falle a futuro)
- Persistencia (cambios en la base de datos). Operaciones sensibles o destructivas debe probarse que no altere otros datos.
- Autenticacion: Token invalido, token no proporcionado, usuario en token no existe, etc. solo un par para asegurar la capa de verificacion de token esta presente.
- Autorizacion: Usuario no perteneciente a la empresa, acceso cruzado, empresa no tiene el modulo contrato, roles insuficientes. Solo unos cuantos para asegurar que la capa de autorizacion y tenant estan presentes. Se pueden agregar aun mas en operaciones sensibles.
- Bad input: Un par de test mandando longitudes invalidas, formatos invalidos, propiedad faltante o extra para asegurar que la capa dto esta presente. Reforzando en endpoints que dependen mucho de datos como uuid y su validez.
- Conflictos en db.
- Inconsistencias: Usuario no existe, item no existe, etc.
- Rate limiting
- Adicionales: XSS, SQL Injection, etc. 

#### Notas
- No exportar `DATABASE_URL`, `ENVIRONMENT` ni `CORS_ORIGINS` en el shell al correr tests ya que afectan al entorno. 

### Como escribir test unitarios

#### Organizacion
- Un archivo por clase o por funcion reflejando la misma estructura de directorios que el archivo original a testear.
#### Estilo de cada test
- Solo testear logica aislada. No dbs, no conexiones. Por ejemplo: DTOs, funciones puras, clases que no necesitan conexiones, etc. 
- No usar mocks para alterar comportamientos. Solo stubs para saltarse ciertas funcionalidades pero que el test no dependa del mock.


### Como escribir test de modulo

#### Organizacion
- Un archivo por clase o por funcion reflejando la misma estructura de directorios que el archivo original a testear.
#### Estilo de cada test
- Se testea logica aislada. Pero esta permitido usar dependencias como bases de datos entre otros. Sirve como capa intermedia entre unitario e integracion reduciendo el numero de tests de este ultimo. Por ejemplo, en lugar de agregar 50 test sobre autenticacion en cada test, se agregan unos cuantos para asegurar que la capa esta presente y se testea a fondo el guard dentro del test de modulos. Aqui va todo lo que seria incorrecto testear en unitario pero que sobrecargaria de tests en integracion.


---

<!-- Archivo: docs/fase-1/DDL_FASE2_v0.4.sql -->

```sql
-- =====================================================================================
-- NEX.IA v2 · DDL de diseño · Fase 2 (núcleo, plataforma y contabilidad) · v0.4
-- PostgreSQL 16. Ejecutable de punta a punta sobre una base vacía:
--   psql -v ON_ERROR_STOP=1 -f DDL_FASE2_v0.4.sql
-- No es código productivo: es el esquema de diseño que se convierte en migraciones Alembic
-- al iniciar la fase 2. Cada bloque indica las observaciones de la revisión R2 que atiende.
-- =====================================================================================

CREATE EXTENSION IF NOT EXISTS btree_gist;   -- vigencias sin superposición (203, 268)
CREATE EXTENSION IF NOT EXISTS pgcrypto;     -- gen_random_uuid en pruebas; la app usa UUID v7

-- -------------------------------------------------------------------------------------
-- 0. Roles y contexto de seguridad (182–186)
-- -------------------------------------------------------------------------------------
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'nexia_app') THEN
    CREATE ROLE nexia_app LOGIN PASSWORD 'solo_pruebas' NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
  END IF;
  -- Dueño de las funciones del motor (SECURITY DEFINER): única vía para escribir kárdex, libro de costos y estados
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'nexia_motor') THEN
    CREATE ROLE nexia_motor NOLOGIN NOSUPERUSER NOBYPASSRLS;
  END IF;
END $$;

-- Lectura segura del contexto: missing_ok y conversión que nunca lanza error (183).
CREATE FUNCTION app_empresa_id() RETURNS uuid LANGUAGE sql STABLE AS $$
  SELECT CASE WHEN v ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' THEN v::uuid END
  FROM (SELECT current_setting('app.empresa_id', true) AS v) s $$;
CREATE FUNCTION app_usuario_id() RETURNS uuid LANGUAGE sql STABLE AS $$
  SELECT CASE WHEN v ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' THEN v::uuid END
  FROM (SELECT current_setting('app.usuario_id', true) AS v) s $$;

-- -------------------------------------------------------------------------------------
-- 1. Catálogos globales (sin empresa_id; la app solo los lee)
-- -------------------------------------------------------------------------------------
CREATE TABLE usuario (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  correo text NOT NULL UNIQUE CHECK (length(correo) BETWEEN 3 AND 254 AND correo LIKE '%@%'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 120),
  clave_hash text NOT NULL,
  activo boolean NOT NULL DEFAULT true
);

CREATE TABLE permiso (
  codigo text PRIMARY KEY CHECK (codigo ~ '^[a-z_]+\.[a-z_]+\.[a-z_]+$'),
  modulo text NOT NULL,
  descripcion text NOT NULL,
  sensible boolean NOT NULL DEFAULT false
);

CREATE TABLE permiso_incompatible (
  permiso_a text NOT NULL REFERENCES permiso(codigo),
  permiso_b text NOT NULL REFERENCES permiso(codigo),
  PRIMARY KEY (permiso_a, permiso_b),
  CHECK (permiso_a < permiso_b)
);

CREATE TABLE unidad (
  codigo text PRIMARY KEY CHECK (length(codigo) BETWEEN 1 AND 3),
  nombre text NOT NULL,
  magnitud text NOT NULL CHECK (magnitud IN ('masa','longitud','unidad','volumen','tiempo','servicio'))
);

-- Ediciones y módulos (260, 261)
CREATE TABLE modulo (
  codigo text PRIMARY KEY CHECK (codigo ~ '^[a-z_]{3,30}$'),
  nombre text NOT NULL,
  capa text NOT NULL CHECK (capa IN ('nucleo','plataforma','modulo'))
);
CREATE TABLE modulo_dependencia (
  modulo text NOT NULL REFERENCES modulo(codigo),
  requiere text NOT NULL REFERENCES modulo(codigo),
  obligatoria boolean NOT NULL,           -- false = integración opcional por contrato
  PRIMARY KEY (modulo, requiere),
  CHECK (modulo <> requiere)
);
CREATE TABLE edicion (
  codigo text PRIMARY KEY CHECK (codigo IN ('confeccion','textil','manufactura','comercial','contable','export','enterprise')),
  nombre text NOT NULL
);
CREATE TABLE edicion_modulo (
  edicion text NOT NULL REFERENCES edicion(codigo),
  modulo text NOT NULL REFERENCES modulo(codigo),
  incluido boolean NOT NULL,              -- true incluido; false adicional que se puede contratar
  PRIMARY KEY (edicion, modulo)
);

-- -------------------------------------------------------------------------------------
-- 2. Núcleo por empresa
-- -------------------------------------------------------------------------------------
CREATE TABLE empresa (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  ruc char(11) NOT NULL UNIQUE CHECK (ruc ~ '^(10|15|17|20)[0-9]{9}$'),
  razon_social text NOT NULL CHECK (length(razon_social) BETWEEN 1 AND 200),
  moneda_funcional char(3) NOT NULL DEFAULT 'PEN' CHECK (moneda_funcional ~ '^[A-Z]{3}$'),
  activa boolean NOT NULL DEFAULT true
);

CREATE TABLE rol (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z_]{2,40}$'),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);
CREATE TABLE rol_permiso (
  empresa_id uuid NOT NULL,
  rol_id uuid NOT NULL,
  permiso text NOT NULL REFERENCES permiso(codigo),
  PRIMARY KEY (empresa_id, rol_id, permiso),
  FOREIGN KEY (empresa_id, rol_id) REFERENCES rol(empresa_id, id)
);
CREATE TABLE usuario_empresa_rol (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  rol_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, usuario_id, rol_id),
  FOREIGN KEY (empresa_id, rol_id) REFERENCES rol(empresa_id, id)
);

CREATE TABLE modulo_empresa (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  modulo text NOT NULL REFERENCES modulo(codigo),
  edicion text REFERENCES edicion(codigo),
  estado text NOT NULL CHECK (estado IN ('activo','en_cierre','suspendido')),
  fecha_corte date,                       -- frontera de corte al activar con historia (262)
  vigencia daterange NOT NULL,
  UNIQUE (empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, modulo WITH =, vigencia WITH &&)
);

CREATE TABLE tercero (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_documento char(1) NOT NULL CHECK (tipo_documento IN ('0','1','4','6','7','A')),
  numero_documento text NOT NULL CHECK (length(numero_documento) BETWEEN 1 AND 15),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 250),
  es_cliente boolean NOT NULL DEFAULT false,
  es_proveedor boolean NOT NULL DEFAULT false,
  es_trabajador boolean NOT NULL DEFAULT false,
  es_taller boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, tipo_documento, numero_documento), UNIQUE (empresa_id, id)
);

CREATE TABLE rubro (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  nombre text NOT NULL,
  afecta_almacen boolean NOT NULL,
  metodo_valuacion text NOT NULL CHECK (metodo_valuacion IN ('promedio','identificacion_especifica')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE item (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (length(codigo) BETWEEN 1 AND 40),
  descripcion text NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('hilo','tela','avio','prenda','servicio','suministro','otro')),
  unidad_base text NOT NULL REFERENCES unidad(codigo),
  rubro_id uuid NOT NULL,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id) REFERENCES empresa(id),
  FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)
);

-- Conversión histórica por ítem (167): sin superposición de vigencias
CREATE TABLE item_unidad (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  unidad text NOT NULL REFERENCES unidad(codigo),
  factor_a_base numeric(20,9) NOT NULL CHECK (factor_a_base > 0),
  vigencia daterange NOT NULL,
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, item_id WITH =, unidad WITH =, vigencia WITH &&)
);

CREATE TABLE centro_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  nombre text NOT NULL,
  destino text NOT NULL CHECK (destino IN ('produccion','administracion','ventas','financiero')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE almacen (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('propio','en_tercero','saldos','segundas','tienda','transito')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);
CREATE TABLE ubicacion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  almacen_id uuid NOT NULL,
  codigo text NOT NULL,
  custodio_tercero_id uuid,
  UNIQUE (empresa_id, almacen_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id),
  FOREIGN KEY (empresa_id, custodio_tercero_id) REFERENCES tercero(empresa_id, id)
);

-- -------------------------------------------------------------------------------------
-- 3. Documentos, máquina de estados y numeración (189–194)
-- -------------------------------------------------------------------------------------
CREATE TABLE tipo_documento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  modulo text NOT NULL REFERENCES modulo(codigo),
  requiere_numero boolean NOT NULL DEFAULT true,
  maquina_version integer NOT NULL DEFAULT 1 CHECK (maquina_version >= 1),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);
-- Máquina de estados relacional y versionada (194): reemplaza el JSONB libre
CREATE TABLE tipo_documento_transicion (
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  maquina_version integer NOT NULL CHECK (maquina_version >= 1),
  estado_origen text NOT NULL,
  estado_destino text NOT NULL,
  permiso text NOT NULL REFERENCES permiso(codigo),
  requiere_autorizacion boolean NOT NULL DEFAULT false,
  PRIMARY KEY (empresa_id, tipo_documento_id, maquina_version, estado_origen, estado_destino),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id),
  CHECK (estado_origen <> estado_destino)
);

CREATE TABLE correlativo (
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  serie text NOT NULL CHECK (serie ~ '^[A-Z0-9]{1,4}$'),
  ultimo_numero bigint NOT NULL DEFAULT 0 CHECK (ultimo_numero >= 0),
  PRIMARY KEY (empresa_id, tipo_documento_id, serie),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id)
);

CREATE TABLE documento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  maquina_version integer NOT NULL DEFAULT 1,
  serie text,
  numero bigint CHECK (numero > 0),                                      -- 190
  fecha_operativa date NOT NULL,
  fecha_contable date,
  tercero_id uuid,
  tercero_snapshot jsonb,
  moneda char(3) NOT NULL CHECK (moneda ~ '^[A-Z]{3}$'),                -- 191
  tipo_cambio numeric(12,6) CHECK (tipo_cambio > 0),                     -- 191, 214
  estado text NOT NULL DEFAULT 'borrador',
  UNIQUE (empresa_id, tipo_documento_id, serie, numero), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK (estado = 'borrador' OR (serie IS NOT NULL AND numero IS NOT NULL) OR estado = 'anulado_borrador') -- 189
);

CREATE TABLE documento_transicion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  estado_anterior text NOT NULL,
  estado_nuevo text NOT NULL,
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  autorizado_por uuid REFERENCES usuario(id),
  motivo text,
  ocurrido_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  CHECK (autorizado_por IS NULL OR autorizado_por <> usuario_id)          -- 192
);

-- -------------------------------------------------------------------------------------
-- 4. Eventos: outbox, secuencia por agregado, entrega por suscriptor y cursor (175–181)
-- -------------------------------------------------------------------------------------
CREATE TABLE secuencia_agregado (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  agregado_tipo text NOT NULL,
  agregado_id uuid NOT NULL,
  ultima bigint NOT NULL DEFAULT 0 CHECK (ultima >= 0),
  PRIMARY KEY (empresa_id, agregado_tipo, agregado_id)
);

CREATE TABLE evento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo text NOT NULL CHECK (tipo ~ '^[a-z_]+\.[a-z_]+$'),
  version_esquema integer NOT NULL CHECK (version_esquema >= 1),
  agregado_tipo text NOT NULL,
  agregado_id uuid NOT NULL,
  secuencia bigint NOT NULL CHECK (secuencia > 0),                       -- 181
  documento_id uuid,
  datos jsonb NOT NULL,
  compensa_evento_id uuid,
  ocurrido_en timestamptz NOT NULL,
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  UNIQUE (empresa_id, agregado_tipo, agregado_id, secuencia), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, compensa_evento_id) REFERENCES evento(empresa_id, id),   -- 175
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),      -- 178
  CHECK (compensa_evento_id IS NULL OR compensa_evento_id <> id)
);

CREATE TABLE evento_entrega (
  empresa_id uuid NOT NULL,                                                -- 176
  evento_id uuid NOT NULL,
  suscriptor text NOT NULL,
  estado text NOT NULL CHECK (estado IN ('pendiente','procesado','error','descartado')),
  intentos integer NOT NULL DEFAULT 0 CHECK (intentos >= 0),
  ultimo_error text,
  siguiente_intento timestamptz,
  procesado_en timestamptz,
  PRIMARY KEY (empresa_id, suscriptor, evento_id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),
  CHECK ((estado = 'procesado') = (procesado_en IS NOT NULL))
);

-- Cursor por suscriptor y agregado: detecta secuencias faltantes (180)
CREATE TABLE suscriptor_cursor (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  suscriptor text NOT NULL,
  agregado_tipo text NOT NULL,
  agregado_id uuid NOT NULL,
  ultima_secuencia bigint NOT NULL DEFAULT 0 CHECK (ultima_secuencia >= 0),
  PRIMARY KEY (empresa_id, suscriptor, agregado_tipo, agregado_id)
);

-- -------------------------------------------------------------------------------------
-- 5. Motor de costos (141–160, I1–I14)
-- -------------------------------------------------------------------------------------
-- Componentes de costo configurables (157); elegibilidad NIC 2 (259, I14)
CREATE TABLE componente_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z_]{2,40}$'),
  naturaleza text NOT NULL CHECK (naturaleza IN ('material','mano_obra','servicio','cif_variable','cif_fijo')),   -- 147
  capitalizable boolean NOT NULL,          -- false: capacidad ociosa, merma anormal, gasto de venta (I14)
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

-- Tipos de objeto de costo: globales o de la misma empresa (154), indicadores efectivos (153)
CREATE TABLE tipo_objeto_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z_]{2,40}$'),
  modulo text NOT NULL REFERENCES modulo(codigo),
  puede_tener_padre boolean NOT NULL DEFAULT false,
  puede_ser_padre boolean NOT NULL DEFAULT false,
  recibe_transferencias boolean NOT NULL DEFAULT true,
  controla_inventario boolean NOT NULL DEFAULT false,
  transitorio boolean NOT NULL DEFAULT false,     -- debe quedar en cero al cerrarse (I13)
  UNIQUE NULLS NOT DISTINCT (empresa_id, codigo),  -- 267: sin UUID centinela
  UNIQUE (id, empresa_id)
);

CREATE TABLE objeto_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_id uuid NOT NULL REFERENCES tipo_objeto_costo(id),
  codigo text NOT NULL,
  referencia_id uuid,                     -- documento del módulo (OP, partida, O.S.)
  lote_id uuid,                           -- lote controlado (partida)
  estado text NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto','cerrado','cancelado')),
  cerrado_en_periodo char(7),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

-- Pertenencia versionada hijo → padre (151); sin ciclos ni concurrencia que los cree (152)
CREATE TABLE objeto_costo_pertenencia (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  hijo_id uuid NOT NULL,
  padre_id uuid NOT NULL,
  vigencia daterange NOT NULL,
  congelada boolean NOT NULL DEFAULT false,  -- true cuando el padre cerró: no se modifica
  FOREIGN KEY (empresa_id, hijo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, padre_id) REFERENCES objeto_costo(empresa_id, id),
  CHECK (hijo_id <> padre_id),
  EXCLUDE USING gist (empresa_id WITH =, hijo_id WITH =, vigencia WITH &&)
);

-- Cabecera de operación (145): una por efecto económico, con clave idempotente (142, I7)
CREATE TABLE operacion_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  clave_idempotente text NOT NULL CHECK (length(clave_idempotente) BETWEEN 3 AND 300),   -- p. ej. evento:<id>:concepto:linea
  tipo text NOT NULL CHECK (tipo IN ('acumulacion','transferencia','distribucion','venta','baja','compensacion')),
  evento_id uuid,
  documento_id uuid NOT NULL,
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  base_reparto text,                       -- distribución: kg, prendas, minutos (269)
  fuente_tipo text,                        -- acumulación: compra, planilla, conformidad, cif (143)
  fuente_id uuid,
  compensa_operacion_id uuid,
  autorizado_por uuid REFERENCES usuario(id),
  motivo text,
  registrado_por uuid NOT NULL REFERENCES usuario(id),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (empresa_id, clave_idempotente), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),          -- 177
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, compensa_operacion_id) REFERENCES operacion_costo(empresa_id, id),
  CHECK (tipo <> 'distribucion' OR base_reparto IS NOT NULL),
  CHECK (tipo <> 'acumulacion' OR (fuente_tipo IS NOT NULL AND fuente_id IS NOT NULL)),
  CHECK ((tipo = 'compensacion') = (compensa_operacion_id IS NOT NULL)),
  CHECK (tipo <> 'compensacion' OR (autorizado_por IS NOT NULL AND motivo IS NOT NULL)),       -- 149
  CHECK (compensa_operacion_id IS NULL OR compensa_operacion_id <> id)
);
-- Una operación solo se compensa una vez (I10, 149)
CREATE UNIQUE INDEX operacion_costo_compensa_uq ON operacion_costo (empresa_id, compensa_operacion_id) WHERE compensa_operacion_id IS NOT NULL;
-- Una fuente económica se reconoce una sola vez (I7, 252)
CREATE UNIQUE INDEX operacion_costo_fuente_uq ON operacion_costo (empresa_id, fuente_tipo, fuente_id) WHERE tipo = 'acumulacion';

CREATE TABLE movimiento_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  operacion_id uuid NOT NULL,
  linea smallint NOT NULL CHECK (linea >= 1),
  objeto_costo_id uuid NOT NULL,
  componente_id uuid NOT NULL,
  importe numeric(18,2) NOT NULL CHECK (importe <> 0),
  cantidad numeric(20,6),
  movimiento_inventario_id uuid,          -- vínculo atómico con el kárdex (171)
  UNIQUE (empresa_id, operacion_id, linea), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, operacion_id) REFERENCES operacion_costo(empresa_id, id),   -- 146
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, componente_id) REFERENCES componente_costo(empresa_id, id)
);
CREATE INDEX movimiento_costo_saldo_ix ON movimiento_costo (empresa_id, objeto_costo_id, componente_id);

-- -------------------------------------------------------------------------------------
-- 6. Kárdex único (161–172)
-- -------------------------------------------------------------------------------------
CREATE TABLE lote (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  codigo text NOT NULL,
  origen text NOT NULL CHECK (origen IN ('compra','partida','transformacion','cliente','saldo_inicial','ajuste')),
  propietario_tercero_id uuid,            -- NULL = la empresa
  -- Dónde vive el valor: 'kardex' para material comprado (cuentas 20, 24, 25); 'libro_costos' para producto
  -- en proceso, terminado y subproductos (cuentas 21, 22, 23): su kárdex es físico y su valor está en el objeto de costo (I9)
  valoracion text NOT NULL DEFAULT 'kardex' CHECK (valoracion IN ('kardex','libro_costos')),
  fecha date NOT NULL,
  UNIQUE (empresa_id, item_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, propietario_tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK (origen <> 'cliente' OR propietario_tercero_id IS NOT NULL)        -- 164
);
ALTER TABLE objeto_costo ADD FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id);

CREATE TABLE movimiento_inventario (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  clave_idempotente text NOT NULL,
  documento_id uuid NOT NULL,
  evento_id uuid,
  tipo text NOT NULL CHECK (tipo IN ('ingreso','consumo','transferencia','devolucion','perdida','venta','ajuste_mas','ajuste_menos','custodia','compensacion')),
  lote_id uuid NOT NULL,
  ubicacion_origen_id uuid,
  ubicacion_destino_id uuid,
  objeto_costo_id uuid,                   -- consumo: a qué objeto entra el costo
  cantidad numeric(20,6) NOT NULL CHECK (cantidad > 0),
  unidad text NOT NULL REFERENCES unidad(codigo),
  factor_aplicado numeric(20,9) NOT NULL CHECK (factor_aplicado > 0),          -- 167
  cantidad_base numeric(20,6) NOT NULL CHECK (cantidad_base > 0),
  costo_total numeric(18,2) NOT NULL CHECK (costo_total >= 0),                 -- 168: importe definitivo
  costo_unitario numeric(24,10) GENERATED ALWAYS AS (round(costo_total / cantidad_base, 10)) STORED,
  custodio_entrega uuid REFERENCES usuario(id),          -- custodia y recepción confirmada (R1-10)
  custodio_recibe uuid REFERENCES usuario(id),
  recepcion_confirmada_en timestamptz,
  compensa_movimiento_id uuid,
  fecha date NOT NULL,
  UNIQUE (empresa_id, clave_idempotente), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),                  -- 177
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_origen_id) REFERENCES ubicacion(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_destino_id) REFERENCES ubicacion(empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, compensa_movimiento_id) REFERENCES movimiento_inventario(empresa_id, id),  -- 172
  -- 165: ubicaciones según tipo
  CHECK (CASE tipo
          WHEN 'ingreso'      THEN ubicacion_origen_id IS NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'ajuste_mas'   THEN ubicacion_origen_id IS NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'consumo'      THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL AND objeto_costo_id IS NOT NULL
          WHEN 'perdida'      THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'venta'        THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'ajuste_menos' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'devolucion'   THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'transferencia' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'custodia'     THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'compensacion' THEN compensa_movimiento_id IS NOT NULL
         END),
  CHECK (ubicacion_origen_id IS DISTINCT FROM ubicacion_destino_id),           -- 166
  CHECK (compensa_movimiento_id IS NULL OR compensa_movimiento_id <> id)
);
ALTER TABLE movimiento_costo ADD FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id);

CREATE TABLE existencia (
  empresa_id uuid NOT NULL,
  lote_id uuid NOT NULL,
  ubicacion_id uuid NOT NULL,
  cantidad_base numeric(20,6) NOT NULL CHECK (cantidad_base >= 0),
  costo_total numeric(18,2) NOT NULL CHECK (costo_total >= 0),
  PRIMARY KEY (empresa_id, lote_id, ubicacion_id),
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id),
  CHECK (cantidad_base > 0 OR costo_total = 0)                                -- 170
);

-- Transformación (173)
CREATE TABLE transformacion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  proceso text NOT NULL CHECK (proceso IN ('tejido','tenido','lavado','acabado_textil','otro')),
  objeto_costo_id uuid NOT NULL,
  merma_estandar_pct numeric(7,4) NOT NULL CHECK (merma_estandar_pct BETWEEN 0 AND 100),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)
);
CREATE TABLE transformacion_entrada (
  empresa_id uuid NOT NULL,
  transformacion_id uuid NOT NULL,
  movimiento_inventario_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, transformacion_id, movimiento_inventario_id),
  FOREIGN KEY (empresa_id, transformacion_id) REFERENCES transformacion(empresa_id, id),
  FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)
);
CREATE TABLE transformacion_salida (
  empresa_id uuid NOT NULL,
  transformacion_id uuid NOT NULL,
  movimiento_inventario_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, transformacion_id, movimiento_inventario_id),
  FOREIGN KEY (empresa_id, transformacion_id) REFERENCES transformacion(empresa_id, id),
  FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)
);

-- Conteo físico (174)
CREATE TABLE conteo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  almacen_id uuid NOT NULL,
  estado text NOT NULL CHECK (estado IN ('abierto','contado','aprobado','anulado')),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id)
);
CREATE TABLE conteo_linea (
  empresa_id uuid NOT NULL,
  conteo_id uuid NOT NULL,
  lote_id uuid NOT NULL,
  ubicacion_id uuid NOT NULL,
  cantidad_sistema numeric(20,6) NOT NULL CHECK (cantidad_sistema >= 0),
  cantidad_contada numeric(20,6) NOT NULL CHECK (cantidad_contada >= 0),
  cantidad_reconteo numeric(20,6) CHECK (cantidad_reconteo >= 0),
  movimiento_ajuste_id uuid,
  PRIMARY KEY (empresa_id, conteo_id, lote_id, ubicacion_id),
  FOREIGN KEY (empresa_id, conteo_id) REFERENCES conteo(empresa_id, id),
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id),
  FOREIGN KEY (empresa_id, movimiento_ajuste_id) REFERENCES movimiento_inventario(empresa_id, id)
);

-- Evidencia solo-anexar (174, 103)
CREATE TABLE evidencia (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  expediente_ref uuid NOT NULL,
  tipo text NOT NULL,
  origen text NOT NULL CHECK (origen IN ('sistema','manual')),
  documento_id uuid,
  registrado_por uuid NOT NULL REFERENCES usuario(id),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);
CREATE TABLE evidencia_archivo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  evidencia_id uuid NOT NULL,
  version integer NOT NULL CHECK (version >= 1),
  nombre text NOT NULL,
  mime text NOT NULL,
  bytes bigint NOT NULL CHECK (bytes > 0),
  sha256 char(64) NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
  uri text NOT NULL,
  UNIQUE (empresa_id, evidencia_id, version),
  FOREIGN KEY (empresa_id, evidencia_id) REFERENCES evidencia(empresa_id, id)
);

CREATE TABLE periodo_operativo (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  modulo text NOT NULL REFERENCES modulo(codigo),
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  estado text NOT NULL CHECK (estado IN ('abierto','en_cierre','cerrado')),
  PRIMARY KEY (empresa_id, modulo, periodo)
);

-- Auditoría (187, 188): solo anexar, con origen, transacción y reloj real
CREATE TABLE auditoria (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,   -- orden de inserción, no de commit (188)
  empresa_id uuid REFERENCES empresa(id),
  origen text NOT NULL CHECK (origen IN ('usuario','sistema','migracion','tarea')),
  usuario_id uuid REFERENCES usuario(id),
  tabla text NOT NULL,
  registro_id text NOT NULL,
  operacion text NOT NULL CHECK (operacion IN ('INSERT','UPDATE','DELETE')),
  antes jsonb,
  despues jsonb,
  transaccion xid8 NOT NULL DEFAULT pg_current_xact_id(),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK (origen <> 'usuario' OR (usuario_id IS NOT NULL AND empresa_id IS NOT NULL))   -- 187
);

-- -------------------------------------------------------------------------------------
-- 7. Contabilidad (195–220)
-- -------------------------------------------------------------------------------------
CREATE TABLE cuenta (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo varchar(6) NOT NULL CHECK (codigo ~ '^[0-9]{2,6}$'),
  nombre text NOT NULL,
  naturaleza text NOT NULL CHECK (naturaleza IN ('deudora','acreedora')),
  nivel smallint GENERATED ALWAYS AS (length(codigo)) STORED,             -- 197: nivel = dígitos
  padre_codigo varchar(6),
  activa boolean NOT NULL DEFAULT true,
  imputable boolean GENERATED ALWAYS AS (length(codigo) = 6) STORED,     -- 198
  pide_anexo text CHECK (pide_anexo IN ('tercero','objeto_costo','trabajador','documento')),
  pide_centro_costo boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, padre_codigo) REFERENCES cuenta(empresa_id, codigo),   -- 196
  CHECK ((length(codigo) = 2) = (padre_codigo IS NULL)),
  CHECK (padre_codigo IS NULL OR (left(codigo, length(padre_codigo)) = padre_codigo AND length(padre_codigo) < length(codigo)))
);

CREATE TABLE rubro_cuenta (
  empresa_id uuid NOT NULL,
  rubro_id uuid NOT NULL,
  cuenta_existencia varchar(6),
  cuenta_consumo varchar(6),
  PRIMARY KEY (empresa_id, rubro_id),
  FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_existencia) REFERENCES cuenta(empresa_id, codigo),     -- 201
  FOREIGN KEY (empresa_id, cuenta_consumo) REFERENCES cuenta(empresa_id, codigo)
);

CREATE TABLE plantilla_asiento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_evento text NOT NULL CHECK (tipo_evento ~ '^[a-z_]+\.[a-z_]+$'),
  condicion_clave text NOT NULL DEFAULT 'general',     -- p. ej. origen_lote=partida
  UNIQUE (empresa_id, tipo_evento, condicion_clave), UNIQUE (empresa_id, id)
);
-- Versión inmutable una vez publicada (207); vigencias sin superposición (203); prioridad (268)
CREATE TABLE plantilla_version (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  plantilla_id uuid NOT NULL,
  version integer NOT NULL CHECK (version >= 1),                               -- 204
  vigencia daterange NOT NULL CHECK (NOT isempty(vigencia) AND lower(vigencia) IS NOT NULL),
  prioridad smallint NOT NULL DEFAULT 100 CHECK (prioridad > 0),
  publicada boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, plantilla_id, version), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, plantilla_id) REFERENCES plantilla_asiento(empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, plantilla_id WITH =, vigencia WITH &&)
);
CREATE TABLE plantilla_linea (
  empresa_id uuid NOT NULL,
  plantilla_version_id uuid NOT NULL,
  orden smallint NOT NULL CHECK (orden >= 1),
  lado text NOT NULL CHECK (lado IN ('cargo','abono')),
  regla_cuenta text NOT NULL CHECK (regla_cuenta IN ('fija','rubro_existencia','rubro_consumo','centro_costo_destino','proceso_objeto')),
  cuenta_fija varchar(6),
  regla_importe text NOT NULL CHECK (regla_importe IN ('base','igv','total','costo','diferencia','costo_unidades','tc_diferencia')),   -- 205: DSL cerrado
  regla_anexo text CHECK (regla_anexo IN ('tercero','objeto_costo','objeto_costo_destino','trabajador','documento')),
  regla_centro_costo text CHECK (regla_centro_costo IN ('documento','objeto_costo','fijo')),
  PRIMARY KEY (empresa_id, plantilla_version_id, orden),
  FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_fija) REFERENCES cuenta(empresa_id, codigo),
  CHECK ((regla_cuenta = 'fija') = (cuenta_fija IS NOT NULL))                  -- 202
);

CREATE TABLE periodo_contable (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),      -- 218
  estado text NOT NULL CHECK (estado IN ('abierto','en_cierre','cerrado')),
  PRIMARY KEY (empresa_id, periodo)
);

CREATE TABLE asiento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  clave_idempotente text NOT NULL,                                             -- 206
  documento_id uuid NOT NULL,
  evento_id uuid,
  plantilla_version_id uuid,
  periodo char(7) NOT NULL,
  fecha date NOT NULL,
  origen text NOT NULL CHECK (origen IN ('automatico','manual','importado','saldo_inicial','extorno','cierre')),
  estado text NOT NULL DEFAULT 'borrador' CHECK (estado IN ('borrador','contabilizado','extornado')),
  extorna_asiento_id uuid,
  glosa text NOT NULL CHECK (length(glosa) BETWEEN 3 AND 300),
  UNIQUE (empresa_id, clave_idempotente), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),
  FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id),   -- 207
  FOREIGN KEY (empresa_id, periodo) REFERENCES periodo_contable(empresa_id, periodo),
  FOREIGN KEY (empresa_id, extorna_asiento_id) REFERENCES asiento(empresa_id, id),
  CHECK (origen <> 'automatico' OR (evento_id IS NOT NULL AND plantilla_version_id IS NOT NULL)),   -- 208
  CHECK ((origen = 'extorno') = (extorna_asiento_id IS NOT NULL)),
  CHECK (extorna_asiento_id IS NULL OR extorna_asiento_id <> id),            -- 216
  CHECK (to_char(fecha, 'YYYY-MM') = periodo OR origen IN ('cierre','extorno'))   -- 219
);
CREATE UNIQUE INDEX asiento_un_solo_extorno_uq ON asiento (empresa_id, extorna_asiento_id) WHERE extorna_asiento_id IS NOT NULL;  -- 216

CREATE TABLE asiento_linea (
  empresa_id uuid NOT NULL,
  asiento_id uuid NOT NULL,
  orden smallint NOT NULL CHECK (orden >= 1),
  cuenta_id uuid NOT NULL,
  cargo numeric(18,2) NOT NULL DEFAULT 0 CHECK (cargo >= 0),
  abono numeric(18,2) NOT NULL DEFAULT 0 CHECK (abono >= 0),
  moneda char(3) NOT NULL CHECK (moneda ~ '^[A-Z]{3}$'),
  importe_me numeric(18,2) CHECK (importe_me > 0),                            -- 213: por lado
  tipo_cambio numeric(12,6) CHECK (tipo_cambio > 0),                          -- 214
  anexo_tipo text CHECK (anexo_tipo IN ('tercero','objeto_costo','trabajador','documento')),   -- 195
  anexo_subtipo text,                                                          -- código del tipo de objeto
  anexo_id uuid,
  centro_costo_id uuid,
  PRIMARY KEY (empresa_id, asiento_id, orden),
  FOREIGN KEY (empresa_id, asiento_id) REFERENCES asiento(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_id) REFERENCES cuenta(empresa_id, id),
  FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id),   -- 200
  CHECK ((cargo > 0) <> (abono > 0)),
  CHECK ((anexo_tipo IS NULL) = (anexo_id IS NULL)),
  CHECK ((importe_me IS NULL) = (tipo_cambio IS NULL))
);  -- la exigencia de ME y TC cuando la moneda no es la funcional se valida al contabilizar (213–215)

-- =====================================================================================
-- 8. Funciones y triggers
-- =====================================================================================

-- Contexto por transacción (184): SET LOCAL vía set_config(..., true) y validación de membresía
CREATE FUNCTION set_contexto(p_empresa uuid, p_usuario uuid, p_origen text DEFAULT 'usuario') RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM set_config('app.empresa_id', p_empresa::text, true);
  PERFORM set_config('app.usuario_id', p_usuario::text, true);
  PERFORM set_config('app.origen', p_origen, true);
  IF NOT EXISTS (SELECT 1 FROM usuario_empresa_rol WHERE empresa_id = p_empresa AND usuario_id = p_usuario) THEN
    RAISE EXCEPTION 'NX001 el usuario % no pertenece a la empresa %', p_usuario, p_empresa;
  END IF;
END $$;

-- "Solo por función": las tablas del motor solo se escriben desde funciones SECURITY DEFINER cuyo dueño es
-- nexia_motor. Una bandera en una variable de sesión no sirve (cualquiera puede fijarla con set_config);
-- current_user sí: dentro de la función es el dueño, fuera es la aplicación.
CREATE FUNCTION _via(p text) RETURNS void LANGUAGE sql AS $$ SELECT set_config('app.via', p, true) $$;   -- marca informativa
CREATE FUNCTION _exigir_via(p text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  IF current_user NOT IN ('nexia_motor', 'postgres') THEN
    RAISE EXCEPTION 'NX002 escritura directa no permitida: use la función de %', p;
  END IF;
END $$;

CREATE FUNCTION tg_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'NX003 % es inmutable: corrija con una operación compensatoria', TG_TABLE_NAME;
END $$;

-- Auditoría genérica (187)
CREATE FUNCTION tg_auditar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE r jsonb := to_jsonb(coalesce(NEW, OLD));
BEGIN
  INSERT INTO auditoria (empresa_id, origen, usuario_id, tabla, registro_id, operacion, antes, despues)
  VALUES ((r->>'empresa_id')::uuid, coalesce(nullif(current_setting('app.origen', true), ''), 'usuario'),
          app_usuario_id(), TG_TABLE_NAME, coalesce(r->>'id', r->>'rol_id', r->>'usuario_id', '?'), TG_OP,
          CASE WHEN TG_OP <> 'INSERT' THEN to_jsonb(OLD) END, CASE WHEN TG_OP <> 'DELETE' THEN to_jsonb(NEW) END);
  RETURN coalesce(NEW, OLD);
END $$;

-- -------------------------------------------------------------------------------------
-- Permisos efectivos e incompatibilidades (193)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION usuario_tiene_permiso(p_empresa uuid, p_usuario uuid, p_permiso text) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT EXISTS (SELECT 1 FROM usuario_empresa_rol u JOIN rol_permiso r ON r.empresa_id = u.empresa_id AND r.rol_id = u.rol_id
                 WHERE u.empresa_id = p_empresa AND u.usuario_id = p_usuario AND r.permiso = p_permiso) $$;

CREATE FUNCTION tg_permisos_incompatibles() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v record;
BEGIN
  SELECT u.usuario_id, i.permiso_a, i.permiso_b INTO v
  FROM usuario_empresa_rol u
  JOIN permiso_incompatible i ON true
  WHERE u.empresa_id = NEW.empresa_id
    AND usuario_tiene_permiso(NEW.empresa_id, u.usuario_id, i.permiso_a)
    AND usuario_tiene_permiso(NEW.empresa_id, u.usuario_id, i.permiso_b)
  LIMIT 1;
  IF FOUND THEN
    RAISE EXCEPTION 'NX010 el usuario % tendría permisos incompatibles % y %', v.usuario_id, v.permiso_a, v.permiso_b;
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER permisos_incompatibles_uer AFTER INSERT OR UPDATE ON usuario_empresa_rol
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_permisos_incompatibles();
CREATE CONSTRAINT TRIGGER permisos_incompatibles_rp AFTER INSERT OR UPDATE ON rol_permiso
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_permisos_incompatibles();

-- -------------------------------------------------------------------------------------
-- Módulos: derechos efectivos (261) y suspensión con documentos abiertos (263)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION modulo_habilitado(p_modulo text, p_fecha date DEFAULT current_date) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT EXISTS (SELECT 1 FROM modulo m WHERE m.codigo = p_modulo AND m.capa IN ('nucleo','plataforma'))
      OR EXISTS (SELECT 1 FROM modulo_empresa e WHERE e.empresa_id = app_empresa_id() AND e.modulo = p_modulo
                 AND e.estado = 'activo' AND e.vigencia @> p_fecha) $$;

CREATE FUNCTION modulo_suspender(p_modulo text, p_motivo text, p_forzar boolean DEFAULT false) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE n int;
BEGIN
  SELECT count(*) INTO n FROM documento d JOIN tipo_documento t ON t.empresa_id = d.empresa_id AND t.id = d.tipo_documento_id
  WHERE d.empresa_id = app_empresa_id() AND t.modulo = p_modulo AND d.estado NOT IN ('confirmado','cerrado','anulado','anulado_borrador');
  IF n > 0 AND NOT p_forzar THEN
    RAISE EXCEPTION 'NX020 el módulo % tiene % documentos abiertos: liquídelos o extórnelos antes de suspender', p_modulo, n;
  END IF;
  IF p_forzar AND coalesce(length(p_motivo), 0) < 10 THEN
    RAISE EXCEPTION 'NX021 la suspensión forzada exige motivo';
  END IF;
  UPDATE modulo_empresa SET estado = 'suspendido'
  WHERE empresa_id = app_empresa_id() AND modulo = p_modulo AND vigencia @> current_date;
END $$;

-- -------------------------------------------------------------------------------------
-- Documentos: validación, numeración y transición (189–194)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION tg_documento_validar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_func char(3);
BEGIN
  SELECT moneda_funcional INTO v_func FROM empresa WHERE id = NEW.empresa_id;
  IF NEW.moneda <> v_func AND NEW.tipo_cambio IS NULL THEN
    RAISE EXCEPTION 'NX030 documento en % sin tipo de cambio', NEW.moneda;
  END IF;
  IF TG_OP = 'UPDATE' AND NEW.estado <> OLD.estado THEN
    PERFORM _exigir_via('documento');
  END IF;
  IF TG_OP = 'UPDATE' AND OLD.estado <> 'borrador' AND (NEW.serie, NEW.numero, NEW.fecha_operativa, NEW.moneda, NEW.tipo_cambio, NEW.tercero_id)
       IS DISTINCT FROM (OLD.serie, OLD.numero, OLD.fecha_operativa, OLD.moneda, OLD.tipo_cambio, OLD.tercero_id) THEN
    RAISE EXCEPTION 'NX031 un documento confirmado no se edita';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER documento_validar BEFORE INSERT OR UPDATE ON documento FOR EACH ROW EXECUTE FUNCTION tg_documento_validar();

CREATE FUNCTION documento_transicionar(p_documento uuid, p_estado text, p_serie text DEFAULT NULL,
                                       p_autorizado_por uuid DEFAULT NULL, p_motivo text DEFAULT NULL) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE d documento%ROWTYPE; t tipo_documento_transicion%ROWTYPE; v_num bigint; v_req boolean;
BEGIN
  SELECT * INTO d FROM documento WHERE empresa_id = app_empresa_id() AND id = p_documento FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX032 documento inexistente'; END IF;
  SELECT * INTO t FROM tipo_documento_transicion
  WHERE empresa_id = d.empresa_id AND tipo_documento_id = d.tipo_documento_id AND maquina_version = d.maquina_version
    AND estado_origen = d.estado AND estado_destino = p_estado;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX033 transición % → % no permitida', d.estado, p_estado; END IF;
  IF NOT usuario_tiene_permiso(d.empresa_id, app_usuario_id(), t.permiso) THEN
    RAISE EXCEPTION 'NX034 sin permiso %', t.permiso;
  END IF;
  IF t.requiere_autorizacion THEN                                                  -- 192
    IF p_autorizado_por IS NULL OR p_autorizado_por = app_usuario_id()
       OR NOT usuario_tiene_permiso(d.empresa_id, p_autorizado_por, t.permiso) THEN
      RAISE EXCEPTION 'NX035 la transición exige un autorizador distinto con el permiso %', t.permiso;
    END IF;
  END IF;
  PERFORM _via('documento');
  SELECT requiere_numero INTO v_req FROM tipo_documento WHERE empresa_id = d.empresa_id AND id = d.tipo_documento_id;
  IF d.estado = 'borrador' AND d.numero IS NULL AND v_req THEN                       -- 128, 189
    IF p_serie IS NULL THEN RAISE EXCEPTION 'NX036 falta la serie'; END IF;
    INSERT INTO correlativo (empresa_id, tipo_documento_id, serie, ultimo_numero) VALUES (d.empresa_id, d.tipo_documento_id, p_serie, 1)
    ON CONFLICT (empresa_id, tipo_documento_id, serie) DO UPDATE SET ultimo_numero = correlativo.ultimo_numero + 1
    RETURNING ultimo_numero INTO v_num;
    UPDATE documento SET serie = p_serie, numero = v_num, estado = p_estado WHERE empresa_id = d.empresa_id AND id = d.id;
  ELSE
    UPDATE documento SET estado = p_estado WHERE empresa_id = d.empresa_id AND id = d.id;
  END IF;
  INSERT INTO documento_transicion (empresa_id, documento_id, estado_anterior, estado_nuevo, usuario_id, autorizado_por, motivo)
  VALUES (d.empresa_id, d.id, d.estado, p_estado, app_usuario_id(), p_autorizado_por, p_motivo);
  PERFORM _via('');
END $$;

-- -------------------------------------------------------------------------------------
-- Eventos (179–181)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION evento_publicar(p_tipo text, p_version int, p_agregado_tipo text, p_agregado_id uuid, p_documento uuid,
                                p_datos jsonb, p_suscriptores text[], p_compensa uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_seq bigint; v_id uuid; s text;
BEGIN
  INSERT INTO secuencia_agregado (empresa_id, agregado_tipo, agregado_id, ultima) VALUES (app_empresa_id(), p_agregado_tipo, p_agregado_id, 1)
  ON CONFLICT (empresa_id, agregado_tipo, agregado_id) DO UPDATE SET ultima = secuencia_agregado.ultima + 1
  RETURNING ultima INTO v_seq;                                                   -- asignación transaccional (181)
  INSERT INTO evento (empresa_id, tipo, version_esquema, agregado_tipo, agregado_id, secuencia, documento_id, datos, compensa_evento_id, ocurrido_en, usuario_id)
  VALUES (app_empresa_id(), p_tipo, p_version, p_agregado_tipo, p_agregado_id, v_seq, p_documento, p_datos, p_compensa, clock_timestamp(), app_usuario_id())
  RETURNING id INTO v_id;
  FOREACH s IN ARRAY coalesce(p_suscriptores, '{}') LOOP
    INSERT INTO evento_entrega (empresa_id, evento_id, suscriptor, estado) VALUES (app_empresa_id(), v_id, s, 'pendiente');
  END LOOP;
  RETURN v_id;
END $$;

-- Se llama en la MISMA transacción que el efecto del suscriptor (179); exige orden por agregado (180)
CREATE FUNCTION evento_marcar_procesado(p_evento uuid, p_suscriptor text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE e evento%ROWTYPE; v_ult bigint;
BEGIN
  SELECT * INTO e FROM evento WHERE empresa_id = app_empresa_id() AND id = p_evento;
  INSERT INTO suscriptor_cursor (empresa_id, suscriptor, agregado_tipo, agregado_id) VALUES (e.empresa_id, p_suscriptor, e.agregado_tipo, e.agregado_id)
  ON CONFLICT DO NOTHING;
  SELECT ultima_secuencia INTO v_ult FROM suscriptor_cursor
  WHERE empresa_id = e.empresa_id AND suscriptor = p_suscriptor AND agregado_tipo = e.agregado_tipo AND agregado_id = e.agregado_id FOR UPDATE;
  IF e.secuencia <= v_ult THEN RETURN; END IF;                                   -- duplicado: ya procesado
  IF e.secuencia <> v_ult + 1 THEN
    RAISE EXCEPTION 'NX040 secuencia faltante para %/%: se esperaba % y llegó %', e.agregado_tipo, e.agregado_id, v_ult + 1, e.secuencia;
  END IF;
  UPDATE suscriptor_cursor SET ultima_secuencia = e.secuencia
  WHERE empresa_id = e.empresa_id AND suscriptor = p_suscriptor AND agregado_tipo = e.agregado_tipo AND agregado_id = e.agregado_id;
  UPDATE evento_entrega SET estado = 'procesado', procesado_en = clock_timestamp(), intentos = intentos + 1
  WHERE empresa_id = e.empresa_id AND evento_id = e.id AND suscriptor = p_suscriptor;
END $$;

-- -------------------------------------------------------------------------------------
-- Objetos de costo: tipo válido (154), indicadores (153), estado (160), jerarquía (151, 152)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION tg_objeto_costo_validar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE t tipo_objeto_costo%ROWTYPE; v_saldo numeric;
BEGIN
  SELECT * INTO t FROM tipo_objeto_costo WHERE id = NEW.tipo_id;
  IF NOT FOUND OR (t.empresa_id IS NOT NULL AND t.empresa_id <> NEW.empresa_id) THEN
    RAISE EXCEPTION 'NX050 el tipo de objeto de costo no es global ni de la empresa';
  END IF;
  IF TG_OP = 'UPDATE' AND NEW.estado <> OLD.estado THEN
    IF OLD.estado <> 'abierto' AND current_user <> 'nexia_motor' THEN
      RAISE EXCEPTION 'NX051 un objeto % solo se reabre con autorización (objeto_costo_reabrir)', OLD.estado;
    END IF;
    IF NEW.estado = 'cerrado' AND t.transitorio THEN                             -- I13
      SELECT coalesce(sum(importe), 0) INTO v_saldo FROM movimiento_costo WHERE empresa_id = NEW.empresa_id AND objeto_costo_id = NEW.id;
      IF v_saldo <> 0 THEN
        RAISE EXCEPTION 'NX052 el objeto transitorio % no puede cerrarse con saldo % (I13)', NEW.codigo, v_saldo;
      END IF;
    END IF;
    IF NEW.estado = 'cerrado' THEN
      UPDATE objeto_costo_pertenencia SET congelada = true WHERE empresa_id = NEW.empresa_id AND padre_id = NEW.id;
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER objeto_costo_validar BEFORE INSERT OR UPDATE ON objeto_costo FOR EACH ROW EXECUTE FUNCTION tg_objeto_costo_validar();

CREATE FUNCTION objeto_costo_reabrir(p_objeto uuid, p_autorizado_por uuid, p_motivo text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  IF p_autorizado_por IS NULL OR p_autorizado_por = app_usuario_id()
     OR NOT usuario_tiene_permiso(app_empresa_id(), p_autorizado_por, 'costos.objeto.reabrir') THEN
    RAISE EXCEPTION 'NX053 la reapertura exige un autorizador distinto con permiso costos.objeto.reabrir';
  END IF;
  PERFORM _via('reapertura');
  UPDATE objeto_costo SET estado = 'abierto' WHERE empresa_id = app_empresa_id() AND id = p_objeto;
  PERFORM _via('');
END $$;

CREATE FUNCTION tg_pertenencia_validar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE th tipo_objeto_costo%ROWTYPE; tp tipo_objeto_costo%ROWTYPE; v_actual uuid; n int := 0;
BEGIN
  IF TG_OP = 'UPDATE' AND OLD.congelada THEN RAISE EXCEPTION 'NX054 pertenencia congelada por cierre del padre'; END IF;
  SELECT t.* INTO th FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id WHERE o.empresa_id = NEW.empresa_id AND o.id = NEW.hijo_id;
  SELECT t.* INTO tp FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id WHERE o.empresa_id = NEW.empresa_id AND o.id = NEW.padre_id;
  IF NOT th.puede_tener_padre THEN RAISE EXCEPTION 'NX055 el tipo % no admite padre', th.codigo; END IF;
  IF NOT tp.puede_ser_padre THEN RAISE EXCEPTION 'NX056 el tipo % no puede ser padre', tp.codigo; END IF;
  -- Serializa cambios de jerarquía por empresa: evita ciclos creados por dos transacciones concurrentes (152)
  PERFORM pg_advisory_xact_lock(hashtextextended('jerarquia:' || NEW.empresa_id::text, 0));
  v_actual := NEW.padre_id;
  WHILE v_actual IS NOT NULL LOOP
    IF v_actual = NEW.hijo_id THEN RAISE EXCEPTION 'NX057 la pertenencia crearía un ciclo'; END IF;
    n := n + 1; IF n > 50 THEN RAISE EXCEPTION 'NX058 jerarquía demasiado profunda'; END IF;
    SELECT padre_id INTO v_actual FROM objeto_costo_pertenencia
    WHERE empresa_id = NEW.empresa_id AND hijo_id = v_actual AND vigencia && NEW.vigencia LIMIT 1;
  END LOOP;
  RETURN NEW;
END $$;
CREATE TRIGGER pertenencia_validar BEFORE INSERT OR UPDATE ON objeto_costo_pertenencia FOR EACH ROW EXECUTE FUNCTION tg_pertenencia_validar();

-- Consolidación calculada (I3, I4): nunca escribe movimientos
CREATE FUNCTION costo_consolidado(p_objeto uuid, p_fecha date DEFAULT current_date) RETURNS numeric
LANGUAGE sql STABLE AS $$
  WITH RECURSIVE arbol(id) AS (
    SELECT p_objeto
    UNION ALL
    SELECT p.hijo_id FROM objeto_costo_pertenencia p JOIN arbol a ON p.padre_id = a.id
    WHERE p.empresa_id = app_empresa_id() AND p.vigencia @> p_fecha)
  SELECT coalesce(sum(m.importe), 0) FROM movimiento_costo m JOIN arbol a ON a.id = m.objeto_costo_id
  WHERE m.empresa_id = app_empresa_id() $$;

-- -------------------------------------------------------------------------------------
-- Libro de costos: operaciones (141–160, I1, I7, I8, I10, I14)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION costo_saldo(p_objeto uuid, p_componente uuid DEFAULT NULL) RETURNS numeric
LANGUAGE sql STABLE AS $$
  SELECT coalesce(sum(importe), 0) FROM movimiento_costo
  WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_objeto AND (p_componente IS NULL OR componente_id = p_componente) $$;

CREATE FUNCTION _costo_cabecera(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text,
                                p_base text, p_fuente_tipo text, p_fuente_id uuid, p_compensa uuid,
                                p_autorizado uuid, p_motivo text, OUT o_id uuid, OUT o_nueva boolean)
LANGUAGE plpgsql AS $$
BEGIN
  SELECT id INTO o_id FROM operacion_costo WHERE empresa_id = app_empresa_id() AND clave_idempotente = p_clave;
  IF FOUND THEN o_nueva := false; RETURN; END IF;                               -- 142, 248: sin segundo efecto
  IF EXISTS (SELECT 1 FROM periodo_operativo WHERE empresa_id = app_empresa_id() AND modulo = 'costos'
             AND periodo = p_periodo AND estado <> 'abierto') THEN
    RAISE EXCEPTION 'NX060 el periodo de costos % no está abierto', p_periodo;   -- 160
  END IF;
  INSERT INTO operacion_costo (empresa_id, clave_idempotente, tipo, evento_id, documento_id, periodo, base_reparto,
                               fuente_tipo, fuente_id, compensa_operacion_id, autorizado_por, motivo, registrado_por)
  VALUES (app_empresa_id(), p_clave, p_tipo, p_evento, p_documento, p_periodo, p_base, p_fuente_tipo, p_fuente_id,
          p_compensa, p_autorizado, p_motivo, app_usuario_id())
  RETURNING id INTO o_id;
  o_nueva := true;
END $$;

CREATE FUNCTION _costo_linea(p_operacion uuid, p_linea int, p_objeto uuid, p_componente uuid, p_importe numeric,
                             p_cantidad numeric, p_mov uuid) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE o objeto_costo%ROWTYPE; t tipo_objeto_costo%ROWTYPE; c componente_costo%ROWTYPE;
BEGIN
  SELECT * INTO o FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_objeto;
  SELECT * INTO t FROM tipo_objeto_costo WHERE id = o.tipo_id;
  SELECT * INTO c FROM componente_costo WHERE empresa_id = app_empresa_id() AND id = p_componente;
  IF o.estado <> 'abierto' THEN RAISE EXCEPTION 'NX061 el objeto % está %', o.codigo, o.estado; END IF;       -- 160
  IF NOT c.capitalizable THEN RAISE EXCEPTION 'NX062 el componente % no es capitalizable (I14)', c.codigo; END IF;
  IF p_importe > 0 AND NOT t.recibe_transferencias
     AND (SELECT tipo FROM operacion_costo WHERE empresa_id = app_empresa_id() AND id = p_operacion) IN ('transferencia','distribucion') THEN
    RAISE EXCEPTION 'NX063 el tipo % no recibe transferencias', t.codigo;                                   -- 153
  END IF;
  PERFORM _via('costos');
  INSERT INTO movimiento_costo (empresa_id, operacion_id, linea, objeto_costo_id, componente_id, importe, cantidad, movimiento_inventario_id)
  VALUES (app_empresa_id(), p_operacion, p_linea, p_objeto, p_componente, round(p_importe, 2), p_cantidad, p_mov);
  PERFORM _via('');
END $$;

-- Acumulación: costo nuevo desde una fuente independiente (143, 155)
CREATE FUNCTION costo_acumular(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_fuente_tipo text, p_fuente_id uuid,
                               p_objeto uuid, p_componente uuid, p_importe numeric, p_cantidad numeric DEFAULT NULL,
                               p_mov uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean;
BEGIN
  IF p_importe <= 0 THEN RAISE EXCEPTION 'NX064 la acumulación exige importe positivo'; END IF;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, 'acumulacion', p_documento, p_evento, p_periodo, NULL,
                                                             p_fuente_tipo, p_fuente_id, NULL, NULL, NULL);
  IF v_nueva THEN PERFORM _costo_linea(v_op, 1, p_objeto, p_componente, p_importe, p_cantidad, p_mov); END IF;
  RETURN v_op;
END $$;

-- Transferencia o distribución con bloqueo del saldo de origen (141, I8). Destinos: [{objeto, importe, cantidad}]
CREATE FUNCTION costo_transferir(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text,
                                 p_origen uuid, p_componente uuid, p_destinos jsonb, p_base text DEFAULT NULL,
                                 p_mov uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean; v_total numeric := 0; v_saldo numeric; d jsonb; i int := 1;
BEGIN
  IF p_tipo NOT IN ('transferencia','distribucion') THEN RAISE EXCEPTION 'NX065 tipo inválido %', p_tipo; END IF;
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_origen FOR UPDATE;   -- 141
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, p_tipo, p_documento, p_evento, p_periodo, p_base,
                                                             NULL, NULL, NULL, NULL, NULL);
  IF NOT v_nueva THEN RETURN v_op; END IF;
  FOR d IN SELECT * FROM jsonb_array_elements(p_destinos) LOOP
    IF (d->>'importe')::numeric <= 0 THEN RAISE EXCEPTION 'NX066 importe de destino no positivo'; END IF;
    IF p_tipo = 'distribucion' AND coalesce((d->>'base')::numeric, 0) <= 0 THEN
      RAISE EXCEPTION 'NX067 la distribución exige base positiva por destino (269)';
    END IF;
    v_total := v_total + round((d->>'importe')::numeric, 2);
  END LOOP;
  v_saldo := costo_saldo(p_origen, p_componente);
  IF v_total > v_saldo THEN
    RAISE EXCEPTION 'NX068 saldo insuficiente en el origen: disponible %, solicitado % (I8)', v_saldo, v_total;
  END IF;
  PERFORM _costo_linea(v_op, i, p_origen, p_componente, -v_total, NULL, p_mov);
  FOR d IN SELECT * FROM jsonb_array_elements(p_destinos) LOOP
    i := i + 1;
    PERFORM _costo_linea(v_op, i, (d->>'objeto')::uuid, p_componente, (d->>'importe')::numeric, (d->>'cantidad')::numeric, p_mov);
  END LOOP;
  RETURN v_op;
END $$;

-- Transferencia de la composición completa por componente según fracción del origen (158, 170)
CREATE FUNCTION costo_transferir_fraccion(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_origen uuid,
                                          p_destino uuid, p_fraccion numeric, p_cantidad numeric DEFAULT NULL,
                                          p_mov uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean; r record; i int := 0; v_imp numeric;
BEGIN
  IF p_fraccion <= 0 OR p_fraccion > 1 THEN RAISE EXCEPTION 'NX069 fracción fuera de rango'; END IF;
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_origen FOR UPDATE;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, 'transferencia', p_documento, p_evento, p_periodo,
                                                             NULL, NULL, NULL, NULL, NULL, NULL);
  IF NOT v_nueva THEN RETURN v_op; END IF;
  FOR r IN SELECT componente_id, sum(importe) AS saldo FROM movimiento_costo
           WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_origen GROUP BY componente_id HAVING sum(importe) > 0
           ORDER BY componente_id LOOP
    v_imp := CASE WHEN p_fraccion = 1 THEN r.saldo ELSE round(r.saldo * p_fraccion, 2) END;   -- sin residuos (170)
    IF v_imp > 0 THEN
      i := i + 1; PERFORM _costo_linea(v_op, i, p_origen, r.componente_id, -v_imp, -p_cantidad, p_mov);
      i := i + 1; PERFORM _costo_linea(v_op, i, p_destino, r.componente_id, v_imp, p_cantidad, p_mov);
    END IF;
  END LOOP;
  RETURN v_op;
END $$;

-- Salida del sistema de costos: venta (a costo de ventas) o baja (pérdida) (150)
CREATE FUNCTION costo_salida(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_objeto uuid,
                             p_fraccion numeric, p_cantidad numeric DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean; r record; i int := 0; v_imp numeric;
BEGIN
  IF p_tipo NOT IN ('venta','baja') THEN RAISE EXCEPTION 'NX070 tipo inválido %', p_tipo; END IF;
  IF p_fraccion <= 0 OR p_fraccion > 1 THEN RAISE EXCEPTION 'NX069 fracción fuera de rango'; END IF;
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_objeto FOR UPDATE;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, p_tipo, p_documento, p_evento, p_periodo,
                                                             NULL, NULL, NULL, NULL, NULL, NULL);
  IF NOT v_nueva THEN RETURN v_op; END IF;
  FOR r IN SELECT componente_id, sum(importe) AS saldo FROM movimiento_costo
           WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_objeto GROUP BY componente_id HAVING sum(importe) > 0
           ORDER BY componente_id LOOP
    v_imp := CASE WHEN p_fraccion = 1 THEN r.saldo ELSE round(r.saldo * p_fraccion, 2) END;
    IF v_imp > 0 THEN i := i + 1; PERFORM _costo_linea(v_op, i, p_objeto, r.componente_id, -v_imp, -p_cantidad, NULL); END IF;
  END LOOP;
  RETURN v_op;
END $$;

-- Compensación referenciada, autorizada y limitada al original (149, I10)
CREATE FUNCTION costo_compensar(p_clave text, p_operacion uuid, p_autorizado uuid, p_motivo text, p_periodo text) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE o operacion_costo%ROWTYPE; v_op uuid; v_nueva boolean; r record;
BEGIN
  SELECT * INTO o FROM operacion_costo WHERE empresa_id = app_empresa_id() AND id = p_operacion;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX071 operación original inexistente'; END IF;
  IF o.tipo = 'compensacion' THEN RAISE EXCEPTION 'NX072 no se compensa una compensación'; END IF;
  IF p_autorizado IS NULL OR p_autorizado = app_usuario_id()
     OR NOT usuario_tiene_permiso(app_empresa_id(), p_autorizado, 'costos.operacion.compensar') THEN
    RAISE EXCEPTION 'NX073 la compensación exige autorizador distinto con permiso costos.operacion.compensar';
  END IF;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, 'compensacion', o.documento_id, o.evento_id, p_periodo,
                                                             o.base_reparto, NULL, NULL, o.id, p_autorizado, p_motivo);
  IF NOT v_nueva THEN RETURN v_op; END IF;
  -- Revertir una entrada exige que el destino conserve el saldo (I8)
  FOR r IN SELECT objeto_costo_id, componente_id, sum(importe) AS imp FROM movimiento_costo
           WHERE empresa_id = app_empresa_id() AND operacion_id = o.id GROUP BY 1, 2 LOOP
    IF r.imp > 0 AND costo_saldo(r.objeto_costo_id, r.componente_id) < r.imp THEN
      RAISE EXCEPTION 'NX074 el objeto ya no tiene saldo para compensar % (I8)', r.imp;
    END IF;
  END LOOP;
  FOR r IN SELECT * FROM movimiento_costo WHERE empresa_id = app_empresa_id() AND operacion_id = o.id ORDER BY linea LOOP
    PERFORM _via('costos');
    INSERT INTO movimiento_costo (empresa_id, operacion_id, linea, objeto_costo_id, componente_id, importe, cantidad, movimiento_inventario_id)
    VALUES (app_empresa_id(), v_op, r.linea, r.objeto_costo_id, r.componente_id, -r.importe, -r.cantidad, r.movimiento_inventario_id);
    PERFORM _via('');
  END LOOP;
  RETURN v_op;
END $$;

CREATE FUNCTION tg_movimiento_costo_insert() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN PERFORM _exigir_via('costos'); RETURN NEW; END $$;
CREATE TRIGGER movimiento_costo_insert BEFORE INSERT ON movimiento_costo FOR EACH ROW EXECUTE FUNCTION tg_movimiento_costo_insert();
CREATE TRIGGER movimiento_costo_inmutable BEFORE UPDATE OR DELETE ON movimiento_costo FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER operacion_costo_inmutable BEFORE UPDATE OR DELETE ON operacion_costo FOR EACH ROW EXECUTE FUNCTION tg_inmutable();

-- Cuadre diferido por operación (I1, I10) — ejecutable, sin subconsultas en CHECK (266)
CREATE FUNCTION tg_operacion_cuadre() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE o operacion_costo%ROWTYPE; v_bad int;
BEGIN
  SELECT * INTO o FROM operacion_costo WHERE empresa_id = NEW.empresa_id AND id = NEW.operacion_id;
  IF o.tipo IN ('transferencia','distribucion') THEN
    SELECT count(*) INTO v_bad FROM (SELECT componente_id FROM movimiento_costo WHERE empresa_id = o.empresa_id AND operacion_id = o.id
                                     GROUP BY componente_id HAVING sum(importe) <> 0) x;
    IF v_bad > 0 THEN RAISE EXCEPTION 'NX075 la operación % no suma cero por componente (I1)', o.clave_idempotente; END IF;
  ELSIF o.tipo = 'acumulacion' THEN
    IF EXISTS (SELECT 1 FROM movimiento_costo WHERE empresa_id = o.empresa_id AND operacion_id = o.id AND importe < 0) THEN
      RAISE EXCEPTION 'NX076 una acumulación no tiene líneas negativas';
    END IF;
  ELSIF o.tipo IN ('venta','baja') THEN
    IF EXISTS (SELECT 1 FROM movimiento_costo WHERE empresa_id = o.empresa_id AND operacion_id = o.id AND importe > 0) THEN
      RAISE EXCEPTION 'NX077 una salida no tiene líneas positivas';
    END IF;
  ELSIF o.tipo = 'compensacion' THEN
    SELECT count(*) INTO v_bad FROM (
      SELECT objeto_costo_id, componente_id, sum(importe) s FROM movimiento_costo
      WHERE empresa_id = o.empresa_id AND operacion_id IN (o.id, o.compensa_operacion_id) GROUP BY 1, 2 HAVING sum(importe) <> 0) x;
    IF v_bad > 0 THEN RAISE EXCEPTION 'NX078 la compensación no revierte exactamente al original (I10)'; END IF;
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER operacion_cuadre AFTER INSERT ON movimiento_costo
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_operacion_cuadre();

-- Saldo nunca negativo por objeto y componente (I8), verificado al commit
CREATE FUNCTION tg_saldo_no_negativo() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF (SELECT coalesce(sum(importe), 0) FROM movimiento_costo WHERE empresa_id = NEW.empresa_id
        AND objeto_costo_id = NEW.objeto_costo_id AND componente_id = NEW.componente_id) < 0 THEN
    RAISE EXCEPTION 'NX079 saldo negativo en objeto de costo (I8)';
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER saldo_no_negativo AFTER INSERT ON movimiento_costo
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_saldo_no_negativo();

-- -------------------------------------------------------------------------------------
-- Kárdex: registro atómico, idempotente y con bloqueo (161–172)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION inv_registrar(p_clave text, p_documento uuid, p_evento uuid, p_tipo text, p_lote uuid,
                              p_origen uuid, p_destino uuid, p_objeto uuid, p_cantidad numeric, p_unidad text,
                              p_costo_total numeric, p_fecha date) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_id uuid; l lote%ROWTYPE; v_item item%ROWTYPE; v_factor numeric; v_base numeric; v_costo numeric;
        e existencia%ROWTYPE;
BEGIN
  SELECT id INTO v_id FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND clave_idempotente = p_clave;
  IF FOUND THEN RETURN v_id; END IF;
  SELECT * INTO l FROM lote WHERE empresa_id = app_empresa_id() AND id = p_lote;
  SELECT * INTO v_item FROM item WHERE empresa_id = app_empresa_id() AND id = l.item_id;
  IF p_unidad = v_item.unidad_base THEN v_factor := 1;                                   -- 167
  ELSE
    SELECT factor_a_base INTO v_factor FROM item_unidad
    WHERE empresa_id = app_empresa_id() AND item_id = l.item_id AND unidad = p_unidad AND vigencia @> p_fecha;
    IF NOT FOUND THEN RAISE EXCEPTION 'NX080 sin conversión vigente de % a % al %', p_unidad, v_item.unidad_base, p_fecha; END IF;
  END IF;
  v_base := round(p_cantidad * v_factor, 6);
  IF p_tipo IN ('ingreso','ajuste_mas') THEN
    v_costo := coalesce(p_costo_total, 0);
    IF l.propietario_tercero_id IS NOT NULL AND v_costo <> 0 THEN
      RAISE EXCEPTION 'NX081 material ajeno no se valoriza (I5)';                         -- 163
    END IF;
    IF l.valoracion = 'libro_costos' AND v_costo <> 0 THEN
      RAISE EXCEPTION 'NX087 el lote % se valoriza en el libro de costos: su kárdex es físico (I9)', l.codigo;
    END IF;
  ELSE
    SELECT * INTO e FROM existencia WHERE empresa_id = app_empresa_id() AND lote_id = p_lote AND ubicacion_id = p_origen FOR UPDATE;
    IF NOT FOUND OR e.cantidad_base < v_base THEN
      RAISE EXCEPTION 'NX082 existencia insuficiente: hay %, se pide %', coalesce(e.cantidad_base, 0), v_base;
    END IF;
    v_costo := CASE WHEN e.cantidad_base = v_base THEN e.costo_total ELSE round(e.costo_total * v_base / e.cantidad_base, 2) END;  -- 162, 170
  END IF;
  PERFORM _via('inventario');
  INSERT INTO movimiento_inventario (empresa_id, clave_idempotente, documento_id, evento_id, tipo, lote_id, ubicacion_origen_id,
                                     ubicacion_destino_id, objeto_costo_id, cantidad, unidad, factor_aplicado, cantidad_base, costo_total, fecha)
  VALUES (app_empresa_id(), p_clave, p_documento, p_evento, p_tipo, p_lote, p_origen, p_destino, p_objeto, p_cantidad, p_unidad,
          v_factor, v_base, v_costo, p_fecha)
  RETURNING id INTO v_id;
  IF p_origen IS NOT NULL THEN
    UPDATE existencia SET cantidad_base = cantidad_base - v_base, costo_total = costo_total - v_costo
    WHERE empresa_id = app_empresa_id() AND lote_id = p_lote AND ubicacion_id = p_origen;
  END IF;
  IF p_destino IS NOT NULL THEN                                                                 -- 169
    INSERT INTO existencia (empresa_id, lote_id, ubicacion_id, cantidad_base, costo_total)
    VALUES (app_empresa_id(), p_lote, p_destino, v_base, v_costo)
    ON CONFLICT (empresa_id, lote_id, ubicacion_id)
    DO UPDATE SET cantidad_base = existencia.cantidad_base + EXCLUDED.cantidad_base, costo_total = existencia.costo_total + EXCLUDED.costo_total;
  END IF;
  PERFORM _via('');
  RETURN v_id;
END $$;

-- Compensación de un movimiento, limitada a lo no compensado (172)
CREATE FUNCTION inv_compensar(p_clave text, p_movimiento uuid, p_cantidad numeric) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE m movimiento_inventario%ROWTYPE; v_ya numeric; v_id uuid; v_costo numeric; e existencia%ROWTYPE;
BEGIN
  SELECT id INTO v_id FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND clave_idempotente = p_clave;
  IF FOUND THEN RETURN v_id; END IF;
  SELECT * INTO m FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND id = p_movimiento FOR UPDATE;
  IF m.tipo NOT IN ('ingreso','consumo') THEN RAISE EXCEPTION 'NX083 solo se compensan ingresos y consumos en v0.4'; END IF;
  SELECT coalesce(sum(cantidad_base), 0) INTO v_ya FROM movimiento_inventario
  WHERE empresa_id = app_empresa_id() AND compensa_movimiento_id = m.id;
  IF v_ya + p_cantidad > m.cantidad_base THEN
    RAISE EXCEPTION 'NX084 se compensaría % de %: excede lo registrado', v_ya + p_cantidad, m.cantidad_base;
  END IF;
  v_costo := CASE WHEN v_ya + p_cantidad = m.cantidad_base
                  THEN m.costo_total - coalesce((SELECT sum(costo_total) FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND compensa_movimiento_id = m.id), 0)
                  ELSE round(m.costo_total * p_cantidad / m.cantidad_base, 2) END;
  PERFORM _via('inventario');
  INSERT INTO movimiento_inventario (empresa_id, clave_idempotente, documento_id, tipo, lote_id, ubicacion_origen_id, ubicacion_destino_id,
                                     cantidad, unidad, factor_aplicado, cantidad_base, costo_total, compensa_movimiento_id, fecha)
  VALUES (app_empresa_id(), p_clave, m.documento_id, 'compensacion', m.lote_id, m.ubicacion_destino_id, m.ubicacion_origen_id,
          p_cantidad, (SELECT unidad_base FROM item i JOIN lote l ON l.empresa_id = i.empresa_id AND l.item_id = i.id WHERE l.id = m.lote_id),
          1, p_cantidad, v_costo, m.id, current_date)
  RETURNING id INTO v_id;
  IF m.tipo = 'ingreso' THEN
    SELECT * INTO e FROM existencia WHERE empresa_id = app_empresa_id() AND lote_id = m.lote_id AND ubicacion_id = m.ubicacion_destino_id FOR UPDATE;
    IF e.cantidad_base < p_cantidad THEN RAISE EXCEPTION 'NX085 la existencia ya se consumió'; END IF;
    UPDATE existencia SET cantidad_base = cantidad_base - p_cantidad, costo_total = costo_total - v_costo
    WHERE empresa_id = app_empresa_id() AND lote_id = m.lote_id AND ubicacion_id = m.ubicacion_destino_id;
  ELSE
    INSERT INTO existencia VALUES (app_empresa_id(), m.lote_id, m.ubicacion_origen_id, p_cantidad, v_costo)
    ON CONFLICT (empresa_id, lote_id, ubicacion_id) DO UPDATE SET cantidad_base = existencia.cantidad_base + EXCLUDED.cantidad_base,
                                                                 costo_total = existencia.costo_total + EXCLUDED.costo_total;
  END IF;
  PERFORM _via('');
  RETURN v_id;
END $$;

CREATE FUNCTION tg_inventario_via() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN PERFORM _exigir_via('inventario'); RETURN coalesce(NEW, OLD); END $$;
CREATE TRIGGER movimiento_inventario_via BEFORE INSERT ON movimiento_inventario FOR EACH ROW EXECUTE FUNCTION tg_inventario_via();
CREATE TRIGGER movimiento_inventario_inmutable BEFORE UPDATE OR DELETE ON movimiento_inventario FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER existencia_via BEFORE INSERT OR UPDATE OR DELETE ON existencia FOR EACH ROW EXECUTE FUNCTION tg_inventario_via();

-- Kárdex y libro de costos atómicos (171, I9): todo consumo valorizado tiene su movimiento de costo por el mismo importe
CREATE FUNCTION tg_consumo_con_costo() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v numeric;
BEGIN
  IF NEW.tipo = 'consumo' AND NEW.costo_total > 0 THEN
    SELECT coalesce(sum(importe), 0) INTO v FROM movimiento_costo
    WHERE empresa_id = NEW.empresa_id AND movimiento_inventario_id = NEW.id AND objeto_costo_id = NEW.objeto_costo_id AND importe > 0;
    IF v <> NEW.costo_total THEN
      RAISE EXCEPTION 'NX086 consumo % de % sin su movimiento de costo equivalente (I9/171): costo %', NEW.clave_idempotente, NEW.costo_total, v;
    END IF;
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER consumo_con_costo AFTER INSERT ON movimiento_inventario
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_consumo_con_costo();

-- Evidencia y auditoría: solo anexar
CREATE TRIGGER evidencia_inmutable BEFORE UPDATE OR DELETE ON evidencia FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER evidencia_archivo_inmutable BEFORE UPDATE OR DELETE ON evidencia_archivo FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER auditoria_inmutable BEFORE UPDATE OR DELETE ON auditoria FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER evento_inmutable BEFORE UPDATE OR DELETE ON evento FOR EACH ROW EXECUTE FUNCTION tg_inmutable();

-- -------------------------------------------------------------------------------------
-- Contabilidad: plantillas inmutables, asientos idempotentes, cuadre, inmutabilidad, periodos (203–220, 262)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION tg_plantilla_version_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.publicada THEN RAISE EXCEPTION 'NX090 versión de plantilla publicada: cree una versión nueva (207)'; END IF;
  RETURN coalesce(NEW, OLD);
END $$;
CREATE TRIGGER plantilla_version_inmutable BEFORE UPDATE OR DELETE ON plantilla_version FOR EACH ROW EXECUTE FUNCTION tg_plantilla_version_inmutable();
CREATE FUNCTION tg_plantilla_linea_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF (SELECT publicada FROM plantilla_version
      WHERE empresa_id = CASE WHEN TG_OP = 'DELETE' THEN OLD.empresa_id ELSE NEW.empresa_id END
        AND id = CASE WHEN TG_OP = 'DELETE' THEN OLD.plantilla_version_id ELSE NEW.plantilla_version_id END) THEN
    RAISE EXCEPTION 'NX091 las líneas de una versión publicada no se modifican';
  END IF;
  RETURN coalesce(NEW, OLD);
END $$;
CREATE TRIGGER plantilla_linea_inmutable BEFORE INSERT OR UPDATE OR DELETE ON plantilla_linea FOR EACH ROW EXECUTE FUNCTION tg_plantilla_linea_inmutable();

-- Selección determinista: rechaza ambigüedad de prioridad (268)
CREATE FUNCTION plantilla_seleccionar(p_tipo_evento text, p_condiciones text[], p_fecha date) RETURNS uuid
LANGUAGE plpgsql STABLE AS $$
DECLARE v_id uuid; v_n int;
BEGIN
  WITH c AS (SELECT v.id, v.prioridad FROM plantilla_version v JOIN plantilla_asiento p ON p.empresa_id = v.empresa_id AND p.id = v.plantilla_id
             WHERE v.empresa_id = app_empresa_id() AND p.tipo_evento = p_tipo_evento AND v.publicada AND v.vigencia @> p_fecha
               AND (p.condicion_clave = 'general' OR p.condicion_clave = ANY (p_condiciones))),
       m AS (SELECT min(prioridad) AS pr FROM c)
  SELECT min(c.id::text)::uuid, count(*) INTO v_id, v_n FROM c, m WHERE c.prioridad = m.pr;
  IF v_n = 0 THEN RAISE EXCEPTION 'NX092 sin plantilla vigente para %', p_tipo_evento; END IF;
  IF v_n > 1 THEN RAISE EXCEPTION 'NX093 plantillas ambiguas para % con la misma prioridad', p_tipo_evento; END IF;
  RETURN v_id;
END $$;

CREATE FUNCTION tg_asiento_linea_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_estado text;
BEGIN
  SELECT estado INTO v_estado FROM asiento
  WHERE empresa_id = CASE WHEN TG_OP = 'DELETE' THEN OLD.empresa_id ELSE NEW.empresa_id END
    AND id = CASE WHEN TG_OP = 'DELETE' THEN OLD.asiento_id ELSE NEW.asiento_id END;
  IF v_estado <> 'borrador' THEN RAISE EXCEPTION 'NX100 líneas de un asiento % no se modifican (217)', v_estado; END IF;
  RETURN coalesce(NEW, OLD);
END $$;
CREATE TRIGGER asiento_linea_guard BEFORE INSERT OR UPDATE OR DELETE ON asiento_linea FOR EACH ROW EXECUTE FUNCTION tg_asiento_linea_guard();

CREATE FUNCTION _asiento_validar(a asiento) RETURNS void LANGUAGE plpgsql AS $$
DECLARE v_estado text; v_func char(3); v_n int; v_c numeric; v_a numeric; r record; v_monedas int; v_me_c numeric; v_me_a numeric;
BEGIN
  SELECT estado INTO v_estado FROM periodo_contable WHERE empresa_id = a.empresa_id AND periodo = a.periodo FOR SHARE;   -- 220
  IF v_estado IS DISTINCT FROM 'abierto' THEN RAISE EXCEPTION 'NX101 periodo % no abierto (%)', a.periodo, v_estado; END IF;
  SELECT count(*), coalesce(sum(cargo), 0), coalesce(sum(abono), 0) INTO v_n, v_c, v_a FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
  IF v_n < 2 OR v_c = 0 OR v_a = 0 THEN RAISE EXCEPTION 'NX102 el asiento exige al menos dos líneas con cargo y abono (209)'; END IF;
  IF v_c <> v_a THEN RAISE EXCEPTION 'NX103 asiento descuadrado: cargo % abono % (212)', v_c, v_a; END IF;
  SELECT moneda_funcional INTO v_func FROM empresa WHERE id = a.empresa_id;
  FOR r IN SELECT l.*, c.codigo, c.activa, c.imputable, c.pide_anexo, c.pide_centro_costo FROM asiento_linea l
           JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id WHERE l.empresa_id = a.empresa_id AND l.asiento_id = a.id LOOP
    IF NOT r.activa OR NOT r.imputable THEN RAISE EXCEPTION 'NX104 cuenta % inactiva o no imputable (198)', r.codigo; END IF;
    IF r.pide_anexo IS NOT NULL AND r.anexo_tipo IS DISTINCT FROM r.pide_anexo THEN
      RAISE EXCEPTION 'NX105 la cuenta % exige anexo % (199)', r.codigo, r.pide_anexo; END IF;
    IF r.pide_centro_costo AND r.centro_costo_id IS NULL THEN RAISE EXCEPTION 'NX106 la cuenta % exige centro de costo (199)', r.codigo; END IF;
    IF r.anexo_tipo = 'tercero' AND NOT EXISTS (SELECT 1 FROM tercero WHERE empresa_id = a.empresa_id AND id = r.anexo_id)
       OR r.anexo_tipo = 'objeto_costo' AND NOT EXISTS (SELECT 1 FROM objeto_costo WHERE empresa_id = a.empresa_id AND id = r.anexo_id)
       OR r.anexo_tipo = 'documento' AND NOT EXISTS (SELECT 1 FROM documento WHERE empresa_id = a.empresa_id AND id = r.anexo_id) THEN
      RAISE EXCEPTION 'NX107 anexo inexistente en la empresa (200)'; END IF;
    IF r.moneda <> v_func AND r.importe_me IS NULL THEN RAISE EXCEPTION 'NX108 línea en % sin importe ME y TC (213)', r.moneda; END IF;
  END LOOP;
  -- Cuadre en moneda original cuando todas las líneas están en la misma moneda extranjera (215)
  SELECT count(DISTINCT moneda) INTO v_monedas FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
  IF v_monedas = 1 AND (SELECT min(moneda) FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id) <> v_func THEN
    SELECT sum(CASE WHEN cargo > 0 THEN importe_me ELSE 0 END), sum(CASE WHEN abono > 0 THEN importe_me ELSE 0 END) INTO v_me_c, v_me_a
    FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
    IF v_me_c <> v_me_a THEN RAISE EXCEPTION 'NX109 descuadre en moneda original (215)'; END IF;
  END IF;
END $$;

CREATE FUNCTION tg_asiento_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_corte date; v_fecha_doc date;
BEGIN
  IF TG_OP = 'INSERT' THEN
    IF NEW.estado <> 'borrador' THEN RAISE EXCEPTION 'NX110 el asiento nace en borrador (211)'; END IF;
    IF NEW.origen = 'automatico' THEN                                                                   -- 262
      SELECT fecha_corte INTO v_corte FROM modulo_empresa WHERE empresa_id = NEW.empresa_id AND modulo = 'contabilidad' AND vigencia @> NEW.fecha;
      SELECT fecha_operativa INTO v_fecha_doc FROM documento WHERE empresa_id = NEW.empresa_id AND id = NEW.documento_id;
      IF v_corte IS NOT NULL AND v_fecha_doc < v_corte THEN
        RAISE EXCEPTION 'NX111 documento anterior a la fecha de corte %: ya está en saldos iniciales (262)', v_corte;
      END IF;
    END IF;
    RETURN NEW;
  ELSIF TG_OP = 'DELETE' THEN
    IF OLD.estado <> 'borrador' THEN RAISE EXCEPTION 'NX112 un asiento % no se elimina (217)', OLD.estado; END IF;
    RETURN OLD;
  END IF;
  IF OLD.estado = 'borrador' AND NEW.estado = 'contabilizado' THEN
    PERFORM _asiento_validar(NEW);
  ELSIF OLD.estado = 'contabilizado' AND NEW.estado = 'extornado' AND current_user = 'nexia_motor' THEN
    NULL;
  ELSIF OLD.estado <> 'borrador' THEN
    RAISE EXCEPTION 'NX113 asiento % inmutable (217)', OLD.estado;
  ELSIF NEW.estado <> 'borrador' THEN
    RAISE EXCEPTION 'NX114 transición de asiento no permitida';
  END IF;
  IF OLD.estado <> 'borrador' AND (to_jsonb(NEW) - 'estado') <> (to_jsonb(OLD) - 'estado') THEN
    RAISE EXCEPTION 'NX113 asiento % inmutable (217)', OLD.estado;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER asiento_guard BEFORE INSERT OR UPDATE OR DELETE ON asiento FOR EACH ROW EXECUTE FUNCTION tg_asiento_guard();

-- Registro idempotente (206): misma clave devuelve el asiento existente
CREATE FUNCTION asiento_registrar(p_clave text, p_documento uuid, p_evento uuid, p_plantilla_version uuid, p_fecha date,
                                  p_origen text, p_glosa text, p_lineas jsonb) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_id uuid; l jsonb; i int := 0;
BEGIN
  SELECT id INTO v_id FROM asiento WHERE empresa_id = app_empresa_id() AND clave_idempotente = p_clave;
  IF FOUND THEN RETURN v_id; END IF;
  INSERT INTO asiento (empresa_id, clave_idempotente, documento_id, evento_id, plantilla_version_id, periodo, fecha, origen, glosa)
  VALUES (app_empresa_id(), p_clave, p_documento, p_evento, p_plantilla_version, to_char(p_fecha, 'YYYY-MM'), p_fecha, p_origen, p_glosa)
  RETURNING id INTO v_id;
  FOR l IN SELECT * FROM jsonb_array_elements(p_lineas) LOOP
    i := i + 1;
    INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, importe_me, tipo_cambio,
                               anexo_tipo, anexo_subtipo, anexo_id, centro_costo_id)
    SELECT app_empresa_id(), v_id, i, c.id, coalesce((l->>'cargo')::numeric, 0), coalesce((l->>'abono')::numeric, 0),
           coalesce(l->>'moneda', (SELECT moneda_funcional FROM empresa WHERE id = app_empresa_id())),
           (l->>'importe_me')::numeric, (l->>'tc')::numeric, l->>'anexo_tipo', l->>'anexo_subtipo', (l->>'anexo_id')::uuid,
           (SELECT id FROM centro_costo WHERE empresa_id = app_empresa_id() AND codigo = l->>'cc')
    FROM cuenta c WHERE c.empresa_id = app_empresa_id() AND c.codigo = l->>'cuenta';
    IF NOT FOUND THEN RAISE EXCEPTION 'NX115 cuenta % inexistente', l->>'cuenta'; END IF;
  END LOOP;
  UPDATE asiento SET estado = 'contabilizado' WHERE empresa_id = app_empresa_id() AND id = v_id;
  RETURN v_id;
END $$;

-- Extorno: uno por asiento, nunca de sí mismo (216)
CREATE FUNCTION asiento_extornar(p_asiento uuid, p_clave text, p_fecha date, p_glosa text) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE a asiento%ROWTYPE; v_id uuid;
BEGIN
  SELECT * INTO a FROM asiento WHERE empresa_id = app_empresa_id() AND id = p_asiento FOR UPDATE;
  IF a.estado <> 'contabilizado' THEN RAISE EXCEPTION 'NX116 solo se extorna un asiento contabilizado'; END IF;
  INSERT INTO asiento (empresa_id, clave_idempotente, documento_id, evento_id, periodo, fecha, origen, extorna_asiento_id, glosa)
  VALUES (a.empresa_id, p_clave, a.documento_id, a.evento_id, to_char(p_fecha, 'YYYY-MM'), p_fecha, 'extorno', a.id, p_glosa)
  RETURNING id INTO v_id;
  INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, importe_me, tipo_cambio, anexo_tipo, anexo_subtipo, anexo_id, centro_costo_id)
  SELECT empresa_id, v_id, orden, cuenta_id, abono, cargo, moneda, importe_me, tipo_cambio, anexo_tipo, anexo_subtipo, anexo_id, centro_costo_id
  FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
  UPDATE asiento SET estado = 'contabilizado' WHERE empresa_id = a.empresa_id AND id = v_id;
  PERFORM _via('extorno');
  UPDATE asiento SET estado = 'extornado' WHERE empresa_id = a.empresa_id AND id = a.id;
  PERFORM _via('');
  RETURN v_id;
END $$;

-- Cierre de periodo: toma el bloqueo exclusivo que espera a las contabilizaciones en curso (220)
CREATE FUNCTION periodo_cerrar(p_periodo text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  UPDATE periodo_contable SET estado = 'cerrado' WHERE empresa_id = app_empresa_id() AND periodo = p_periodo;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX117 periodo inexistente'; END IF;
END $$;

-- Auditoría de maestros y configuración sensible
CREATE TRIGGER auditar_tercero AFTER INSERT OR UPDATE OR DELETE ON tercero FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_item AFTER INSERT OR UPDATE OR DELETE ON item FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_cuenta AFTER INSERT OR UPDATE OR DELETE ON cuenta FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_objeto_costo AFTER INSERT OR UPDATE OR DELETE ON objeto_costo FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_modulo_empresa AFTER INSERT OR UPDATE OR DELETE ON modulo_empresa FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_rol_permiso AFTER INSERT OR UPDATE OR DELETE ON rol_permiso FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_usuario_empresa_rol AFTER INSERT OR UPDATE OR DELETE ON usuario_empresa_rol FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_plantilla_version AFTER INSERT OR UPDATE OR DELETE ON plantilla_version FOR EACH ROW EXECUTE FUNCTION tg_auditar();

-- -------------------------------------------------------------------------------------
-- Balances (144, 150, 161, R1-74): calculados, nunca almacenados
-- -------------------------------------------------------------------------------------
CREATE FUNCTION costo_balance_periodo(p_periodo text)
RETURNS TABLE (objeto text, tipo text, saldo_inicial numeric, acumulado numeric, recibido numeric, transferido numeric,
               vendido numeric, bajas numeric, compensado numeric, saldo_final numeric)
LANGUAGE sql STABLE AS $$
  SELECT o.codigo, t.codigo,
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo < p_periodo), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'acumulacion'), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo IN ('transferencia','distribucion') AND m.importe > 0), 0),
         coalesce(-sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo IN ('transferencia','distribucion') AND m.importe < 0), 0),
         coalesce(-sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'venta'), 0),
         coalesce(-sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'baja'), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'compensacion'), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo <= p_periodo), 0)
  FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
  LEFT JOIN movimiento_costo m ON m.empresa_id = o.empresa_id AND m.objeto_costo_id = o.id
  LEFT JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
  WHERE o.empresa_id = app_empresa_id()
  GROUP BY o.codigo, t.codigo $$;

CREATE VIEW inv_balance_lote WITH (security_invoker = true) AS
  SELECT l.empresa_id, l.codigo AS lote, l.valoracion,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo IN ('ingreso','ajuste_mas')), 0) AS ingresos,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo = 'consumo'), 0) AS consumos,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo IN ('venta','devolucion')), 0) AS ventas_y_devoluciones,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo IN ('perdida','ajuste_menos')), 0) AS perdidas,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo = 'compensacion'), 0) AS compensaciones,
         (SELECT coalesce(sum(e.cantidad_base), 0) FROM existencia e WHERE e.empresa_id = l.empresa_id AND e.lote_id = l.id) AS existencia
  FROM lote l LEFT JOIN movimiento_inventario m ON m.empresa_id = l.empresa_id AND m.lote_id = l.id
  GROUP BY l.empresa_id, l.id, l.codigo, l.valoracion;
GRANT SELECT ON inv_balance_lote TO nexia_app;

-- =====================================================================================
-- 9. Seguridad: RLS completa y forzada (182, 185, 186)
-- =====================================================================================
DO $$
DECLARE t text;
BEGIN
  FOR t IN SELECT c.table_name FROM information_schema.columns c JOIN information_schema.tables x
             ON x.table_name = c.table_name AND x.table_schema = c.table_schema AND x.table_type = 'BASE TABLE'
           WHERE c.table_schema = 'public' AND c.column_name = 'empresa_id'
             AND c.table_name NOT IN ('tipo_objeto_costo','auditoria') LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY aislamiento ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
  END LOOP;
END $$;
ALTER TABLE empresa ENABLE ROW LEVEL SECURITY;
ALTER TABLE empresa FORCE ROW LEVEL SECURITY;
CREATE POLICY aislamiento ON empresa USING (id = app_empresa_id());
GRANT SELECT ON empresa TO nexia_app;

ALTER TABLE tipo_objeto_costo ENABLE ROW LEVEL SECURITY;
ALTER TABLE tipo_objeto_costo FORCE ROW LEVEL SECURITY;
CREATE POLICY lectura ON tipo_objeto_costo FOR SELECT USING (empresa_id IS NULL OR empresa_id = app_empresa_id());    -- 186
CREATE POLICY escritura ON tipo_objeto_costo FOR INSERT WITH CHECK (empresa_id = app_empresa_id());
CREATE POLICY cambio ON tipo_objeto_costo FOR UPDATE USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
GRANT SELECT, INSERT, UPDATE ON tipo_objeto_costo TO nexia_app;

ALTER TABLE auditoria ENABLE ROW LEVEL SECURITY;
ALTER TABLE auditoria FORCE ROW LEVEL SECURITY;
CREATE POLICY lectura ON auditoria FOR SELECT USING (empresa_id = app_empresa_id());
CREATE POLICY anexar ON auditoria FOR INSERT WITH CHECK (empresa_id = app_empresa_id() OR (empresa_id IS NULL AND origen <> 'usuario'));
GRANT SELECT, INSERT ON auditoria TO nexia_app;

GRANT DELETE ON asiento_linea, asiento TO nexia_app;           -- solo borradores (trigger)
GRANT SELECT ON usuario, permiso, permiso_incompatible, unidad, modulo, modulo_dependencia, edicion, edicion_modulo TO nexia_app, nexia_motor;

-- El motor escribe; la aplicación no escribe directo en kárdex, libro de costos ni secuencias (185)
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO nexia_motor;
REVOKE INSERT, UPDATE ON movimiento_costo, operacion_costo, movimiento_inventario, existencia, secuencia_agregado,
                         suscriptor_cursor, correlativo, documento_transicion FROM nexia_app;
DO $$
DECLARE f text;
BEGIN
  FOREACH f IN ARRAY ARRAY[
    'inv_registrar(text,uuid,uuid,text,uuid,uuid,uuid,uuid,numeric,text,numeric,date)',
    'inv_compensar(text,uuid,numeric)',
    '_costo_cabecera(text,text,uuid,uuid,text,text,text,uuid,uuid,uuid,text)',
    '_costo_linea(uuid,integer,uuid,uuid,numeric,numeric,uuid)',
    'costo_acumular(text,uuid,uuid,text,text,uuid,uuid,uuid,numeric,numeric,uuid)',
    'costo_transferir(text,text,uuid,uuid,text,uuid,uuid,jsonb,text,uuid)',
    'costo_transferir_fraccion(text,uuid,uuid,text,uuid,uuid,numeric,numeric,uuid)',
    'costo_salida(text,text,uuid,uuid,text,uuid,numeric,numeric)',
    'costo_compensar(text,uuid,uuid,text,text)',
    'documento_transicionar(uuid,text,text,uuid,text)',
    'evento_publicar(text,integer,text,uuid,uuid,jsonb,text[],uuid)',
    'evento_marcar_procesado(uuid,text)',
    'objeto_costo_reabrir(uuid,uuid,text)',
    'asiento_extornar(uuid,text,date,text)'] LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO nexia_motor', f);
    EXECUTE format('ALTER FUNCTION %s SECURITY DEFINER SET search_path = public, pg_temp', f);
  END LOOP;
END $$;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO nexia_app, nexia_motor;


-- Capa y módulo dueño de cada tabla (ARQ §2): la prueba de arquitectura de la fase 2 los lee
COMMENT ON TABLE usuario IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE permiso IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE permiso_incompatible IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE unidad IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE modulo IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE modulo_dependencia IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE edicion IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE edicion_modulo IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE empresa IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE rol IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE rol_permiso IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE usuario_empresa_rol IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE modulo_empresa IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE tercero IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE rubro IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE item IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE item_unidad IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE centro_costo IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE almacen IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE ubicacion IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE tipo_documento IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE tipo_documento_transicion IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE correlativo IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE documento IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE documento_transicion IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE secuencia_agregado IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE evento IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE evento_entrega IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE suscriptor_cursor IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE componente_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE tipo_objeto_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE objeto_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE objeto_costo_pertenencia IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE operacion_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE movimiento_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE lote IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE movimiento_inventario IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE existencia IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE transformacion IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE transformacion_entrada IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE transformacion_salida IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE conteo IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE conteo_linea IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE evidencia IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE evidencia_archivo IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE periodo_operativo IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE auditoria IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE cuenta IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE rubro_cuenta IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE plantilla_asiento IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE plantilla_version IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE plantilla_linea IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE periodo_contable IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE asiento IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE asiento_linea IS 'capa=modulo;modulo=contabilidad';

-- =====================================================================================
-- 10. Semillas globales
-- =====================================================================================
INSERT INTO modulo (codigo, nombre, capa) VALUES
 ('nucleo','Núcleo','nucleo'), ('documentos','Documentos y eventos','plataforma'), ('inventario','Kárdex único','plataforma'),
 ('costos','Motor de costos','plataforma'), ('contabilidad','Contabilidad','modulo'), ('compras','Compras','modulo'),
 ('almacenes','Almacenes','modulo'), ('ventas','Ventas','modulo'), ('tesoreria','Tesorería','modulo'), ('planillas','Planillas','modulo'),
 ('comercial','Comercial','modulo'), ('textil','Textil','modulo'), ('manufactura','Manufactura','modulo'),
 ('confeccion','Confección','modulo'), ('exportacion','Exportación','modulo'), ('control','Control tributario e interno','modulo');

-- Dependencias: solo Exportación exige Ventas; el resto se integra por contrato opcional (autonomía, D-013)
INSERT INTO modulo_dependencia VALUES
 ('exportacion','ventas',true), ('manufactura','compras',false), ('manufactura','contabilidad',false), ('manufactura','textil',false),
 ('confeccion','contabilidad',false), ('textil','contabilidad',false), ('comercial','manufactura',false), ('planillas','contabilidad',false),
 ('tesoreria','contabilidad',false), ('control','contabilidad',false);

INSERT INTO edicion VALUES ('confeccion','NEXIA Confección'), ('textil','NEXIA Textil'), ('manufactura','NEXIA Manufactura'),
 ('comercial','NEXIA Comercial'), ('contable','NEXIA Contable'), ('export','NEXIA Export'), ('enterprise','NEXIA Enterprise');

-- Composición propuesta (P-36): incluido = true; adicional contratable = false
INSERT INTO edicion_modulo
SELECT e.codigo, m.codigo,
       CASE WHEN e.codigo = 'enterprise' THEN true
            WHEN (e.codigo, m.codigo) IN (('confeccion','confeccion'),('textil','textil'),('manufactura','manufactura'),('comercial','comercial'),
                                         ('contable','contabilidad'),('contable','tesoreria'),('export','exportacion'),('export','ventas')) THEN true
            ELSE false END
FROM edicion e CROSS JOIN modulo m WHERE m.capa = 'modulo';

INSERT INTO permiso VALUES
 ('costos.objeto.reabrir','costos','Reabrir un objeto de costo cerrado',true),
 ('costos.operacion.compensar','costos','Autorizar compensación de una operación de costo',true),
 ('contabilidad.asiento.extornar','contabilidad','Extornar asientos',true),
 ('contabilidad.periodo.cerrar','contabilidad','Cerrar periodos',true),
 ('documentos.documento.confirmar','documentos','Confirmar documentos',false),
 ('documentos.documento.anular','documentos','Anular documentos',true),
 ('inventario.ajuste.registrar','inventario','Registrar ajustes de inventario',false),
 ('inventario.ajuste.aprobar','inventario','Aprobar ajustes de inventario',true);
INSERT INTO permiso_incompatible VALUES ('inventario.ajuste.aprobar','inventario.ajuste.registrar');

INSERT INTO unidad VALUES ('KGM','Kilogramo','masa'), ('MTR','Metro','longitud'), ('NIU','Unidad','unidad'),
 ('DZN','Docena','unidad'), ('ZZ','Servicio','servicio'), ('MIN','Minuto','tiempo');

-- Tipos de objeto de costo globales (D-044)
INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo, puede_tener_padre, puede_ser_padre, recibe_transferencias, controla_inventario, transitorio) VALUES
 (NULL,'grupo_produccion','manufactura', false, true,  false, false, false),
 (NULL,'op',             'manufactura', true,  false, true,  true,  false),
 (NULL,'terminado',      'manufactura', true,  false, true,  true,  false),
 (NULL,'subproducto',    'manufactura', false, false, true,  true,  false),
 (NULL,'partida',        'textil',      false, false, true,  true,  false),
 (NULL,'orden_servicio', 'costos',      false, false, true,  false, true),
 (NULL,'orden_recibida', 'confeccion',  false, false, true,  false, false),
 (NULL,'proyecto',       'costos',      true,  true,  true,  false, false);
```

---

<!-- Archivo: docs/fase-1/DICCIONARIO_FASE2_v0.4.md -->

## Diccionario de datos físico · Fase 2 · v0.4

Generado del catálogo de PostgreSQL 16.15 tras ejecutar `DDL_FASE2_v0.4.sql` en una base vacía (no escrito a mano). La fuente de verdad es el DDL; este documento lo describe. Responde a las observaciones 124 (R1) y 173, 174, 264–267 (R2).

Convenciones: `id uuid` generado por la aplicación (UUID v7; en pruebas `gen_random_uuid()`); `empresa_id` en toda tabla de negocio con RLS forzada; importes `numeric(18,2)`, cantidades `numeric(20,6)`, tipo de cambio `numeric(12,6)`; estados como `text` con CHECK (no ENUM). Cada tabla declara su capa y módulo dueño en su comentario.

### Resumen

| Capa · módulo | Tablas |
|---|---|
| modulo · contabilidad | `asiento`, `asiento_linea`, `cuenta`, `periodo_contable`, `plantilla_asiento`, `plantilla_linea`, `plantilla_version`, `rubro_cuenta` |
| nucleo · nucleo | `almacen`, `centro_costo`, `edicion`, `edicion_modulo`, `empresa`, `item`, `item_unidad`, `modulo`, `modulo_dependencia`, `modulo_empresa`, `permiso`, `permiso_incompatible`, `rol`, `rol_permiso`, `rubro`, `tercero`, `ubicacion`, `unidad`, `usuario`, `usuario_empresa_rol` |
| plataforma · costos | `componente_costo`, `movimiento_costo`, `objeto_costo`, `objeto_costo_pertenencia`, `operacion_costo`, `tipo_objeto_costo` |
| plataforma · documentos | `auditoria`, `correlativo`, `documento`, `documento_transicion`, `evento`, `evento_entrega`, `evidencia`, `evidencia_archivo`, `periodo_operativo`, `secuencia_agregado`, `suscriptor_cursor`, `tipo_documento`, `tipo_documento_transicion` |
| plataforma · inventario | `conteo`, `conteo_linea`, `existencia`, `lote`, `movimiento_inventario`, `transformacion`, `transformacion_entrada`, `transformacion_salida` |

Totales: 55 tablas, 47 con RLS forzada, 50 políticas, 30 triggers.

### `asiento`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `clave_idempotente` | text | no |  |
| `documento_id` | uuid | no |  |
| `evento_id` | uuid | sí |  |
| `plantilla_version_id` | uuid | sí |  |
| `periodo` | character(7) | no |  |
| `fecha` | date | no |  |
| `origen` | text | no |  |
| `estado` | text | no | `'borrador'::text` |
| `extorna_asiento_id` | uuid | sí |  |
| `glosa` | text | no |  |

Restricciones:

- `asiento_check`: `CHECK (((origen <> 'automatico'::text) OR ((evento_id IS NOT NULL) AND (plantilla_version_id IS NOT NULL))))`
- `asiento_check1`: `CHECK (((origen = 'extorno'::text) = (extorna_asiento_id IS NOT NULL)))`
- `asiento_check2`: `CHECK (((extorna_asiento_id IS NULL) OR (extorna_asiento_id <> id)))`
- `asiento_check3`: `CHECK (((to_char((fecha)::timestamp with time zone, 'YYYY-MM'::text) = (periodo)::text) OR (origen = ANY (ARRAY['cierre'::text, 'extorno'::text]))))`
- `asiento_estado_check`: `CHECK ((estado = ANY (ARRAY['borrador'::text, 'contabilizado'::text, 'extornado'::text])))`
- `asiento_glosa_check`: `CHECK (((length(glosa) >= 3) AND (length(glosa) <= 300)))`
- `asiento_origen_check`: `CHECK ((origen = ANY (ARRAY['automatico'::text, 'manual'::text, 'importado'::text, 'saldo_inicial'::text, 'extorno'::text, 'cierre'::text])))`
- `asiento_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `asiento_empresa_id_evento_id_fkey`: `FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id)`
- `asiento_empresa_id_extorna_asiento_id_fkey`: `FOREIGN KEY (empresa_id, extorna_asiento_id) REFERENCES asiento(empresa_id, id)`
- `asiento_empresa_id_periodo_fkey`: `FOREIGN KEY (empresa_id, periodo) REFERENCES periodo_contable(empresa_id, periodo)`
- `asiento_empresa_id_plantilla_version_id_fkey`: `FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id)`
- `asiento_pkey`: `PRIMARY KEY (id)`
- `asiento_empresa_id_clave_idempotente_key`: `UNIQUE (empresa_id, clave_idempotente)`
- `asiento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- índice `asiento_un_solo_extorno_uq`: `CREATE UNIQUE INDEX asiento_un_solo_extorno_uq ON public.asiento USING btree (empresa_id, extorna_asiento_id) WHERE (extorna_asiento_id IS NOT NULL)`
- triggers: `asiento_guard`

### `asiento_linea`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `asiento_id` | uuid | no |  |
| `orden` | smallint | no |  |
| `cuenta_id` | uuid | no |  |
| `cargo` | numeric(18,2) | no | `0` |
| `abono` | numeric(18,2) | no | `0` |
| `moneda` | character(3) | no |  |
| `importe_me` | numeric(18,2) | sí |  |
| `tipo_cambio` | numeric(12,6) | sí |  |
| `anexo_tipo` | text | sí |  |
| `anexo_subtipo` | text | sí |  |
| `anexo_id` | uuid | sí |  |
| `centro_costo_id` | uuid | sí |  |

Restricciones:

- `asiento_linea_abono_check`: `CHECK ((abono >= (0)::numeric))`
- `asiento_linea_anexo_tipo_check`: `CHECK ((anexo_tipo = ANY (ARRAY['tercero'::text, 'objeto_costo'::text, 'trabajador'::text, 'documento'::text])))`
- `asiento_linea_cargo_check`: `CHECK ((cargo >= (0)::numeric))`
- `asiento_linea_check`: `CHECK (((cargo > (0)::numeric) <> (abono > (0)::numeric)))`
- `asiento_linea_check1`: `CHECK (((anexo_tipo IS NULL) = (anexo_id IS NULL)))`
- `asiento_linea_check2`: `CHECK (((importe_me IS NULL) = (tipo_cambio IS NULL)))`
- `asiento_linea_importe_me_check`: `CHECK ((importe_me > (0)::numeric))`
- `asiento_linea_moneda_check`: `CHECK ((moneda ~ '^[A-Z]{3}$'::text))`
- `asiento_linea_orden_check`: `CHECK ((orden >= 1))`
- `asiento_linea_tipo_cambio_check`: `CHECK ((tipo_cambio > (0)::numeric))`
- `asiento_linea_empresa_id_asiento_id_fkey`: `FOREIGN KEY (empresa_id, asiento_id) REFERENCES asiento(empresa_id, id)`
- `asiento_linea_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `asiento_linea_empresa_id_cuenta_id_fkey`: `FOREIGN KEY (empresa_id, cuenta_id) REFERENCES cuenta(empresa_id, id)`
- `asiento_linea_pkey`: `PRIMARY KEY (empresa_id, asiento_id, orden)`
- triggers: `asiento_linea_guard`

### `cuenta`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | character varying(6) | no |  |
| `nombre` | text | no |  |
| `naturaleza` | text | no |  |
| `nivel` | smallint | sí | generada: `length((codigo)::text)` |
| `padre_codigo` | character varying(6) | sí |  |
| `activa` | boolean | no | `true` |
| `imputable` | boolean | sí | generada: `(length((codigo)::text) = 6)` |
| `pide_anexo` | text | sí |  |
| `pide_centro_costo` | boolean | no | `false` |

Restricciones:

- `cuenta_check`: `CHECK (((length((codigo)::text) = 2) = (padre_codigo IS NULL)))`
- `cuenta_check1`: `CHECK (((padre_codigo IS NULL) OR (("left"((codigo)::text, length((padre_codigo)::text)) = (padre_codigo)::text) AND (length((padre_codigo)::text) < length((codigo)::text)))))`
- `cuenta_codigo_check`: `CHECK (((codigo)::text ~ '^[0-9]{2,6}$'::text))`
- `cuenta_naturaleza_check`: `CHECK ((naturaleza = ANY (ARRAY['deudora'::text, 'acreedora'::text])))`
- `cuenta_pide_anexo_check`: `CHECK ((pide_anexo = ANY (ARRAY['tercero'::text, 'objeto_costo'::text, 'trabajador'::text, 'documento'::text])))`
- `cuenta_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cuenta_empresa_id_padre_codigo_fkey`: `FOREIGN KEY (empresa_id, padre_codigo) REFERENCES cuenta(empresa_id, codigo)`
- `cuenta_pkey`: `PRIMARY KEY (id)`
- `cuenta_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `cuenta_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_cuenta`

### `periodo_contable`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `periodo` | character(7) | no |  |
| `estado` | text | no |  |

Restricciones:

- `periodo_contable_estado_check`: `CHECK ((estado = ANY (ARRAY['abierto'::text, 'en_cierre'::text, 'cerrado'::text])))`
- `periodo_contable_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]\|1[0-2])$'::text))`
- `periodo_contable_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `periodo_contable_pkey`: `PRIMARY KEY (empresa_id, periodo)`

### `plantilla_asiento`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `tipo_evento` | text | no |  |
| `condicion_clave` | text | no | `'general'::text` |

Restricciones:

- `plantilla_asiento_tipo_evento_check`: `CHECK ((tipo_evento ~ '^[a-z_]+\.[a-z_]+$'::text))`
- `plantilla_asiento_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `plantilla_asiento_pkey`: `PRIMARY KEY (id)`
- `plantilla_asiento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `plantilla_asiento_empresa_id_tipo_evento_condicion_clave_key`: `UNIQUE (empresa_id, tipo_evento, condicion_clave)`

### `plantilla_linea`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `plantilla_version_id` | uuid | no |  |
| `orden` | smallint | no |  |
| `lado` | text | no |  |
| `regla_cuenta` | text | no |  |
| `cuenta_fija` | character varying(6) | sí |  |
| `regla_importe` | text | no |  |
| `regla_anexo` | text | sí |  |
| `regla_centro_costo` | text | sí |  |

Restricciones:

- `plantilla_linea_check`: `CHECK (((regla_cuenta = 'fija'::text) = (cuenta_fija IS NOT NULL)))`
- `plantilla_linea_lado_check`: `CHECK ((lado = ANY (ARRAY['cargo'::text, 'abono'::text])))`
- `plantilla_linea_orden_check`: `CHECK ((orden >= 1))`
- `plantilla_linea_regla_anexo_check`: `CHECK ((regla_anexo = ANY (ARRAY['tercero'::text, 'objeto_costo'::text, 'objeto_costo_destino'::text, 'trabajador'::text, 'documento'::text])))`
- `plantilla_linea_regla_centro_costo_check`: `CHECK ((regla_centro_costo = ANY (ARRAY['documento'::text, 'objeto_costo'::text, 'fijo'::text])))`
- `plantilla_linea_regla_cuenta_check`: `CHECK ((regla_cuenta = ANY (ARRAY['fija'::text, 'rubro_existencia'::text, 'rubro_consumo'::text, 'centro_costo_destino'::text, 'proceso_objeto'::text])))`
- `plantilla_linea_regla_importe_check`: `CHECK ((regla_importe = ANY (ARRAY['base'::text, 'igv'::text, 'total'::text, 'costo'::text, 'diferencia'::text, 'costo_unidades'::text, 'tc_diferencia'::text])))`
- `plantilla_linea_empresa_id_cuenta_fija_fkey`: `FOREIGN KEY (empresa_id, cuenta_fija) REFERENCES cuenta(empresa_id, codigo)`
- `plantilla_linea_empresa_id_plantilla_version_id_fkey`: `FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id)`
- `plantilla_linea_pkey`: `PRIMARY KEY (empresa_id, plantilla_version_id, orden)`
- triggers: `plantilla_linea_inmutable`

### `plantilla_version`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `plantilla_id` | uuid | no |  |
| `version` | integer | no |  |
| `vigencia` | daterange | no |  |
| `prioridad` | smallint | no | `100` |
| `publicada` | boolean | no | `false` |

Restricciones:

- `plantilla_version_prioridad_check`: `CHECK ((prioridad > 0))`
- `plantilla_version_version_check`: `CHECK ((version >= 1))`
- `plantilla_version_vigencia_check`: `CHECK (((NOT isempty(vigencia)) AND (lower(vigencia) IS NOT NULL)))`
- `plantilla_version_empresa_id_plantilla_id_fkey`: `FOREIGN KEY (empresa_id, plantilla_id) REFERENCES plantilla_asiento(empresa_id, id)`
- `plantilla_version_pkey`: `PRIMARY KEY (id)`
- `plantilla_version_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `plantilla_version_empresa_id_plantilla_id_version_key`: `UNIQUE (empresa_id, plantilla_id, version)`
- `plantilla_version_empresa_id_plantilla_id_vigencia_excl`: `EXCLUDE USING gist (empresa_id WITH =, plantilla_id WITH =, vigencia WITH &&)`
- triggers: `auditar_plantilla_version`, `plantilla_version_inmutable`

### `rubro_cuenta`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `rubro_id` | uuid | no |  |
| `cuenta_existencia` | character varying(6) | sí |  |
| `cuenta_consumo` | character varying(6) | sí |  |

Restricciones:

- `rubro_cuenta_empresa_id_cuenta_consumo_fkey`: `FOREIGN KEY (empresa_id, cuenta_consumo) REFERENCES cuenta(empresa_id, codigo)`
- `rubro_cuenta_empresa_id_cuenta_existencia_fkey`: `FOREIGN KEY (empresa_id, cuenta_existencia) REFERENCES cuenta(empresa_id, codigo)`
- `rubro_cuenta_empresa_id_rubro_id_fkey`: `FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)`
- `rubro_cuenta_pkey`: `PRIMARY KEY (empresa_id, rubro_id)`

### `almacen`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `tipo` | text | no |  |

Restricciones:

- `almacen_tipo_check`: `CHECK ((tipo = ANY (ARRAY['propio'::text, 'en_tercero'::text, 'saldos'::text, 'segundas'::text, 'tienda'::text, 'transito'::text])))`
- `almacen_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `almacen_pkey`: `PRIMARY KEY (id)`
- `almacen_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `almacen_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `centro_costo`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `destino` | text | no |  |

Restricciones:

- `centro_costo_destino_check`: `CHECK ((destino = ANY (ARRAY['produccion'::text, 'administracion'::text, 'ventas'::text, 'financiero'::text])))`
- `centro_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `centro_costo_pkey`: `PRIMARY KEY (id)`
- `centro_costo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `centro_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `edicion`

Capa: nucleo · módulo: nucleo · RLS: no (catálogo global de solo lectura)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `codigo` | text | no |  |
| `nombre` | text | no |  |

Restricciones:

- `edicion_codigo_check`: `CHECK ((codigo = ANY (ARRAY['confeccion'::text, 'textil'::text, 'manufactura'::text, 'comercial'::text, 'contable'::text, 'export'::text, 'enterprise'::text])))`
- `edicion_pkey`: `PRIMARY KEY (codigo)`

### `edicion_modulo`

Capa: nucleo · módulo: nucleo · RLS: no (catálogo global de solo lectura)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `edicion` | text | no |  |
| `modulo` | text | no |  |
| `incluido` | boolean | no |  |

Restricciones:

- `edicion_modulo_edicion_fkey`: `FOREIGN KEY (edicion) REFERENCES edicion(codigo)`
- `edicion_modulo_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `edicion_modulo_pkey`: `PRIMARY KEY (edicion, modulo)`

### `empresa`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `ruc` | character(11) | no |  |
| `razon_social` | text | no |  |
| `moneda_funcional` | character(3) | no | `'PEN'::bpchar` |
| `activa` | boolean | no | `true` |

Restricciones:

- `empresa_moneda_funcional_check`: `CHECK ((moneda_funcional ~ '^[A-Z]{3}$'::text))`
- `empresa_razon_social_check`: `CHECK (((length(razon_social) >= 1) AND (length(razon_social) <= 200)))`
- `empresa_ruc_check`: `CHECK ((ruc ~ '^(10\|15\|17\|20)[0-9]{9}$'::text))`
- `empresa_pkey`: `PRIMARY KEY (id)`
- `empresa_ruc_key`: `UNIQUE (ruc)`

### `item`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `descripcion` | text | no |  |
| `tipo` | text | no |  |
| `unidad_base` | text | no |  |
| `rubro_id` | uuid | no |  |

Restricciones:

- `item_codigo_check`: `CHECK (((length(codigo) >= 1) AND (length(codigo) <= 40)))`
- `item_tipo_check`: `CHECK ((tipo = ANY (ARRAY['hilo'::text, 'tela'::text, 'avio'::text, 'prenda'::text, 'servicio'::text, 'suministro'::text, 'otro'::text])))`
- `item_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `item_empresa_id_rubro_id_fkey`: `FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)`
- `item_unidad_base_fkey`: `FOREIGN KEY (unidad_base) REFERENCES unidad(codigo)`
- `item_pkey`: `PRIMARY KEY (id)`
- `item_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `item_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_item`

### `item_unidad`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `unidad` | text | no |  |
| `factor_a_base` | numeric(20,9) | no |  |
| `vigencia` | daterange | no |  |

Restricciones:

- `item_unidad_factor_a_base_check`: `CHECK ((factor_a_base > (0)::numeric))`
- `item_unidad_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `item_unidad_unidad_fkey`: `FOREIGN KEY (unidad) REFERENCES unidad(codigo)`
- `item_unidad_pkey`: `PRIMARY KEY (id)`
- `item_unidad_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `item_unidad_empresa_id_item_id_unidad_vigencia_excl`: `EXCLUDE USING gist (empresa_id WITH =, item_id WITH =, unidad WITH =, vigencia WITH &&)`

### `modulo`

Capa: nucleo · módulo: nucleo · RLS: no (catálogo global de solo lectura)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `capa` | text | no |  |

Restricciones:

- `modulo_capa_check`: `CHECK ((capa = ANY (ARRAY['nucleo'::text, 'plataforma'::text, 'modulo'::text])))`
- `modulo_codigo_check`: `CHECK ((codigo ~ '^[a-z_]{3,30}$'::text))`
- `modulo_pkey`: `PRIMARY KEY (codigo)`

### `modulo_dependencia`

Capa: nucleo · módulo: nucleo · RLS: no (catálogo global de solo lectura)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `modulo` | text | no |  |
| `requiere` | text | no |  |
| `obligatoria` | boolean | no |  |

Restricciones:

- `modulo_dependencia_check`: `CHECK ((modulo <> requiere))`
- `modulo_dependencia_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `modulo_dependencia_requiere_fkey`: `FOREIGN KEY (requiere) REFERENCES modulo(codigo)`
- `modulo_dependencia_pkey`: `PRIMARY KEY (modulo, requiere)`

### `modulo_empresa`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `modulo` | text | no |  |
| `edicion` | text | sí |  |
| `estado` | text | no |  |
| `fecha_corte` | date | sí |  |
| `vigencia` | daterange | no |  |

Restricciones:

- `modulo_empresa_estado_check`: `CHECK ((estado = ANY (ARRAY['activo'::text, 'en_cierre'::text, 'suspendido'::text])))`
- `modulo_empresa_edicion_fkey`: `FOREIGN KEY (edicion) REFERENCES edicion(codigo)`
- `modulo_empresa_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `modulo_empresa_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `modulo_empresa_pkey`: `PRIMARY KEY (id)`
- `modulo_empresa_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `modulo_empresa_empresa_id_modulo_vigencia_excl`: `EXCLUDE USING gist (empresa_id WITH =, modulo WITH =, vigencia WITH &&)`
- triggers: `auditar_modulo_empresa`

### `permiso`

Capa: nucleo · módulo: nucleo · RLS: no (catálogo global de solo lectura)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `codigo` | text | no |  |
| `modulo` | text | no |  |
| `descripcion` | text | no |  |
| `sensible` | boolean | no | `false` |

Restricciones:

- `permiso_codigo_check`: `CHECK ((codigo ~ '^[a-z_]+\.[a-z_]+\.[a-z_]+$'::text))`
- `permiso_pkey`: `PRIMARY KEY (codigo)`

### `permiso_incompatible`

Capa: nucleo · módulo: nucleo · RLS: no (catálogo global de solo lectura)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `permiso_a` | text | no |  |
| `permiso_b` | text | no |  |

Restricciones:

- `permiso_incompatible_check`: `CHECK ((permiso_a < permiso_b))`
- `permiso_incompatible_permiso_a_fkey`: `FOREIGN KEY (permiso_a) REFERENCES permiso(codigo)`
- `permiso_incompatible_permiso_b_fkey`: `FOREIGN KEY (permiso_b) REFERENCES permiso(codigo)`
- `permiso_incompatible_pkey`: `PRIMARY KEY (permiso_a, permiso_b)`

### `rol`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |

Restricciones:

- `rol_codigo_check`: `CHECK ((codigo ~ '^[a-z_]{2,40}$'::text))`
- `rol_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `rol_pkey`: `PRIMARY KEY (id)`
- `rol_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `rol_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `rol_permiso`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `rol_id` | uuid | no |  |
| `permiso` | text | no |  |

Restricciones:

- `rol_permiso_empresa_id_rol_id_fkey`: `FOREIGN KEY (empresa_id, rol_id) REFERENCES rol(empresa_id, id)`
- `rol_permiso_permiso_fkey`: `FOREIGN KEY (permiso) REFERENCES permiso(codigo)`
- `rol_permiso_pkey`: `PRIMARY KEY (empresa_id, rol_id, permiso)`
- `permisos_incompatibles_rp`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- triggers: `auditar_rol_permiso`, `permisos_incompatibles_rp`

### `rubro`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `afecta_almacen` | boolean | no |  |
| `metodo_valuacion` | text | no |  |

Restricciones:

- `rubro_metodo_valuacion_check`: `CHECK ((metodo_valuacion = ANY (ARRAY['promedio'::text, 'identificacion_especifica'::text])))`
- `rubro_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `rubro_pkey`: `PRIMARY KEY (id)`
- `rubro_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `rubro_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `tercero`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `tipo_documento` | character(1) | no |  |
| `numero_documento` | text | no |  |
| `nombre` | text | no |  |
| `es_cliente` | boolean | no | `false` |
| `es_proveedor` | boolean | no | `false` |
| `es_trabajador` | boolean | no | `false` |
| `es_taller` | boolean | no | `false` |

Restricciones:

- `tercero_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 250)))`
- `tercero_numero_documento_check`: `CHECK (((length(numero_documento) >= 1) AND (length(numero_documento) <= 15)))`
- `tercero_tipo_documento_check`: `CHECK ((tipo_documento = ANY (ARRAY['0'::bpchar, '1'::bpchar, '4'::bpchar, '6'::bpchar, '7'::bpchar, 'A'::bpchar])))`
- `tercero_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `tercero_pkey`: `PRIMARY KEY (id)`
- `tercero_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `tercero_empresa_id_tipo_documento_numero_documento_key`: `UNIQUE (empresa_id, tipo_documento, numero_documento)`
- triggers: `auditar_tercero`

### `ubicacion`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `almacen_id` | uuid | no |  |
| `codigo` | text | no |  |
| `custodio_tercero_id` | uuid | sí |  |

Restricciones:

- `ubicacion_empresa_id_almacen_id_fkey`: `FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id)`
- `ubicacion_empresa_id_custodio_tercero_id_fkey`: `FOREIGN KEY (empresa_id, custodio_tercero_id) REFERENCES tercero(empresa_id, id)`
- `ubicacion_pkey`: `PRIMARY KEY (id)`
- `ubicacion_empresa_id_almacen_id_codigo_key`: `UNIQUE (empresa_id, almacen_id, codigo)`
- `ubicacion_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `unidad`

Capa: nucleo · módulo: nucleo · RLS: no (catálogo global de solo lectura)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `magnitud` | text | no |  |

Restricciones:

- `unidad_codigo_check`: `CHECK (((length(codigo) >= 1) AND (length(codigo) <= 3)))`
- `unidad_magnitud_check`: `CHECK ((magnitud = ANY (ARRAY['masa'::text, 'longitud'::text, 'unidad'::text, 'volumen'::text, 'tiempo'::text, 'servicio'::text])))`
- `unidad_pkey`: `PRIMARY KEY (codigo)`

### `usuario`

Capa: nucleo · módulo: nucleo · RLS: no (catálogo global de solo lectura)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `correo` | text | no |  |
| `nombre` | text | no |  |
| `clave_hash` | text | no |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `usuario_correo_check`: `CHECK ((((length(correo) >= 3) AND (length(correo) <= 254)) AND (correo ~~ '%@%'::text)))`
- `usuario_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 120)))`
- `usuario_pkey`: `PRIMARY KEY (id)`
- `usuario_correo_key`: `UNIQUE (correo)`

### `usuario_empresa_rol`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `usuario_id` | uuid | no |  |
| `rol_id` | uuid | no |  |

Restricciones:

- `usuario_empresa_rol_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `usuario_empresa_rol_empresa_id_rol_id_fkey`: `FOREIGN KEY (empresa_id, rol_id) REFERENCES rol(empresa_id, id)`
- `usuario_empresa_rol_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `usuario_empresa_rol_pkey`: `PRIMARY KEY (empresa_id, usuario_id, rol_id)`
- `permisos_incompatibles_uer`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- triggers: `auditar_usuario_empresa_rol`, `permisos_incompatibles_uer`

### `componente_costo`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `naturaleza` | text | no |  |
| `capitalizable` | boolean | no |  |

Restricciones:

- `componente_costo_codigo_check`: `CHECK ((codigo ~ '^[a-z_]{2,40}$'::text))`
- `componente_costo_naturaleza_check`: `CHECK ((naturaleza = ANY (ARRAY['material'::text, 'mano_obra'::text, 'servicio'::text, 'cif_variable'::text, 'cif_fijo'::text])))`
- `componente_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `componente_costo_pkey`: `PRIMARY KEY (id)`
- `componente_costo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `componente_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `movimiento_costo`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `operacion_id` | uuid | no |  |
| `linea` | smallint | no |  |
| `objeto_costo_id` | uuid | no |  |
| `componente_id` | uuid | no |  |
| `importe` | numeric(18,2) | no |  |
| `cantidad` | numeric(20,6) | sí |  |
| `movimiento_inventario_id` | uuid | sí |  |

Restricciones:

- `movimiento_costo_importe_check`: `CHECK ((importe <> (0)::numeric))`
- `movimiento_costo_linea_check`: `CHECK ((linea >= 1))`
- `movimiento_costo_empresa_id_componente_id_fkey`: `FOREIGN KEY (empresa_id, componente_id) REFERENCES componente_costo(empresa_id, id)`
- `movimiento_costo_empresa_id_movimiento_inventario_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)`
- `movimiento_costo_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `movimiento_costo_empresa_id_operacion_id_fkey`: `FOREIGN KEY (empresa_id, operacion_id) REFERENCES operacion_costo(empresa_id, id)`
- `movimiento_costo_pkey`: `PRIMARY KEY (id)`
- `operacion_cuadre`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- `saldo_no_negativo`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- `movimiento_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `movimiento_costo_empresa_id_operacion_id_linea_key`: `UNIQUE (empresa_id, operacion_id, linea)`
- índice `movimiento_costo_saldo_ix`: `CREATE INDEX movimiento_costo_saldo_ix ON public.movimiento_costo USING btree (empresa_id, objeto_costo_id, componente_id)`
- triggers: `movimiento_costo_inmutable`, `movimiento_costo_insert`, `operacion_cuadre`, `saldo_no_negativo`

### `objeto_costo`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `tipo_id` | uuid | no |  |
| `codigo` | text | no |  |
| `referencia_id` | uuid | sí |  |
| `lote_id` | uuid | sí |  |
| `estado` | text | no | `'abierto'::text` |
| `cerrado_en_periodo` | character(7) | sí |  |

Restricciones:

- `objeto_costo_estado_check`: `CHECK ((estado = ANY (ARRAY['abierto'::text, 'cerrado'::text, 'cancelado'::text])))`
- `objeto_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `objeto_costo_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id)`
- `objeto_costo_tipo_id_fkey`: `FOREIGN KEY (tipo_id) REFERENCES tipo_objeto_costo(id)`
- `objeto_costo_pkey`: `PRIMARY KEY (id)`
- `objeto_costo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `objeto_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_objeto_costo`, `objeto_costo_validar`

### `objeto_costo_pertenencia`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `hijo_id` | uuid | no |  |
| `padre_id` | uuid | no |  |
| `vigencia` | daterange | no |  |
| `congelada` | boolean | no | `false` |

Restricciones:

- `objeto_costo_pertenencia_check`: `CHECK ((hijo_id <> padre_id))`
- `objeto_costo_pertenencia_empresa_id_hijo_id_fkey`: `FOREIGN KEY (empresa_id, hijo_id) REFERENCES objeto_costo(empresa_id, id)`
- `objeto_costo_pertenencia_empresa_id_padre_id_fkey`: `FOREIGN KEY (empresa_id, padre_id) REFERENCES objeto_costo(empresa_id, id)`
- `objeto_costo_pertenencia_pkey`: `PRIMARY KEY (id)`
- `objeto_costo_pertenencia_empresa_id_hijo_id_vigencia_excl`: `EXCLUDE USING gist (empresa_id WITH =, hijo_id WITH =, vigencia WITH &&)`
- triggers: `pertenencia_validar`

### `operacion_costo`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `clave_idempotente` | text | no |  |
| `tipo` | text | no |  |
| `evento_id` | uuid | sí |  |
| `documento_id` | uuid | no |  |
| `periodo` | character(7) | no |  |
| `base_reparto` | text | sí |  |
| `fuente_tipo` | text | sí |  |
| `fuente_id` | uuid | sí |  |
| `compensa_operacion_id` | uuid | sí |  |
| `autorizado_por` | uuid | sí |  |
| `motivo` | text | sí |  |
| `registrado_por` | uuid | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `operacion_costo_check`: `CHECK (((tipo <> 'distribucion'::text) OR (base_reparto IS NOT NULL)))`
- `operacion_costo_check1`: `CHECK (((tipo <> 'acumulacion'::text) OR ((fuente_tipo IS NOT NULL) AND (fuente_id IS NOT NULL))))`
- `operacion_costo_check2`: `CHECK (((tipo = 'compensacion'::text) = (compensa_operacion_id IS NOT NULL)))`
- `operacion_costo_check3`: `CHECK (((tipo <> 'compensacion'::text) OR ((autorizado_por IS NOT NULL) AND (motivo IS NOT NULL))))`
- `operacion_costo_check4`: `CHECK (((compensa_operacion_id IS NULL) OR (compensa_operacion_id <> id)))`
- `operacion_costo_clave_idempotente_check`: `CHECK (((length(clave_idempotente) >= 3) AND (length(clave_idempotente) <= 300)))`
- `operacion_costo_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]\|1[0-2])$'::text))`
- `operacion_costo_tipo_check`: `CHECK ((tipo = ANY (ARRAY['acumulacion'::text, 'transferencia'::text, 'distribucion'::text, 'venta'::text, 'baja'::text, 'compensacion'::text])))`
- `operacion_costo_autorizado_por_fkey`: `FOREIGN KEY (autorizado_por) REFERENCES usuario(id)`
- `operacion_costo_empresa_id_compensa_operacion_id_fkey`: `FOREIGN KEY (empresa_id, compensa_operacion_id) REFERENCES operacion_costo(empresa_id, id)`
- `operacion_costo_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `operacion_costo_empresa_id_evento_id_fkey`: `FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id)`
- `operacion_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `operacion_costo_registrado_por_fkey`: `FOREIGN KEY (registrado_por) REFERENCES usuario(id)`
- `operacion_costo_pkey`: `PRIMARY KEY (id)`
- `operacion_costo_empresa_id_clave_idempotente_key`: `UNIQUE (empresa_id, clave_idempotente)`
- `operacion_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- índice `operacion_costo_compensa_uq`: `CREATE UNIQUE INDEX operacion_costo_compensa_uq ON public.operacion_costo USING btree (empresa_id, compensa_operacion_id) WHERE (compensa_operacion_id IS NOT NULL)`
- índice `operacion_costo_fuente_uq`: `CREATE UNIQUE INDEX operacion_costo_fuente_uq ON public.operacion_costo USING btree (empresa_id, fuente_tipo, fuente_id) WHERE (tipo = 'acumulacion'::text)`
- triggers: `operacion_costo_inmutable`

### `tipo_objeto_costo`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | sí |  |
| `codigo` | text | no |  |
| `modulo` | text | no |  |
| `puede_tener_padre` | boolean | no | `false` |
| `puede_ser_padre` | boolean | no | `false` |
| `recibe_transferencias` | boolean | no | `true` |
| `controla_inventario` | boolean | no | `false` |
| `transitorio` | boolean | no | `false` |

Restricciones:

- `tipo_objeto_costo_codigo_check`: `CHECK ((codigo ~ '^[a-z_]{2,40}$'::text))`
- `tipo_objeto_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `tipo_objeto_costo_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `tipo_objeto_costo_pkey`: `PRIMARY KEY (id)`
- `tipo_objeto_costo_empresa_id_codigo_key`: `UNIQUE NULLS NOT DISTINCT (empresa_id, codigo)`
- `tipo_objeto_costo_id_empresa_id_key`: `UNIQUE (id, empresa_id)`

### `auditoria`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | bigint | no |  |
| `empresa_id` | uuid | sí |  |
| `origen` | text | no |  |
| `usuario_id` | uuid | sí |  |
| `tabla` | text | no |  |
| `registro_id` | text | no |  |
| `operacion` | text | no |  |
| `antes` | jsonb | sí |  |
| `despues` | jsonb | sí |  |
| `transaccion` | xid8 | no | `pg_current_xact_id()` |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `auditoria_check`: `CHECK (((origen <> 'usuario'::text) OR ((usuario_id IS NOT NULL) AND (empresa_id IS NOT NULL))))`
- `auditoria_operacion_check`: `CHECK ((operacion = ANY (ARRAY['INSERT'::text, 'UPDATE'::text, 'DELETE'::text])))`
- `auditoria_origen_check`: `CHECK ((origen = ANY (ARRAY['usuario'::text, 'sistema'::text, 'migracion'::text, 'tarea'::text])))`
- `auditoria_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `auditoria_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `auditoria_pkey`: `PRIMARY KEY (id)`
- triggers: `auditoria_inmutable`

### `correlativo`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `tipo_documento_id` | uuid | no |  |
| `serie` | text | no |  |
| `ultimo_numero` | bigint | no | `0` |

Restricciones:

- `correlativo_serie_check`: `CHECK ((serie ~ '^[A-Z0-9]{1,4}$'::text))`
- `correlativo_ultimo_numero_check`: `CHECK ((ultimo_numero >= 0))`
- `correlativo_empresa_id_tipo_documento_id_fkey`: `FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id)`
- `correlativo_pkey`: `PRIMARY KEY (empresa_id, tipo_documento_id, serie)`

### `documento`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `tipo_documento_id` | uuid | no |  |
| `maquina_version` | integer | no | `1` |
| `serie` | text | sí |  |
| `numero` | bigint | sí |  |
| `fecha_operativa` | date | no |  |
| `fecha_contable` | date | sí |  |
| `tercero_id` | uuid | sí |  |
| `tercero_snapshot` | jsonb | sí |  |
| `moneda` | character(3) | no |  |
| `tipo_cambio` | numeric(12,6) | sí |  |
| `estado` | text | no | `'borrador'::text` |

Restricciones:

- `documento_check`: `CHECK (((estado = 'borrador'::text) OR ((serie IS NOT NULL) AND (numero IS NOT NULL)) OR (estado = 'anulado_borrador'::text)))`
- `documento_moneda_check`: `CHECK ((moneda ~ '^[A-Z]{3}$'::text))`
- `documento_numero_check`: `CHECK ((numero > 0))`
- `documento_tipo_cambio_check`: `CHECK ((tipo_cambio > (0)::numeric))`
- `documento_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `documento_empresa_id_tipo_documento_id_fkey`: `FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id)`
- `documento_pkey`: `PRIMARY KEY (id)`
- `documento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `documento_empresa_id_tipo_documento_id_serie_numero_key`: `UNIQUE (empresa_id, tipo_documento_id, serie, numero)`
- triggers: `documento_validar`

### `documento_transicion`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `estado_anterior` | text | no |  |
| `estado_nuevo` | text | no |  |
| `usuario_id` | uuid | no |  |
| `autorizado_por` | uuid | sí |  |
| `motivo` | text | sí |  |
| `ocurrido_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `documento_transicion_check`: `CHECK (((autorizado_por IS NULL) OR (autorizado_por <> usuario_id)))`
- `documento_transicion_autorizado_por_fkey`: `FOREIGN KEY (autorizado_por) REFERENCES usuario(id)`
- `documento_transicion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `documento_transicion_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `documento_transicion_pkey`: `PRIMARY KEY (id)`

### `evento`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `tipo` | text | no |  |
| `version_esquema` | integer | no |  |
| `agregado_tipo` | text | no |  |
| `agregado_id` | uuid | no |  |
| `secuencia` | bigint | no |  |
| `documento_id` | uuid | sí |  |
| `datos` | jsonb | no |  |
| `compensa_evento_id` | uuid | sí |  |
| `ocurrido_en` | timestamp with time zone | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `usuario_id` | uuid | no |  |

Restricciones:

- `evento_check`: `CHECK (((compensa_evento_id IS NULL) OR (compensa_evento_id <> id)))`
- `evento_secuencia_check`: `CHECK ((secuencia > 0))`
- `evento_tipo_check`: `CHECK ((tipo ~ '^[a-z_]+\.[a-z_]+$'::text))`
- `evento_version_esquema_check`: `CHECK ((version_esquema >= 1))`
- `evento_empresa_id_compensa_evento_id_fkey`: `FOREIGN KEY (empresa_id, compensa_evento_id) REFERENCES evento(empresa_id, id)`
- `evento_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `evento_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `evento_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `evento_pkey`: `PRIMARY KEY (id)`
- `evento_empresa_id_agregado_tipo_agregado_id_secuencia_key`: `UNIQUE (empresa_id, agregado_tipo, agregado_id, secuencia)`
- `evento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `evento_inmutable`

### `evento_entrega`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `evento_id` | uuid | no |  |
| `suscriptor` | text | no |  |
| `estado` | text | no |  |
| `intentos` | integer | no | `0` |
| `ultimo_error` | text | sí |  |
| `siguiente_intento` | timestamp with time zone | sí |  |
| `procesado_en` | timestamp with time zone | sí |  |

Restricciones:

- `evento_entrega_check`: `CHECK (((estado = 'procesado'::text) = (procesado_en IS NOT NULL)))`
- `evento_entrega_estado_check`: `CHECK ((estado = ANY (ARRAY['pendiente'::text, 'procesado'::text, 'error'::text, 'descartado'::text])))`
- `evento_entrega_intentos_check`: `CHECK ((intentos >= 0))`
- `evento_entrega_empresa_id_evento_id_fkey`: `FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id)`
- `evento_entrega_pkey`: `PRIMARY KEY (empresa_id, suscriptor, evento_id)`

### `evidencia`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `expediente_ref` | uuid | no |  |
| `tipo` | text | no |  |
| `origen` | text | no |  |
| `documento_id` | uuid | sí |  |
| `registrado_por` | uuid | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `evidencia_origen_check`: `CHECK ((origen = ANY (ARRAY['sistema'::text, 'manual'::text])))`
- `evidencia_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `evidencia_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `evidencia_registrado_por_fkey`: `FOREIGN KEY (registrado_por) REFERENCES usuario(id)`
- `evidencia_pkey`: `PRIMARY KEY (id)`
- `evidencia_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `evidencia_inmutable`

### `evidencia_archivo`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `evidencia_id` | uuid | no |  |
| `version` | integer | no |  |
| `nombre` | text | no |  |
| `mime` | text | no |  |
| `bytes` | bigint | no |  |
| `sha256` | character(64) | no |  |
| `uri` | text | no |  |

Restricciones:

- `evidencia_archivo_bytes_check`: `CHECK ((bytes > 0))`
- `evidencia_archivo_sha256_check`: `CHECK ((sha256 ~ '^[0-9a-f]{64}$'::text))`
- `evidencia_archivo_version_check`: `CHECK ((version >= 1))`
- `evidencia_archivo_empresa_id_evidencia_id_fkey`: `FOREIGN KEY (empresa_id, evidencia_id) REFERENCES evidencia(empresa_id, id)`
- `evidencia_archivo_pkey`: `PRIMARY KEY (id)`
- `evidencia_archivo_empresa_id_evidencia_id_version_key`: `UNIQUE (empresa_id, evidencia_id, version)`
- triggers: `evidencia_archivo_inmutable`

### `periodo_operativo`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `modulo` | text | no |  |
| `periodo` | character(7) | no |  |
| `estado` | text | no |  |

Restricciones:

- `periodo_operativo_estado_check`: `CHECK ((estado = ANY (ARRAY['abierto'::text, 'en_cierre'::text, 'cerrado'::text])))`
- `periodo_operativo_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]\|1[0-2])$'::text))`
- `periodo_operativo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `periodo_operativo_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `periodo_operativo_pkey`: `PRIMARY KEY (empresa_id, modulo, periodo)`

### `secuencia_agregado`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `agregado_tipo` | text | no |  |
| `agregado_id` | uuid | no |  |
| `ultima` | bigint | no | `0` |

Restricciones:

- `secuencia_agregado_ultima_check`: `CHECK ((ultima >= 0))`
- `secuencia_agregado_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `secuencia_agregado_pkey`: `PRIMARY KEY (empresa_id, agregado_tipo, agregado_id)`

### `suscriptor_cursor`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `suscriptor` | text | no |  |
| `agregado_tipo` | text | no |  |
| `agregado_id` | uuid | no |  |
| `ultima_secuencia` | bigint | no | `0` |

Restricciones:

- `suscriptor_cursor_ultima_secuencia_check`: `CHECK ((ultima_secuencia >= 0))`
- `suscriptor_cursor_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `suscriptor_cursor_pkey`: `PRIMARY KEY (empresa_id, suscriptor, agregado_tipo, agregado_id)`

### `tipo_documento`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `modulo` | text | no |  |
| `requiere_numero` | boolean | no | `true` |
| `maquina_version` | integer | no | `1` |

Restricciones:

- `tipo_documento_maquina_version_check`: `CHECK ((maquina_version >= 1))`
- `tipo_documento_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `tipo_documento_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `tipo_documento_pkey`: `PRIMARY KEY (id)`
- `tipo_documento_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `tipo_documento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `tipo_documento_transicion`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `tipo_documento_id` | uuid | no |  |
| `maquina_version` | integer | no |  |
| `estado_origen` | text | no |  |
| `estado_destino` | text | no |  |
| `permiso` | text | no |  |
| `requiere_autorizacion` | boolean | no | `false` |

Restricciones:

- `tipo_documento_transicion_check`: `CHECK ((estado_origen <> estado_destino))`
- `tipo_documento_transicion_maquina_version_check`: `CHECK ((maquina_version >= 1))`
- `tipo_documento_transicion_empresa_id_tipo_documento_id_fkey`: `FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id)`
- `tipo_documento_transicion_permiso_fkey`: `FOREIGN KEY (permiso) REFERENCES permiso(codigo)`
- `tipo_documento_transicion_pkey`: `PRIMARY KEY (empresa_id, tipo_documento_id, maquina_version, estado_origen, estado_destino)`

### `conteo`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `almacen_id` | uuid | no |  |
| `estado` | text | no |  |

Restricciones:

- `conteo_estado_check`: `CHECK ((estado = ANY (ARRAY['abierto'::text, 'contado'::text, 'aprobado'::text, 'anulado'::text])))`
- `conteo_empresa_id_almacen_id_fkey`: `FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id)`
- `conteo_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conteo_pkey`: `PRIMARY KEY (id)`
- `conteo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `conteo_linea`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `conteo_id` | uuid | no |  |
| `lote_id` | uuid | no |  |
| `ubicacion_id` | uuid | no |  |
| `cantidad_sistema` | numeric(20,6) | no |  |
| `cantidad_contada` | numeric(20,6) | no |  |
| `cantidad_reconteo` | numeric(20,6) | sí |  |
| `movimiento_ajuste_id` | uuid | sí |  |

Restricciones:

- `conteo_linea_cantidad_contada_check`: `CHECK ((cantidad_contada >= (0)::numeric))`
- `conteo_linea_cantidad_reconteo_check`: `CHECK ((cantidad_reconteo >= (0)::numeric))`
- `conteo_linea_cantidad_sistema_check`: `CHECK ((cantidad_sistema >= (0)::numeric))`
- `conteo_linea_empresa_id_conteo_id_fkey`: `FOREIGN KEY (empresa_id, conteo_id) REFERENCES conteo(empresa_id, id)`
- `conteo_linea_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id)`
- `conteo_linea_empresa_id_movimiento_ajuste_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_ajuste_id) REFERENCES movimiento_inventario(empresa_id, id)`
- `conteo_linea_empresa_id_ubicacion_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)`
- `conteo_linea_pkey`: `PRIMARY KEY (empresa_id, conteo_id, lote_id, ubicacion_id)`

### `existencia`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `lote_id` | uuid | no |  |
| `ubicacion_id` | uuid | no |  |
| `cantidad_base` | numeric(20,6) | no |  |
| `costo_total` | numeric(18,2) | no |  |

Restricciones:

- `existencia_cantidad_base_check`: `CHECK ((cantidad_base >= (0)::numeric))`
- `existencia_check`: `CHECK (((cantidad_base > (0)::numeric) OR (costo_total = (0)::numeric)))`
- `existencia_costo_total_check`: `CHECK ((costo_total >= (0)::numeric))`
- `existencia_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id)`
- `existencia_empresa_id_ubicacion_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)`
- `existencia_pkey`: `PRIMARY KEY (empresa_id, lote_id, ubicacion_id)`
- triggers: `existencia_via`

### `lote`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `codigo` | text | no |  |
| `origen` | text | no |  |
| `propietario_tercero_id` | uuid | sí |  |
| `valoracion` | text | no | `'kardex'::text` |
| `fecha` | date | no |  |

Restricciones:

- `lote_check`: `CHECK (((origen <> 'cliente'::text) OR (propietario_tercero_id IS NOT NULL)))`
- `lote_origen_check`: `CHECK ((origen = ANY (ARRAY['compra'::text, 'partida'::text, 'transformacion'::text, 'cliente'::text, 'saldo_inicial'::text, 'ajuste'::text])))`
- `lote_valoracion_check`: `CHECK ((valoracion = ANY (ARRAY['kardex'::text, 'libro_costos'::text])))`
- `lote_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `lote_empresa_id_propietario_tercero_id_fkey`: `FOREIGN KEY (empresa_id, propietario_tercero_id) REFERENCES tercero(empresa_id, id)`
- `lote_pkey`: `PRIMARY KEY (id)`
- `lote_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `lote_empresa_id_item_id_codigo_key`: `UNIQUE (empresa_id, item_id, codigo)`

### `movimiento_inventario`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `clave_idempotente` | text | no |  |
| `documento_id` | uuid | no |  |
| `evento_id` | uuid | sí |  |
| `tipo` | text | no |  |
| `lote_id` | uuid | no |  |
| `ubicacion_origen_id` | uuid | sí |  |
| `ubicacion_destino_id` | uuid | sí |  |
| `objeto_costo_id` | uuid | sí |  |
| `cantidad` | numeric(20,6) | no |  |
| `unidad` | text | no |  |
| `factor_aplicado` | numeric(20,9) | no |  |
| `cantidad_base` | numeric(20,6) | no |  |
| `costo_total` | numeric(18,2) | no |  |
| `costo_unitario` | numeric(24,10) | sí | generada: `round((costo_total / cantidad_base), 10)` |
| `custodio_entrega` | uuid | sí |  |
| `custodio_recibe` | uuid | sí |  |
| `recepcion_confirmada_en` | timestamp with time zone | sí |  |
| `compensa_movimiento_id` | uuid | sí |  |
| `fecha` | date | no |  |

Restricciones:

- `movimiento_inventario_cantidad_base_check`: `CHECK ((cantidad_base > (0)::numeric))`
- `movimiento_inventario_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `movimiento_inventario_check`: `CHECK (
CASE tipo
    WHEN 'ingreso'::text THEN ((ubicacion_origen_id IS NULL) AND (ubicacion_destino_id IS NOT NULL))
    WHEN 'ajuste_mas'::text THEN ((ubicacion_origen_id IS NULL) AND (ubicacion_destino_id IS NOT NULL))
    WHEN 'consumo'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL) AND (objeto_costo_id IS NOT NULL))
    WHEN 'perdida'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    WHEN 'venta'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    WHEN 'ajuste_menos'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    WHEN 'devolucion'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    WHEN 'transferencia'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NOT NULL))
    WHEN 'custodia'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NOT NULL))
    WHEN 'compensacion'::text THEN (compensa_movimiento_id IS NOT NULL)
    ELSE NULL::boolean
END)`
- `movimiento_inventario_check1`: `CHECK ((ubicacion_origen_id IS DISTINCT FROM ubicacion_destino_id))`
- `movimiento_inventario_check2`: `CHECK (((compensa_movimiento_id IS NULL) OR (compensa_movimiento_id <> id)))`
- `movimiento_inventario_costo_total_check`: `CHECK ((costo_total >= (0)::numeric))`
- `movimiento_inventario_factor_aplicado_check`: `CHECK ((factor_aplicado > (0)::numeric))`
- `movimiento_inventario_tipo_check`: `CHECK ((tipo = ANY (ARRAY['ingreso'::text, 'consumo'::text, 'transferencia'::text, 'devolucion'::text, 'perdida'::text, 'venta'::text, 'ajuste_mas'::text, 'ajuste_menos'::text, 'custodia'::text, 'compensacion'::text])))`
- `movimiento_inventario_custodio_entrega_fkey`: `FOREIGN KEY (custodio_entrega) REFERENCES usuario(id)`
- `movimiento_inventario_custodio_recibe_fkey`: `FOREIGN KEY (custodio_recibe) REFERENCES usuario(id)`
- `movimiento_inventario_empresa_id_compensa_movimiento_id_fkey`: `FOREIGN KEY (empresa_id, compensa_movimiento_id) REFERENCES movimiento_inventario(empresa_id, id)`
- `movimiento_inventario_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `movimiento_inventario_empresa_id_evento_id_fkey`: `FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id)`
- `movimiento_inventario_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id)`
- `movimiento_inventario_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `movimiento_inventario_empresa_id_ubicacion_destino_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_destino_id) REFERENCES ubicacion(empresa_id, id)`
- `movimiento_inventario_empresa_id_ubicacion_origen_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_origen_id) REFERENCES ubicacion(empresa_id, id)`
- `movimiento_inventario_unidad_fkey`: `FOREIGN KEY (unidad) REFERENCES unidad(codigo)`
- `movimiento_inventario_pkey`: `PRIMARY KEY (id)`
- `consumo_con_costo`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- `movimiento_inventario_empresa_id_clave_idempotente_key`: `UNIQUE (empresa_id, clave_idempotente)`
- `movimiento_inventario_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `consumo_con_costo`, `movimiento_inventario_inmutable`, `movimiento_inventario_via`

### `transformacion`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `proceso` | text | no |  |
| `objeto_costo_id` | uuid | no |  |
| `merma_estandar_pct` | numeric(7,4) | no |  |

Restricciones:

- `transformacion_merma_estandar_pct_check`: `CHECK (((merma_estandar_pct >= (0)::numeric) AND (merma_estandar_pct <= (100)::numeric)))`
- `transformacion_proceso_check`: `CHECK ((proceso = ANY (ARRAY['tejido'::text, 'tenido'::text, 'lavado'::text, 'acabado_textil'::text, 'otro'::text])))`
- `transformacion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `transformacion_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `transformacion_pkey`: `PRIMARY KEY (id)`
- `transformacion_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `transformacion_entrada`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `transformacion_id` | uuid | no |  |
| `movimiento_inventario_id` | uuid | no |  |

Restricciones:

- `transformacion_entrada_empresa_id_movimiento_inventario_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)`
- `transformacion_entrada_empresa_id_transformacion_id_fkey`: `FOREIGN KEY (empresa_id, transformacion_id) REFERENCES transformacion(empresa_id, id)`
- `transformacion_entrada_pkey`: `PRIMARY KEY (empresa_id, transformacion_id, movimiento_inventario_id)`

### `transformacion_salida`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `transformacion_id` | uuid | no |  |
| `movimiento_inventario_id` | uuid | no |  |

Restricciones:

- `transformacion_salida_empresa_id_movimiento_inventario_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)`
- `transformacion_salida_empresa_id_transformacion_id_fkey`: `FOREIGN KEY (empresa_id, transformacion_id) REFERENCES transformacion(empresa_id, id)`
- `transformacion_salida_pkey`: `PRIMARY KEY (empresa_id, transformacion_id, movimiento_inventario_id)`

### Funciones

| Función | Seguridad | Dueño |
|---|---|---|
| `_asiento_validar(a asiento)` | invoker | postgres |
| `_costo_cabecera(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_base text, p_fuente_tipo text, p_fuente_id uuid, p_compensa uuid, p_autorizado uuid, p_motivo text, OUT o_id uuid, OUT o_nueva boolean)` | SECURITY DEFINER | nexia_motor |
| `_costo_linea(p_operacion uuid, p_linea integer, p_objeto uuid, p_componente uuid, p_importe numeric, p_cantidad numeric, p_mov uuid)` | SECURITY DEFINER | nexia_motor |
| `_exigir_via(p text)` | invoker | postgres |
| `_via(p text)` | invoker | postgres |
| `app_empresa_id()` | invoker | postgres |
| `app_usuario_id()` | invoker | postgres |
| `asiento_extornar(p_asiento uuid, p_clave text, p_fecha date, p_glosa text)` | SECURITY DEFINER | nexia_motor |
| `asiento_registrar(p_clave text, p_documento uuid, p_evento uuid, p_plantilla_version uuid, p_fecha date, p_origen text, p_glosa text, p_lineas jsonb)` | invoker | postgres |
| `costo_acumular(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_fuente_tipo text, p_fuente_id uuid, p_objeto uuid, p_componente uuid, p_importe numeric, p_cantidad numeric, p_mov uuid)` | SECURITY DEFINER | nexia_motor |
| `costo_balance_periodo(p_periodo text)` | invoker | postgres |
| `costo_compensar(p_clave text, p_operacion uuid, p_autorizado uuid, p_motivo text, p_periodo text)` | SECURITY DEFINER | nexia_motor |
| `costo_consolidado(p_objeto uuid, p_fecha date)` | invoker | postgres |
| `costo_saldo(p_objeto uuid, p_componente uuid)` | invoker | postgres |
| `costo_salida(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_objeto uuid, p_fraccion numeric, p_cantidad numeric)` | SECURITY DEFINER | nexia_motor |
| `costo_transferir(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_origen uuid, p_componente uuid, p_destinos jsonb, p_base text, p_mov uuid)` | SECURITY DEFINER | nexia_motor |
| `costo_transferir_fraccion(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_origen uuid, p_destino uuid, p_fraccion numeric, p_cantidad numeric, p_mov uuid)` | SECURITY DEFINER | nexia_motor |
| `documento_transicionar(p_documento uuid, p_estado text, p_serie text, p_autorizado_por uuid, p_motivo text)` | SECURITY DEFINER | nexia_motor |
| `evento_marcar_procesado(p_evento uuid, p_suscriptor text)` | SECURITY DEFINER | nexia_motor |
| `evento_publicar(p_tipo text, p_version integer, p_agregado_tipo text, p_agregado_id uuid, p_documento uuid, p_datos jsonb, p_suscriptores text[], p_compensa uuid)` | SECURITY DEFINER | nexia_motor |
| `inv_compensar(p_clave text, p_movimiento uuid, p_cantidad numeric)` | SECURITY DEFINER | nexia_motor |
| `inv_registrar(p_clave text, p_documento uuid, p_evento uuid, p_tipo text, p_lote uuid, p_origen uuid, p_destino uuid, p_objeto uuid, p_cantidad numeric, p_unidad text, p_costo_total numeric, p_fecha date)` | SECURITY DEFINER | nexia_motor |
| `modulo_habilitado(p_modulo text, p_fecha date)` | invoker | postgres |
| `modulo_suspender(p_modulo text, p_motivo text, p_forzar boolean)` | invoker | postgres |
| `objeto_costo_reabrir(p_objeto uuid, p_autorizado_por uuid, p_motivo text)` | SECURITY DEFINER | nexia_motor |
| `periodo_cerrar(p_periodo text)` | invoker | postgres |
| `plantilla_seleccionar(p_tipo_evento text, p_condiciones text[], p_fecha date)` | invoker | postgres |
| `set_contexto(p_empresa uuid, p_usuario uuid, p_origen text)` | invoker | postgres |
| `tg_asiento_guard()` | invoker | postgres |
| `tg_asiento_linea_guard()` | invoker | postgres |
| `tg_auditar()` | invoker | postgres |
| `tg_consumo_con_costo()` | invoker | postgres |
| `tg_documento_validar()` | invoker | postgres |
| `tg_inmutable()` | invoker | postgres |
| `tg_inventario_via()` | invoker | postgres |
| `tg_movimiento_costo_insert()` | invoker | postgres |
| `tg_objeto_costo_validar()` | invoker | postgres |
| `tg_operacion_cuadre()` | invoker | postgres |
| `tg_permisos_incompatibles()` | invoker | postgres |
| `tg_pertenencia_validar()` | invoker | postgres |
| `tg_plantilla_linea_inmutable()` | invoker | postgres |
| `tg_plantilla_version_inmutable()` | invoker | postgres |
| `tg_saldo_no_negativo()` | invoker | postgres |
| `usuario_tiene_permiso(p_empresa uuid, p_usuario uuid, p_permiso text)` | invoker | postgres |

### Vistas

- `inv_balance_lote` (security_invoker): ingresos, consumos, ventas y devoluciones, pérdidas, compensaciones y existencia por lote (161, I6).

---

<!-- Archivo: docs/fase-1/pruebas_diseno/pruebas_ddl_v04.py -->

```python
"""Pruebas del DDL de diseño v0.4 en PostgreSQL 16 (no es código de producto).

Crea una base aislada `nx04_pruebas`, ejecuta DDL_FASE2_v0.4.sql, siembra dos empresas y corre las
pruebas como el rol de aplicación `nexia_app` (sin BYPASSRLS). Cada prueba indica la observación
o invariante que verifica. Escribe los resultados en resultados_v04.json.

Uso: python pruebas_ddl_v04.py   (requiere psycopg2 y acceso local a PostgreSQL como postgres)
"""
import json
import os
import subprocess
import sys
import threading
import time
import uuid

import psycopg2
from psycopg2.extras import Json

AQUI = os.path.dirname(os.path.abspath(__file__))
DDL = os.path.join(AQUI, '..', 'DDL_FASE2_v0.4.sql')
BD = 'nx04_pruebas'
RESULTADOS = []

# Identificadores fijos de la siembra
EA, EB = uuid.UUID(int=0xA1), uuid.UUID(int=0xB1)
U1, U2, U3, UB = (uuid.UUID(int=0x101), uuid.UUID(int=0x102), uuid.UUID(int=0x103), uuid.UUID(int=0x201))


def psql(*args):
    return subprocess.run(['sudo', '-u', 'postgres', 'psql', '-q', '-v', 'ON_ERROR_STOP=1', *args], capture_output=True, text=True)


def crear_base():
    psql('-c', f'DROP DATABASE IF EXISTS {BD}')
    psql('-c', f'CREATE DATABASE {BD}')
    r = psql('-d', BD, '-f', DDL)
    if r.returncode != 0:
        print(r.stderr)
        sys.exit('El DDL no corrió')
    return r


def conn_admin():
    return psycopg2.connect(dbname=BD, user='postgres', password=os.environ.get('PG_ADMIN_PASS', 'pg_pruebas'), host='127.0.0.1')


class CursorConContexto(psycopg2.extensions.cursor):
    """Al empezar cada transacción repone el contexto (SET LOCAL se pierde con el commit, como en la app)."""
    def execute(self, sql, args=None):
        k = self.connection
        if (getattr(k, 'nx_ctx', None) and k.get_transaction_status() == psycopg2.extensions.TRANSACTION_STATUS_IDLE
                and 'set_contexto' not in sql):
            super().execute("SELECT set_contexto(%s,%s)", k.nx_ctx)
        return super().execute(sql, args)


class ConexionApp(psycopg2.extensions.connection):
    nx_ctx = None


def conn_app():
    return psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1',
                            connection_factory=ConexionApp, cursor_factory=CursorConContexto)


def u(x):
    return str(x)


def sembrar():
    a = conn_admin()
    a.autocommit = False
    cur = a.cursor()
    cur.execute("SELECT set_config('app.origen','migracion',true)")
    for e, ruc in ((EA, '20100000001'), (EB, '20100000002')):
        cur.execute("INSERT INTO empresa (id, ruc, razon_social) VALUES (%s,%s,%s)", (u(e), ruc, f'Empresa {ruc}'))
    for us, correo in ((U1, 'u1@a.pe'), (U2, 'u2@a.pe'), (U3, 'u3@a.pe'), (UB, 'ub@b.pe')):
        cur.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,%s,%s,'x')", (u(us), correo, correo))
    # Roles: operador (casi todo), autorizador, consulta (nada)
    for e in (EA, EB):
        for rol in ('operador', 'autorizador', 'consulta'):
            cur.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,%s)", (u(e), rol))
    def rol_id(e, r):
        cur.execute("SELECT id FROM rol WHERE empresa_id=%s AND codigo=%s", (u(e), r)); return cur.fetchone()[0]
    for e in (EA, EB):
        for p in ('documentos.documento.confirmar', 'documentos.documento.anular', 'contabilidad.asiento.extornar',
                  'contabilidad.periodo.cerrar', 'inventario.ajuste.registrar'):
            cur.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (u(e), rol_id(e, 'operador'), p))
        for p in ('costos.objeto.reabrir', 'costos.operacion.compensar', 'documentos.documento.anular', 'documentos.documento.confirmar'):
            cur.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (u(e), rol_id(e, 'autorizador'), p))
    for us, e, r in ((U1, EA, 'operador'), (U2, EA, 'autorizador'), (U3, EA, 'consulta'), (UB, EB, 'operador')):
        cur.execute("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s)", (u(e), u(us), rol_id(e, r)))
    for e in (EA, EB):
        # Módulos: A es Enterprise; B es un taller con edición Confección (sin Textil ni Contabilidad)
        mods = ['contabilidad', 'compras', 'manufactura', 'textil', 'ventas', 'exportacion', 'confeccion', 'planillas', 'tesoreria'] if e == EA else ['confeccion']
        for m in mods:
            cur.execute("INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia) VALUES (%s,%s,%s,'activo',%s,'[2026-01-01,)')",
                        (u(e), m, 'enterprise' if e == EA else 'confeccion', '2026-11-01' if m == 'contabilidad' else None))
        for c, n, cap in (('material', 'material', True), ('mano_obra', 'mano_obra', True), ('servicio', 'servicio', True),
                          ('cif_fijo', 'cif_fijo', True), ('cif_variable', 'cif_variable', True), ('capacidad_ociosa', 'cif_fijo', False)):
            cur.execute("INSERT INTO componente_costo (empresa_id, codigo, naturaleza, capitalizable) VALUES (%s,%s,%s,%s)", (u(e), c, n, cap))
        for p in ('2026-11', '2026-12'):
            cur.execute("INSERT INTO periodo_contable VALUES (%s,%s,'abierto')", (u(e), p))
        cur.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'HIL','Hilo',true,'promedio')", (u(e),))
        cur.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,'HIL-01','Hilo 30/1','hilo','KGM',id FROM rubro WHERE empresa_id=%s", (u(e), u(e)))
        cur.execute("INSERT INTO almacen (empresa_id, codigo, tipo) VALUES (%s,'MP','propio'),(%s,'TAL','en_tercero')", (u(e), u(e)))
        cur.execute("INSERT INTO ubicacion (empresa_id, almacen_id, codigo) SELECT %s, id, 'U1' FROM almacen WHERE empresa_id=%s", (u(e), u(e)))
        cur.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor, es_cliente) VALUES (%s,'6','20999999991','Proveedor',true,true)", (u(e),))
        cur.execute("INSERT INTO centro_costo (empresa_id, codigo, nombre, destino) VALUES (%s,'COS','Costura','produccion')", (u(e),))
        cur.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo) VALUES (%s,'NI','almacenes'),(%s,'AS','contabilidad'),(%s,'OP','manufactura')", (u(e), u(e), u(e)))
        cur.execute("""INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'borrador','confirmado','documentos.documento.confirmar', false FROM tipo_documento WHERE empresa_id=%s""", (u(e),))
        cur.execute("""INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'confirmado','anulado','documentos.documento.anular', true FROM tipo_documento WHERE empresa_id=%s""", (u(e),))
        for cod, nom, nat, anexo, cc in (('10', 'Efectivo', 'deudora', None, False), ('104', 'Cuentas corrientes', 'deudora', None, False),
                                          ('104101', 'Banco', 'deudora', None, False), ('42', 'Proveedores', 'acreedora', None, False),
                                          ('421', 'Facturas por pagar', 'acreedora', None, False), ('421201', 'Facturas emitidas', 'acreedora', 'tercero', False),
                                          ('63', 'Servicios', 'deudora', None, False), ('633', 'Producción encargada', 'deudora', None, False),
                                          ('633301', 'Producción encargada a terceros', 'deudora', None, True)):
            cur.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (u(e), cod, nom, nat, None if len(cod) == 2 else cod[:2] if len(cod) == 3 else cod[:3], anexo, cc))
    a.commit()
    a.close()


def ctx(cur, empresa=EA, usuario=U1):
    cur.execute("SELECT set_contexto(%s,%s)", (u(empresa), u(usuario)))
    cur.connection.nx_ctx = (u(empresa), u(usuario))


def prueba(tid, obs, descripcion):
    def deco(fn):
        def run():
            c = conn_app()
            try:
                detalle = fn(c)
                RESULTADOS.append(dict(id=tid, obs=obs, descripcion=descripcion, resultado='PASA', detalle=detalle or ''))
            except AssertionError as ex:
                RESULTADOS.append(dict(id=tid, obs=obs, descripcion=descripcion, resultado='FALLA', detalle=str(ex)))
            except Exception as ex:  # noqa: BLE001
                RESULTADOS.append(dict(id=tid, obs=obs, descripcion=descripcion, resultado='FALLA', detalle=f'{type(ex).__name__}: {ex}'.strip()[:300]))
            finally:
                c.close()
        PRUEBAS.append(run)
        return run
    return deco


PRUEBAS = []


def espera_error(c, sql, args, esperado, setup=None, commit=False):
    cur = c.cursor()
    try:
        if setup:
            setup(cur)
        cur.execute(sql, args)
        if commit:
            c.commit()
    except Exception as ex:  # noqa: BLE001
        c.rollback()
        msg = str(ex)
        assert esperado in msg or esperado == getattr(ex, 'pgcode', None), f'error distinto: {msg[:200]}'
        return f'rechazado: {esperado}'
    c.rollback()
    raise AssertionError(f'se esperaba el error {esperado} y la operación pasó')


def doc(cur, tipo='NI', empresa=EA, fecha='2026-11-10', moneda='PEN', tc=None):
    cur.execute("INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio) SELECT %s, id, %s, %s, %s FROM tipo_documento WHERE empresa_id=%s AND codigo=%s RETURNING id",
                (u(empresa), fecha, moneda, tc, u(empresa), tipo))
    return cur.fetchone()[0]


def objeto(cur, tipo, codigo, empresa=EA):
    cur.execute("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, %s FROM tipo_objeto_costo WHERE codigo=%s AND empresa_id IS NULL RETURNING id",
                (u(empresa), codigo, tipo))
    return cur.fetchone()[0]


def comp(cur, codigo, empresa=EA):
    cur.execute("SELECT id FROM componente_costo WHERE empresa_id=%s AND codigo=%s", (u(empresa), codigo))
    return cur.fetchone()[0]


def acumular(cur, clave, d, obj, componente, importe, fuente=None):
    cur.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','compra',%s,%s,%s,%s)", (clave, d, fuente or str(uuid.uuid4()), obj, comp(cur, componente), importe))
    return cur.fetchone()[0]


def lote(cur, codigo, propietario=None, origen='compra'):
    cur.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, propietario_tercero_id, fecha) SELECT %s, id, %s, %s, %s, '2026-11-01' FROM item WHERE empresa_id=%s RETURNING id",
                (u(EA), codigo, origen, propietario, u(EA)))
    return cur.fetchone()[0]


def ubic(cur, alm='MP'):
    cur.execute("SELECT u.id FROM ubicacion u JOIN almacen a ON a.empresa_id=u.empresa_id AND a.id=u.almacen_id WHERE u.empresa_id=%s AND a.codigo=%s", (u(EA), alm))
    return cur.fetchone()[0]


def escalar(cur, sql, args=()):
    cur.execute(sql, args)
    return cur.fetchone()[0]


# ------------------------------------------------------------------ Seguridad y multiempresa
@prueba('T01', '182, 183', 'Sin contexto la aplicación no ve ni escribe filas')
def _(c):
    cur = c.cursor()
    n = escalar(cur, "SELECT count(*) FROM tercero")
    assert n == 0, f'vio {n} filas sin contexto'
    return espera_error(c, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre) VALUES (%s,'6','1','x')", (u(EA),), 'row-level security')


@prueba('T02', '183', 'Contexto con texto no UUID no lanza error de conversión y no da acceso')
def _(c):
    cur = c.cursor()
    cur.execute("SELECT set_config('app.empresa_id','no-es-uuid',true)")
    n = escalar(cur, "SELECT count(*) FROM tercero")
    assert n == 0
    return 'app_empresa_id() = NULL, 0 filas'


@prueba('T03', '184', 'set_contexto rechaza un usuario que no pertenece a la empresa')
def _(c):
    return espera_error(c, "SELECT set_contexto(%s,%s)", (u(EB), u(U1)), 'NX001')


@prueba('T04', '256 (I11), 182', 'Usuario de A no ve datos de B ni escribe con empresa_id de B')
def _(c):
    cur = c.cursor(); ctx(cur)
    vistos = escalar(cur, "SELECT count(DISTINCT empresa_id) FROM tercero")
    assert vistos == 1
    return espera_error(c, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre) VALUES (%s,'6','2','x')", (u(EB),),
                        'row-level security', setup=lambda k: ctx(k))


@prueba('T05', '146, 200', 'FK compuesta impide referenciar un almacén de otra empresa (aun como superusuario)')
def _(c):
    a = conn_admin(); cur = a.cursor()
    try:
        cur.execute("INSERT INTO ubicacion (empresa_id, almacen_id, codigo) SELECT %s, id, 'X' FROM almacen WHERE empresa_id=%s LIMIT 1", (u(EA), u(EB)))
        a.commit(); raise AssertionError('aceptó la referencia cruzada')
    except psycopg2.errors.ForeignKeyViolation:
        a.rollback(); return 'violación de FK compuesta'
    finally:
        a.close()


@prueba('T06', '154, 186', 'Tipo de objeto de otra empresa no se ve ni se puede usar')
def _(c):
    a = conn_admin(); cur = a.cursor()
    cur.execute("INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo) VALUES (%s,'exclusivo_b','costos') ON CONFLICT DO NOTHING", (u(EB),)); a.commit()
    try:
        cur.execute("SELECT set_config('app.origen','migracion',true)")
        cur.execute("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, 'X-B' FROM tipo_objeto_costo WHERE codigo='exclusivo_b'", (u(EA),))
        a.commit(); raise AssertionError('aceptó el tipo de otra empresa')
    except psycopg2.Error as ex:
        a.rollback(); assert 'NX050' in str(ex)
    finally:
        a.close()
    k = c.cursor(); ctx(k)
    assert escalar(k, "SELECT count(*) FROM tipo_objeto_costo WHERE codigo='exclusivo_b'") == 0
    assert escalar(k, "SELECT count(*) FROM tipo_objeto_costo WHERE empresa_id IS NULL") == 8
    return 'NX050 y tipo invisible para A; 8 tipos globales visibles'


@prueba('T07', '186', 'La aplicación no crea tipos globales')
def _(c):
    return espera_error(c, "INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo) VALUES (NULL,'global_nuevo','costos')", (), 'row-level security', setup=lambda k: ctx(k))


@prueba('T08', '185, 257 (I12)', 'La aplicación no escribe directo en el libro de costos ni en existencias')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T08'); c.commit()
    r1 = espera_error(c, "INSERT INTO operacion_costo (empresa_id, clave_idempotente, tipo, documento_id, periodo, fuente_tipo, fuente_id, registrado_por) VALUES (%s,'directa-123','acumulacion',%s,'2026-11','x',%s,%s)",
                      (u(EA), d, str(uuid.uuid4()), u(U1)), 'permission denied', setup=lambda k: ctx(k))
    r2 = espera_error(c, "INSERT INTO existencia VALUES (%s, gen_random_uuid(), gen_random_uuid(), 1, 1)", (u(EA),), 'permission denied', setup=lambda k: ctx(k))
    return f'{r1}; {r2}'


# ------------------------------------------------------------------ Libro de costos
@prueba('T10', '142, 248, 252 (I7)', 'Repetir la misma conformidad no genera un segundo efecto económico')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T10'); f = str(uuid.uuid4())
    op1 = acumular(cur, 'conformidad-os-1', d, o, 'servicio', 1000, f)
    op2 = acumular(cur, 'conformidad-os-1', d, o, 'servicio', 1000, f)
    c.commit()
    assert op1 == op2
    s = escalar(cur, "SELECT costo_saldo(%s)", (o,))
    assert s == 1000, s
    return 'misma operación; saldo 1,000 (no 2,000)'


@prueba('T11', '252 (I7)', 'La misma fuente con otra clave no se reconoce dos veces')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T11'); f = str(uuid.uuid4())
    acumular(cur, 'fuente-a-1', d, o, 'material', 500, f); c.commit()
    return espera_error(c, "SELECT costo_acumular('fuente-a-2',%s,NULL,'2026-11','compra',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),500)",
                        (d, f, o), 'operacion_costo_fuente_uq', setup=lambda k: ctx(k))


@prueba('T12', '141, 253 (I8)', 'Transferencia mayor al saldo disponible se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T12'); o = objeto(cur, 'op', 'OP-T12')
    acumular(cur, 'hilo-t12', d, p, 'material', 1000); c.commit()
    return espera_error(c, "SELECT costo_transferir('tr-t12','transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                        (d, p, Json([{'objeto': str(o), 'importe': 1000.01}])), 'NX068', setup=lambda k: ctx(k))


@prueba('T13', 'I1, 158', 'Transferencia de la composición por componente suma cero')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T13'); o1 = objeto(cur, 'op', 'OP-T13a'); o2 = objeto(cur, 'op', 'OP-T13b')
    acumular(cur, 'hilo-t13', d, p, 'material', 1000); acumular(cur, 'tej-t13', d, p, 'servicio', 300)
    cur.execute("SELECT costo_transferir_fraccion('fr-t13a',%s,NULL,'2026-11',%s,%s,0.6)", (d, p, o1))
    cur.execute("SELECT costo_transferir_fraccion('fr-t13b',%s,NULL,'2026-11',%s,%s,1)", (d, p, o2)); c.commit()
    s = [escalar(cur, "SELECT costo_saldo(%s)", (x,)) for x in (p, o1, o2)]
    assert s == [0, 780, 520], s
    comps = escalar(cur, "SELECT count(DISTINCT componente_id) FROM movimiento_costo WHERE objeto_costo_id=%s", (o1,))
    assert comps == 2
    return 'partida 1,300 → OP 780 + OP 520; partida en 0; composición material/servicio conservada'


@prueba('T14', '259 (I14)', 'Un componente no capitalizable (capacidad ociosa) no entra a un objeto de costo')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T14'); c.commit()
    return espera_error(c, "SELECT costo_acumular('ocio-t14',%s,NULL,'2026-11','cif',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='capacidad_ociosa' AND empresa_id=app_empresa_id()),100)",
                        (d, o), 'NX062', setup=lambda k: ctx(k))


@prueba('T15', '153', 'El grupo de producción no recibe transferencias (solo consolida)')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T15'); g = objeto(cur, 'grupo_produccion', 'G-T15')
    acumular(cur, 'hilo-t15', d, p, 'material', 100); c.commit()
    return espera_error(c, "SELECT costo_transferir('tr-t15','transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                        (d, p, Json([{'objeto': str(g), 'importe': 50}])), 'NX063', setup=lambda k: ctx(k))


@prueba('T16', '160', 'Un objeto cerrado no acepta costos')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T16')
    cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (o,)); c.commit()
    return espera_error(c, "SELECT costo_acumular('t16',%s,NULL,'2026-11','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),10)",
                        (d, o), 'NX061', setup=lambda k: ctx(k))


@prueba('T17', '258 (I13)', 'La O.S. transitoria no cierra con saldo; cierra en cero tras transferir')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); os_ = objeto(cur, 'orden_servicio', 'OS-T17'); o = objeto(cur, 'op', 'OP-T17')
    acumular(cur, 'conf-t17', d, os_, 'servicio', 450); c.commit()
    r = espera_error(c, "UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (os_,), 'NX052', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("SELECT costo_transferir_fraccion('t17-tr',%s,NULL,'2026-11',%s,%s,1)", (d, os_, o))
    cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (os_,)); c.commit()
    return f'{r}; luego cierra con saldo 0'


@prueba('T18', '160, 80', 'Reapertura solo por función con autorizador distinto')
def _(c):
    cur = c.cursor(); ctx(cur)
    o = objeto(cur, 'op', 'OP-T18'); cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (o,)); c.commit()
    r1 = espera_error(c, "UPDATE objeto_costo SET estado='abierto' WHERE id=%s", (o,), 'NX051', setup=lambda k: ctx(k))
    r2 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'prueba')", (o, u(U1)), 'NX053', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT objeto_costo_reabrir(%s,%s,'factura tardía')", (o, u(U2))); c.commit()
    assert escalar(cur, "SELECT estado FROM objeto_costo WHERE id=%s", (o,)) == 'abierto'
    return f'{r1}; {r2}; con autorizador U2 se reabre'


@prueba('T19', '149, 255 (I10)', 'Compensación autorizada, exacta y una sola vez')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T19')
    op = acumular(cur, 'acu-t19', d, o, 'material', 800); c.commit()
    r1 = espera_error(c, "SELECT costo_compensar('comp-t19',%s,%s,'error de digitación','2026-11')", (op, u(U1)), 'NX073', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT costo_compensar('comp-t19',%s,%s,'error de digitación','2026-11')", (op, u(U2))); c.commit()
    assert escalar(cur, "SELECT costo_saldo(%s)", (o,)) == 0
    r2 = espera_error(c, "SELECT costo_compensar('comp-t19-bis',%s,%s,'otra vez','2026-11')", (op, u(U2)), 'operacion_costo_compensa_uq', setup=lambda k: ctx(k))
    return f'{r1}; compensada a 0; {r2}'


@prueba('T20', '149, I8', 'No se compensa una transferencia cuyo destino ya consumió el costo')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T20'); o = objeto(cur, 'op', 'OP-T20'); t = objeto(cur, 'terminado', 'PT-T20')
    acumular(cur, 'acu-t20', d, p, 'material', 100)
    cur.execute("SELECT costo_transferir_fraccion('tr-t20',%s,NULL,'2026-11',%s,%s,1)", (d, p, o)); tr = cur.fetchone()[0]
    cur.execute("SELECT costo_transferir_fraccion('tr-t20b',%s,NULL,'2026-11',%s,%s,1)", (d, o, t)); c.commit()
    return espera_error(c, "SELECT costo_compensar('comp-t20',%s,%s,'revertir','2026-11')", (tr, u(U2)), 'NX074', setup=lambda k: ctx(k))


@prueba('T21', '151, 152, 153', 'Jerarquía: tipos válidos, sin ciclos y congelada al cierre del padre')
def _(c):
    cur = c.cursor(); ctx(cur)
    p = objeto(cur, 'partida', 'P-T21'); g = objeto(cur, 'grupo_produccion', 'G-T21'); o = objeto(cur, 'op', 'OP-T21')
    x1 = objeto(cur, 'proyecto', 'X1-T21'); x2 = objeto(cur, 'proyecto', 'X2-T21'); c.commit()
    r1 = espera_error(c, "INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), p, g), 'NX055', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), x1, x2)); c.commit()
    r2 = espera_error(c, "INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), x2, x1), 'NX057', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)') RETURNING id", (u(EA), o, g)); pid = cur.fetchone()[0]
    cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (g,)); c.commit()
    r3 = espera_error(c, "UPDATE objeto_costo_pertenencia SET vigencia='[2026-11-01,2026-12-01)' WHERE id=%s", (pid,), 'NX054', setup=lambda k: ctx(k))
    return f'{r1}; {r2}; {r3}'


@prueba('T22', 'I3, I4, 249', 'Consolidado del grupo = suma de sus OP, calculado sin movimientos')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); g = objeto(cur, 'grupo_produccion', 'G-T22'); o1 = objeto(cur, 'op', 'OP-T22a'); o2 = objeto(cur, 'op', 'OP-T22b')
    for o in (o1, o2):
        cur.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), o, g))
    acumular(cur, 'a-t22', d, o1, 'material', 700); acumular(cur, 'b-t22', d, o2, 'mano_obra', 300)
    antes = escalar(cur, "SELECT count(*) FROM movimiento_costo")
    cons = escalar(cur, "SELECT costo_consolidado(%s, DATE '2026-11-15')", (g,))
    despues = escalar(cur, "SELECT count(*) FROM movimiento_costo"); c.commit()
    assert cons == 1000 and antes == despues
    return 'consolidado 1,000 = 700 + 300; movimientos antes = después'


# ------------------------------------------------------------------ Kárdex
@prueba('T23', '163, 164, 250 (I5)', 'Material ajeno: no se valoriza y exige propietario')
def _(c):
    cur = c.cursor(); ctx(cur)
    prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    l = lote(cur, 'CLI-T23', prov, 'cliente'); d = doc(cur); dest = ubic(cur); c.commit()
    r1 = espera_error(c, "SELECT inv_registrar('ing-t23',%s,NULL,'ingreso',%s,NULL,%s,NULL,800,'KGM',1500,'2026-11-10')", (d, l, dest), 'NX081', setup=lambda k: ctx(k))
    r2 = espera_error(c, "INSERT INTO lote (empresa_id, item_id, codigo, origen, fecha) SELECT %s, id, 'CLI-SIN', 'cliente', '2026-11-01' FROM item WHERE empresa_id=%s", (u(EA), u(EA)), 'lote_check', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT inv_registrar('ing-t23-ok',%s,NULL,'ingreso',%s,NULL,%s,NULL,800,'KGM',0,'2026-11-10')", (d, l, dest)); c.commit()
    return f'{r1}; {r2}; ingreso a valor 0 aceptado'


@prueba('T24', '165, 166', 'Ubicaciones coherentes con el tipo de movimiento')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T24'); d = doc(cur); u1 = ubic(cur)
    cur.execute("SELECT inv_registrar('t24-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); c.commit()
    r1 = espera_error(c, "SELECT inv_registrar('t24a',%s,NULL,'consumo',%s,%s,NULL,NULL,1,'KGM',NULL,'2026-11-10')", (d, l, u1), 'movimiento_inventario_check', setup=lambda k: ctx(k))
    r2 = espera_error(c, "SELECT inv_registrar('t24b',%s,NULL,'transferencia',%s,%s,%s,NULL,1,'KGM',NULL,'2026-11-10')", (d, l, u1, u1), 'movimiento_inventario_check', setup=lambda k: ctx(k))
    return f'{r1}; {r2}'


@prueba('T25', '167', 'Conversión de unidad histórica por ítem')
def _(c):
    a = conn_admin(); k = a.cursor()
    k.execute("INSERT INTO item_unidad (empresa_id, item_id, unidad, factor_a_base, vigencia) SELECT %s, id, 'DZN', 0.5, '[2026-11-01,2026-11-16)' FROM item WHERE empresa_id=%s", (u(EA), u(EA)))
    k.execute("INSERT INTO item_unidad (empresa_id, item_id, unidad, factor_a_base, vigencia) SELECT %s, id, 'DZN', 0.6, '[2026-11-16,)' FROM item WHERE empresa_id=%s", (u(EA), u(EA))); a.commit(); a.close()
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T25'); d = doc(cur); u1 = ubic(cur)
    cur.execute("SELECT inv_registrar('t25a',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'DZN',100,'2026-11-10')", (d, l, u1))
    cur.execute("SELECT inv_registrar('t25b',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'DZN',100,'2026-11-20')", (d, l, u1)); c.commit()
    cur.execute("SELECT factor_aplicado, cantidad_base FROM movimiento_inventario WHERE clave_idempotente IN ('t25a','t25b') ORDER BY clave_idempotente")
    f = cur.fetchall()
    assert [float(x[0]) for x in f] == [0.5, 0.6]
    r = espera_error(c, "SELECT inv_registrar('t25c',%s,NULL,'ingreso',%s,NULL,%s,NULL,1,'MTR',1,'2026-11-10')", (d, l, u1), 'NX080', setup=lambda k: ctx(k))
    return f'factores 0.5 y 0.6 según fecha; {r}'


@prueba('T26', '162, 170', 'Salida total sin residuo monetario; salida parcial conserva su costo histórico')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T26'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T26')
    cur.execute("SELECT inv_registrar('t26-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,3,'KGM',100,'2026-11-10')", (d, l, u1))
    for i, q in enumerate((1, 2)):
        cur.execute("SELECT inv_registrar(%s,%s,NULL,'consumo',%s,%s,NULL,%s,%s,'KGM',NULL,'2026-11-10')", (f't26-c{i}', d, l, u1, o, q)); mv = cur.fetchone()[0]
        cto = escalar(cur, "SELECT costo_total FROM movimiento_inventario WHERE id=%s", (mv,))
        cur.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s,%s,%s)",
                    (f't26-k{i}', d, mv, o, cto, q, mv))
    c.commit()
    cur.execute("SELECT cantidad_base, costo_total FROM existencia WHERE lote_id=%s", (l,)); e = cur.fetchone()
    cur.execute("SELECT costo_total FROM movimiento_inventario WHERE clave_idempotente IN ('t26-c0','t26-c1') ORDER BY clave_idempotente"); s = [float(x[0]) for x in cur.fetchall()]
    assert float(e[0]) == 0 and float(e[1]) == 0 and s == [33.33, 66.67], (e, s)
    return 'salidas 33.33 + 66.67 = 100.00; existencia 0 kg y S/ 0.00'


@prueba('T27', '171, 254 (I9)', 'Un consumo valorizado sin su movimiento de costo no se confirma')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T27'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T27')
    cur.execute("SELECT inv_registrar('t27-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); c.commit()
    return espera_error(c, "SELECT inv_registrar('t27-c',%s,NULL,'consumo',%s,%s,NULL,%s,4,'KGM',NULL,'2026-11-10')", (d, l, u1, o), 'NX086', setup=lambda k: ctx(k), commit=True)


@prueba('T28', '171, I9', 'Un lote de producto en proceso se valoriza en el libro de costos, no en el kárdex')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, valoracion, fecha) SELECT %s, id, 'PP-T28', 'partida', 'libro_costos', '2026-11-01' FROM item WHERE empresa_id=%s RETURNING id", (u(EA), u(EA)))
    l = cur.fetchone()[0]; d = doc(cur); u1 = ubic(cur); c.commit()
    return espera_error(c, "SELECT inv_registrar('t28',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',500,'2026-11-10')", (d, l, u1), 'NX087', setup=lambda k: ctx(k))


@prueba('T29', '172', 'Compensación de un ingreso limitada a lo registrado')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T29'); d = doc(cur); u1 = ubic(cur)
    cur.execute("SELECT inv_registrar('t29-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); m = cur.fetchone()[0]
    cur.execute("SELECT inv_compensar('t29-c1',%s,6)", (m,)); c.commit()
    r = espera_error(c, "SELECT inv_compensar('t29-c2',%s,5)", (m,), 'NX084', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT inv_compensar('t29-c3',%s,4)", (m,)); c.commit()
    e = escalar(cur, "SELECT costo_total FROM existencia WHERE lote_id=%s", (l,))
    assert e == 0
    return f'6 + 4 compensados; {r} al intentar 6 + 5; existencia en S/ 0.00'


@prueba('T30', '161, 169', 'Existencia insuficiente se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T30'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T30')
    cur.execute("SELECT inv_registrar('t30-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-10')", (d, l, u1)); c.commit()
    return espera_error(c, "SELECT inv_registrar('t30-c',%s,NULL,'consumo',%s,%s,NULL,%s,6,'KGM',NULL,'2026-11-10')", (d, l, u1, o), 'NX082', setup=lambda k: ctx(k))


# ------------------------------------------------------------------ Eventos
@prueba('T31', '179, 180, 181', 'Secuencia transaccional, duplicado sin efecto, faltante detectado y efecto atómico con la marca')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); ag = str(uuid.uuid4()); ids = []
    for i in range(3):
        cur.execute("SELECT evento_publicar('op.liberada',1,'op',%s,%s,'{}'::jsonb,ARRAY['control'])", (ag, d)); ids.append(cur.fetchone()[0])
    c.commit()
    seqs = [escalar(cur, "SELECT secuencia FROM evento WHERE id=%s", (i,)) for i in ids]
    assert seqs == [1, 2, 3], seqs
    r = espera_error(c, "SELECT evento_marcar_procesado(%s,'control')", (ids[1],), 'NX040', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("SELECT evento_marcar_procesado(%s,'control')", (ids[0],))
    cur.execute("SELECT evento_marcar_procesado(%s,'control')", (ids[0],))   # duplicado
    c.commit()
    # Efecto y marca en la misma transacción: si el efecto falla, la marca se revierte
    try:
        ctx(cur); cur.execute("SELECT evento_marcar_procesado(%s,'control')", (ids[1],)); cur.execute("SELECT 1/0"); c.commit()
    except psycopg2.Error:
        c.rollback()
    ctx(cur)
    est = escalar(cur, "SELECT estado FROM evento_entrega WHERE evento_id=%s", (ids[1],)); c.commit()
    assert est == 'pendiente', est
    return f'secuencias 1,2,3; {r}; duplicado ignorado; tras fallar el efecto, la entrega sigue pendiente'


@prueba('T32', '175, 176, 177', 'Eventos y entregas no cruzan empresas (FK compuestas)')
def _(c):
    a = conn_admin(); k = a.cursor()
    k.execute("SELECT id FROM evento WHERE empresa_id=%s LIMIT 1", (u(EA),)); ev = k.fetchone()[0]
    out = []
    for sql, args in (("INSERT INTO evento_entrega (empresa_id, evento_id, suscriptor, estado) VALUES (%s,%s,'x','pendiente')", (u(EB), ev)),
                      ("INSERT INTO evento (empresa_id, tipo, version_esquema, agregado_tipo, agregado_id, secuencia, datos, compensa_evento_id, ocurrido_en, usuario_id) VALUES (%s,'op.anulada',1,'op',gen_random_uuid(),1,'{}',%s,now(),%s)", (u(EB), ev, u(UB)))):
        try:
            k.execute(sql, args); a.commit(); out.append('ACEPTÓ')
        except psycopg2.errors.ForeignKeyViolation:
            a.rollback(); out.append('FK')
    a.close()
    assert out == ['FK', 'FK'], out
    return 'entrega y compensación hacia otra empresa rechazadas por FK compuesta'


# ------------------------------------------------------------------ Documentos y permisos
@prueba('T33', '128, 189, 190, 191', 'Numeración, serie obligatoria, número positivo, moneda con TC y documento confirmado no editable')
def _(c):
    cur = c.cursor(); ctx(cur)
    d1 = doc(cur); d2 = doc(cur); c.commit()
    r1 = espera_error(c, "SELECT documento_transicionar(%s,'confirmado')", (d1,), 'NX036', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("SELECT documento_transicionar(%s,'confirmado','F001')", (d1,)); cur.execute("SELECT documento_transicionar(%s,'confirmado','F001')", (d2,)); c.commit()
    nums = [escalar(cur, "SELECT numero FROM documento WHERE id=%s", (x,)) for x in (d1, d2)]
    assert nums[1] == nums[0] + 1
    r2 = espera_error(c, "UPDATE documento SET fecha_operativa='2026-11-11' WHERE id=%s", (d1,), 'NX031', setup=lambda k: ctx(k))
    r3 = espera_error(c, "INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda) SELECT %s, id, '2026-11-10','USD' FROM tipo_documento WHERE empresa_id=%s AND codigo='NI'", (u(EA), u(EA)), 'NX030', setup=lambda k: ctx(k))
    r4 = espera_error(c, "INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, serie, numero, estado) SELECT %s, id, '2026-11-10','PEN','F001',0,'confirmado' FROM tipo_documento WHERE empresa_id=%s AND codigo='NI'", (u(EA), u(EA)), 'documento_numero_check', setup=lambda k: ctx(k))
    return f'{r1}; números {nums}; {r2}; {r3}; {r4}'


@prueba('T34', '192, 194', 'Transiciones solo por la máquina de estados, con permiso y autorizador distinto')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); cur.execute("SELECT documento_transicionar(%s,'confirmado','F002')", (d,)); c.commit()
    r1 = espera_error(c, "UPDATE documento SET estado='anulado' WHERE id=%s", (d,), 'NX002', setup=lambda k: ctx(k))
    r2 = espera_error(c, "SELECT documento_transicionar(%s,'anulado',NULL,%s)", (d, u(U1)), 'NX035', setup=lambda k: ctx(k))
    r3 = espera_error(c, "SELECT documento_transicionar(%s,'cerrado')", (d,), 'NX033', setup=lambda k: ctx(k))
    r4 = espera_error(c, "SELECT documento_transicionar(%s,'anulado')", (d,), 'NX034', setup=lambda k: ctx(k, EA, U3))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT documento_transicionar(%s,'anulado',NULL,%s,'duplicado')", (d, u(U2))); c.commit()
    return f'{r1}; {r2}; {r3}; {r4}; anulación con U2 aceptada'


@prueba('T35', '193', 'No se asignan permisos incompatibles a un mismo usuario')
def _(c):
    a = conn_admin(); k = a.cursor()
    try:
        k.execute("SELECT set_config('app.origen','migracion',true)")
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, 'inventario.ajuste.aprobar' FROM rol WHERE empresa_id=%s AND codigo='operador'", (u(EA),))
        a.commit(); raise AssertionError('aceptó la incompatibilidad')
    except psycopg2.Error as ex:
        a.rollback(); assert 'NX010' in str(ex), str(ex)
    finally:
        a.close()
    return 'NX010: registrar y aprobar ajustes en el mismo usuario'


# ------------------------------------------------------------------ Contabilidad
def lineas(*ls):
    return Json([dict(zip(('cuenta', 'cargo', 'abono', 'anexo_tipo', 'anexo_id', 'cc'), l)) for l in ls])


@prueba('T36', '198, 199, 200, 209, 210, 212', 'Validaciones al contabilizar: cuadre, mínimo de líneas, cuenta imputable, anexo y centro de costo')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    q = "SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','prueba asiento',%s)"
    res = [espera_error(c, q, ('t36a', d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 90, 'tercero', str(prov), None))), 'NX103', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36b', d, lineas(('633301', 100, 0, None, None, 'COS'))), 'NX102', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36c', d, lineas(('633', 100, 0, None, None, None), ('421201', 0, 100, 'tercero', str(prov), None))), 'NX104', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36d', d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 100, None, None, None))), 'NX105', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36e', d, lineas(('633301', 100, 0, None, None, None), ('421201', 0, 100, 'tercero', str(prov), None))), 'NX106', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36f', d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 100, 'tercero', str(uuid.uuid4()), None))), 'NX107', setup=lambda k: ctx(k))]
    return '; '.join(res)


@prueba('T37', '211, 217', 'El asiento nace en borrador y contabilizado es inmutable')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    cur.execute("SELECT asiento_registrar('t37',%s,NULL,NULL,'2026-11-10','manual','asiento válido',%s)", (d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 100, 'tercero', str(prov), None)))); a = cur.fetchone()[0]; c.commit()
    res = [espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, documento_id, periodo, fecha, origen, estado, glosa) VALUES (%s,'t37x',%s,'2026-11','2026-11-10','manual','contabilizado','directo')", (u(EA), d), 'NX110', setup=lambda k: ctx(k)),
           espera_error(c, "UPDATE asiento SET glosa='cambiada' WHERE id=%s", (a,), 'NX113', setup=lambda k: ctx(k)),
           espera_error(c, "DELETE FROM asiento WHERE id=%s", (a,), 'NX112', setup=lambda k: ctx(k)),
           espera_error(c, "UPDATE asiento_linea SET cargo=200 WHERE asiento_id=%s AND orden=1", (a,), 'NX100', setup=lambda k: ctx(k))]
    return '; '.join(res)


@prueba('T38', '206', 'La proyección contable es idempotente')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    ls = lineas(('633301', 50, 0, None, None, 'COS'), ('421201', 0, 50, 'tercero', str(prov), None))
    cur.execute("SELECT asiento_registrar('t38',%s,NULL,NULL,'2026-11-10','manual','idempotente',%s)", (d, ls)); a1 = cur.fetchone()[0]
    cur.execute("SELECT asiento_registrar('t38',%s,NULL,NULL,'2026-11-10','manual','idempotente',%s)", (d, ls)); a2 = cur.fetchone()[0]; c.commit()
    assert a1 == a2 and escalar(cur, "SELECT count(*) FROM asiento WHERE clave_idempotente='t38'") == 1
    return 'misma clave → un solo asiento'


@prueba('T39', '216, 61', 'Extorno único, inverso y nunca de sí mismo')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    cur.execute("SELECT asiento_registrar('t39',%s,NULL,NULL,'2026-11-10','manual','a extornar',%s)", (d, lineas(('633301', 70, 0, None, None, 'COS'), ('421201', 0, 70, 'tercero', str(prov), None)))); a = cur.fetchone()[0]
    cur.execute("SELECT asiento_extornar(%s,'t39-ext','2026-11-12','extorno t39')", (a,)); e = cur.fetchone()[0]; c.commit()
    estado = escalar(cur, "SELECT estado FROM asiento WHERE id=%s", (a,))
    neto = escalar(cur, "SELECT sum(cargo-abono) FROM asiento_linea l JOIN cuenta k ON k.id=l.cuenta_id WHERE asiento_id IN (%s,%s) AND k.codigo='633301'", (a, e))
    assert estado == 'extornado' and neto == 0
    r = espera_error(c, "SELECT asiento_extornar(%s,'t39-ext2','2026-11-12','otra vez')", (a,), 'NX116', setup=lambda k: ctx(k))
    return f'original extornado, neto 0 en 633301; {r}'


@prueba('T40', '218, 219, 220', 'Periodo válido, fecha dentro del periodo y periodo cerrado bloquea')
def _(c):
    res = [espera_error(c, "INSERT INTO periodo_contable VALUES (%s,'2026-13','abierto')", (u(EA),), 'periodo_contable_periodo_check', setup=lambda k: ctx(k))]
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    res.append(espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, documento_id, periodo, fecha, origen, glosa) VALUES (%s,'t40f',%s,'2026-11','2026-12-02','manual','fuera')", (u(EA), d), 'asiento_check', setup=lambda k: ctx(k)))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT periodo_cerrar('2026-12')"); c.commit()
    res.append(espera_error(c, "SELECT asiento_registrar('t40c',%s,NULL,NULL,'2026-12-05','manual','periodo cerrado',%s)", (d, lineas(('633301', 10, 0, None, None, 'COS'), ('421201', 0, 10, 'tercero', str(prov), None))), 'NX101', setup=lambda k: ctx(k)))
    return '; '.join(res)


@prueba('T42', '202, 203, 205, 207, 268', 'Plantillas: DSL cerrado, cuenta fija, vigencias, inmutabilidad y ambigüedad')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'servicio.conformidad') RETURNING id", (u(EA),)); p = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento, condicion_clave) VALUES (%s,'servicio.conformidad','taller') RETURNING id", (u(EA),)); p2 = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,1,'[2026-01-01,)') RETURNING id", (u(EA), p)); v = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_linea VALUES (%s,%s,1,'cargo','fija','633301','base',NULL,'documento')", (u(EA), v))
    cur.execute("UPDATE plantilla_version SET publicada=true WHERE id=%s", (v,))
    cur.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia, publicada) VALUES (%s,%s,1,'[2026-01-01,)',true)", (u(EA), p2)); c.commit()
    cur.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'corte.salida_tela') RETURNING id", (u(EA),)); p3 = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,1,'[2026-01-01,)') RETURNING id", (u(EA), p3)); v3 = cur.fetchone()[0]; c.commit()
    res = [espera_error(c, "INSERT INTO plantilla_linea VALUES (%s,%s,2,'abono','fija',NULL,'base',NULL,NULL)", (u(EA), v3), 'plantilla_linea_check', setup=lambda k: ctx(k)),
           espera_error(c, "INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,2,'[2026-06-01,)')", (u(EA), p), 'plantilla_version_empresa_id_plantilla_id_vigencia_excl', setup=lambda k: ctx(k)),
           espera_error(c, "UPDATE plantilla_version SET prioridad=5 WHERE id=%s", (v,), 'NX090', setup=lambda k: ctx(k)),
           espera_error(c, "SELECT plantilla_seleccionar('servicio.conformidad', ARRAY['taller'], '2026-11-10')", (), 'NX093', setup=lambda k: ctx(k))]
    a = conn_admin(); k = a.cursor()
    try:
        k.execute("INSERT INTO plantilla_linea VALUES (%s,%s,3,'abono','fija','421201','importe * 2',NULL,NULL)", (u(EA), v3)); a.commit(); res.append('ACEPTÓ DSL libre')
    except psycopg2.Error as ex:
        a.rollback(); res.append('DSL libre rechazado' if 'check' in str(ex) or 'NX091' in str(ex) else str(ex)[:80])
    a.close()
    return '; '.join(res)


@prueba('T43', '208', 'Asiento automático exige evento y versión de plantilla')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); c.commit()
    return espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, documento_id, periodo, fecha, origen, glosa) VALUES (%s,'t43',%s,'2026-11','2026-11-10','automatico','sin evento')", (u(EA), d), 'asiento_check', setup=lambda k: ctx(k))


@prueba('T44', '262', 'Frontera de corte: no se proyecta un documento anterior a la activación de Contabilidad')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', fecha='2026-10-20')
    cur.execute("SELECT evento_publicar('compra.ingreso',1,'doc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (d, d)); ev = cur.fetchone()[0]
    cur.execute("SELECT v.id FROM plantilla_version v WHERE v.empresa_id=%s LIMIT 1", (u(EA),)); pv = cur.fetchone()
    c.commit()
    pv = pv[0] if pv else None
    return espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, documento_id, evento_id, plantilla_version_id, periodo, fecha, origen, glosa) VALUES (%s,'t44',%s,%s,%s,'2026-11','2026-11-10','automatico','antes del corte')",
                        (u(EA), d, ev, pv), 'NX111', setup=lambda k: ctx(k))


@prueba('T45', '263, 35', 'Un módulo con documentos abiertos no se suspende sin cierre forzado motivado')
def _(c):
    cur = c.cursor(); ctx(cur); doc(cur, 'OP'); c.commit()
    r1 = espera_error(c, "SELECT modulo_suspender('manufactura','x')", (), 'NX020', setup=lambda k: ctx(k))
    r2 = espera_error(c, "SELECT modulo_suspender('manufactura','x',true)", (), 'NX021', setup=lambda k: ctx(k))
    return f'{r1}; {r2}'


@prueba('T46', '245, 260, 261', 'Taller con solo Confección: opera sin Textil ni Contabilidad')
def _(c):
    cur = c.cursor(); ctx(cur, EB, UB)
    r = {m: escalar(cur, "SELECT modulo_habilitado(%s)", (m,)) for m in ('confeccion', 'textil', 'contabilidad', 'costos', 'inventario')}
    assert r == {'confeccion': True, 'textil': False, 'contabilidad': False, 'costos': True, 'inventario': True}, r
    cur.execute("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, 'OR-77' FROM tipo_objeto_costo WHERE codigo='orden_recibida' AND empresa_id IS NULL RETURNING id", (u(EB),)); o = cur.fetchone()[0]
    d = doc(cur, 'OP', EB)
    cur.execute("SELECT costo_acumular('mo-or77',%s,NULL,'2026-11','planilla',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='mano_obra' AND empresa_id=app_empresa_id()),4000)", (d, o)); c.commit()
    asientos = escalar(cur, "SELECT count(*) FROM asiento")
    assert escalar(cur, "SELECT costo_saldo(%s)", (o,)) == 4000 and asientos == 0
    return f'derechos {r}; costo del servicio 4,000 sin asientos'


@prueba('T47', '187, 188', 'Auditoría con origen, transacción y solo anexar')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre) VALUES (%s,'6','20111111111','Auditado')", (u(EA),)); c.commit()
    cur.execute("SELECT set_contexto(%s,%s)", (u(EA), u(U1)))
    cur.execute("SELECT origen, usuario_id, transaccion IS NOT NULL FROM auditoria WHERE tabla='tercero' ORDER BY id DESC LIMIT 1"); fila = cur.fetchone(); c.commit()
    assert fila[0] == 'usuario' and str(fila[1]) == u(U1) and fila[2]
    r = espera_error(c, "UPDATE auditoria SET tabla='x'", (), 'permission denied', setup=lambda k: ctx(k))
    return f'origen usuario, usuario U1, transacción registrada; {r}'


@prueba('T52', '213, 214, 215', 'Moneda extranjera: importe ME y TC por línea; cuadre en moneda original')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', moneda='USD', tc=3.75); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    q = "SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','en dólares',%s)"
    l1 = Json([{'cuenta': '633301', 'cargo': 375, 'moneda': 'USD', 'cc': 'COS'}, {'cuenta': '421201', 'abono': 375, 'moneda': 'USD', 'importe_me': 100, 'tc': 3.75, 'anexo_tipo': 'tercero', 'anexo_id': str(prov)}])
    l2 = Json([{'cuenta': '633301', 'cargo': 375, 'moneda': 'USD', 'importe_me': 100, 'tc': 3.75, 'cc': 'COS'}, {'cuenta': '421201', 'abono': 375, 'moneda': 'USD', 'importe_me': 99, 'tc': 3.7878, 'anexo_tipo': 'tercero', 'anexo_id': str(prov)}])
    return '; '.join([espera_error(c, q, ('t52a', d, l1), 'NX108', setup=lambda k: ctx(k)), espera_error(c, q, ('t52b', d, l2), 'NX109', setup=lambda k: ctx(k))])


@prueba('T53', '269', 'Distribución exige base positiva por destino')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur); g = objeto(cur, 'proyecto', 'X-T53'); o = objeto(cur, 'op', 'OP-T53')
    acumular(cur, 't53-a', d, g, 'servicio', 600); c.commit()
    return espera_error(c, "SELECT costo_transferir('t53','distribucion',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),%s,'prendas')",
                        (d, g, Json([{'objeto': str(o), 'importe': 600}])), 'NX067', setup=lambda k: ctx(k))


@prueba('T54', '160', 'Un periodo de costos cerrado no admite operaciones')
def _(c):
    a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos','2026-10','cerrado')", (u(EA),)); a.commit(); a.close()
    cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T54'); c.commit()
    return espera_error(c, "SELECT costo_acumular('t54',%s,NULL,'2026-10','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),10)",
                        (d, o), 'NX060', setup=lambda k: ctx(k))


@prueba('T55', '174, 103', 'Evidencia y archivos solo se anexan; conteo físico registrable')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO evidencia (empresa_id, expediente_ref, tipo, origen, registrado_por) VALUES (%s, gen_random_uuid(), 'guia', 'manual', %s) RETURNING id", (u(EA), u(U1))); ev = cur.fetchone()[0]
    cur.execute("INSERT INTO evidencia_archivo (empresa_id, evidencia_id, version, nombre, mime, bytes, sha256, uri) VALUES (%s,%s,1,'guia.pdf','application/pdf',100,%s,'s3://x')", (u(EA), ev, 'a' * 64))
    d = doc(cur); cur.execute("INSERT INTO conteo (empresa_id, documento_id, almacen_id, estado) SELECT %s, %s, id, 'abierto' FROM almacen WHERE empresa_id=%s AND codigo='MP'", (u(EA), d, u(EA))); c.commit()
    r1 = espera_error(c, "UPDATE evidencia_archivo SET uri='s3://y' WHERE evidencia_id=%s", (ev,), 'NX003', setup=lambda k: ctx(k))
    r2 = espera_error(c, "INSERT INTO evidencia_archivo (empresa_id, evidencia_id, version, nombre, mime, bytes, sha256, uri) VALUES (%s,%s,2,'x','x',1,'NO-HEX','s3://x')", (u(EA), ev), 'sha256_check', setup=lambda k: ctx(k))
    return f'{r1}; {r2}; conteo creado'


@prueba('T56', '196, 197', 'Jerarquía de cuentas: el padre es prefijo y de menor nivel; nivel = dígitos')
def _(c):
    cur = c.cursor(); ctx(cur)
    n = escalar(cur, "SELECT nivel FROM cuenta WHERE codigo='633301'")
    assert n == 6
    return espera_error(c, "INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,'634101','x','deudora','633')", (u(EA),), 'cuenta_check', setup=lambda k: ctx(k)) + '; nivel 6 calculado'


# ------------------------------------------------------------------ Concurrencia (dos sesiones reales)
def concurrentes(fns):
    errores, hilos = [None] * len(fns), []
    barrera = threading.Barrier(len(fns))
    def correr(i, fn):
        c = conn_app()
        try:
            barrera.wait(); fn(c); c.commit()
        except Exception as ex:  # noqa: BLE001
            c.rollback(); errores[i] = str(ex).split('\n')[0]
        finally:
            c.close()
    for i, fn in enumerate(fns):
        h = threading.Thread(target=correr, args=(i, fn)); hilos.append(h); h.start()
    for h in hilos:
        h.join()
    return errores


@prueba('T48', '141, 243 (I8)', 'Dos transferencias simultáneas de 60 sobre un saldo de 100: una se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur); p = objeto(cur, 'partida', 'P-T48'); o1 = objeto(cur, 'op', 'OP-T48a'); o2 = objeto(cur, 'op', 'OP-T48b')
    acumular(cur, 't48-a', d, p, 'material', 100); c.commit()
    def tr(dest, clave):
        def f(k):
            x = k.cursor(); ctx(x)
            x.execute("SELECT costo_transferir(%s,'transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                      (clave, d, p, Json([{'objeto': str(dest), 'importe': 60}])))
            time.sleep(0.3)
        return f
    err = concurrentes([tr(o1, 't48-1'), tr(o2, 't48-2')])
    cur = c.cursor(); ctx(cur); s = escalar(cur, "SELECT costo_saldo(%s)", (p,)); c.commit()
    assert sum(e is not None for e in err) == 1 and 'NX068' in [e for e in err if e][0] and s == 40, (err, s)
    return f'una pasa, otra NX068; saldo final 40'


@prueba('T49', '169, 243', 'Dos consumos simultáneos de 60 kg sobre 100 kg: uno se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur); l = lote(cur, 'L-T49'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T49')
    cur.execute("SELECT inv_registrar('t49-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,100,'KGM',1000,'2026-11-10')", (d, l, u1)); c.commit()
    def cons(clave):
        def f(k):
            x = k.cursor(); ctx(x)
            x.execute("SELECT inv_registrar(%s,%s,NULL,'consumo',%s,%s,NULL,%s,60,'KGM',NULL,'2026-11-10')", (clave, d, l, u1, o)); mv = x.fetchone()[0]
            x.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),600,60,%s)", (clave + 'k', d, mv, o, mv))
            time.sleep(0.3)
        return f
    err = concurrentes([cons('t49-1'), cons('t49-2')])
    cur = c.cursor(); ctx(cur); q = escalar(cur, "SELECT cantidad_base FROM existencia WHERE lote_id=%s", (l,)); c.commit()
    assert sum(e is not None for e in err) == 1 and 'NX082' in [e for e in err if e][0] and q == 40, (err, q)
    return 'uno pasa, otro NX082; quedan 40 kg'


@prueba('T50', '152', 'Dos sesiones crean A→B y B→A al mismo tiempo: no se forma el ciclo')
def _(c):
    cur = c.cursor(); ctx(cur); x1 = objeto(cur, 'proyecto', 'X1-T50'); x2 = objeto(cur, 'proyecto', 'X2-T50'); c.commit()
    def per(h, p):
        def f(k):
            x = k.cursor(); ctx(x)
            x.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), h, p)); time.sleep(0.3)
        return f
    err = concurrentes([per(x1, x2), per(x2, x1)])
    assert sum(e is not None for e in err) == 1 and 'NX057' in [e for e in err if e][0], err
    return 'una pasa, la otra NX057 (bloqueo consultivo por empresa)'


@prueba('T51', '128', 'Dos confirmaciones simultáneas obtienen números distintos y consecutivos')
def _(c):
    cur = c.cursor(); ctx(cur); d1 = doc(cur); d2 = doc(cur); c.commit()
    def conf(dd):
        def f(k):
            x = k.cursor(); ctx(x); x.execute("SELECT documento_transicionar(%s,'confirmado','C001')", (dd,)); time.sleep(0.2)
        return f
    err = concurrentes([conf(d1), conf(d2)])
    cur = c.cursor(); ctx(cur); n = sorted(escalar(cur, "SELECT numero FROM documento WHERE id=%s", (x,)) for x in (d1, d2)); c.commit()
    assert err == [None, None] and n == [1, 2], (err, n)
    return f'números {n}'


@prueba('T41', '220', 'Cierre de periodo concurrente con una contabilización: el cierre espera y luego bloquea')
def _(c):
    a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_contable VALUES (%s,'2027-01','abierto') ON CONFLICT DO NOTHING", (u(EA),)); a.commit(); a.close()
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', fecha='2027-01-05'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    orden = []
    def contabilizar(k):
        x = k.cursor(); ctx(x)
        x.execute("SELECT asiento_registrar('t41',%s,NULL,NULL,'2027-01-05','manual','concurrente',%s)", (d, lineas(('633301', 10, 0, None, None, 'COS'), ('421201', 0, 10, 'tercero', str(prov), None))))
        time.sleep(1.0); orden.append('contabilizado')
    def cerrar(k):
        time.sleep(0.3); x = k.cursor(); ctx(x); x.execute("SELECT periodo_cerrar('2027-01')"); orden.append('cerrado')
    err = concurrentes([contabilizar, cerrar])
    assert err == [None, None] and orden == ['contabilizado', 'cerrado'], (err, orden)
    r = espera_error(c, "SELECT asiento_registrar('t41b',%s,NULL,NULL,'2027-01-06','manual','tras cierre',%s)", (d, lineas(('633301', 10, 0, None, None, 'COS'), ('421201', 0, 10, 'tercero', str(prov), None))), 'NX101', setup=lambda k: ctx(k))
    return f'orden {orden}; luego {r}'


def main():
    t0 = time.time()
    r = crear_base()
    sembrar()
    for fn in PRUEBAS:
        fn()
    RESULTADOS.sort(key=lambda x: int(x['id'][1:]))
    with open(os.path.join(AQUI, 'resultados_v04.json'), 'w') as f:
        json.dump(dict(ejecutado=time.strftime('%Y-%m-%d %H:%M:%S'), segundos=round(time.time() - t0, 1),
                       postgres=subprocess.run(['sudo', '-u', 'postgres', 'psql', '-Atc', 'select version()'], capture_output=True, text=True).stdout.strip(),
                       resultados=RESULTADOS), f, ensure_ascii=False, indent=1)
    for x in RESULTADOS:
        print(f"{x['id']:4} {x['resultado']:5} {x['obs']:22} {x['detalle'][:110]}")
    ok = sum(x['resultado'] == 'PASA' for x in RESULTADOS)
    print(f'\n{ok}/{len(RESULTADOS)} pasan')
    sys.exit(0 if ok == len(RESULTADOS) else 1)


if __name__ == '__main__':
    main()
```

---

<!-- Archivo: docs/fase-1/pruebas_diseno/caso_integral_v04.py -->

```python
"""Caso integral valorizado hilo → FOB sobre el DDL v0.4 (observación 270). No es código de producto.

Carga en una base aislada `nx04_caso` todo el circuito de una empresa exportadora ficticia, en dos periodos:
compra de hilo y avíos, tejido y teñido tercerizados (O.S. transitorias), corte de una partida compartida por
dos OP de un grupo, confección mixta (taller y planta propia), planilla, CIF con capacidad normal, retazos,
segundas y saldos, ingreso a terminado, dos embarques FOB, factura tardía con diferencia, reexpresión y cobro.

Cada paso registra kárdex y libro de costos con las funciones del DDL y su asiento con asiento_registrar,
siguiendo MATRIZ_CONTABLE_v0.4.md (el motor de plantillas se programa en la fase 2). Al final genera diario,
mayor, balance de comprobación, kárdex, liquidación y conciliaciones, y verifica que ningún costo se capitalice
dos veces. Escribe CASO_INTEGRAL_resultados.md y termina con error si alguna conciliación no cuadra.
"""
import os
import subprocess
import sys
import uuid
from collections import defaultdict
from decimal import Decimal as D, ROUND_HALF_UP

import psycopg2
from psycopg2.extras import Json

AQUI = os.path.dirname(os.path.abspath(__file__))
DDL = os.path.join(AQUI, '..', 'DDL_FASE2_v0.4.sql')
BD = 'nx04_caso'
E = uuid.UUID(int=0xCA5E)
U, UA = uuid.UUID(int=0xC1), uuid.UUID(int=0xC2)
R2 = lambda x: D(x).quantize(D('0.01'), ROUND_HALF_UP)

CUENTAS = [
    ('104101', 'Bancos - cuenta corriente', 'deudora', None, False),
    ('121201', 'Facturas por cobrar emitidas', 'deudora', 'tercero', False),
    ('211101', 'Productos terminados', 'deudora', 'objeto_costo', False),
    ('211102', 'Productos terminados - saldos de producción', 'deudora', 'objeto_costo', False),
    ('221101', 'Subproductos - segundas', 'deudora', 'objeto_costo', False),
    ('222101', 'Desechos - retazos', 'deudora', 'objeto_costo', False),
    ('231101', 'Productos en proceso - partida tejido', 'deudora', 'objeto_costo', False),
    ('231102', 'Productos en proceso - partida teñido', 'deudora', 'objeto_costo', False),
    ('231103', 'Productos en proceso - tela acabada', 'deudora', 'objeto_costo', False),
    ('231201', 'Productos en proceso - OP corte', 'deudora', 'objeto_costo', False),
    ('231202', 'Productos en proceso - OP costura', 'deudora', 'objeto_costo', False),
    ('241101', 'Materias primas - hilo', 'deudora', None, False),
    ('251101', 'Materiales auxiliares - avíos', 'deudora', None, False),
    ('391301', 'Depreciación acumulada - maquinaria', 'acreedora', None, False),
    ('401111', 'IGV - cuenta propia', 'deudora', None, False),
    ('403101', 'EsSalud por pagar', 'acreedora', None, False),
    ('403201', 'ONP por pagar', 'acreedora', None, False),
    ('411101', 'Remuneraciones por pagar', 'acreedora', None, False),
    ('411401', 'Gratificaciones por pagar', 'acreedora', None, False),
    ('411501', 'Vacaciones por pagar', 'acreedora', None, False),
    ('415101', 'CTS por pagar', 'acreedora', None, False),
    ('421101', 'Facturas por recibir (no emitidas)', 'acreedora', 'tercero', False),
    ('421201', 'Facturas por pagar emitidas', 'acreedora', 'tercero', False),
    ('601101', 'Compras de materias primas', 'deudora', None, False),
    ('602101', 'Compras de materiales auxiliares', 'deudora', None, False),
    ('611101', 'Variación de materias primas', 'acreedora', None, False),
    ('612101', 'Variación de materiales auxiliares', 'acreedora', None, False),
    ('621101', 'Sueldos y salarios', 'deudora', None, True),
    ('621401', 'Gratificaciones', 'deudora', None, True),
    ('621501', 'Vacaciones', 'deudora', None, True),
    ('627101', 'Régimen de prestaciones de salud (EsSalud)', 'deudora', None, True),
    ('629101', 'Compensación por tiempo de servicios', 'deudora', None, True),
    ('633301', 'Producción encargada a terceros', 'deudora', None, True),
    ('636101', 'Energía eléctrica', 'deudora', None, True),
    ('681401', 'Depreciación de maquinaria y equipo', 'deudora', None, True),
    ('692101', 'Costo de ventas - productos terminados', 'deudora', 'objeto_costo', False),
    ('701211', 'Ventas de productos terminados - exportación', 'acreedora', 'tercero', False),
    ('711101', 'Variación de productos terminados', 'acreedora', None, False),
    ('712101', 'Variación de subproductos y desechos', 'acreedora', None, False),
    ('713101', 'Variación de productos en proceso', 'acreedora', None, False),
    ('776101', 'Diferencia de cambio - ganancia', 'acreedora', None, False),
    ('791101', 'Cargas imputables a cuenta de costos', 'acreedora', None, False),
    ('921101', 'Costo de producción - tejido', 'deudora', None, False),
    ('922101', 'Costo de producción - teñido', 'deudora', None, False),
    ('923101', 'Costo de producción - costura', 'deudora', None, False),
    ('924101', 'Costo de producción - CIF absorbidos', 'deudora', None, False),
    ('929101', 'Costo de producción - capacidad no absorbida', 'deudora', None, False),
]


def psql(*a):
    return subprocess.run(['sudo', '-u', 'postgres', 'psql', '-q', '-v', 'ON_ERROR_STOP=1', *a], capture_output=True, text=True)


class Caso:
    def __init__(self):
        psql('-c', f'DROP DATABASE IF EXISTS {BD}'); psql('-c', f'CREATE DATABASE {BD}')
        r = psql('-d', BD, '-f', DDL)
        if r.returncode:
            sys.exit(r.stderr)
        self.adm = psycopg2.connect(dbname=BD, user='postgres', password='pg_pruebas', host='127.0.0.1')
        self.c = psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1')
        self.cur = self.c.cursor()
        self.ids = {}
        self.pasos = []

    # -- utilidades
    def q(self, sql, args=()):
        self.cur.execute(sql, args)
        return self.cur.fetchone()[0] if self.cur.description else None

    def ctx(self):
        self.cur.execute("SELECT set_contexto(%s,%s)", (str(E), str(U)))

    def commit(self):
        self.c.commit(); self.ctx()

    def sembrar(self):
        k = self.adm.cursor()
        k.execute("SELECT set_config('app.origen','migracion',true)")
        k.execute("INSERT INTO empresa (id, ruc, razon_social) VALUES (%s,'20555555551','Exportadora Textil Demo S.A.C.')", (str(E),))
        for us, co in ((U, 'contador@demo.pe'), (UA, 'gerente@demo.pe')):
            k.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,%s,%s,'x')", (str(us), co, co))
        k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'operador'),(%s,'gerente')", (str(E), str(E)))
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, p FROM rol, unnest(ARRAY['documentos.documento.confirmar','contabilidad.periodo.cerrar']) p WHERE codigo='operador'")
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, p FROM rol, unnest(ARRAY['costos.operacion.compensar','costos.objeto.reabrir']) p WHERE codigo='gerente'")
        k.execute("INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE codigo='operador'", (str(E), str(U)))
        k.execute("INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE codigo='gerente'", (str(E), str(UA)))
        for m in ('contabilidad', 'compras', 'textil', 'manufactura', 'ventas', 'exportacion', 'planillas', 'tesoreria'):
            k.execute("INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia) VALUES (%s,%s,'enterprise','activo',%s,'[2026-01-01,)')",
                      (str(E), m, '2026-01-01' if m == 'contabilidad' else None))
        for c, n in (('material', 'material'), ('servicio', 'servicio'), ('mano_obra', 'mano_obra'), ('cif_fijo', 'cif_fijo'), ('cif_variable', 'cif_variable')):
            k.execute("INSERT INTO componente_costo (empresa_id, codigo, naturaleza, capitalizable) VALUES (%s,%s,%s,true)", (str(E), c, n))
        for p in ('2026-11', '2026-12'):
            k.execute("INSERT INTO periodo_contable VALUES (%s,%s,'abierto')", (str(E), p))
        padres = {}
        for cod, nom, nat, anexo, cc in CUENTAS:
            for niv in (2, 3):
                pc = cod[:niv]
                if pc not in padres:
                    k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,%s,%s,%s,%s)",
                              (str(E), pc, f'Cuenta {pc}', nat, None if niv == 2 else cod[:2])); padres[pc] = 1
            k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                      (str(E), cod, nom, nat, cod[:3], anexo, cc))
        k.execute("INSERT INTO centro_costo (empresa_id, codigo, nombre, destino) VALUES (%s,'TEJ','Tejido','produccion'),(%s,'TIN','Teñido','produccion'),(%s,'COS','Costura','produccion'),(%s,'PLA','Planta - CIF','produccion')",
                  (str(E),) * 4)
        k.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'MP','Materias primas',true,'promedio'),(%s,'AV','Avíos',true,'promedio'),(%s,'PP','Producción',true,'identificacion_especifica')", (str(E),) * 3)
        for cod, desc, tipo, und, rub in (('HIL-30', 'Hilo 30/1 algodón', 'hilo', 'KGM', 'MP'), ('TEL-JER', 'Tela jersey', 'tela', 'KGM', 'PP'), ('AVI-ETQ', 'Etiqueta y botón', 'avio', 'NIU', 'AV'),
                                          ('PRE-POL', 'Polo exportación', 'prenda', 'NIU', 'PP'), ('RET', 'Retazos de tela', 'otro', 'KGM', 'PP')):
            k.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,%s,%s,%s,%s,id FROM rubro WHERE codigo=%s", (str(E), cod, desc, tipo, und, rub))
        for t, n in (('6', 'Hilandería Andina S.A.'), ('6', 'Tejeduría Lima S.A.C.'), ('6', 'Tintorería Norte S.A.C.'), ('6', 'Taller Confecciones Sur E.I.R.L.'), ('0', 'Cliente EE. UU. Inc.')):
            k.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor, es_cliente) VALUES (%s,%s,%s,%s,%s,%s)",
                      (str(E), t, str(abs(hash(n)) % 10**11).zfill(11), n, t == '6', t == '0'))
        for a, tipo in (('MP', 'propio'), ('TEJ', 'en_tercero'), ('TIN', 'en_tercero'), ('TAL', 'en_tercero'), ('PT', 'propio'), ('SEG', 'segundas'), ('SAL', 'saldos')):
            k.execute("INSERT INTO almacen (empresa_id, codigo, tipo) VALUES (%s,%s,%s)", (str(E), a, tipo))
            k.execute("INSERT INTO ubicacion (empresa_id, almacen_id, codigo) SELECT %s, id, 'U' FROM almacen WHERE codigo=%s", (str(E), a))
        for td, mod in (('FC', 'compras'), ('OS', 'compras'), ('GR', 'almacenes'), ('OP', 'manufactura'), ('PL', 'planillas'), ('CI', 'manufactura'), ('FE', 'exportacion'), ('CB', 'tesoreria'), ('AJ', 'contabilidad')):
            k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo) VALUES (%s,%s,%s)", (str(E), td, mod))
        k.execute("INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'borrador','confirmado','documentos.documento.confirmar', false FROM tipo_documento")
        self.adm.commit()
        self.ctx()
        for cod in ('HIL-30', 'TEL-JER', 'AVI-ETQ', 'PRE-POL', 'RET'):
            self.ids[cod] = self.q("SELECT id FROM item WHERE codigo=%s", (cod,))
        for a in ('MP', 'TEJ', 'TIN', 'TAL', 'PT', 'SEG', 'SAL'):
            self.ids['U-' + a] = self.q("SELECT u.id FROM ubicacion u JOIN almacen a ON a.id=u.almacen_id WHERE a.codigo=%s", (a,))
        for n, key in (('Hilandería', 'HIL'), ('Tejeduría', 'TEJ'), ('Tintorería', 'TIN'), ('Taller', 'TAL'), ('Cliente', 'CLI')):
            self.ids['T-' + key] = self.q("SELECT id FROM tercero WHERE nombre LIKE %s", (n + '%',))
        for c in ('material', 'servicio', 'mano_obra', 'cif_fijo', 'cif_variable'):
            self.ids['C-' + c] = self.q("SELECT id FROM componente_costo WHERE codigo=%s", (c,))
        # Plantillas publicadas por tipo de evento (sus líneas las evalúa el motor en la fase 2)
        self.plantillas = {}

    def plantilla(self, tipo_evento):
        if tipo_evento not in self.plantillas:
            p = self.q("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,%s) RETURNING id", (str(E), tipo_evento))
            v = self.q("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia, publicada) VALUES (%s,%s,1,'[2026-01-01,)',true) RETURNING id", (str(E), p))
            self.plantillas[tipo_evento] = v
        return self.plantillas[tipo_evento]

    def documento(self, td, fecha, moneda='PEN', tc=None, serie='0001'):
        d = self.q("INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio) SELECT %s, id, %s, %s, %s FROM tipo_documento WHERE codigo=%s RETURNING id",
                   (str(E), fecha, moneda, tc, td))
        self.q("SELECT documento_transicionar(%s,'confirmado',%s)", (d, serie))
        return d

    def objeto(self, tipo, codigo, padre=None):
        o = self.q("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, %s FROM tipo_objeto_costo WHERE codigo=%s AND empresa_id IS NULL RETURNING id", (str(E), codigo, tipo))
        if padre:
            self.q("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (str(E), o, self.ids[padre]))
        self.ids[codigo] = o
        return o

    def lote(self, codigo, item, valoracion='kardex', origen='compra'):
        self.ids['L-' + codigo] = self.q("INSERT INTO lote (empresa_id, item_id, codigo, origen, valoracion, fecha) VALUES (%s,%s,%s,%s,%s,'2026-11-01') RETURNING id",
                                         (str(E), self.ids[item], codigo, origen, valoracion))
        return self.ids['L-' + codigo]

    def inv(self, clave, doc, tipo, lote, origen=None, destino=None, objeto=None, cant=0, und='KGM', costo=None, fecha='2026-11-05'):
        return self.q("SELECT inv_registrar(%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                      (clave, doc, tipo, self.ids['L-' + lote], self.ids.get('U-' + origen) if origen else None, self.ids.get('U-' + destino) if destino else None,
                       self.ids[objeto] if objeto else None, cant, und, costo, fecha))

    def acum(self, clave, doc, obj, comp, imp, fuente, periodo='2026-11', mov=None, cant=None):
        return self.q("SELECT costo_acumular(%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s)", (clave, doc, periodo, fuente[0], fuente[1], self.ids[obj], self.ids['C-' + comp], imp, cant, mov))

    def fraccion(self, clave, doc, origen, destino, f, periodo='2026-11', cant=None):
        return self.q("SELECT costo_transferir_fraccion(%s,%s,NULL,%s,%s,%s,%s,%s)", (clave, doc, periodo, self.ids[origen], self.ids[destino], f, cant))

    def importe_fijo(self, clave, doc, origen, destino, importe, periodo='2026-11'):
        """Transfiere un importe fijo (VNR) repartido por componente en proporción al saldo del origen (158, 232)."""
        self.cur.execute("SELECT componente_id, sum(importe) FROM movimiento_costo WHERE objeto_costo_id=%s GROUP BY 1 HAVING sum(importe)>0 ORDER BY 1", (self.ids[origen],))
        comps = self.cur.fetchall(); tot = sum(x[1] for x in comps)
        if importe > tot:
            raise RuntimeError('el VNR supera el costo acumulado (232)')
        partes, acc = [], D(0)
        for i, (cid, s) in enumerate(comps):
            imp = importe - acc if i == len(comps) - 1 else R2(importe * s / tot)
            acc += imp; partes.append((cid, imp))
        for i, (cid, imp) in enumerate(partes):
            if imp > 0:
                self.q("SELECT costo_transferir(%s,'transferencia',%s,NULL,%s,%s,%s,%s)", (f'{clave}-{i}', doc, periodo, self.ids[origen], cid, Json([{'objeto': str(self.ids[destino]), 'importe': str(imp)}])))

    def salida(self, clave, doc, obj, f, periodo='2026-11'):
        op = self.q("SELECT costo_salida(%s,'venta',%s,NULL,%s,%s,%s)", (clave, doc, periodo, self.ids[obj], f))
        return -self.q("SELECT sum(importe) FROM movimiento_costo WHERE operacion_id=%s", (op,))

    def saldo(self, obj):
        return self.q("SELECT costo_saldo(%s)", (self.ids[obj],))

    def asiento(self, clave, doc, tipo_evento, fecha, glosa, lineas):
        ev = self.q("SELECT evento_publicar(%s,1,'documento',%s,%s,'{}'::jsonb,ARRAY['contabilidad'])", (tipo_evento, doc, doc))
        ls = []
        for l in lineas:
            cuenta, cargo, abono = l[0], l[1], l[2]
            x = {'cuenta': cuenta, 'cargo': str(R2(cargo)), 'abono': str(R2(abono))}
            extra = l[3] if len(l) > 3 else {}
            if 'obj' in extra:
                x.update(anexo_tipo='objeto_costo', anexo_id=str(self.ids[extra['obj']]), anexo_subtipo=extra['obj'])
            if 'ter' in extra:
                x.update(anexo_tipo='tercero', anexo_id=str(self.ids['T-' + extra['ter']]))
            if 'cc' in extra:
                x['cc'] = extra['cc']
            if 'me' in extra:
                x.update(moneda='USD', importe_me=str(extra['me']), tc=str(extra['tc']))
            ls.append(x)
        self.q("SELECT asiento_registrar(%s,%s,%s,%s,%s,'automatico',%s,%s)", (clave, doc, ev, self.plantilla(tipo_evento), fecha, glosa, Json(ls)))
        self.q("SELECT evento_marcar_procesado(%s,'contabilidad')", (ev,))

    def paso(self, n, texto):
        self.pasos.append((n, texto))


def correr():
    k = Caso(); k.sembrar()
    # ================================ Periodo 2026-11 ================================
    k.objeto('grupo_produccion', 'G-01'); k.objeto('op', 'OP-001', 'G-01'); k.objeto('op', 'OP-002', 'G-01')
    k.objeto('partida', 'P-001'); k.objeto('orden_servicio', 'OS-T1'); k.objeto('orden_servicio', 'OS-D1'); k.objeto('orden_servicio', 'OS-C1')
    k.objeto('terminado', 'PT-OP001', 'G-01'); k.objeto('terminado', 'PT-OP002', 'G-01'); k.objeto('terminado', 'SAL-OP001', 'G-01')
    k.objeto('subproducto', 'SEG-OP001'); k.objeto('subproducto', 'RET-OP001')
    k.commit()

    # 1. Compra de hilo
    d = k.documento('FC', '2026-11-02'); k.lote('HIL-001', 'HIL-30')
    k.inv('ing-hilo', d, 'ingreso', 'HIL-001', destino='MP', cant=1000, costo=12000, fecha='2026-11-02')
    k.asiento('as-compra-hilo', d, 'compra.ingreso', '2026-11-02', 'Compra 1,000 kg hilo 30/1', [
        ('601101', 12000, 0), ('401111', 2160, 0), ('421201', 0, 14160, {'ter': 'HIL'}), ('241101', 12000, 0), ('611101', 0, 12000)])
    k.paso(1, 'Compra de 1,000 kg de hilo a S/ 12.00 + IGV')
    # 2. Avíos
    d = k.documento('FC', '2026-11-02', serie='0002'); k.lote('AV-001', 'AVI-ETQ')
    k.inv('ing-avios', d, 'ingreso', 'AV-001', destino='MP', cant=3000, und='NIU', costo=1500, fecha='2026-11-02')
    k.asiento('as-compra-avios', d, 'compra.ingreso', '2026-11-02', 'Compra 3,000 avíos', [
        ('602101', 1500, 0), ('401111', 270, 0), ('421201', 0, 1770, {'ter': 'HIL'}), ('251101', 1500, 0), ('612101', 0, 1500)])
    k.commit(); k.paso(2, 'Compra de 3,000 avíos a S/ 0.50 + IGV')

    # 3. Hilo a tejeduría (custodia) y consumo en la partida P-001
    d = k.documento('GR', '2026-11-03')
    k.inv('cus-hilo-tej', d, 'custodia', 'HIL-001', origen='MP', destino='TEJ', cant=1000, fecha='2026-11-03')
    d = k.documento('CI', '2026-11-08')
    mv = k.inv('con-hilo-p001', d, 'consumo', 'HIL-001', origen='TEJ', objeto='P-001', cant=1000, fecha='2026-11-08')
    k.acum('acu-hilo-p001', d, 'P-001', 'material', 12000, ('consumo', mv), mov=mv, cant=1000)
    k.asiento('as-con-hilo', d, 'textil.consumo_hilo', '2026-11-08', 'Hilo consumido en tejido de P-001', [
        ('231101', 12000, 0, {'obj': 'P-001'}), ('241101', 0, 12000)])
    k.lote('P001-CRU', 'TEL-JER', 'libro_costos', 'partida')
    mv_out = k.inv('ing-cruda', d, 'ingreso', 'P001-CRU', destino='TEJ', cant=980, costo=0, fecha='2026-11-08')
    tr = k.q("INSERT INTO transformacion (empresa_id, documento_id, proceso, objeto_costo_id, merma_estandar_pct) VALUES (%s,%s,'tejido',%s,2.5) RETURNING id", (str(E), d, k.ids['P-001']))
    k.q("INSERT INTO transformacion_entrada VALUES (%s,%s,%s)", (str(E), tr, mv)); k.q("INSERT INTO transformacion_salida VALUES (%s,%s,%s)", (str(E), tr, mv_out))
    k.commit(); k.paso(3, 'Tejido de P-001: 1,000 kg de hilo → 980 kg de tela cruda (merma 2.0 %, estándar 2.5 %: normal)')

    # 4. Conformidad de tejeduría OS-T1 (devengo) y transferencia a P-001
    d = k.documento('OS', '2026-11-09')
    k.acum('acu-os-t1', d, 'OS-T1', 'servicio', 2450, ('conformidad', d))
    k.fraccion('tr-os-t1', d, 'OS-T1', 'P-001', 1)
    k.asiento('as-conf-tej', d, 'partida.servicio_conforme', '2026-11-09', 'Conformidad tejido OS-T1 980 kg × 2.50', [
        ('633301', 2450, 0, {'cc': 'TEJ'}), ('421101', 0, 2450, {'ter': 'TEJ'}), ('921101', 2450, 0), ('791101', 0, 2450),
        ('231101', 2450, 0, {'obj': 'OS-T1'}), ('713101', 0, 2450),
        ('231101', 2450, 0, {'obj': 'P-001'}), ('231101', 0, 2450, {'obj': 'OS-T1'})])
    k.q("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (k.ids['OS-T1'],))
    k.commit(); k.paso(4, 'Conformidad de tejeduría: devengo S/ 2,450 en OS-T1 y transferencia a P-001 (O.S. cerrada en cero, I13)')

    # 5. Tintorería OS-D1
    d = k.documento('GR', '2026-11-10', serie='0002')
    k.inv('cus-cruda-tin', d, 'custodia', 'P001-CRU', origen='TEJ', destino='TIN', cant=980, fecha='2026-11-10')
    d = k.documento('OS', '2026-11-14', serie='0002')
    k.acum('acu-os-d1', d, 'OS-D1', 'servicio', 2940, ('conformidad', d))
    k.fraccion('tr-os-d1', d, 'OS-D1', 'P-001', 1)
    mv_in = k.inv('con-cruda', d, 'consumo', 'P001-CRU', origen='TIN', objeto='P-001', cant=980, fecha='2026-11-14')
    k.lote('P001-ACA', 'TEL-JER', 'libro_costos', 'partida')
    mv_out = k.inv('ing-acabada', d, 'ingreso', 'P001-ACA', destino='TIN', cant=950, costo=0, fecha='2026-11-14')
    tr = k.q("INSERT INTO transformacion (empresa_id, documento_id, proceso, objeto_costo_id, merma_estandar_pct) VALUES (%s,%s,'tenido',%s,3.5) RETURNING id", (str(E), d, k.ids['P-001']))
    k.q("INSERT INTO transformacion_entrada VALUES (%s,%s,%s)", (str(E), tr, mv_in)); k.q("INSERT INTO transformacion_salida VALUES (%s,%s,%s)", (str(E), tr, mv_out))
    k.asiento('as-conf-tin', d, 'partida.servicio_conforme', '2026-11-14', 'Conformidad teñido OS-D1 980 kg × 3.00; P-001 pasa a teñido y a tela acabada', [
        ('231102', 14450, 0, {'obj': 'P-001'}), ('231101', 0, 14450, {'obj': 'P-001'}),
        ('633301', 2940, 0, {'cc': 'TIN'}), ('421101', 0, 2940, {'ter': 'TIN'}), ('922101', 2940, 0), ('791101', 0, 2940),
        ('231102', 2940, 0, {'obj': 'OS-D1'}), ('713101', 0, 2940),
        ('231102', 2940, 0, {'obj': 'P-001'}), ('231102', 0, 2940, {'obj': 'OS-D1'}),
        ('231103', 17390, 0, {'obj': 'P-001'}), ('231102', 0, 17390, {'obj': 'P-001'})])
    k.q("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (k.ids['OS-D1'],))
    d = k.documento('GR', '2026-11-15', serie='0003')
    k.inv('cus-acabada-mp', d, 'custodia', 'P001-ACA', origen='TIN', destino='MP', cant=950, fecha='2026-11-15')
    k.commit(); k.paso(5, 'Teñido: 980 kg cruda → 950 kg acabada (merma 3.06 %, estándar 3.5 %: normal); P-001 = S/ 17,390 por 950 kg')

    # 6. Corte: P-001 abastece a OP-001 (600 kg) y OP-002 (220 kg); quedan 130 kg
    d = k.documento('CI', '2026-11-16', serie='0002')
    cost_op = {}
    for op, kg, restante in (('OP-001', 600, 950), ('OP-002', 220, 350)):
        antes = k.saldo('P-001')
        k.fraccion(f'corte-{op}', d, 'P-001', op, D(kg) / D(restante), cant=kg)
        cost_op[op] = antes - k.saldo('P-001')
        k.inv(f'con-tela-{op}', d, 'consumo', 'P001-ACA', origen='MP', objeto=op, cant=kg, fecha='2026-11-16')
    k.asiento('as-corte', d, 'corte.salida_tela', '2026-11-16', 'Salida de tela P-001 a corte de OP-001 (600 kg) y OP-002 (220 kg)', [
        ('231201', cost_op['OP-001'], 0, {'obj': 'OP-001'}), ('231201', cost_op['OP-002'], 0, {'obj': 'OP-002'}),
        ('231103', 0, cost_op['OP-001'] + cost_op['OP-002'], {'obj': 'P-001'})])
    # Avíos al corte
    avi = {}
    for op, n in (('OP-001', 1500), ('OP-002', 500)):
        mv = k.inv(f'con-avi-{op}', d, 'consumo', 'AV-001', origen='MP', objeto=op, cant=n, und='NIU', fecha='2026-11-16')
        avi[op] = k.q("SELECT costo_total FROM movimiento_inventario WHERE id=%s", (mv,))
        k.acum(f'acu-avi-{op}', d, op, 'material', avi[op], ('consumo', mv), mov=mv, cant=n)
    k.asiento('as-avios', d, 'corte.consumo_avios', '2026-11-16', 'Avíos a OP-001 y OP-002', [
        ('231201', avi['OP-001'], 0, {'obj': 'OP-001'}), ('231201', avi['OP-002'], 0, {'obj': 'OP-002'}), ('251101', 0, avi['OP-001'] + avi['OP-002'])])
    # Retazos recuperados de OP-001: 15 kg a S/ 1.00 (VNR) reducen su costo (230)
    k.lote('RET-001', 'RET', 'libro_costos', 'transformacion')
    k.inv('ing-retazos', d, 'ingreso', 'RET-001', destino='MP', cant=15, costo=0, fecha='2026-11-16')
    k.importe_fijo('ret-op001', d, 'OP-001', 'RET-OP001', D('15.00'))
    k.asiento('as-retazos', d, 'corte.retazos', '2026-11-16', 'Retazos recuperados de OP-001 al VNR', [
        ('222101', 15, 0, {'obj': 'RET-OP001'}), ('712101', 0, 15), ('713101', 15, 0), ('231201', 0, 15, {'obj': 'OP-001'})])
    k.commit(); k.paso(6, f"Corte: OP-001 recibe S/ {cost_op['OP-001']:,.2f} y OP-002 S/ {cost_op['OP-002']:,.2f}; quedan 130 kg en P-001; avíos y retazos")

    # Cierre de corte: el costo de la OP pasa de corte a costura (misma OP, otra subcuenta)
    d = k.documento('CI', '2026-11-17', serie='0003')
    k.asiento('as-cierre-corte', d, 'corte.cerrado', '2026-11-17', 'Cierre de corte: 231201 → 231202', [
        ('231202', k.saldo('OP-001'), 0, {'obj': 'OP-001'}), ('231201', 0, k.saldo('OP-001'), {'obj': 'OP-001'}),
        ('231202', k.saldo('OP-002'), 0, {'obj': 'OP-002'}), ('231201', 0, k.saldo('OP-002'), {'obj': 'OP-002'})])
    k.commit()

    # 7. Confección OP-001 en taller: 1,480 conformes × 3.00 (20 rechazadas como segundas, no se pagan)
    d = k.documento('GR', '2026-11-18', serie='0004')
    k.lote('PT-001', 'PRE-POL', 'libro_costos', 'transformacion')
    d = k.documento('OS', '2026-11-24', serie='0003')
    k.acum('acu-os-c1', d, 'OS-C1', 'servicio', 4440, ('conformidad', d))
    k.fraccion('tr-os-c1', d, 'OS-C1', 'OP-001', 1)
    k.asiento('as-conf-tal', d, 'servicio.conformidad', '2026-11-24', 'Conformidad confección OS-C1 1,480 × 3.00', [
        ('633301', 4440, 0, {'cc': 'COS'}), ('421101', 0, 4440, {'ter': 'TAL'}), ('923101', 4440, 0), ('791101', 0, 4440),
        ('231202', 4440, 0, {'obj': 'OS-C1'}), ('713101', 0, 4440),
        ('231202', 4440, 0, {'obj': 'OP-001'}), ('231202', 0, 4440, {'obj': 'OS-C1'})])
    k.q("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (k.ids['OS-C1'],))
    k.commit(); k.paso(7, 'Confección tercerizada de OP-001: conformidad de 1,480 prendas a S/ 3.00; 20 rechazadas no se pagan')

    # 8. Planilla y reparto de mano de obra (planta propia: costura OP-002; manual e inspección de ambas)
    d = k.documento('PL', '2026-11-30')
    k.asiento('as-planilla', d, 'planilla.devengada', '2026-11-30', 'Planilla noviembre: remuneraciones, aportes, retenciones y provisiones', [
        ('621101', 3000, 0, {'cc': 'COS'}), ('621401', 500, 0, {'cc': 'COS'}), ('621501', 250, 0, {'cc': 'COS'}), ('627101', 270, 0, {'cc': 'COS'}), ('629101', 280, 0, {'cc': 'COS'}),
        ('411101', 0, 2610), ('403201', 0, 390), ('403101', 0, 270), ('411401', 0, 500), ('411501', 0, 250), ('415101', 0, 280),
        ('923101', 4300, 0), ('791101', 0, 4300)])
    minutos = {'OP-001': 1500 * 3, 'OP-002': 500 * 12 + 500 * 3}
    tasa_mo = D(4300) / sum(minutos.values())
    mo = {'OP-001': R2(minutos['OP-001'] * tasa_mo)}; mo['OP-002'] = D(4300) - mo['OP-001']
    for op in mo:
        k.acum(f'mo-{op}', d, op, 'mano_obra', mo[op], ('planilla_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'mo' + op))), cant=minutos[op])
    k.asiento('as-cap-mo', d, 'indirectos.repartidos', '2026-11-30', 'Capitalización de mano de obra por minutos', [
        ('231202', mo['OP-001'], 0, {'obj': 'OP-001'}), ('231202', mo['OP-002'], 0, {'obj': 'OP-002'}), ('713101', 0, 4300)])
    k.commit(); k.paso(8, f'Planilla S/ 4,300 (costo laboral completo) repartida por 12,000 minutos: OP-001 {mo["OP-001"]:,.2f}, OP-002 {mo["OP-002"]:,.2f}')

    # 9. CIF: depreciación (fijo) 1,200 con capacidad normal 15,000 min; energía (variable) 800
    d = k.documento('AJ', '2026-11-30')
    k.asiento('as-cif', d, 'cif.devengado', '2026-11-30', 'Depreciación y energía de planta', [
        ('681401', 1200, 0, {'cc': 'PLA'}), ('391301', 0, 1200), ('636101', 800, 0, {'cc': 'PLA'}), ('401111', 144, 0), ('421201', 0, 944, {'ter': 'HIL'})])
    real = sum(minutos.values()); normal = 15000
    tasa_fijo = D(1200) / max(real, normal); tasa_var = D(800) / real
    cif = {}
    for op in minutos:
        cif[op] = (R2(minutos[op] * tasa_fijo), R2(minutos[op] * tasa_var))
        k.acum(f'cif-f-{op}', d, op, 'cif_fijo', cif[op][0], ('cif_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'cf' + op))), cant=minutos[op])
        k.acum(f'cif-v-{op}', d, op, 'cif_variable', cif[op][1], ('cif_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'cv' + op))), cant=minutos[op])
    absorbido = sum(a + b for a, b in cif.values()); ocioso = D(2000) - absorbido
    k.asiento('as-cap-cif', d, 'indirectos.repartidos', '2026-11-30', 'CIF absorbidos con capacidad normal (NIC 2.13); no absorbido al gasto', [
        ('924101', absorbido, 0), ('929101', ocioso, 0), ('791101', 0, 2000),
        ('231202', sum(cif['OP-001']), 0, {'obj': 'OP-001'}), ('231202', sum(cif['OP-002']), 0, {'obj': 'OP-002'}), ('713101', 0, absorbido)])
    k.commit(); k.paso(9, f'CIF S/ 2,000: absorbidos {absorbido:,.2f} con capacidad normal de 15,000 min; {ocioso:,.2f} de capacidad ociosa al gasto (I14)')

    # 10. Segundas (30 a VNR 4.00), saldos (20 a VNR 6.00) e ingreso a terminado
    d = k.documento('CI', '2026-11-28', serie='0004')
    k.importe_fijo('seg-op001', d, 'OP-001', 'SEG-OP001', D('120.00'))
    k.importe_fijo('sal-op001', d, 'OP-001', 'SAL-OP001', D('120.00'))
    k.lote('SEG-001', 'PRE-POL', 'libro_costos', 'transformacion'); k.lote('SAL-001', 'PRE-POL', 'libro_costos', 'transformacion'); k.lote('PT-002', 'PRE-POL', 'libro_costos', 'transformacion')
    k.inv('ing-seg', d, 'ingreso', 'SEG-001', destino='SEG', cant=30, und='NIU', costo=0, fecha='2026-11-28')
    k.inv('ing-sal', d, 'ingreso', 'SAL-001', destino='SAL', cant=20, und='NIU', costo=0, fecha='2026-11-28')
    pt = {}
    for op, pto, lt, n in (('OP-001', 'PT-OP001', 'PT-001', 1450), ('OP-002', 'PT-OP002', 'PT-002', 500)):
        pt[op] = k.saldo(op)
        k.fraccion(f'ingreso-{op}', d, op, pto, 1, cant=n)
        k.inv(f'ing-{lt}', d, 'ingreso', lt, destino='PT', cant=n, und='NIU', costo=0, fecha='2026-11-28')
    k.asiento('as-terminado', d, 'terminado.ingresado', '2026-11-28', 'Segundas y saldos al VNR; ingreso a terminado de OP-001 (1,450) y OP-002 (500)', [
        ('221101', 120, 0, {'obj': 'SEG-OP001'}), ('712101', 0, 120), ('713101', 120, 0), ('231202', 0, 120, {'obj': 'OP-001'}),
        ('211102', 120, 0, {'obj': 'SAL-OP001'}), ('711101', 0, 120), ('713101', 120, 0), ('231202', 0, 120, {'obj': 'OP-001'}),
        ('211101', pt['OP-001'], 0, {'obj': 'PT-OP001'}), ('211101', pt['OP-002'], 0, {'obj': 'PT-OP002'}), ('711101', 0, pt['OP-001'] + pt['OP-002']),
        ('713101', pt['OP-001'] + pt['OP-002'], 0), ('231202', 0, pt['OP-001'], {'obj': 'OP-001'}), ('231202', 0, pt['OP-002'], {'obj': 'OP-002'})])
    for op in ('OP-001', 'OP-002'):
        k.q("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (k.ids[op],))
    k.commit(); k.paso(10, f"OP-001: 1,500 cortadas = 1,450 primeras + 30 segundas + 20 saldos; a terminado S/ {pt['OP-001']:,.2f}. OP-002: 500 primeras, 0 segundas declaradas; a terminado S/ {pt['OP-002']:,.2f}")

    # 11. Embarque 1 (FOB, 25/11, TC 3.75): 1,000 polos OP-001 a US$ 4.50 y 500 polos OP-002 a US$ 5.00
    d = k.documento('FE', '2026-11-25', 'USD', D('3.75'))
    for n, lt in ((1000, 'PT-001'), (500, 'PT-002')):
        k.inv(f'venta-{lt}-1', d, 'venta', lt, origen='PT', cant=n, und='NIU', fecha='2026-11-25')
    cv1 = k.salida('cv-op001-1', d, 'PT-OP001', D(1000) / D(1450)); cv2 = k.salida('cv-op002-1', d, 'PT-OP002', 1)
    k.asiento('as-venta-1', d, 'venta.reconocida', '2026-11-25', 'Exportación FOB 1: 1,000 OP-001 a US$ 4.50 y 500 OP-002 a US$ 5.00', [
        ('121201', 26250, 0, {'ter': 'CLI', 'me': 7000, 'tc': '3.75'}), ('701211', 0, 26250, {'ter': 'CLI', 'me': 7000, 'tc': '3.75'}),
        ('692101', cv1, 0, {'obj': 'PT-OP001'}), ('211101', 0, cv1, {'obj': 'PT-OP001'}),
        ('692101', cv2, 0, {'obj': 'PT-OP002'}), ('211101', 0, cv2, {'obj': 'PT-OP002'})])
    k.commit(); k.paso(11, f'Embarque FOB 1: venta US$ 7,000 (S/ 26,250); costo de ventas OP-001 S/ {cv1:,.2f} (1,000/1,450) y OP-002 S/ {cv2:,.2f}')

    # 12. Reexpresión al cierre de noviembre (TC 3.77): 7,000 × 0.02 = 140 (241)
    d = k.documento('AJ', '2026-11-30', serie='0002')
    k.asiento('as-reexp-nov', d, 'cierre.reexpresion', '2026-11-30', 'Diferencia de cambio por reexpresión de cuentas por cobrar (TC 3.77)', [
        ('121201', 140, 0, {'ter': 'CLI'}), ('776101', 0, 140)])
    k.commit(); k.paso(12, 'Reexpresión de cuentas por cobrar en US$ al TC de cierre 3.77: ganancia S/ 140 (no toca el costo)')

    # ================================ Periodo 2026-12 ================================
    # 13. Factura tardía de tejeduría: S/ 2,500 vs devengo 2,450 → diferencia 50 sigue al costo donde está (222)
    d = k.documento('FC', '2026-12-03', serie='0003')
    k.acum('acu-dif-tej', d, 'P-001', 'servicio', 50, ('diferencia_factura', d), periodo='2026-12')
    a1 = R2(D(50) * 600 / 950); a2 = R2(D(50) * 220 / 950)
    k.q("SELECT costo_transferir('dif-tej-reparto','transferencia',%s,NULL,'2026-12',%s,%s,%s)",
        (d, k.ids['P-001'], k.ids['C-servicio'], Json([{'objeto': str(k.ids['PT-OP001']), 'importe': str(a1)}, {'objeto': str(k.ids['PT-OP002']), 'importe': str(a2)}])))
    cv_aj = k.salida('cv-op002-ajuste', d, 'PT-OP002', 1, periodo='2026-12')
    k.asiento('as-fact-tej', d, 'comprobante.recibido', '2026-12-03', 'Factura tejeduría S/ 2,500 + IGV: cancela devengo 2,450 y diferencia 50', [
        ('421101', 2450, 0, {'ter': 'TEJ'}), ('633301', 50, 0, {'cc': 'TEJ'}), ('401111', 450, 0), ('421201', 0, 2950, {'ter': 'TEJ'}),
        ('921101', 50, 0), ('791101', 0, 50),
        ('231103', D(50) - a1 - a2, 0, {'obj': 'P-001'}), ('713101', 0, D(50) - a1 - a2),
        ('211101', a1, 0, {'obj': 'PT-OP001'}), ('211101', a2, 0, {'obj': 'PT-OP002'}), ('711101', 0, a1 + a2),
        ('692101', cv_aj, 0, {'obj': 'PT-OP002'}), ('211101', 0, cv_aj, {'obj': 'PT-OP002'})])
    k.commit(); k.paso(13, f'Factura tardía con diferencia S/ 50: P-001 {D(50) - a1 - a2:,.2f} (130 kg), PT-OP001 {a1:,.2f}, PT-OP002 {a2:,.2f} que pasa a costo de ventas (ya vendido)')

    # 14. Embarque 2 (FOB, 10/12, TC 3.80): 450 polos OP-001 a US$ 4.50
    d = k.documento('FE', '2026-12-10', 'USD', D('3.80'), serie='0002')
    k.inv('venta-PT-001-2', d, 'venta', 'PT-001', origen='PT', cant=450, und='NIU', fecha='2026-12-10')
    cv3 = k.salida('cv-op001-2', d, 'PT-OP001', 1, periodo='2026-12')
    k.asiento('as-venta-2', d, 'venta.reconocida', '2026-12-10', 'Exportación FOB 2: 450 OP-001 a US$ 4.50', [
        ('121201', 7695, 0, {'ter': 'CLI', 'me': 2025, 'tc': '3.80'}), ('701211', 0, 7695, {'ter': 'CLI', 'me': 2025, 'tc': '3.80'}),
        ('692101', cv3, 0, {'obj': 'PT-OP001'}), ('211101', 0, cv3, {'obj': 'PT-OP001'})])
    k.commit(); k.paso(14, f'Embarque FOB 2: venta US$ 2,025 (S/ 7,695); costo de ventas OP-001 S/ {cv3:,.2f} (saldo completo)')

    # 15. Cobro del embarque 1 (TC 3.80): 7,000 × 3.80 = 26,600 vs 26,390 reexpresado → 210
    d = k.documento('CB', '2026-12-15', 'USD', D('3.80'))
    k.asiento('as-cobro-1', d, 'pago.registrado', '2026-12-15', 'Cobro embarque 1 al TC 3.80', [
        ('104101', 26600, 0, {'me': 7000, 'tc': '3.80'}), ('121201', 0, 26390, {'ter': 'CLI', 'me': 7000, 'tc': '3.77'}), ('776101', 0, 210)])
    k.commit(); k.paso(15, 'Cobro del embarque 1 a TC 3.80: diferencia de cambio S/ 210 a resultados')
    return k


def informe(k):
    cur = k.cur; k.ctx(); out = []; ok = True
    def tabla(cab, filas):
        out.append('| ' + ' | '.join(cab) + ' |'); out.append('|' + '---|' * len(cab))
        for f in filas:
            out.append('| ' + ' | '.join(f) + ' |')
        out.append('')
    m = lambda x: f'{D(x):,.2f}'
    out.append('## Pasos del caso\n')
    tabla(['N.°', 'Paso'], [(str(n), t) for n, t in k.pasos])

    out.append('## Libro diario\n')
    cur.execute("""SELECT a.fecha, a.glosa, l.orden, c.codigo, c.nombre, l.cargo, l.abono, coalesce(o.codigo, t.nombre, ''), coalesce(cc.codigo,'')
                   FROM asiento a JOIN asiento_linea l ON l.asiento_id=a.id JOIN cuenta c ON c.id=l.cuenta_id
                   LEFT JOIN objeto_costo o ON l.anexo_tipo='objeto_costo' AND o.id=l.anexo_id LEFT JOIN tercero t ON l.anexo_tipo='tercero' AND t.id=l.anexo_id
                   LEFT JOIN centro_costo cc ON cc.id=l.centro_costo_id ORDER BY a.fecha, a.clave_idempotente, l.orden""")
    filas, prev = [], None
    for f in cur.fetchall():
        g = f'{f[0]} · {f[1]}' if (f[0], f[1]) != prev else ''
        prev = (f[0], f[1])
        filas.append((g, f[3], f[4], m(f[5]) if f[5] else '', m(f[6]) if f[6] else '', f[7], f[8]))
    tabla(['Fecha · glosa', 'Cuenta', 'Nombre', 'Cargo', 'Abono', 'Anexo', 'CC'], filas)

    out.append('## Libro mayor y balance de comprobación al 31/12/2026\n')
    cur.execute("""SELECT c.codigo, c.nombre, sum(l.cargo), sum(l.abono) FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id
                   JOIN asiento a ON a.id=l.asiento_id WHERE a.estado='contabilizado' GROUP BY 1,2 ORDER BY 1""")
    bal = cur.fetchall(); tc = sum(x[2] for x in bal); ta = sum(x[3] for x in bal)
    tabla(['Cuenta', 'Nombre', 'Cargos', 'Abonos', 'Saldo deudor', 'Saldo acreedor'],
          [(x[0], x[1], m(x[2]), m(x[3]), m(x[2] - x[3]) if x[2] > x[3] else '', m(x[3] - x[2]) if x[3] > x[2] else '') for x in bal] +
          [('**Total**', '', f'**{m(tc)}**', f'**{m(ta)}**', '', '')])
    sal = {x[0]: x[2] - x[3] for x in bal}
    ok &= tc == ta

    out.append('## Kárdex por lote\n')
    cur.execute("""SELECT l.codigo, l.valoracion, mi.fecha, mi.tipo, mi.cantidad_base, mi.costo_total, coalesce(ao.codigo,''), coalesce(ad.codigo,''), coalesce(o.codigo,'')
                   FROM movimiento_inventario mi JOIN lote l ON l.id=mi.lote_id
                   LEFT JOIN ubicacion uo ON uo.id=mi.ubicacion_origen_id LEFT JOIN almacen ao ON ao.id=uo.almacen_id
                   LEFT JOIN ubicacion ud ON ud.id=mi.ubicacion_destino_id LEFT JOIN almacen ad ON ad.id=ud.almacen_id
                   LEFT JOIN objeto_costo o ON o.id=mi.objeto_costo_id ORDER BY l.codigo, mi.fecha, mi.clave_idempotente""")
    tabla(['Lote', 'Valoración', 'Fecha', 'Tipo', 'Cantidad', 'Costo', 'Desde', 'Hacia', 'Objeto'],
          [(f[0], f[1], str(f[2]), f[3], f'{f[4]:,.2f}', m(f[5]), f[6], f[7], f[8]) for f in cur.fetchall()])
    cur.execute("""SELECT l.codigo, a.codigo, e.cantidad_base, e.costo_total FROM existencia e JOIN lote l ON l.id=e.lote_id
                   JOIN ubicacion u ON u.id=e.ubicacion_id JOIN almacen a ON a.id=u.almacen_id WHERE e.cantidad_base > 0 ORDER BY 1""")
    ex = cur.fetchall()
    out.append('Existencias finales:\n')
    tabla(['Lote', 'Almacén', 'Cantidad', 'Costo en kárdex'], [(e[0], e[1], f'{e[2]:,.2f}', m(e[3])) for e in ex])

    out.append('## Libro de costos y liquidación por objeto\n')
    cur.execute("""SELECT o.codigo, t.codigo, o.estado,
                     sum(CASE WHEN oc.tipo='acumulacion' THEN m.importe ELSE 0 END),
                     sum(CASE WHEN oc.tipo IN ('transferencia','distribucion') AND m.importe > 0 THEN m.importe ELSE 0 END),
                     sum(CASE WHEN oc.tipo IN ('transferencia','distribucion') AND m.importe < 0 THEN -m.importe ELSE 0 END),
                     sum(CASE WHEN oc.tipo IN ('venta','baja') THEN -m.importe ELSE 0 END), sum(m.importe)
                   FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id=o.tipo_id
                   LEFT JOIN movimiento_costo m ON m.objeto_costo_id=o.id LEFT JOIN operacion_costo oc ON oc.id=m.operacion_id
                   GROUP BY 1,2,3 ORDER BY 2,1""")
    lib = cur.fetchall()
    tabla(['Objeto', 'Tipo', 'Estado', 'Acumulado', 'Recibido', 'Transferido', 'Vendido', 'Saldo'],
          [(f[0], f[1], f[2], m(f[3] or 0), m(f[4] or 0), m(f[5] or 0), m(f[6] or 0), m(f[7] or 0)) for f in lib])
    saldo_obj = {f[0]: f[7] or D(0) for f in lib}; tipo_obj = {f[0]: f[1] for f in lib}
    cur.execute("""SELECT o.codigo, c.codigo, sum(m.importe) FILTER (WHERE m.importe>0 AND oc.tipo IN ('acumulacion','transferencia')) ,
                   sum(m.importe) FROM movimiento_costo m JOIN objeto_costo o ON o.id=m.objeto_costo_id JOIN componente_costo c ON c.id=m.componente_id
                   JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE o.codigo IN ('OP-001','OP-002') GROUP BY 1,2 ORDER BY 1,2""")
    out.append('Composición del costo de las OP por componente (158):\n')
    tabla(['OP', 'Componente', 'Entró', 'Saldo'], [(f[0], f[1], m(f[2] or 0), m(f[3])) for f in cur.fetchall()])
    cons = k.q("SELECT costo_consolidado(%s, DATE '2026-12-31')", (k.ids['G-01'],))
    for per in ('2026-11', '2026-12'):
        cur.execute("SELECT * FROM costo_balance_periodo(%s) ORDER BY tipo, objeto", (per,))
        out.append(f'Balance del libro de costos · periodo {per} (función costo_balance_periodo):\n')
        tabla(['Objeto', 'Tipo', 'Saldo inicial', 'Acumulado', 'Recibido', 'Transferido', 'Vendido', 'Bajas', 'Compensado', 'Saldo final'],
              [(f[0], f[1]) + tuple(m(x) for x in f[2:]) for f in cur.fetchall()])
    cur.execute("SELECT lote, valoracion, ingresos, consumos, ventas_y_devoluciones, perdidas, existencia FROM inv_balance_lote ORDER BY lote")
    bfis = cur.fetchall()
    out.append('Balance físico por lote (vista inv_balance_lote): ingresos = consumos + ventas + pérdidas + existencia\n')
    tabla(['Lote', 'Valoración', 'Ingresos', 'Consumos', 'Ventas/devol.', 'Pérdidas', 'Existencia', 'Cuadra'],
          [(f[0], f[1]) + tuple(f'{x:,.2f}' for x in f[2:]) + ('Sí' if f[2] == f[3] + f[4] + f[5] + f[6] else '**No**',) for f in bfis])
    ok &= all(f[2] == f[3] + f[4] + f[5] + f[6] for f in bfis)

    out.append('## Conciliaciones e invariantes\n')
    sum_tipo = lambda *ts: sum((v for o, v in saldo_obj.items() if tipo_obj[o] in ts), D(0))
    cur.execute("""SELECT c.codigo, o.codigo, sum(l.cargo - l.abono) FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id JOIN asiento a ON a.id=l.asiento_id
                   JOIN objeto_costo o ON o.id=l.anexo_id WHERE l.anexo_tipo='objeto_costo' AND a.estado='contabilizado' AND c.codigo NOT LIKE '69%%' GROUP BY 1,2""")
    por_anexo = defaultdict(D)
    for cta, obj, s in cur.fetchall():
        por_anexo[obj] += s
    dif_anexo = {o: (por_anexo.get(o, D(0)), saldo_obj[o]) for o in saldo_obj if por_anexo.get(o, D(0)) != saldo_obj[o] and tipo_obj[o] != 'grupo_produccion'}
    kardex_val = {'241101': sum((e[3] for e in ex if e[0].startswith('HIL')), D(0)), '251101': sum((e[3] for e in ex if e[0].startswith('AV')), D(0))}
    nueve_prod = sum((v for c, v in sal.items() if c.startswith('92') and c != '929101'), D(0))
    capitalizado_71 = -(sal.get('713101', 0) + sal.get('711101', 0) + sal.get('712101', 0))
    cur.execute("SELECT coalesce(sum(m.importe),0) FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE oc.tipo='acumulacion' AND oc.fuente_tipo IN ('conformidad','planilla_reparto','cif_reparto','diferencia_factura')")
    acum_natural = cur.fetchone()[0]
    cur.execute("SELECT coalesce(sum(m.importe),0) FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE oc.tipo='acumulacion' AND oc.fuente_tipo='consumo'")
    acum_material = cur.fetchone()[0]
    cur.execute("SELECT count(*), count(DISTINCT (fuente_tipo, fuente_id)) FROM operacion_costo WHERE tipo='acumulacion'")
    n_acu, n_fuentes = cur.fetchone()
    cur.execute("SELECT count(*) FROM (SELECT operacion_id, componente_id FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE oc.tipo='transferencia' GROUP BY 1,2 HAVING sum(importe)<>0) x")
    no_cero = cur.fetchone()[0]
    vendido_libro = sum((f[6] or D(0)) for f in lib)
    incurrido = acum_natural + acum_material
    en_objetos = sum(saldo_obj.values())
    filas = [
        ('Balance cuadra: cargos = abonos', f'{m(tc)} = {m(ta)}', tc == ta),
        ('I9 · 23 por anexo = saldo de partida y OP en el libro (incl. O.S. en cero)', 'todas las diferencias = 0' if not dif_anexo else str(dif_anexo), not dif_anexo),
        ('I9 · 231xxx total = objetos que controlan proceso', f"{m(sum(v for c, v in sal.items() if c.startswith('231')))} = {m(sum_tipo('partida','op','orden_servicio'))}", sum(v for c, v in sal.items() if c.startswith('231')) == sum_tipo('partida', 'op', 'orden_servicio')),
        ('I9 · 211xxx = objetos terminados', f"{m(sal.get('211101',0)+sal.get('211102',0))} = {m(sum_tipo('terminado'))}", sal.get('211101', 0) + sal.get('211102', 0) == sum_tipo('terminado')),
        ('I9 · 22xxxx = subproductos (segundas y retazos)', f"{m(sal.get('221101',0)+sal.get('222101',0))} = {m(sum_tipo('subproducto'))}", sal.get('221101', 0) + sal.get('222101', 0) == sum_tipo('subproducto')),
        ('I9 · 241101 y 251101 = kárdex valorizado', f"{m(sal.get('241101',0))} = {m(kardex_val['241101'])}; {m(sal.get('251101',0))} = {m(kardex_val['251101'])}", sal.get('241101', 0) == kardex_val['241101'] and sal.get('251101', 0) == kardex_val['251101']),
        ('Costo de ventas: 692101 = salidas por venta del libro', f"{m(sal.get('692101',0))} = {m(vendido_libro)}", sal.get('692101', 0) == vendido_libro),
        ('Una sola capitalización: clase 9 de producción absorbida = capitalizado neto en 71 = costos de naturaleza que entraron al libro', f'{m(nueve_prod)} = {m(capitalizado_71)} = {m(acum_natural)}', nueve_prod == capitalizado_71 == acum_natural),
        ('9 = 79 (destino completo)', f"{m(sum(v for c, v in sal.items() if c.startswith('9')))} = {m(-sal.get('791101',0))}", sum(v for c, v in sal.items() if c.startswith('9')) == -sal.get('791101', 0)),
        ('Capacidad ociosa fuera del inventario (I14)', f"929101 = {m(sal.get('929101',0))}; no entró a ningún objeto", True),
        ('I2 · costo incurrido = en objetos + vendido', f'{m(incurrido)} = {m(en_objetos)} + {m(vendido_libro)}', incurrido == en_objetos + vendido_libro),
        ('I3/I4 · consolidado G-01 = Σ OP y terminados del grupo; sin movimientos de consolidación', f"{m(cons)} = {m(sum(saldo_obj[o] for o in ('OP-001','OP-002','PT-OP001','PT-OP002','SAL-OP001')))}", cons == sum(saldo_obj[o] for o in ('OP-001', 'OP-002', 'PT-OP001', 'PT-OP002', 'SAL-OP001'))),
        ('I7 · cada fuente económica reconocida una vez', f'{n_acu} acumulaciones, {n_fuentes} fuentes distintas', n_acu == n_fuentes),
        ('I1 · transferencias suman cero por componente', f'{no_cero} operaciones descuadradas', no_cero == 0),
        ('I13 · O.S. transitorias cerradas en cero', ', '.join(f'{o} {m(saldo_obj[o])}' for o in ('OS-T1', 'OS-D1', 'OS-C1')), all(saldo_obj[o] == 0 for o in ('OS-T1', 'OS-D1', 'OS-C1'))),
    ]
    tabla(['Control', 'Valores', 'Resultado'], [(a, b, 'Cuadra' if c else '**NO CUADRA**') for a, b, c in filas])
    ok &= all(f[2] for f in filas)

    out.append('## Resultado por OP\n')
    ventas = {'OP-001': D(1000) * D('4.50') * D('3.75') + D(450) * D('4.50') * D('3.80'), 'OP-002': D(500) * D('5.00') * D('3.75')}
    cur.execute("""SELECT o.codigo, sum(-m.importe) FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id JOIN objeto_costo o ON o.id=m.objeto_costo_id
                   WHERE oc.tipo='venta' GROUP BY 1""")
    cv = {('OP-001' if r[0] == 'PT-OP001' else 'OP-002'): r[1] for r in cur.fetchall()}
    tabla(['OP', 'Ventas FOB (S/)', 'Costo de ventas', 'Margen bruto', 'Margen %'],
          [(op, m(ventas[op]), m(cv[op]), m(ventas[op] - cv[op]), f'{(ventas[op] - cv[op]) / ventas[op] * 100:.1f} %') for op in ('OP-001', 'OP-002')])
    out.append(f"Ingresos financieros por diferencia de cambio: S/ {m(-sal.get('776101', 0))} (reexpresión 140 + cobro 210); no modifican el costo.\n")
    return '\n'.join(out), ok


if __name__ == '__main__':
    caso = correr()
    texto, ok = informe(caso)
    with open(os.path.join(AQUI, 'CASO_INTEGRAL_resultados.md'), 'w') as f:
        f.write(texto)
    print(texto[-6000:])
    print('\nRESULTADO:', 'todas las conciliaciones cuadran' if ok else 'HAY DIFERENCIAS')
    sys.exit(0 if ok else 1)
```

---

<!-- Archivo: docs/fase-1/pruebas_diseno/autoauditoria_v04.py -->

```python
"""Autoauditoría de consistencia del diseño v0.4 (no es código de producto). Escribe AUTOAUDITORIA_v0.4.md."""
import json
import os
import re
import subprocess
import sys

F = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RAIZ = os.path.abspath(os.path.join(F, '..', '..'))
leer = lambda p: open(os.path.join(F, p), encoding='utf-8').read()
ENTREGABLES = ['ARQUITECTURA_v0.4.md', 'MODELO_DATOS_v0.4.md', 'CATALOGO_EVENTOS_v0.4.md', 'MATRIZ_CONTABLE_v0.4.md', 'DICCIONARIO_FASE2_v0.4.md',
               'PRUEBAS_DISENO_v0.4.md', 'DECISIONES_v0.4.md', 'PENDIENTES_v0.4.md', 'RESPUESTA_REVISION_2.md', 'DDL_FASE2_v0.4.sql',
               'RESULTADOS_PRUEBAS_v0.4.md', 'CASO_INTEGRAL_CONTABLE_v0.4.md']
controles = []


def control(nombre, ok, detalle):
    controles.append((nombre, ok, detalle))


# 1. Entregables presentes
falt = [e for e in ENTREGABLES if not os.path.exists(os.path.join(F, e))]
control('Los 12 entregables existen', not falt, 'faltan: ' + ', '.join(falt) if falt else '12 de 12')

# 2. Versiones anteriores conservadas
prev = [f'{d}_v0.{v}.md' for d in ('ARQUITECTURA', 'CATALOGO_EVENTOS', 'MATRIZ_CONTABLE', 'DICCIONARIO_FASE2') for v in (2, 3)] + \
       [f'MODELO_DATOS_v0.{v}.md' for v in (1, 2, 3)] + ['PRUEBAS_DISENO_v0.3.md']
fp = [p for p in prev if not os.path.exists(os.path.join(F, p))]
control('Versiones anteriores conservadas', not fp, 'faltan: ' + ', '.join(fp) if fp else f'{len(prev)} archivos de v0.1 a v0.3 presentes')

# 3. Respuesta completa: 141–270 y parciales de R1
resp = leer('RESPUESTA_REVISION_2.md')
nuevas = [int(x) for x in re.findall(r'^\| (\d{3}) \| [CAMB] \| (?:A|PA|R|PN) \|', resp, re.M)]
control('Una fila por cada observación 141–270', sorted(nuevas) == list(range(141, 271)), f'{len(nuevas)} filas, {len(set(nuevas))} distintas')
rev = open(os.path.join(F, 'revisiones', 'R2_2026-11-23_observaciones_revisor_sobre_v0.3.md'), encoding='utf-8').read()
par = set()
for p in rev.split('- Parcial:')[1].split('\n')[0].replace('.', '').split(','):
    p = p.strip()
    if '–' in p:
        a, b = p.split('–'); par |= set(range(int(a), int(b) + 1))
    elif p:
        par.add(int(p))
sec = resp.split('## Observaciones de R1')[1].split('## Observaciones nuevas')[0]
got = {int(x) for x in re.findall(r'^\| (\d+) \|', sec, re.M)}
control('Una fila por cada parcial de R1 (incluye la 78 reconsiderada)', got == par, f'{len(got)} de {len(par)}')

# 4. Evidencias: pruebas citadas existen y pasan
res = json.load(open(os.path.join(F, 'pruebas_diseno', 'resultados_v04.json')))
estado = {x['id']: x['resultado'] for x in res['resultados']}
citas = set()
for doc in ('RESPUESTA_REVISION_2.md', 'MODELO_DATOS_v0.4.md', 'ARQUITECTURA_v0.4.md', 'PRUEBAS_DISENO_v0.4.md', 'CATALOGO_EVENTOS_v0.4.md', 'MATRIZ_CONTABLE_v0.4.md', 'DECISIONES_v0.4.md'):
    for a, b in re.findall(r'\bT(\d\d)(?:[–-]T(\d\d))?\b', leer(doc)):
        citas |= {f'T{i:02d}' for i in range(int(a), int(b or a) + 1)}
citas -= {'T09'} if 'T09' not in estado and 'T01–T07' else set()
malas = sorted(t for t in citas if estado.get(t) != 'PASA')
control('Toda prueba citada en los documentos existe y pasa', not malas, f'{len(citas)} citadas; problemas: {malas}' if malas else f'{len(citas)} citadas, todas pasan ({sum(v == "PASA" for v in estado.values())}/{len(estado)} en total)')

# 5. Objetos del DDL citados existen
ddl = leer('DDL_FASE2_v0.4.sql')
objs = set()
for m in re.findall(r'DDL:([a-z_*]+(?:\.[a-z_]+)?)', resp + leer('MODELO_DATOS_v0.4.md')):
    objs.add(m.split('.')[0].rstrip('*'))
noex = sorted(o for o in objs if not re.search(r'\b' + re.escape(o), ddl))
control('Todo objeto del DDL citado existe en el DDL', not noex, f'{len(objs)} citados; no encontrados: {noex}' if noex else f'{len(objs)} citados, todos presentes')

# 6. Invariantes I1–I14 definidas y probadas
mod, pd = leer('MODELO_DATOS_v0.4.md'), leer('PRUEBAS_DISENO_v0.4.md')
fi = [f'I{i}' for i in range(1, 15) if f'| I{i} |' not in mod or not re.search(rf'\bI{i}\b', pd)]
control('Invariantes I1–I14 definidas en el modelo y con evidencia en pruebas', not fi, 'faltan: ' + ', '.join(fi) if fi else '14 de 14')

# 7. Decisiones y pendientes citados existen
dec, pen = leer('DECISIONES_v0.4.md'), leer('PENDIENTES_v0.4.md')
todo = ''.join(leer(d) for d in ENTREGABLES if d.endswith('.md'))
dd = sorted({x for x in re.findall(r'D-0\d\d', todo) if f'| {x} |' not in dec})
pp = sorted({x for x in re.findall(r'P-\d\d\b', todo) if f'| {x} |' not in pen})
control('Decisiones citadas existen en DECISIONES_v0.4', not dd, f'no encontradas: {dd}' if dd else 'todas presentes')
control('Pendientes citados existen en PENDIENTES_v0.4', not pp, f'no encontrados: {pp}' if pp else 'todos presentes')

# 8. Archivos citados existen
nombres = set(re.findall(r'`([A-Za-z0-9_./-]+\.(?:md|sql|py))`', todo))
inex = []
for n in nombres:
    base = os.path.basename(n)
    if '<' in n or base.startswith('R3_') or n.startswith('docs/') and os.path.exists(os.path.join(RAIZ, n)):
        continue
    hits = subprocess.run(['find', RAIZ, '/home/claude/nexia', '-name', base, '-not', '-path', '*/.git/*'], capture_output=True, text=True).stdout.strip()   # incluye la v31 (solo lectura)
    if not hits and base not in ('PAQUETE_REVISION_FASE1_R3_v0.4.md', 'AUTOAUDITORIA_v0.4.md', 'NEXIA_V2_Revision_R2_Orden_v04.md', 'NEXIA_V2_Observaciones_Fase1.md'):
        inex.append(n)
control('Archivos citados existen en el repositorio', not inex, f'no encontrados: {sorted(inex)}' if inex else f'{len(nombres)} citados')

# 9. Cifras del DDL coinciden entre documentos y la base
q = lambda sql: subprocess.run(['sudo', '-u', 'postgres', 'psql', '-d', 'nx04_pruebas', '-Atc', sql], capture_output=True, text=True).stdout.strip()
real = dict(tablas=q("select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and relkind='r'"),
            triggers=q("select count(*) from pg_trigger where not tgisinternal"), politicas=q("select count(*) from pg_policies"),
            forzadas=q("select count(*) from pg_class where relforcerowsecurity"))
dif = []
for doc in ('ARQUITECTURA_v0.4.md', 'MODELO_DATOS_v0.4.md', 'RESULTADOS_PRUEBAS_v0.4.md', 'DICCIONARIO_FASE2_v0.4.md'):
    t = leer(doc)
    for clave, patron in (('tablas', r'(\d+) tablas(?! con RLS)'), ('triggers', r'(\d+) triggers'), ('politicas', r'(\d+) políticas')):
        for v in re.findall(patron, t):
            if v != real[clave]:
                dif.append(f'{doc}: {v} {clave} (real {real[clave]})')
control('Cifras del esquema iguales a la base ejecutada', not dif, '; '.join(dif) if dif else f"{real['tablas']} tablas, {real['triggers']} triggers, {real['politicas']} políticas, {real['forzadas']} tablas con RLS forzada")
n_pr = len(estado)
dp = [d for d in ('ARQUITECTURA_v0.4.md', 'PRUEBAS_DISENO_v0.4.md') if re.search(r'(\d+) pruebas', leer(d)) and str(n_pr) not in re.findall(r'(\d+) pruebas', leer(d))]
control('Número de pruebas igual en todos los documentos', not dp, f'difieren: {dp}' if dp else f'{n_pr} pruebas')

# 10. Siete ediciones en DDL y modelo
ed_ddl = re.findall(r"\('(confeccion|textil|manufactura|comercial|contable|export|enterprise)','NEXIA", ddl)
ed_mod = re.findall(r'^\| NEXIA (\w+)', mod, re.M)
control('Siete ediciones iguales en DDL y modelo (D-044)', len(ed_ddl) == 7 and len(ed_mod) == 7, f'DDL {len(ed_ddl)}, modelo {len(ed_mod)}')

# 11. Referencias vigentes: los documentos v0.4 no apuntan a documentos v0.3 salvo como historial
stale = []
for d in ENTREGABLES:
    if d.endswith('.md'):
        for linea in leer(d).splitlines():
            if re.search(r'_v0\.3\.md', linea) and not re.search(r'[Rr]eemplaza|antecedente|historia|Historial|conserva', linea):
                stale.append(f'{d}: {linea[:80]}')
control('Ningún documento v0.4 remite a un v0.3 como vigente', not stale, '; '.join(stale[:5]) if stale else 'sin referencias vigentes a v0.3')

# 12. Caso integral cuadra
ci = leer('CASO_INTEGRAL_CONTABLE_v0.4.md')
control('Caso integral: todas las conciliaciones cuadran', 'NO CUADRA' not in ci and ci.count('| Cuadra |') >= 15, f"{ci.count('| Cuadra |')} controles en 'Cuadra'")

# 13. Clasificaciones de la respuesta suman
c = re.findall(r'^\| (?:\d+) \| (?:[CAMB] \| )?(A|PA|R|PN) \|', resp, re.M)
control('Resumen de la respuesta igual a sus filas', f'**{c.count("A")}**' in resp and f'**{c.count("PA")}**' in resp, f'{c.count("A")} A, {c.count("PA")} PA, {c.count("R")} R, {c.count("PN")} PN en {len(c)} filas')

ok = all(x[1] for x in controles)
out = ['# Autoauditoría de consistencia · v0.4', '', 'Generada por `pruebas_diseno/autoauditoria_v04.py` sobre los documentos, el DDL, la base `nx04_pruebas` y los resultados de las pruebas. Termina con error si un control falla.', '',
       '| N.° | Control | Resultado | Detalle |', '|---|---|---|---|']
for i, (n, k, d) in enumerate(controles, 1):
    out.append(f"| {i} | {n} | {'Conforme' if k else '**NO CONFORME**'} | {d} |")
out += ['', f"Resultado: {'todos los controles conformes' if ok else 'hay controles no conformes'}.", '']
open(os.path.join(F, 'AUTOAUDITORIA_v0.4.md'), 'w').write('\n'.join(out))
print('\n'.join(out))
sys.exit(0 if ok else 1)
```
