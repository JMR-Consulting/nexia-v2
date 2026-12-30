# Microapps — prototipos de referencia (D-258)

Prototipos HTML de las microapps de JMR, hechos antes de integrarlas a NEX.IA 2.1. Sirven como especificación funcional de los módulos
que se construirán sobre el núcleo: muestran qué hace cada pantalla y qué espera el usuario. **No son código del sistema**: guardan los datos
en el navegador, no tienen servidor ni usuario y clave, y no pasan por las pruebas. Un módulo existe solo cuando está completo (tablas
migradas, endpoints, pruebas, pantalla y manual).

Los datos de ejemplo son genéricos. En la copia del repositorio se reemplazaron los nombres reales de personas, negocios y paraderos.

| Prototipo | Para quién | Qué hace | Módulo de 2.1 |
|---|---|---|---|
| prototipos/barberia.html | Barberías | Cortes por barbero con un toque, gastos, caja del día por medio de pago, clientes a los que ya les toca volver con su mensaje de WhatsApp | Caja del negocio |
| prototipos/mi_puesto.html (+ manual_mi_puesto.html) | Puestos de mercado (pollería, carnes, verduras, frutas, abarrotes, especería, menú, bazar) | Ventas y gastos por medio de pago, merma, fiado, deudas con proveedores, lista de «se acabó» | Mi Puesto (D-264) |
| prototipos/taxis.html | Empresas de taxis | Cuota diaria por chofer (seis días a la semana), paraderos, efectivo, Yape o Plin, control de presentación del chofer y del auto, recibo y recordatorio por WhatsApp | Cobranza de cuotas |
| prototipos/cobranza_junta.html (+ manual_cobranza_junta.html) | Juntas y asociaciones de mercado | Padrón de puestos, cuotas (mantenimiento, luz, agua, vigilancia), quién está al día y quién debe | Cobranza de cuotas |
| prototipos/auditoria_preventiva_sunat.html (+ manual_auditoria_preventiva_sunat.html) | Estudios contables y pymes | Compara el TXT del PLE presentado con el regenerado del sistema contable: «validado» o la lista de diferencias con los indicadores 8 (no anotado) y 9 (modificado); análisis de riesgos de los libros, incluido el cruce con el banco | Contabilidad y Estudio contable |

Pendiente antes de programar los módulos: regla de anulación de cobros (los prototipos no la tienen), modelo de datos sobre el núcleo
(terceros, ítems, documentos) y plantillas de asiento de la caja y de la cobranza.

Estado (26/12/2026): Caja del negocio (D-259), Cobranza de cuotas (D-260) y la validación del PLE de la auditoría preventiva (D-261) ya
están en nexia-v2. Los prototipos quedan congelados como especificación: todo cambio se hace en el producto, no en los prototipos.
Mi Puesto (D-264) se sumó el 27/12/2026; los clientes que deben volver de la barbería (D-265) y la hoja de control de taxis (D-266), el 30/12/2026.
