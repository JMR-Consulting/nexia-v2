# NEXIA-V2 — R2: registro de correcciones para v0.4

Dictamen de la revisión anterior: fase 1 observada; no autorizar programación formal de fase 2 hasta cerrar los defectos críticos. D-044 y siete ediciones aprobadas conceptualmente. Este archivo es un registro operativo resumido de la revisión R2, no una nueva auditoría ni una certificación de ejecución SQL.

## Verificación R2 de observaciones anteriores

- Sí: 2, 4, 6–9, 11–12, 14, 17–18, 20–26, 29–30, 32, 35, 40, 42, 45, 47–48, 51–52, 54, 56, 58, 71–72, 76, 81, 83–84, 86–88, 90–102, 104–105, 107–112, 114–115, 117, 119, 121–123, 125–127, 136–138, 140.
- Parcial: 1, 3, 5, 10, 13, 16, 19, 27–28, 31, 33–34, 36–37, 39, 43–44, 46, 49–50, 53, 55, 60–64, 69, 73–75, 78–80, 82, 103, 113, 116, 118, 120, 124, 128–135.
- 78: reconsiderada por D-044; admitir ponderación por talla, presentación o consumo cuando las diferencias sean materiales.

## Observaciones nuevas: registro operativo

C = crítica; A = alta; M = media; B = baja. Conservar numeración para responder individualmente.

