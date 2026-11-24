# Pruebas de diseño · v0.3

> Historial: versión v0.3. **Reemplazada por `PRUEBAS_DISENO_v0.4.md`.**

Pedido de Pablo (23/11/2026, D-044): demostrar con escenarios que el diseño soporta el objeto de costo genérico, las partidas compartidas, las modalidades y la consolidación sin duplicidades, antes de la segunda revisión.

Método: los seis escenarios se simulan con el libro de costos del diseño (`movimiento_costo` y sus cuatro operaciones) en `pruebas_diseno/simulacion_costos.py`. El script no es código de producto: verifica las invariantes I1–I6 de `MODELO_DATOS_v0.3.md` §3 y termina con error si alguna falla. Las restricciones del DDL (`DICCIONARIO_FASE2_v0.3.md`) se probaron además en PostgreSQL 16: una salida con importe positivo y un movimiento de "consolidación" son rechazados por la base.

Importes ilustrativos en soles; no son datos de LIVES.

## Datos de los escenarios

| Elemento | Datos |
|---|---|
| Grupo G-01 | OP-001 (1,000 prendas), OP-002 (800), OP-003 (1,200) |
| Partida P-001 | 500 kg: hilo 6,000 + O.S. tejeduría OS-T1 2,500 + O.S. tintorería OS-D1 1,500 = 10,000 → 20.00 por kg |
| Partida P-002 | 600 kg: hilo 7,800 + OS-T2 3,000 + OS-D2 2,400 = 13,200 → 22.00 por kg |
| Consumos | P-001: OP-001 300 kg, OP-002 150 kg (quedan 50) · P-002: OP-002 200 kg, OP-003 350 kg (quedan 50) |
| Confección | OP-001 en taller (OS-C1, 1,000 × 3.50) · OP-002 en planta (800 × 12 min × 0.25) · OP-003 mixta: 700 en taller (OS-C3 × 3.50) y 500 en planta |
| Indirectos | 12 min por prenda × 0.10 por minuto |
| Costo cargado al grupo | Flete 600 repartido a las OP por prendas. La base es ilustrativa: la define P-35 |
| Taller independiente | Orden recibida OR-77: 2,000 prendas, tela del cliente 800 kg, 10 min × 0.20, indirectos 1,000, tarifa 4.00 |

## Resultados

| # | Escenario | Qué se verifica | Resultado |
|---|---|---|---|
| E1 | Grupo de producción con múltiples OP | El grupo es objeto padre; cada OP mantiene su costo individual: OP-001 10,900 · OP-002 10,920 · OP-003 13,330 | Cumple |
| E2 | Partida compartida entre varias OP | P-001 transfiere 6,000 a OP-001 y 3,000 a OP-002 por kg consumidos; conserva 1,000 por sus 50 kg | Cumple (I1, I6) |
| E3 | OP que consume varias partidas | OP-002 recibe 3,000 de P-001 y 4,400 de P-002 | Cumple (I1) |
| E4 | Taller de confección independiente, sin Textil ni Contabilidad | Costo del servicio 5,000, ingreso 8,000; tela del cliente valorizada en 0; balance 800 kg = 760 consumidos + 40 devueltos; ningún asiento | Cumple (I2, I5) |
| E5 | Producción propia y tercerizada | OP-001 tercerizada, OP-002 propia, OP-003 mixta; cada O.S. transfiere su costo y queda en cero | Cumple (I1) |
| E6 | Consolidación sin duplicidades | Consolidado G-01 = 35,150 = Σ OP; costo incurrido 37,250 = 35,150 en OP + 2,100 en partidas; la consolidación no escribió movimientos | Cumple (I2, I3, I4) |
| Control negativo | Se siembra una entrada sin salida y una consolidación grabada | Las invariantes la detectan (I1, I2 e I4 fallan) | Cumple: el control funciona |

## Cuadre del costo incurrido (E6)

| Concepto | Importe |
|---|---|
| Hilo (P-001 y P-002) | 13,800.00 |
| O.S. textiles (tejeduría y tintorería) | 9,400.00 |
| O.S. de confección (OP-001 y OP-003) | 5,950.00 |
| Mano de obra propia (OP-002 y OP-003) | 3,900.00 |
| Indirectos | 3,600.00 |
| Flete del grupo | 600.00 |
| **Total incurrido** | **37,250.00** |
| En OP (consolidado G-01) | 35,150.00 |
| En existencia de partidas (100 kg) | 2,100.00 |
| **Total en objetos de costo** | **37,250.00** |

## Asientos de los escenarios (resumen)

| Paso | Asiento | Escenario |
|---|---|---|
| Conformidad de OS-T1 | 633301 / 421101; destino 9 / 791101; 2311xx anexo OS-T1 / 713101; reclasificación 2311xx anexo P-001 / 2311xx anexo OS-T1 | E2 |
| Salida de P-001 a corte | 231201 anexo OP-001 6,000 y anexo OP-002 3,000 / 231103 anexo P-001 9,000 | E2, E3 |
| Conformidad de OS-C1 | 633301 / 421101; destino; 231202 anexo OS-C1 / 713101; reclasificación 231202 anexo OP-001 / 231202 anexo OS-C1 | E5 |
| Consolidación de G-01 | Sin asiento | E6 |
| Taller OR-77 | Sin asientos (Contabilidad no contratada) | E4 |

## Salida del script

```
Escenarios E1, E2, E3, E5 y E6 · grupo G-01
  Objeto   Tipo                     Saldo
  G-01     grupo_produccion          0.00
  OP-001   op                   10,900.00
  OP-002   op                   10,920.00
  OP-003   op                   13,330.00
  P-001    partida               1,000.00
  P-002    partida               1,100.00
  OS-T1    orden_servicio            0.00
  OS-D1    orden_servicio            0.00
  OS-T2    orden_servicio            0.00
  OS-D2    orden_servicio            0.00
  OS-C1    orden_servicio            0.00
  OS-C3    orden_servicio            0.00
  Consolidado G-01 = 35,150.00  ·  suma OP = 35,150.00
  Existencia en partidas = 2,100.00 (P-001 50 kg, P-002 50 kg)
  [integral] I1 transferencias suman cero · I2 incurrido 37,250.00 = saldos 37,250.00 · I4 sin movimientos de consolidación → OK
  I3 consolidado = Σ OP + saldo propio del grupo → OK
  I6 kg recibidos = consumidos + existencia por partida → OK
  O.S. con saldo cero tras transferir a su objeto receptor → OK

Escenario E4 · taller independiente (Confección sola)
  Costo del servicio OR-77 = 5,000.00 · ingreso por servicio = 8,000.00 · margen = 3,000.00
  I5 material del cliente valorizado en 0 y balance 800 = 760 + 40 → OK
  Módulos activos: Confección. Sin Textil, sin Contabilidad: no se genera ningún asiento; el costo vive en el libro de costos.
  [taller] I1 transferencias suman cero · I2 incurrido 5,000.00 = saldos 5,000.00 · I4 sin movimientos de consolidación → OK

Control negativo · errores sembrados a propósito (deben fallar)
  [con errores sembrados] I1 transferencias suman cero · I2 incurrido 1,000.00 = saldos 3,000.00 · I4 sin movimientos de consolidación → FALLA: I1 transferencia o distribución que no suma cero; I2 incurrido 1000.00 ≠ saldos 3000.00; I4 la consolidación escribió movimientos
  Las invariantes detectan la duplicidad → OK

RESULTADO: todas las invariantes se cumplen
```
