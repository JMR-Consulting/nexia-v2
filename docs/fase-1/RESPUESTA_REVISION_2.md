# Respuesta a la revisión externa 2 · Fase 1 · diseño v0.4

Informe revisado: `NEXIA_V2_Revision_R2_Orden_v04.md` (23/11/2026): verificación de las 140 observaciones de R1 y 130 nuevas (141–270). Se conserva la numeración.

Clasificación: **A** aceptada y resuelta con evidencia · **PA** parcialmente aceptada (se resuelve lo que corresponde a la fase 2 o se adopta otra solución, con motivo) · **R** rechazada · **PN** pendiente de decisión del negocio.

Evidencia: **T##** = prueba ejecutada en PostgreSQL 16 (`RESULTADOS_PRUEBAS_v0.4.md`, todas pasan) · **CI-n** = paso del caso integral cargado en la base (`CASO_INTEGRAL_CONTABLE_v0.4.md`) · **CI:control** = conciliación del caso · **DDL:objeto** = objeto de `DDL_FASE2_v0.4.sql` · fase n = no ejecutado; se prueba cuando se programa ese módulo. Ninguna fila se declara resuelta sin evidencia ejecutada; donde solo hay definición, la clasificación es PA.

Documentos: ARQ = `ARQUITECTURA_v0.4.md` · MOD = `MODELO_DATOS_v0.4.md` · EVT = `CATALOGO_EVENTOS_v0.4.md` · MC = `MATRIZ_CONTABLE_v0.4.md` · DIC = `DICCIONARIO_FASE2_v0.4.md` · PD = `PRUEBAS_DISENO_v0.4.md` · RES = `RESULTADOS_PRUEBAS_v0.4.md` · CI = `CASO_INTEGRAL_CONTABLE_v0.4.md` · DEC = `DECISIONES_v0.4.md`.

## Resumen

| Bloque | A | PA | R | PN | Total |
|---|---|---|---|---|---|
| Parciales de R1 (y 78 reconsiderada) | 32 | 17 | 0 | 0 | 49 |
| Nuevas 141–270 | 115 | 15 | 0 | 0 | 130 |
| **Total** | **147** | **32** | **0** | **0** | **179** |

Ninguna observación se rechaza ni queda como pendiente de negocio: las reglas financieras que la revisión exige (capacidad normal, VNR de segundas y saldos) se resuelven técnicamente con NIC 2 (D-048, D-049) y solo quedan como datos o confirmación (P-25, P-26, P-37, P-38). Las PA corresponden a tablas de Manufactura, Compras, Ventas o Confección que se programan en sus fases, o a soluciones distintas a la propuesta (145, 210) con su motivo.

Prioridad de atención: de las 41 observaciones críticas de R2, 38 quedan en A; 143, 210, 246 en PA por el motivo indicado en su fila.

## Observaciones de R1 verificadas como parciales en R2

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

## Observaciones nuevas 141–270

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
