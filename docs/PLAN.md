# Plan NEX.IA v2

Alcance (D-011): sistema administrativo y de producción textil, desde la PO del cliente hasta la exportación con packing list.

Responsables: Pablo Quiroz (negocio, validación, aprobación de cada fase) y Claude (código, pruebas, documentación).
Los técnicos se incorporan cuando el producto funcione. La versión 31 sigue en producción con sus clientes hasta que la v2 iguale su contabilidad.

Alcance (D-011): administrativo, RRHH, producción, textil, confección y exportación; de la PO del cliente al packing list.

Regla: no se avanza de fase sin la aprobación de Pablo. Al cerrar cada fase hay revisión externa (otra IA) sobre un paquete preparado; cada observación se verifica antes de aplicarse.

| Fase | Contenido | Criterio de salida | Estado |
|---|---|---|---|
| 0. Inventario v31 | Qué se rescata y qué se descarta; pruebas ejecutadas; los 33 documentos seguidos hasta su asiento; uso real de cada tabla | Lista aprobada por Pablo | En curso |
| 1. Diseño | Modelo de datos, diccionario, plantilla de asiento por documento | Aprobado por Pablo | Pendiente |
| 2. Núcleo | Empresas y usuarios, terceros, ítems, almacenes, motor de documentos, motor contable con anexo y centro de costo | Pruebas de punta a punta | Pendiente |
| 3. Contabilidad | Portada y mejorada desde v31; migración de datos v31 → v2 | Iguala lo que operan los clientes de v31 | Pendiente |
| 4. RRHH | Empleados (621101) y obreros (621201), parte diario por proceso, beneficios | Planilla de un mes que cuadra con su asiento | Pendiente |
| 5. Comercial, producción, textil y confección | PO del cliente, estilo, cotización, OP, explosión; partida (hilo, tejido, teñido); orden de corte, costura, acabado; motor de costos genérico y liquidación por proceso | Una OP liquidada que cuadra con su cuenta 23 | Pendiente |
| 6. Exportación | Packing list, guía, factura de exportación, DAM, costo de ventas al cierre | Una OP de la PO al embarque, con su packing list | Pendiente |
| 7. Infraestructura y entrega | Servidor, respaldos, traspaso a los técnicos | Revisado paso a paso | Pendiente |
