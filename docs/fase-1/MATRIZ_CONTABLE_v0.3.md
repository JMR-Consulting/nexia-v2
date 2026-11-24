# Matriz contable · v0.3

> Historial: versión v0.3. **Reemplazada por `MATRIZ_CONTABLE_v0.4.md`.**

Responde a las observaciones 38–63 y 83. Reemplaza la tabla "Eventos y asientos de Manufactura" del modelo v0.1.

Reglas:
- Las cuentas son de 6 dígitos del plan de la empresa (D-004). Las de esta matriz siguen la estructura del PCGE y deben confirmarse contra el plan de la empresa antes de cargarse como semilla (P-23). Donde la regla dice "desde…", la cuenta no es fija: la resuelve el motor.
- Cada plantilla tiene versión y vigencia; el asiento guarda la versión aplicada.
- Anexo y centro de costo en cada línea según `pide_anexo` y `pide_centro_costo` de la cuenta.
- Cada asiento cuadra cargos = abonos en moneda funcional y en moneda original.
- Capitalización única: el costo entra a la 23 en un solo punto por concepto (reparto por OP o recepción conforme). La prueba mensual verifica: clase 9 de producción del periodo = capitalizado en 23 vía 71 + no absorbido a gasto.

## Mano de obra e indirectos

| Evento | Línea del asiento | Cargo | Abono | Importe | Anexo / CC |
|---|---|---|---|---|---|
| `planilla.devengada` (Planillas, una sola vez) | Remuneración y beneficios | 621101 sueldos / 621102 salarios (P-24), 6214xx gratificaciones, 6215xx vacaciones, 629xxx CTS, 627xxx aportes | 41xxxx, 403xxx | Costo laboral completo | Trabajador · CC del trabajador |
| | Destino | Desde CC (clase 9 del proceso) | 791101 | Mismo | CC |
| `indirectos.repartidos` (Manufactura) | Capitalización por OP | Desde proceso: 2312xx | 713101 | Minutos de la OP × tasa del fondo | OP · CC del proceso |
| | No absorbido (capacidad ociosa, si P-26 lo aprueba) | Sin capitalización: queda como gasto del periodo. En la clase 9 se reclasifica al centro de costo "costo no absorbido" para que se vea | | Fondo − absorbido | CC |

El parte diario y el ticket no generan asientos: dan las bases de reparto (D-040, obs. 40 y 71).

## Motor de costos: transferencias, distribuciones y consolidación (D-044)

| Operación | Asiento | Nota |
|---|---|---|
| Acumulación | El de su evento de origen (compra, conformidad, reparto de indirectos) | Única capitalización del costo |
| Transferencia entre objetos que controlan inventario (partida → OP) | Cargo 23 del proceso destino, anexo destino / abono 23 del proceso origen, anexo origen | Ver "salida de tela a corte" |
| Transferencia de O.S. a su receptor (O.S. de tejeduría o tintorería → partida; O.S. de confección → OP) | Cargo 23xxxx anexo receptor / abono 23xxxx anexo O.S., misma cuenta del proceso | Reclasificación de anexo en la misma transacción que la conformidad; la O.S. queda en cero |
| Distribución (grupo → sus OP) | Cargo 23xxxx anexo de cada OP / abono 23xxxx anexo del grupo | Solo si existe costo registrado en el grupo (P-35) |
| Consolidación (grupo = Σ OP) | **Sin asiento** | Es un reporte; un asiento duplicaría el costo |

## Servicios textiles (O.S. de tejeduría y tintorería)

| Evento | Cargo | Abono | Importe | Anexo / CC |
|---|---|---|---|---|
| `partida.servicio_conforme` (devengo) | 633301 | 421101 | kg conformes × tarifa | Tercero, O.S. · CC del proceso textil |
| | Desde CC (clase 9) | 791101 | Mismo | CC |
| | 2311xx del proceso de la partida | 713101 | Mismo | Anexo O.S. |
| | 2311xx | 2311xx | Mismo | Cargo anexo partida / abono anexo O.S. (transferencia) |

## Tela y corte

