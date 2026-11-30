# Contrato de alcance · Contabilidad: control tributario e interno · v0.1

Pablo, 30/11/2026 (D-144: el control tributario es parte de Contabilidad; D-146). Se trabaja por bloques. Cada bloque cierra con migración, endpoints, pruebas, pantalla y su línea en DECISIONES.md.

## Principios

| N.° | Principio |
|---|---|
| CT-1 | Cada comprobante tiene su expediente, identificado por su número (serie-número) y el RUC: lo que SUNAT pide se encuentra por ese número. |
| CT-2 | Contabilidad conoce los comprobantes por los eventos de Compras y Ventas, nunca por sus tablas (D-013). |
| CT-3 | El archivo se guarda una vez, con su huella, y ampara todos los comprobantes que sustenta. |
| CT-4 | Responder a SUNAT es descargar un paquete: carpeta por comprobante, índice de lo que hay y de lo que falta. |

## Bloques

| Bloque | Contenido | Estado |
|---|---|---|
| T.1 | Expediente de sustento por comprobante: OC, guías de remisión del remitente y del transportista, contrato, cotización, conformidad, correos, XML, constancias de pago y de detracción. Búsqueda por comprobante, RUC, razón social o número de sustento; sustento exigido por tipo y faltantes; paquete ZIP por periodo o por lista con índice en Excel | Hecho (D-146) |
| T.2 | Requerimientos de SUNAT: número, fecha de notificación, plazo, periodo, tributo y lista de comprobantes pedidos. Alertas por vencer; el paquete del requerimiento sale de su lista. Respuesta registrada con fecha y cargo | Por hacer (P-84) |
| T.3 | Controles internos con alerta: comprobantes sin sustento al cierre del periodo, proveedor no habido o no hallado (padrón SUNAT), operaciones que exigen medio de pago (bancarización) sin constancia, guías sin factura | Por hacer (P-84) |
| T.4 | Lectura del XML: comprobante y guía electrónicos leídos del propio archivo (serie-número, RUC, fecha, montos) para validar contra el registro | Por hacer |
