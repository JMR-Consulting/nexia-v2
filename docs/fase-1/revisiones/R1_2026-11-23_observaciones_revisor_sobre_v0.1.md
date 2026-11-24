# NEX.IA V2 --- Revisión externa de Fase 1

Documento: paquete_revision_fase1.md (23/11/2026). Revisión de diseño, no de código. Las referencias tributarias y cuentas deben validarse contra normativa vigente y plan empresarial.

## Núcleo y trazabilidad

  ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                N.° Sección del documento   Observación                                                    Gravedad      Propuesta concreta
  ----------------- ----------------------- -------------------------------------------------------------- ------------- -----------------------------------------------------------------------
                  1 Núcleo                  No se explicita empresa_id en transacciones.                   Crítica       Incorporar empresa_id, integridad por tenant y RLS.

                  2 OP                      Falta objeto de costo genérico D-005.                          Alta          Crear objeto_costo con tipo, origen y estado.

                  3 Grupo producción        No se distribuyen partidas compartidas.                        Crítica       Relacionar partida--OP con cantidades, costos y reservas.

                  4 Caja packing            No identifica paquetes efectivamente encajados.                Crítica       Crear detalle de caja y asignación caja--paquete con cantidades.

                  5 Lotes                   Falta genealogía hilado--tela.                                 Crítica       Crear transformación con entradas y salidas muchos a muchos.

                  6 Certificados            Un certificado por lote no cubre múltiples esquemas.           Alta          Crear lote_certificado y alcance con vigencia e instalación.

                  7 Tela comprada           Certificado de tela no demuestra origen del hilo.              Alta          Registrar genealogía externa y evidencias faltantes.

                  8 Consumo corte           Falta vínculo explícito con tizado y rollos.                   Alta          Vincular tizado, componente, lote, rollo y movimiento.

                  9 Paquete                 No contempla divisiones y fusiones.                            Alta          Registrar genealogía de paquetes con cantidades y motivo.

                 10 Movimiento paquete      Faltan origen, destino, OS y responsables.                     Alta          Registrar custodios, guías y recepción confirmada.

                 11 Acabado                 Falta orden de acabado.                                        Alta          Crear órdenes, operaciones, paquetes, inspecciones y reprocesos.

                 12 Ingreso terminado       Pierde procedencia del paquete.                                Crítica       Vincular lote terminado, paquete, acabado y calidad.

                 13 Lote tela               Un almacén y saldo no representan distribución física.         Alta          Separar identidad, movimientos, ubicación, propiedad y valor.

                 14 Estilo versión          No se congelan estándares históricos.                          Alta          Versionar BOM, ruta, consumos y tarifas.

                 15 Modalidad mixta         Una modalidad por orden no permite asignaciones mixtas.        Alta          Asignar cantidades por proceso, paquete, planta y taller.

                 16 Propiedad material      Una OP puede mezclar material propio y ajeno.                  Crítica       Registrar propietario y custodio por lote y movimiento.

                 17 Segundas                Falta disposición posterior.                                   Alta          Registrar almacenamiento, reproceso, venta, destrucción y devolución.

                 18 Saldo prenda            No se vincula contrato específico.                             Alta          Registrar contrato, versión, retención y excepciones.

                 19 Ítem                    Faltan unidades alternativas y conversiones.                   Alta          Crear conversiones por ítem y cantidades normalizadas.

                 20 Documento               Un asiento_id no cubre ajustes y extornos.                     Alta          Relacionar documento con múltiples asientos mediante eventos.

                 21 PO--OP                  ¿Cómo se vinculan reposiciones, adicionales y cancelaciones?   Alta          Definir relaciones por línea y revisiones comerciales.
  ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## Desmontaje D-013

  ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                N.° Sección del documento   Observación                                                 Gravedad      Propuesta concreta
  ----------------- ----------------------- ----------------------------------------------------------- ------------- -------------------------------------------------------------------
                 22 Núcleo                  D-013 y el modelo discrepan sobre servicios obligatorios.   Crítica       Definir núcleo, infraestructura compartida y módulos licenciados.

                 23 Tipo documento          Depende de plantilla contable opcional.                     Crítica       Contabilidad debe poseer asociación evento--plantilla.

                 24 Documento               asiento_id introduce dependencia contable.                  Alta          Mantener proyección contable mediante contrato público.

                 25 Inventarios             Riesgo de dos kárdex para el mismo material.                Crítica       Un único propietario de movimientos y servicio básico compartido.

                 26 Orden confección        Puede duplicar obligaciones de Compras.                     Alta          Separar orden operativa de contractual y vincularlas.

                 27 Evento                  Un estado no sirve para varios consumidores.                Crítica       Outbox y estado por suscriptor con intentos y errores.

                 28 Activación posterior    No se define recuperación histórica.                        Crítica       Definir fecha de corte con saldos o replay autorizado.

                 29 Confirmación            Bloqueo contable y asincronía no reconciliados.             Crítica       Definir validaciones sincrónicas y estados pendientes explícitos.

                 30 Atomicidad              No se garantiza publicación junto al documento.             Crítica       Transactional Outbox en la misma transacción.

                 31 Idempotencia            Riesgo de duplicados y desorden.                            Crítica       UUID, versión, secuencia y unicidad por consumidor.

                 32 Referencias             Sin FK pueden existir referencias inválidas.                Alta          Validar por contratos y proyecciones locales por empresa.

                 33 Confección sola         Depende de OP y corte externos.                             Crítica       Admitir orden recibida, ficha simplificada y material ajeno.

                 34 Contabilidad sola       ¿Cómo opera sin Compras ni Ventas?                          Alta          Definir registro manual, importación y saldos iniciales.

                 35 Desactivación           No se regulan operaciones abiertas.                         Alta          Estados activo, cierre, suspendido y consulta histórica.

                 36 Contratos               Eventos sin esquemas ni versiones.                          Alta          Catálogo formal de eventos, campos, unidades y correcciones.

                 37 Fases 3--4              Riesgo de desmontar después de construir.                   Alta          Probar ediciones aisladas desde fase 2.
  ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## Asientos PCGE

  -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                N.° Sección del documento    Observación                                                Gravedad      Propuesta concreta
  ----------------- ------------------------ ---------------------------------------------------------- ------------- ---------------------------------------------------------------------------
                 38 D-004                    ¿Cuál es el plan maestro de seis dígitos?                  Alta          Adjuntar catálogo con naturaleza, jerarquía y anexos.

                 39 Salida tela              23/23 no cubre todos los orígenes.                         Crítica       Parametrizar según clasificación y propiedad del inventario.

                 40 Mano de obra             Parte diario puede duplicar pasivo de planilla.            Crítica       Devengar desde planilla y distribuir mediante partes.

                 41 Cuenta 621201            6212 corresponde a comisiones, no jornales genéricos.      Alta          Usar extensión de 6211 para sueldos y salarios.

                 42 Mano de obra             Faltan beneficios y aportes patronales.                    Alta          Incorporar devengos laborales y distribución a OP.

                 43 Factura taller           Falta IGV en plantilla 6333/42.                            Alta          Separar base 633301, IGV recuperable 401111 y total 421201 según plan.

                 44 Servicios taller         Factura tardía subvalúa OP.                                Crítica       Devengar por conformidad y regularizar sin duplicar.

                 45 Destino 9/79             911101 genérica no diferencia naturaleza y destino.        Alta          Configurar cuentas analíticas por proceso y centro.

                 46 Capitalización           Riesgo de duplicar clase 9 y cuenta 23.                    Crítica       Conciliar naturaleza, destino y capitalización única.

                 47 Envío taller             Traslado no equivale a transformación.                     Alta          Separar custodia de transferencia de proceso.

                 48 Recepción taller         No distingue parciales y rechazos.                         Alta          Transferir costo de unidades aceptadas y conservar saldo.

                 49 Ingreso terminado        21/711 y 713/23 sin importe definido.                      Alta          Usar mismo costo aprobado de unidades terminadas.

                 50 Indirectos               No concilia fondo previo con absorción.                    Crítica       Registrar fondo, absorbido, no absorbido y regularización.

                 51 Embarque                 691101 corresponde a mercaderías.                          Crítica       Usar extensión 6921 para productos terminados, según plan.

                 52 Embarque                 Despacho no siempre equivale a transferencia de control.   Alta          Separar fechas y reconocer costo junto al ingreso.

                 53 Segundas                 Sin asiento no cubre deterioros ni pérdidas.               Crítica       Eventos separados de clasificación, deterioro y disposición.

                 54 Mermas                   No distingue normales y anormales.                         Crítica       Excluir pérdidas anormales del costo capitalizable.

                 55 Desmedros                Falta desvalorización y baja.                              Alta          Definir 69/29 según naturaleza y baja sin duplicar gasto.

                 56 Devoluciones proveedor   Faltan reversión y ajuste fiscal.                          Alta          Vincular devolución y nota de crédito al comprobante original.

                 57 Descuentos taller        Nota de débito no es mecanismo universal.                  Alta          Distinguir nota de crédito, penalidad e indemnización.

                 58 Ajustes inventario       Faltan sobrantes y faltantes.                              Alta          Plantillas por tipo con autorización y sustento.

                 59 Muestras                 Faltan plantillas cobrables y gratuitas.                   Alta          Separar costo de ventas, gasto comercial e IGV aplicable.

                 60 Maquila                  No define contabilidad de servicio con material ajeno.     Crítica       Excluir material ajeno y reconocer costos propios e ingresos de servicio.

                 61 Extornos                 No se regulan anulaciones ni reaperturas.                  Alta          Eventos compensatorios sin eliminar asientos.

                 62 Plantillas               Falta vigencia y versión.                                  Alta          Guardar versión aplicada por asiento.

                 63 Asiento línea            Falta partida doble, precisión y redondeo.                 Alta          NUMERIC y validación cargos igual abonos.
  -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## Costeo y liquidación

  ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                N.° Sección del documento   Observación                                                    Gravedad      Propuesta concreta
  ----------------- ----------------------- -------------------------------------------------------------- ------------- -------------------------------------------------------------------------------------
                 64 D-018/D-025             Costo por embarque y saldo cero no reconciliados.              Crítica       Calcular ajustes por diferencia acumulada entre costo, ventas e inventario.

                 65 Embarques parciales     Costos nuevos pueden quedar sin distribuir.                    Crítica       Costo acumulado objetivo menos costo reconocido, repartiendo ajustes.

                 66 Saldos cero             Valor comercial positivo no justifica costo cero bajo NIC 2.   Crítica       Separar costo gerencial y financiero; evaluar materialidad y VNR.

                 67 Segundas                Valor recuperable puede distorsionar margen.                   Alta          Definir política de asignación según naturaleza y VNR.

                 68 Indirectos              Minutos reales sin capacidad normal sobrevaloran inventario.   Crítica       Separar fijos y variables; gasto por capacidad ociosa no absorbida.

                 69 Minutos                 No distingue propios, estándar, reales y facturados.           Alta          Fondos separados; no cargar instalaciones propias a terceros sin causalidad.

                 70 Minuto propio           No distingue espera, mantenimiento y ociosidad.                Alta          Definir denominadores y tratamiento de tiempos improductivos.

                 71 Ticket y parte          Riesgo de duplicar minutos.                                    Crítica       Fuente primaria y conciliación, no suma independiente.

                 72 Tasa minuto             Falta planta, proceso y versión.                               Alta          Incluir fondo, centro, capacidad y versión aprobada.

                 73 Liquidación             Falta registro detallado de componentes de costo.              Crítica       Crear movimiento_costo inmutable con origen, rubro, importe y periodo.

                 74 Liquidación             Faltan saldos iniciales y finales.                             Crítica       Conciliar entradas, agregados, transferencias, pérdidas y saldos.

                 75 OP parcial              Costo total no debe imputarse a prendas terminadas.            Crítica       Separar WIP, terminado y ventas; unidades equivalentes cuando proceda.

                 76 Partidas compartidas    Falta método de distribución.                                  Alta          Asignar por kg consumidos y conservar costo remanente.

                 77 Valorización            ¿Qué método se aplicará por inventario?                        Crítica       Aprobar promedio, PEPS o identificación específica según corresponda.

                 78 Prendas primera         Unidades pueden tener costos heterogéneos.                     Alta          Ponderar por consumo y minutos si diferencias significativas.

                 79 Facturas tardías        No hay tratamiento después de embarque o cierre.               Crítica       Provisiones y ajustes entre inventario y ventas; distinguir errores y estimaciones.

                 80 Reapertura OP           No se define efecto sobre asientos históricos.                 Crítica       Liquidaciones versionadas, autorización y compensaciones.

                 81 Reprocesos              Faltan órdenes y costos de reproceso.                          Alta          Vincular paquete, defecto, consumos y tratamiento normal/anormal.

                 82 Costo venta OP          Falta línea de embarque y unicidad.                            Alta          Registrar lote, línea, versión y clave única.

                 83 Moneda extranjera       No se define tipo de cambio ni diferencias.                    Alta          Reconocimiento inicial y diferencias separadas.

                 84 Prueba fase 3           Una OP no prueba el motor.                                     Alta          Conciliar múltiples OP, reservas, parciales, pérdidas y reaperturas.

                 85 OP cancelada            ¿Qué pasa sin ventas que absorban costo?                       Crítica       Definir recuperación, deterioro y VNR sin dividir por cero.
  ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## Control tributario e interno

  ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                N.° Sección del documento   Observación                                                Gravedad      Propuesta concreta
  ----------------- ----------------------- ---------------------------------------------------------- ------------- -----------------------------------------------------------------------
                 86 Regla alerta            Base legal sin vigencia.                                   Alta          Versionar norma, artículo, condiciones y validación.

                 87 Mermas                  Estándar interno no acredita deducibilidad.                Alta          Controlar informe técnico y requisitos del art. 21 c) Reglamento LIR.

                 88 Desmedros               Regla general no contempla modalidades legales.            Alta          Expediente con comunicación, valorización y acreditación aplicable.

                 89 Muestras                No toda entrega gratuita es retiro gravado.                Alta          Parametrizar excepciones, límites y condiciones IGV.

                 90 Detracciones            12 % indiscriminado puede ser incorrecto.                  Alta          Catálogo SPOT con código, tasa, umbral, excepciones y vigencia.

                 91 Detracciones            Falta oportunidad de depósito y crédito fiscal.            Alta          Registrar vencimiento, depósito y periodo de crédito.

                 92 Bancarización           No distingue pagos parciales ni moneda.                    Alta          Evaluar obligación total y medios admitidos según Ley 28194.

                 93 Operaciones reales      Expediente completo no prueba prestación.                  Alta          Cruzar capacidad, materiales, producción, comprobantes y pagos.

                 94 Capacidad taller        Faltan máquinas y turnos.                                  Alta          Registrar capacidad histórica declarada y verificada.

                 95 Subcontratación         No se contempla taller subcontratado.                      Alta          Registrar autorización, custodia y establecimientos efectivos.

                 96 Guías                   Falta modelo GRE.                                          Alta          Contratos con origen, destino, transportista, cantidades y estado.

                 97 Proveedores             Estado RUC no cubre todo el sustento.                      Alta          Consultas históricas y validez de comprobantes.

                 98 Comprobantes            Falta validación electrónica y notas.                      Alta          Eventos de validación, anulaciones y conciliación tributaria.

                 99 Drawback                No toda exportación solicita restitución.                  Alta          Activar control solo para acogidas y registrar insumos elegibles.

                100 Exportación             Falta saldo a favor exportador.                            Alta          Contratos de compras, ventas, DAM y conciliación mensual.

                101 Valor mercado           Falta fuente de precio de saldos.                          Media         Registrar comparables, calidad y autorizaciones.

                102 Expediente              Una OS puede abarcar varios periodos.                      Alta          Expediente contractual con cortes por periodo.

                103 Evidencia               Hash no prueba autenticidad ni fecha.                      Alta          Almacenamiento inmutable, origen, identidad y versiones.

                104 Balance certificado     Compras vs consumo omite existencias y transformaciones.   Crítica       Balance por esquema, lote, ubicación y periodo.

                105 Certificaciones         Esquemas tienen requisitos distintos.                      Alta          Configurar reglas específicas de cadena de custodia.

                106 Aduana destino          ¿Qué evidencias exige cada mercado y cliente?              Alta          Expedientes configurables y faltantes explícitos.

                107 Tejeduría               Balance omite pendientes y residuos.                       Alta          Incluir existencias, devoluciones, residuos y pérdidas.

                108 Tintorería              Hilo--tela cruda no representa teñido.                     Alta          Balances propios con humedad, tratamientos y pesaje.

                109 Corte                   Sobrecorte y consumo unitario mezclan magnitudes.          Alta          Comparar kg netos por prenda y controlar sobrecorte aparte.

                110 Taller                  Piezas y prendas no son equivalentes.                      Crítica       BOM y prendas equivalentes con pendientes y devoluciones.

                111 Balance OP              Primeras y saldos pueden duplicarse.                       Crítica       Estados mutuamente excluyentes y conciliación de cantidades.

                112 Packing                 Omite pendientes, reprocesos y saldos.                     Alta          Balance con existencias iniciales/finales y movimientos.

                113 Inventario físico       Faltan tablas de conteo.                                   Alta          Crear conteos, reconteos, diferencias y ajustes aprobados.

                114 Cero segundas           No implica necesariamente irregularidad.                   Media         Declaración explícita de calidad incluso con cero.

                115 Factura sobre OS        Compara magnitudes incompatibles.                          Alta          Separar precio unitario, cantidad e importe acumulado.

                116 Servicio duplicado      Varias OS pueden ser legítimas.                            Alta          Unicidad por comprobante, conformidad y paquete facturado.

                117 Costo cotizado          Falta presupuesto versionado.                              Alta          Línea base por OP, rubro y proceso independiente de Comercial.

                118 Segregación             Faltan funciones incompatibles.                            Alta          Permisos y doble autorización en operaciones sensibles.

                119 Cierre alertas          Adjunto no garantiza sustento suficiente.                  Media         Criterios de aceptación, revisión y reapertura.
  ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## Implementación

  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                N.° Sección del documento   Observación                                                       Gravedad      Propuesta concreta
  ----------------- ----------------------- ----------------------------------------------------------------- ------------- ------------------------------------------------------------------
                120 Matriz decisiones       Modelo declara D-001--018 e incorpora posteriores parcialmente.   Alta          Matriz decisión--tabla--evento--regla--prueba.

                121 D-011                   Identificador duplicado y decisiones entre pendientes.            Baja          Consolidar historial e identificadores únicos.

                122 Glosario                Grupo y OP se confunden.                                          Alta          Definir PO, OP, grupo textil, partida, corte y paquete.

                123 D-005                   Frontera genérica y sectorial indefinida.                         Alta          Motor genérico con entidades especializadas en módulos textiles.

                124 Diccionario             Faltan tipos, nulabilidad, cardinalidad y restricciones.          Crítica       Completar esquema físico PostgreSQL antes de programar.

                125 Alembic                 No se define coexistencia de módulos apagados.                    Alta          Migraciones comunes; licencia no elimina tablas.

                126 Arquitectura            No se define monolito o servicios.                                Alta          Monolito modular inicial con contratos internos.

                127 SQLAlchemy              No se impiden importaciones ORM cruzadas.                         Alta          Pruebas estáticas de dependencias y acceso por contratos.

                128 Numeración              Falta control concurrente de correlativos.                        Alta          Secuencias o bloqueos y unicidad; evitar MAX+1.

                129 Concurrencia            Doble consumo o despacho posible.                                 Crítica       Bloqueos transaccionales y pruebas simultáneas.

                130 Estados                 Transiciones no definidas.                                        Alta          Máquinas de estados con permisos y eventos.

                131 Periodo cerrado         No se regula documento operativo tardío.                          Alta          Separar fechas y regularizar sin modificar periodos cerrados.

                132 Auditoría               Falta historial general de cambios.                               Alta          Registrar usuario, empresa, fecha, antes/después y motivo.

                133 Pruebas                 Endpoints no garantizan invariantes.                              Alta          Pruebas de conservación de masa, costo y partida doble.

                134 Pruebas modularidad     Faltan combinaciones de licencias.                                Alta          Matriz de ediciones, activación y suspensión.

                135 Pruebas eventos         No se simulan interrupciones ni duplicados.                       Crítica       Probar fallos, reintentos, desorden y recuperación.

                136 Migración v31           Falta estrategia de saldos e identificadores.                     Alta          Mapeo UUID, conciliación, corte y reversión.

                137 Fase 6                  Contratos tardíos obligarían a reconstruir Manufactura.           Crítica       Definir PO--OP, lote--corte y terminado--packing en fase 1.

                138 Infraestructura         Respaldos y seguridad demasiado tardíos.                          Alta          Requisitos de restauración, secretos y aislamiento desde fase 2.

                139 Rendimiento             ¿Qué volumen y concurrencia requiere cada edición?                Media         Definir pruebas de carga por tickets, OP y movimientos.

                140 Aprobación              Persisten decisiones críticas pendientes.                         Crítica       Emitir v0.2 y segunda revisión antes de fase 2.
  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## Conclusión

**FASE 1 OBSERVADA --- NO APROBADA PARA PROGRAMACIÓN.** Resolver independencia modular, integridad de eventos, trazabilidad y conciliación contable. Revisar saldos a costo cero, indirectos y embarques parciales conforme a NIC 2. Entregar modelo v0.2, catálogo de eventos, matriz contable y diccionario completo. No iniciar fase 2 hasta resolver los bloqueantes y aprobar el diseño actualizado.
