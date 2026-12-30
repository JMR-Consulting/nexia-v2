# Manuales de usuario por módulo (v1.0, 28/11/2026; edición Contable actualizada el 15/12/2026; sectores el 20/12/2026; Ventas, Contabilidad, Tesorería, Estudio contable y Activo fijo el 26/12/2026)

Dieciocho manuales .docx (MAN-NX-01 a MAN-NX-18), uno por grupo del menú, con la identidad de JMR Consulting y pantallazos reales: el 10 Tesorería y el 11 Estudio contable desde el 15/12/2026; desde el 20/12/2026 el 12 Planillas, 13 Activo fijo, 14 Transporte, 15 Manufactura (con Corte, Calidad y Acabado), 16 Textil, 17 Comercial y exportación y 18 Agroexportación, y el 10 en su versión 1.1 con el pago de tributos. El 24/12/2026 el 07 Contabilidad pasa a la versión 1.2 (Mis vencimientos, validación de los libros PLE y redondeo en moneda extranjera) y el 09 Taller a la 1.1 (planilla del destajo y modalidad de pago, D-243); sus nuevos pantallazos salen de las demos de backend/scripts/demo_empresa.py y demo_sectores.py. El 03 Compras y el 05 Almacén pasan a la versión 1.1 (orden de compra, recepción, factura contra la orden, transferencia y ajuste de precio) con la base de backend/scripts/demos/esc_compras.py. El 26/12/2026 el 11 Estudio contable pasa a la versión 1.1 (avisos de vencimiento por correo y WhatsApp, D-256).

| Archivo | Uso |
|---|---|
| contenido.py | Texto de cada manual (pasos, tablas, reglas, mensajes). Se edita aquí y se regenera |
| capturas.py | Toma los pantallazos del entorno de prueba (servidor local, puerto 8765 o el de NEXIA_MANUAL_URL). Lee el usuario y la clave de las variables NEXIA_MANUAL_CORREO y NEXIA_MANUAL_CLAVE. Con rutas como argumento toma solo esas |
| sectores/extras_tributos.py | Completa la empresa de demostración contable con lo que piden los manuales 04, 07, 10, 11 y 13: certificado de prueba, pago con retención y su comprobante, cobro con percepción y su comprobante, guía del remitente, cuentas de efectivo, capital y accionistas, un intangible y la configuración de avisos. Se puede correr varias veces; no simula respuestas de SUNAT |
| procesar.py | Quita el menú lateral y recorta cada pantallazo entre «desde» y «recorte» (fracciones de la altura); deja /tmp/man/proc y contenido_proc.json |
| sectores/cargar.py y backend/scripts/demos/esc_*.py | Bases de demostración de los manuales 12 a 18 (los escenarios viven en backend/scripts/demos y también los usan las demos para prospectos, D-241), una por escenario, cargadas por la API con los ayudantes de las pruebas; nombres y RUC ficticios. Claves por variables de entorno |
| sectores/capturas_sectores.py | Pantallazos de los manuales 12 a 18 (página completa, con clics a los detalles) desde un servidor local por base |
| construir.js | Arma los .docx (docx-js, A4, Calibri, azul marino y dorado). Con códigos como argumento arma solo esos (node construir.js MAN-NX-10 MAN-NX-11) |

Los pantallazos y los .docx no se versionan (las capturas no van al repositorio). Al cambiar una pantalla, se vuelve a tomar la
captura y se regenera el manual del módulo.

## Versión 26/12/2026 (D-257)

| Manual | Versión | Qué cambió |
|---|---|---|
| MAN-NX-04 Ventas | 2.0 | Emisor y certificado, emisión electrónica (0101, 1001, 0200, 1004), comunicación de baja, guías del remitente y del transportista, comprobantes de retención y percepción, reversión RR |
| MAN-NX-07 Contabilidad | 1.3 | Estados financieros y Libro de Inventarios y Balances, cuentas de efectivo y rubros de flujos, capital, accionistas e inversiones, PLE 13.1 |
| MAN-NX-10 Tesorería | 1.2 | Percepción en el cobro (401132) y retención en el pago (401141) con sus asientos |
| MAN-NX-11 Estudio contable | 1.1 | Avisos de vencimiento por correo y WhatsApp |
| MAN-NX-13 Activo fijo | 1.1 | Intangibles (clase de la cuenta 34), PLE 7.1 y origen del 3.9 |

Base: empresa de demostración contable (sectores/demo_empresa.py hasta el 24/12/2026 más sectores/extras_tributos.py), servidor local indicado en NEXIA_MANUAL_URL.

## MAN-NX-19 Caja del negocio (26/12/2026, D-259)

Primera microapp. Pantallazos de una empresa de la edición NEXIA Microapps con un negocio de servicios de ejemplo; el pantallazo de celular
(nombre terminado en «_movil») se toma a 390 px y procesar.py no le quita menú lateral. Además del .docx se entrega una versión HTML breve.

## MAN-NX-20 Cobranza de cuotas (26/12/2026, D-260)

Segunda microapp. Pantallazos de una junta de mercado de ejemplo de la edición NEXIA Microapps; los de celular («_movil») se toman a 390 px.

## MAN-NX-21 Auditoría preventiva del PLE (26/12/2026, D-261)

Manual breve solo en HTML, escrito a mano (no pasa por contenido.py). Pantallazos de la empresa de demostración con un TXT presentado
armado a partir del Diario de noviembre (un asiento quitado, una glosa y un importe cambiados), en escritorio y a 390 px.
v1.1 (D-262): sección «Analizar libros» con el ejemplo del prototipo (empresa textil ficticia, marzo de 2025) y el extracto de ejemplo.

MAN-NX-20 v1.1 (D-263): sección de la revisión del chofer y del auto; el pantallazo se tomó con la junta de ejemplo configurada un momento como taxis (chofer, paradero).

## MAN-NX-22 Mi Puesto (27/12/2026, D-264)

Manual breve solo en HTML, escrito a mano. Pantallazos de una pollería de ejemplo cargada en la base local (seis cierres, seis productos, dos clientes con fiado y un proveedor).

MAN-NX-19 v1.1 (D-265): sección «Clientes que ya deben volver», con un pantallazo de celular de la barbería de ejemplo local (cinco clientes y sus visitas de noviembre y diciembre).

MAN-NX-20 v1.2 (D-266): sección «Hoja de control (taxis)» con un pantallazo de celular de un paradero de ejemplo en la base local.

MAN-NX-21 v1.2 (D-267): secciones «Expediente de fehaciencia» e «Informe preliminar», con pantallazos de la demo contable local y los libros de ejemplo de las pruebas.
