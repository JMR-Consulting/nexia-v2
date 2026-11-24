# Pendientes de información

Lista única de lo que falta conseguir o aclarar. Cada línea dice quién puede darlo y qué fase detiene. Se marca como resuelto con fecha y se mueve la respuesta a `DECISIONES.md` o al levantamiento que corresponda.

Estados: **Abierto** · **En curso** · **Resuelto**.

## Procesos y pantallas del ERP de referencia

| # | Pendiente | Quién puede darlo | Detiene | Estado |
|---|---|---|---|---|
| P-02 | Pantalla o documento de **ingreso a producto terminado** | Acabados / Almacén | Fase 3 | Abierto |
| P-03 | **Parte diario de mano de obra**: dónde se registran los minutos por trabajador (planta y acabado) | Ingeniería / Planeamiento | Fase 3 (tasa del minuto propio) | Abierto |
| P-04 | **Packing list**: pantalla y campos (Acabados › Packing List) | Acabados / Comercial | Fase 6 | Abierto |
| P-05 | Cómo se calcula el **precio por prenda de la O.S.** a partir de la cotización (minutos × tarifa u otra fórmula) | Planeamiento / Comercial | Fase 3 | Abierto |
| P-06 | Diferencia de 6 % entre minutos de talleres en Perspectiva Interna (13.21 M) y en las O.S. (12.47 M), ene–set 2026 | Ingeniería / Costos | Validación de minutos (fase 3) | Abierto |
| P-22 | Pantalla del **packing list de saldos** y qué documento genera su botón de traslado al almacén de Logística (sin presionarlo) | Acabados / Logística (Sara) | Fase 3 | Abierto |
| P-07 | Tabla de la base de datos de la que sale cada reporte clave (segundas, Cotizado/Real, Capacidad Vendida) | Sistemas (Juan Villegas) | Migración (fase 5) | Abierto |

## Certificaciones y trazabilidad

| # | Pendiente | Quién puede darlo | Detiene | Estado |
|---|---|---|---|---|
| P-08 | Certificado de transacción **GOTS** real (en blanco o con datos tapados) | Comercial / Calidad | Formato del documento (fase 6) | Abierto |
| P-09 | Pedido de información de la **aduana de EE. UU.** sobre lo exportado y la respuesta que se envió | Comercial / Exportaciones | Formato del expediente por embarque (fase 6) | Abierto |
| P-10 | Formato propio de trazabilidad que pida algún cliente (por ejemplo Coyuchi, Sezane) | Comercial | Formato del pasaporte (fase 6) | Abierto |
| P-11 | Qué datos guarda hoy LIVES del **lote de hilado** (lote del proveedor, certificado) y dónde | Logística / Textil | Diseño de `lote_hilado` (fase 6) | Abierto |

## Reglas de negocio por definir

| # | Pendiente | Quién decide | Detiene | Estado |
|---|---|---|---|---|
| P-12 | Cálculo de la **tasa del minuto propio**: propuesta = costo de MO propia del mes ÷ minutos propios trabajados | Pablo | Fase 3 | Abierto |
| P-13 | **Costos que llegan tarde** a una OP con embarque parcial: opción A (ajuste al costo de ventas del mes) u opción B (todo al pendiente). Recomendada: A | Pablo | Fase 3 | Abierto |
| P-14 | **Umbrales por defecto** de cada alerta tributaria y de control interno (merma por proceso, tasa de segundas, días de tela en terceros) | Pablo | Fase 2 (catálogo de alertas) | Abierto |
| P-15 | Cómo entran los **correos con talleres** al expediente: A buzón, B conexión al correo (recomendada), C carga manual | Pablo | Fase 2 (trazabilidad) | Abierto |
| P-16 | Modalidad **prestador de servicio** (taller que recibe material ajeno): control en cantidad sin valorizar | Pablo | Fase 4 (edición Confección) | Abierto |
| P-17 | Confección para talleres: control por paquete y por operario, pago a destajo | Pablo + un taller de referencia | Fase 4 | Abierto |
| P-18 | Otros reparos frecuentes en fiscalizaciones textiles para el catálogo de alertas | Pablo | Fase 2 | Abierto |

## Repositorio y entorno

| # | Pendiente | Quién | Detiene | Estado |
|---|---|---|---|---|
| P-19 | Poner privado el repositorio antiguo `PabloQuiroz-50/nexia-v30` (hoy público) | Pablo | Seguridad | Abierto |
| P-20 | Revisión y fusión de la propuesta #179 en la v31 (correcciones de diferencia de cambio y cierre de OP) | Técnicos + Pablo | v31 en producción | Abierto |
| P-21 | Ruta de cierre de OP en `costos/lote_service.py` que no genera asiento: ¿algún cliente la usa? | Pablo | v31 en producción | Abierto |

## Resueltos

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
