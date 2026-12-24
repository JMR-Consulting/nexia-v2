# Prueba de volumen · edición Contable · 17/12/2026

Un año (2026) de una empresa mediana de servicios. Se cargó por los servicios del sistema, igual que un usuario: cada comprobante pasa por el evento, la plantilla, el asiento y la cartera. La base es local (`nexia_volumen`), con PostgreSQL 16 y un solo proceso de API, como en Railway. Los datos son de carga, generados para medir; no corresponden a ninguna empresa. Los guiones están en `prueba_volumen/` (las claves se pasan por entorno: `NEXIA_VOLUMEN_CLAVE`, `NEXIA_VOLUMEN_BD`).

## Volumen cargado

| Concepto | Cantidad |
|---|---:|
| Clientes / proveedores | 400 / 250 |
| Facturas de venta (8 % en dólares, 1 a 6 líneas) | 11,700 |
| Notas de crédito de venta | 300 |
| Facturas de compra (1 a 6 líneas, con centro de costo) | 9,000 |
| Cobros / pagos | 6,000 / 3,000 |
| Asientos / líneas de asiento | 30,000 / 88,624 |
| Tamaño de la base | 315 MB |

## Hallazgo: facturas en dólares rechazadas (corregido, D-227)

Una de cada cuatro facturas en dólares con varias líneas no se podía registrar: el asiento salía descuadrado por un céntimo (215 de 915 en la carga). Causa: cada importe se convertía a soles y se redondeaba por separado. Se corrigió en el motor contable: el céntimo lo absorbe la línea de ingreso o gasto mayor, sin tocar la cuenta por cobrar o por pagar ni el IGV (migración 0099). Las pruebas de ventas y compras cubren el caso.

## Integridad al cierre de la carga

| Control | Resultado |
|---|---|
| Cargos = abonos del año | S/ 498,194,275.86 = S/ 498,194,275.86 |
| Cartera contra contabilidad al 31/12 | 0 diferencias |
| Asientos descuadrados | 0 (el sistema no los admite) |

## Tiempos

**Registro** (4 usuarios a la vez): venta 124 ms promedio, 256 ms el 95 %; compra 135 ms y 270 ms; cobro 165 ms; pago 161 ms. Son unos 30 comprobantes por segundo.

**Reportes** (mes típico: junio, 2,509 asientos; mediana de tres llamadas):

| Módulo | Reporte | Filas | Tiempo |
|---|---|---:|---:|
| Contabilidad | Balance de comprobación acumulado a diciembre (pantalla, Excel, PDF) | 12 cuentas | 0.07 s |
| Contabilidad | Libro diario del mes | 7,488 líneas | 0.15 s |
| Contabilidad | Libro diario del mes · Excel | — | 0.56 s |
| Contabilidad | Libro diario del mes · PDF | 686 KB | **5.7 s** |
| Contabilidad | Libro mayor 121201 del mes (pantalla / PDF) | 1,475 líneas | 0.09 s / 0.78 s |
| Contabilidad | PLE 5.1 diario y 6.1 mayor del mes | 1.5 MB c/u | 0.17 s |
| Contabilidad | Expediente tributario, no habidos, guías sin comprobante | — | ≤ 0.03 s |
| Ventas | Registro de ventas del mes | 983 | 0.12 s |
| Compras | Registro de compras del mes | 784 | 0.09 s |
| Tesorería | Cartera por cobrar pendiente | 5,700 | 0.21 s |
| Tesorería | Cartera por pagar pendiente | 6,000 | 0.22 s |
| Tesorería | Movimientos del banco del año | 8,521 | 0.21 s |
| Controles | Cartera contra contabilidad al 31/12 | — | 0.13 s |

**Pantallas** (navegador, hasta pintar la tabla completa): libro diario de diciembre, 9,380 filas, 1.5 s; cuentas por pagar, 6,000 filas, 1.3 s; cuentas por cobrar, 5,700 filas, 1.1 s; las demás, menos de 0.5 s.

## Veredicto

- El volumen de una empresa mediana no es un riesgo para el piloto: los reportes de pantalla responden en menos de un cuarto de segundo, y las pantallas en menos de 1.5 s.
- **A vigilar:** el libro diario en PDF (5.7 s por mes con 7,500 líneas). Con el triple de volumen o el procesador de Railway, puede pasar de 15 s. Si el piloto lo usa mensualmente, conviene generarlo en segundo plano.
- Las tablas pintan todas las filas sin paginar. Con 9,000 filas todavía responden; desde unas 30,000 filas habrá que paginar o virtualizar.

# Repetición · 24/12/2026 (D-245)

Misma carga, en una base nueva con las 105 migraciones y el código al commit 4d3fe88: 12,000 ventas (incluidas 300 notas de crédito), 9,000 compras, 6,000 cobros, 3,000 pagos, 30,000 asientos y 88,620 líneas; 305 MB.

| Control | 17/12 | 24/12 |
|---|---|---|
| Cargos = abonos del año | Cuadra | S/ 498,931,807.93 = S/ 498,931,807.93 |
| Cartera contra contabilidad al 31/12 | 0 diferencias | 0 diferencias (927 saldos por tercero y cuenta) |
| Conciliación entre módulos, 12 meses (D-241) | — | 0 diferencias |
| Libros PLE del año con las reglas del Anexo 2 (D-244) | — | 198,180 registros en 36 archivos, 0 observaciones; el peor mes en 0.34 s |
| Registro: venta / compra / cobro / pago (promedio · 95 %) | 124/256 · 135/270 · 165 · 161 ms | 107/232 · 114/232 · 142/191 · 134/145 ms |
| Libro diario del mes en pantalla / PDF | 0.15 s / 5.7 s | 0.15 s / 5.3 s |
| Validación PLE 5.1 o 6.1 del mes (7,423 registros) | — | 0.23 s |
| Cartera por cobrar pendiente (5,700) | 0.21 s | 0.20 s |

Los tiempos se mantienen o mejoran con todos los módulos agregados. Sigue a vigilar el libro diario en PDF (5.3 s con 7,400 líneas). Guiones en `prueba_volumen/` (cargar.py y medir.py).
