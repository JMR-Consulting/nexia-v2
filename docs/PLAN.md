# Plan NEX.IA v2

Alcance (D-011): sistema administrativo y de producción textil, desde la PO del cliente hasta la exportación con packing list.

Responsables: Pablo Quiroz (negocio, validación, aprobación de cada fase) y Claude (código, pruebas, documentación).
Los técnicos se incorporan cuando el producto funcione. La versión 31 sigue en producción con sus clientes hasta que la v2 iguale su contabilidad.

Regla: no se avanza de fase sin la aprobación expresa de Pablo. Al cerrar cada fase hay revisión externa (otra IA) sobre un paquete preparado; cada observación se verifica antes de aplicarse.

| Fase | Contenido | Criterio de salida | Estado |
|---|---|---|---|
| 0. Inventario v31 | Qué se rescata y qué se descarta; pruebas ejecutadas; uso real de cada tabla | Inventario entregado | Cerrada (23/11) |
| 1. Diseño del núcleo y de Manufactura | Modelo de datos y diccionario; plantillas de asiento por documento; modalidades propio/tercero/mixto (D-012); dueño del material o prestador del servicio; contratos entre módulos (D-013) | Aprobado por Pablo y revisión externa | Aprobada el 23/11 sin R5 (autorización de inicio de la fase 2); R4 respondida en v0.6 |
| 2. Núcleo | Empresas, usuarios y permisos, terceros, ítems, motor de documentos, motor contable con anexo y centro de costo, motor de costos genérico, catálogo de las siete ediciones | Pruebas de punta a punta; matriz de ediciones en CI; pruebas de eventos, concurrencia y partida doble; secretos, respaldo y restauración probados | En desarrollo desde el 23/11 (rama `fase2-desarrollo`): críticas R4 cerradas (DDL v0.6, 105 pruebas), backend, Alembic, CI y primeras pantallas. Detalle en `docs/fase-2/AVANCE_FASE2.md` |
| 3. Manufactura | OP, orden de corte, confección en planta y terceros, acabado, calidad, producto terminado, minutos (D-008), cierre y liquidación por proceso (D-007) | Un juego de OP (partidas compartidas, embarques parciales, mermas anormales, reproceso, saldos, una reapertura) liquidado y cuadrado contra la 23; diccionario físico de Manufactura emitido antes de empezar | Pendiente |
| 4. Confección (recorte) | Edición para talleres: órdenes recibidas, paquetes, operarios, eficiencia, facturación del servicio | Un taller opera con la edición sola | En desarrollo desde el 28/11 (adelantada por Pablo, D-112): bloques 4.1 a 4.8 y 4.3c hechos (D-113 a D-117, D-120 a D-125); la edición opera sola (prueba test_edicion_confeccion); faltan 4.3b (P-66) y el piloto (P-65) |
| 5. Administrativo | Compras, almacenes, contabilidad (portada de v31), tesorería, planillas (621101/621201); migración de clientes v31 | Iguala lo que operan los clientes de v31 | Parcial: Compras y Ventas (registro y SIRE), kárdex y costos por orden hechos en la fase 3 (D-105 a D-111); Tesorería mínima hecha (D-127; P-57 por confirmar); Planillas P.1 y P.2 hechas (D-128; P-71), faltan P.3 (destajo y pago) y P.4 (PLAME, liquidaciones); falta emisión electrónica (P-51) |
| 6. Textil, Comercial, Export y Enterprise | Partidas (hilo, tejido, teñido); comercial (PO, estilo, cotización, explosión); exportación (packing list, guía, factura, DAM) | Una PO recorrida hasta su exportación | Pendiente |
| 7. Infraestructura y entrega | Servidor, respaldos, traspaso a los técnicos | Revisado paso a paso | Adelantada en parte (D-118): imagen, respaldo y simulacro, registro técnico, cabeceras y límite de ingreso; falta publicar (P-52, P-68) y el traspaso |