| Evento | Cargo | Abono | Importe | Anexo / CC |
|---|---|---|---|---|
| `corte.salida_tela`, lote de partida propia | 231201 | 231103 (231104 si estaba reservada) | kg × costo del lote | OP, orden de corte · CC Corte |
| `corte.salida_tela`, tela comprada acabada | 231201 | Desde rubro del ítem (materia prima, 24xxxx) | kg × costo del lote | Igual |
| `corte.salida_tela`, tela del cliente | Sin asiento: solo kárdex con propietario tercero | | | |
| `corte.cerrado` (paso de corte a costura) | 231202 | 231201 | Costo acumulado de la orden de corte, menos retazos con valor | OP |

## Confección en taller

| Evento | Cargo | Abono | Importe | Anexo / CC |
|---|---|---|---|---|
| `paquete.enviado` | Sin asiento: cambio de custodia en el kárdex (obs. 47) | | | Taller |
| `servicio.conformidad` (devengo) | 633301 | 421101 (por recibir) | Prendas conformes × precio pactado | Taller, OP · CC Costura |
| | Destino desde CC | 791101 | Mismo | CC Costura |
| | 231202 | 713101 | Mismo | OP |
| `comprobante.recibido` del taller | 421101 + 401111 (IGV) | 421201 | Base + IGV | Taller |
| Diferencia factura vs devengo | 633301 o abono a 633301 | 421101 | Diferencia (alerta si supera umbral) | Taller, OP |
| `paquete.recibido` (traslado a acabado) | 231204 | 231202 | Costo de las unidades aceptadas; rechazos y faltantes quedan en 231202 hasta su disposición | OP, paquete |

## Terminado, segundas, mermas y reprocesos

| Evento | Cargo | Abono | Importe | Nota |
|---|---|---|---|---|
| `terminado.ingresado` | 211101 | 711101 | Costo de las unidades terminadas (método P-28) | OP |
| | 713101 | 231204 | Mismo | OP |
| `segunda.declarada`, política costo cero | Sin asiento | | | P-25 |
| `segunda.declarada`, política VNR | 221101 (subproducto) | 712101 / reduce costo del principal | VNR | P-25 |
| `merma.declarada` normal | Sin asiento: queda en el costo | | | Hasta el estándar del proceso |
| `merma.declarada` anormal | Gasto por pérdida anormal (P-23) | 2312xx del proceso | Costo de lo perdido sobre el estándar | NIC 2.16 a) |
| `reproceso.cerrado` anormal | Gasto por pérdida anormal (P-23) | 2312xx | Costo del reproceso | |

## Ventas, costo de ventas y existencias

| Evento | Cargo | Abono | Importe | Nota |
|---|---|---|---|---|
| `venta.reconocida` | 692101 | 211101 | Costo de ventas objetivo acumulado − reconocido (D-036) | 692 productos terminados; 691 es mercaderías (obs. 51) |
| Muestra cobrable | 692101 | 211101 | Costo | Con su ingreso |
| Muestra no cobrable | Gasto de ventas (P-23) | 211101 | Costo | Más IGV por retiro según D-021 y P-32 |
| `inventario.ajuste_aprobado` faltante | Gasto por faltante (P-23) | Cuenta de la existencia | Costo | Con autorización y sustento |
| `inventario.ajuste_aprobado` sobrante | Cuenta de la existencia | Ingreso por sobrante (P-23) | Costo | |
| Desvalorización | 695xxx | 29xxxx | Costo − VNR | |
| Baja por destrucción | 29xxxx (hasta lo desvalorizado) y gasto por el resto | Cuenta de la existencia | Costo | Acta y comunicación a SUNAT |
| `op.cancelada` | Existencia recuperable al VNR; gasto por el exceso | 2312xx | Costo acumulado | Con autorización; P-34 |

## Maquila (prestador del servicio, material ajeno)

| Evento | Cargo | Abono | Nota |
|---|---|---|---|
| Ingreso de material del cliente | Sin asiento | | Kárdex con propietario tercero, sin valor |
| Costos propios del servicio | Naturaleza → destino → capitalización en servicio en proceso (cuenta según P-23) | | Solo costos propios |
| Facturación del servicio | 121xxx | 704xxx prestación de servicios + 401111 | |
| Costo del servicio | 69xxxx costo del servicio | Servicio en proceso | |

## Moneda extranjera

El costo se registra en moneda funcional al tipo de cambio de la fecha de la operación. La diferencia de cambio entre el devengo y el pago de la cuenta por pagar va a 676xxx / 776xxx; nunca modifica el costo de la OP (obs. 83).