| N.º | Área | Gravedad | Corrección requerida |
|---|---|---|---|
|141|Costos|C|Bloquear saldo de origen y evitar transferencias superiores al disponible.|
|142|Costos|C|Clave idempotente económica por empresa, evento, concepto, línea y operación.|
|143|Costos|C|Conciliar acumulaciones con fuentes independientes.|
|144|Costos|A|Balance con saldo inicial, costos netos, saldo final, ventas y bajas.|
|145|Costos|A|Cabecera operacion_costo con evento, estado y clave idempotente.|
|146|Costos|C|Cuadre por empresa y grupo; FK compuestas.|
|147|Costos|A|Validar naturaleza y conservación por componente.|
|148|Costos|M|Separar movimientos monetarios y exclusivamente físicos.|
|149|Costos|C|Compensación referenciada, autorizada y limitada al original.|
|150|Costos|A|Separar costo histórico, saldo vigente, vendido y margen.|
|151|Costos|A|Versionar pertenencia grupo–OP y congelar cierres.|
|152|Costos|A|Impedir ciclos jerárquicos incluso concurrentes.|
|153|Costos|A|Hacer efectivos los indicadores del tipo de objeto.|
|154|Costos|C|Tipos globales o de la misma empresa exclusivamente.|
|155|Costos|A|Distinguir acumulación, capitalización y consolidación.|
|156|Costos|A|Permitir costo propio del servicio con material ajeno a valor cero.|
|157|Costos|A|Catálogo configurable de componentes de costo.|
|158|Costos|A|Transferir composición del costo por componente.|
|159|Costos|A|Separar real, estándar, presupuesto y ajustes.|
|160|Costos|A|Validar estado, periodo y reapertura.|
|161|Inventario|A|Balance físico completo con devoluciones, pérdidas y transformaciones.|
|162|Inventario|A|Conservar valoración histórica de cada salida.|
|163|Inventario|C|Impedir valorización de material ajeno en movimientos y existencias.|
|164|Inventario|A|Exigir propietario de material del cliente.|
|165|Inventario|A|Validar ubicaciones según tipo de movimiento.|
|166|Inventario|M|Impedir transferencias a la misma ubicación salvo excepción explícita.|
|167|Inventario|A|Validar conversión histórica de unidad por ítem.|
|168|Inventario|A|Registrar importe total definitivo y precisión ampliada.|
|169|Inventario|A|UPSERT y bloqueo de existencia; prueba concurrente.|
|170|Inventario|A|Evitar residuos monetarios injustificados con cantidad cero.|
|171|Inventario|C|Vincular kárdex y libro de costos atómicamente.|
|172|Inventario|A|FK compuesta y límite de cantidades compensadas.|
|173|Plataforma|A|DDL de transformación, entradas y salidas.|
|174|Plataforma|A|DDL de evidencias, archivos, conteos y líneas.|
|175|Eventos|C|FK compuesta para evento compensado.|
|176|Eventos|A|Aislamiento de evento_entrega por empresa.|
|177|Eventos|C|FK compuestas a evento en inventario y costos.|
|178|Eventos|A|FK compuesta a documento cuando corresponda.|
|179|Eventos|C|Efecto y marca de procesamiento en misma transacción.|
|180|Eventos|A|Cursor, reintentos y secuencias faltantes.|
|181|Eventos|M|Secuencia positiva y asignación transaccional.|
|182|Seguridad|C|RLS completa, FORCE y rol sin BYPASSRLS.|
|183|Seguridad|A|current_setting con missing_ok y conversión UUID segura.|
|184|Seguridad|C|SET LOCAL por transacción y validación de membresía.|
|185|Seguridad|A|No confiar solo en parámetro de sesión; restringir privilegios.|
|186|Seguridad|A|Políticas diferenciadas para tipos globales.|
|187|Auditoría|A|Clasificar origen y exigir empresa cuando corresponda.|
|188|Auditoría|M|No confundir bigserial con orden de commit.|
|189|Documentos|A|Serie y número obligatorios según estado y tipo.|
|190|Documentos|M|Número positivo.|
|191|Documentos|A|Validar moneda, tipo de cambio y fecha.|
|192|Documentos|A|Validar independencia y permisos de autorizadores.|
|193|Seguridad|A|Validar incompatibilidades de permisos efectivos.|
|194|Documentos|A|Versionar y validar máquina de estados JSONB.|
|195|Contabilidad|C|Anexo genérico objeto_costo y subtipo.|
|196|Contabilidad|A|FK de cuenta padre y validación jerárquica.|
|197|Contabilidad|M|Convención de nivel de cuenta.|
|198|Contabilidad|C|Solo cuentas activas e imputables.|
|199|Contabilidad|C|Exigir anexos y centros según cuenta.|
|200|Contabilidad|C|Aislar anexos y centros por empresa.|
|201|Contabilidad|A|FK compuesta rubro-cuenta y validación.|
|202|Contabilidad|A|Exigir cuenta_fija cuando aplique.|
|203|Contabilidad|A|Impedir vigencias superpuestas.|
|204|Contabilidad|M|Fechas válidas y versión positiva.|
|205|Contabilidad|A|DSL restringido para reglas de importe.|
|206|Contabilidad|C|Idempotencia de proyección contable.|
|207|Contabilidad|A|FK a versión inmutable de plantilla.|
|208|Contabilidad|A|Evento y plantilla obligatorios según origen.|
|209|Contabilidad|C|Asiento contabilizado con mínimo dos líneas y ambos lados positivos.|
|210|Contabilidad|C|Constraint trigger diferido ejecutable para cuadre.|
|211|Contabilidad|C|Validar también transición de cabecera.|
|212|Contabilidad|A|Cuadre agregado además de CHECK por línea.|
|213|Contabilidad|A|Importe original firmado o por lado, moneda y TC.|
|214|Contabilidad|A|TC positivo cuando corresponda.|
|215|Contabilidad|A|Cuadre moneda funcional y reglas por moneda original.|
|216|Contabilidad|C|Prohibir autoextorno y limitar reversión acumulada.|
|217|Contabilidad|C|Inmutabilidad de asientos contabilizados.|
|218|Contabilidad|M|Periodo con mes válido.|
|219|Contabilidad|A|Fecha contable consistente con periodo.|
|220|Contabilidad|C|Bloquear periodo durante cierre y contabilización.|
|221|Matriz|A|Circuito completo de provisión y factura de servicios textiles.|
|222|Matriz|C|Diferencias de factura ajustan naturaleza, destino, inventario y vendido.|
|223|Matriz|A|Plantillas de diferencias positivas y negativas.|
|224|Matriz|C|Un único circuito O.S.–OP sin segunda capitalización.|
|225|Matriz|A|Separar reparto MOD y CIF.|
|226|Matriz|A|Desglosar remuneraciones, aportes y retenciones.|
|227|Matriz|C|Capacidad normal obligatoria para valoración financiera NIC 2.|
|228|Matriz|A|Conciliar capitalización, consumos y transferencias por fuente.|
|229|Matriz|C|Circuito de adquisición, ingreso, consumo y devolución de hilo y avíos.|
|230|Matriz|A|Recuperación de retazos reduce costo del proceso.|
|231|Matriz|C|Ingreso terminado con asientos atómicos e idempotentes.|
|232|Matriz|C|Segundas: reducir costo principal y limitar total distribuido.|
|233|Matriz|A|Distinguir subproducto, segunda calidad, residuo y desecho.|
|234|Matriz|A|Reversión de deterioro limitada al original.|
|235|Matriz|A|Separar normalidad técnica, contable y tributaria de merma.|
|236|Matriz|A|Recuperable al menor entre costo atribuible y VNR.|
|237|Matriz|A|Ajuste de costo vendido positivo o negativo referenciado.|
|238|Matriz|A|Ingreso, devoluciones, notas de crédito y recuperación de inventario.|
|239|Matriz|A|Circuito PCGE de servicios en proceso, terminados y vendidos.|
|240|Matriz|M|Anticipos separados del ingreso devengado.|
|241|Matriz|A|Reexpresión de obligaciones monetarias al cierre.|
|242|Pruebas E1|M|Grupo con reasignación, cierre, venta y consolidación multinivel.|
|243|Pruebas E2|A|Partida compartida: sobreconsumo y concurrencia.|
|244|Pruebas E3|A|Varias partidas: devolución y revalorización posterior.|
|245|Pruebas E4|A|Taller independiente con Textil y Contabilidad desactivados.|
|246|Pruebas E5|C|Exclusividad de costeo propio/tercerizado por operación y paquete.|
|247|Pruebas E6|A|Consolidación con ventas, pérdidas, devoluciones y reapertura.|
|248|Pruebas|C|Repetir conformidad y rechazar segundo efecto económico.|
|249|Pruebas|A|Consolidación contra resultados independientes y ciclos.|
|250|Pruebas|A|Inserción negativa de material ajeno valorizado.|
|251|Pruebas|A|Migración PostgreSQL 16 limpia y pruebas de restricciones y concurrencia.|
|252|Invariantes|C|I7: unicidad de reconocimiento económico.|
|253|Invariantes|C|I8: saldo transferible suficiente.|
|254|Invariantes|C|I9: conciliación entre costos, inventarios y contabilidad cuando estén habilitados.|
|255|Invariantes|C|I10: compensación referenciada y limitada.|
|256|Invariantes|C|I11: aislamiento multiempresa.|
|257|Invariantes|C|I12: atomicidad de efectos obligatorios.|
|258|Invariantes|A|I13: saldo transferible cero al cierre de O.S. o excepción aprobada.|
|259|Invariantes|C|I14: elegibilidad financiera de costos conforme a NIC 2.|
|260|Ediciones|A|Matriz de capacidades y dependencias por edición.|
|261|Ediciones|A|Derechos efectivos por módulo como fuente de autorización.|
|262|Ediciones|C|Frontera de corte al activar Contabilidad; no duplicar saldos y eventos.|
|263|Ediciones|A|Liquidación y extorno de documentos anteriores a suspensión.|
|264|DDL|A|SQL completo, versionado y ejecutable.|
|265|DDL|A|Ejecutar DDL, funciones, triggers, RLS y semillas.|
|266|DDL|A|No usar subconsultas agregadas en CHECK; trigger diferible.|
|267|DDL|B|Considerar UNIQUE NULLS NOT DISTINCT en lugar de UUID centinela.|
|268|DDL|A|Prioridades y rechazo de condiciones de plantilla ambiguas.|
|269|DDL|A|Base de distribución registrada, positiva y versionada.|
|270|Matriz|C|Caso integral valorizado hilo–FOB con diario, mayor, balance, kárdex y liquidación.|

## Entregables exigidos para v0.4

Actualizar arquitectura, modelo, catálogo de eventos, matriz contable, diccionario fase 2, pruebas, decisiones y pendientes. Entregar RESPUESTA_REVISION_2.md con una fila por cada observación parcial anterior y cada nueva 141–270: clasificación A/PA/R/PN, respuesta, evidencia exacta y prueba. No declarar resuelto sin evidencia. Adjuntar DDL de diseño ejecutable y resultados reales de PostgreSQL 16 si está disponible; si no, declarar no ejecutado. Mantener módulos autónomos, producción interna/externa/mixta, siete ediciones y D-044. No modificar código productivo ni fusionar ramas sin autorización. Las PN operativas pueden quedar en fase 3, no las reglas financieras obligatorias ni los contratos necesarios de fase 2.
