# Plan NEX.IA v2

Alcance (D-011): sistema administrativo y de producción textil, desde la PO del cliente hasta la exportación con packing list.

Responsables: Pablo Quiroz (negocio, validación, aprobación de cada fase) y Claude (código, pruebas, documentación).
Los técnicos se incorporan cuando el producto funcione. La versión 31 sigue en producción con sus clientes hasta que la v2 iguale su contabilidad.

Regla: no se avanza de fase sin la aprobación expresa de Pablo. Al cerrar cada fase hay revisión externa (otra IA) sobre un paquete preparado; cada observación se verifica antes de aplicarse.

| Fase | Contenido | Criterio de salida | Estado |
|---|---|---|---|
| 0. Inventario v31 | Qué se rescata y qué se descarta; pruebas ejecutadas; uso real de cada tabla | Inventario entregado | Cerrada (23/11) |
| 1. Diseño del núcleo y de Manufactura | Modelo de datos y diccionario; plantillas de asiento por documento; modalidades propio/tercero/mixto (D-012); dueño del material o prestador del servicio; contratos entre módulos (D-013) | Aprobado por Pablo y revisión externa | R1 (140 obs.) → v0.2; D-044 → v0.3; R2 (130 obs.) → v0.4; R3 (96 obs., 271–366, aprobación condicionada) → v0.5 emitida el 23/11 en la rama `fase1-v0.5`: 21 críticas aceptadas con evidencia, 95 pruebas en PostgreSQL 16 (55 de regresión), caso integral corregido y conciliado paso a paso con oráculo independiente; espera la revisión 4. Sin merge a `main` ni desarrollo funcional de la fase 2 hasta la aprobación posterior a R4 |
| 2. Núcleo | Empresas, usuarios y permisos, terceros, ítems, motor de documentos, motor contable con anexo y centro de costo, motor de costos genérico, catálogo de las siete ediciones | Pruebas de punta a punta; matriz de ediciones en CI; pruebas de eventos, concurrencia y partida doble; secretos, respaldo y restauración probados | Pendiente |
| 3. Manufactura | OP, orden de corte, confección en planta y terceros, acabado, calidad, producto terminado, minutos (D-008), cierre y liquidación por proceso (D-007) | Un juego de OP (partidas compartidas, embarques parciales, mermas anormales, reproceso, saldos, una reapertura) liquidado y cuadrado contra la 23; diccionario físico de Manufactura emitido antes de empezar | Pendiente |
| 4. Confección (recorte) | Edición para talleres: órdenes recibidas, paquetes, operarios, eficiencia, facturación del servicio | Un taller opera con la edición sola | Pendiente |
| 5. Administrativo | Compras, almacenes, contabilidad (portada de v31), tesorería, planillas (621101/621201); migración de clientes v31 | Iguala lo que operan los clientes de v31 | Pendiente |
| 6. Textil, Comercial, Export y Enterprise | Partidas (hilo, tejido, teñido); comercial (PO, estilo, cotización, explosión); exportación (packing list, guía, factura, DAM) | Una PO recorrida hasta su exportación | Pendiente |
| 7. Infraestructura y entrega | Servidor, respaldos, traspaso a los técnicos | Revisado paso a paso | Pendiente |
