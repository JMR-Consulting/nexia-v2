# Contrato funcional — Planillas v0.2

v0.2 (29/11): respuestas de Pablo a P-71 (D-129): asignación familiar voluntaria en MYPE; SIS semicontributivo opcional en microempresa (S/ 15 del empleador); CTS de la pequeña empresa con 1/6 de su gratificación; tasas AFP automáticas desde la SBS.

Fecha: 29/11/2026. Decisiones de Pablo (29/11): régimen general y MYPE; planilla mensual completa en el primer bloque (PLAME y T-Registro en el siguiente); el destajo de Confección entra a la planilla; gratificación, CTS y vacaciones se provisionan cada mes. Registro: D-128.

## 1. Alcance por bloques

| Bloque | Contenido | Estado |
|---|---|---|
| P.1 | Parámetros (UIT, RMV, EsSalud, ONP, AFP por mes de devengue), trabajadores y contratos | Hecho (D-128) |
| P.2 | Planilla mensual: novedades, cálculo, renta de 5.ª, aportes, provisiones, cierre (documento PLA), asiento y boletas | Hecho (D-128) |
| P.3 | Destajo de Confección como remuneración variable; pago del neto desde Tesorería | Pendiente |
| P.4 | PLAME (archivos para SUNAT) y T-Registro; liquidación de beneficios sociales; pago de gratificación y CTS | Pendiente |

## 2. Reglas de cálculo (base legal a confirmar por Pablo en P-71)

| Concepto | Régimen general (D. Leg. 728; D. Ley 22342) | Pequeña empresa | Microempresa |
|---|---|---|---|
| Remuneración | Mensual fija, proporcional a los días del mes (mes de 30 días) desde el ingreso y hasta el cese | Igual | Igual |
| Asignación familiar | 10 % de la RMV vigente, si el contrato la tiene | No obligatoria: solo si la empresa la otorga | No obligatoria: solo si la empresa la otorga |
| Horas extra | Valor hora = remuneración ÷ 30 ÷ 8; primeras dos horas del día +25 %, siguientes +35 % (se registran las horas de cada tramo) | Igual | Igual |
| Faltas y tardanzas | Remuneración ÷ 30 por día; valor minuto = valor hora ÷ 60 | Igual | Igual |
| ONP | 13 % de la remuneración afecta | Igual | Igual |
| AFP | Aporte 10 %, prima de seguro (hasta la remuneración máxima asegurable) y comisión sobre flujo si el afiliado está en flujo; tasas por AFP y mes de devengue | Igual | Igual |
| EsSalud (empleador) | 9 % de la remuneración afecta, con base mínima la RMV | Igual | 9 %, o SIS semicontributivo: S/ 15 mensuales del empleador (asiento 627101 contra 403901) |
| Gratificación (provisión) | 1/6 de la remuneración computable al mes, más bonificación extraordinaria del 9 % (Ley 30334) | 1/12 al mes (media remuneración por semestre) más 9 % | No corresponde |
| CTS (provisión) | (remuneración computable + 1/6 de la gratificación) ÷ 12 | (remuneración computable + 1/6 de su gratificación) ÷ 24: media remuneración por año | No corresponde |
| Vacaciones (provisión) | Remuneración computable ÷ 12 (30 días por año) | ÷ 24 (15 días) | ÷ 24 (15 días) |
| Renta de 5.ª | Proyección anual (remuneraciones del año, más las que faltan y las gratificaciones de julio y diciembre con su bonificación), menos 7 UIT; escala 8 %, 14 %, 17 %, 20 % y 30 % por tramos de 5, 20, 35 y 45 UIT; retención: enero a marzo ÷ 12; abril ÷ 9; mayo a julio ÷ 8; agosto ÷ 5; setiembre a noviembre ÷ 4; diciembre, el saldo (restando las retenciones previas desde abril) | Igual | Igual |

Remuneración computable: remuneración del mes más asignación familiar (sin horas extra ni descuentos). Remuneración afecta (ONP, AFP, EsSalud, 5.ª): total de ingresos del mes menos faltas y tardanzas.

## 3. Valores vigentes cargados (editables; P-71)

| Parámetro | Valor | Fuente |
|---|---|---|
| UIT 2026 | S/ 5,500 | D. S. 301-2025-EF |
| RMV | S/ 1,130 hasta set-2026; S/ 1,230 desde 01/10/2026 | D. S. 015-2026-TR (segundo tramo a S/ 1,300 pendiente de decreto) |
| AFP (devengue 2026-08) | Aporte 10 %; prima 1.37 %; RMA S/ 12,672.65; flujo: Habitat 1.47 %, Integra 1.55 %, Prima 1.60 %, Profuturo 1.69 % | SBS (Profuturo, de fuente secundaria: confirmar) |

## 4. Asiento de la planilla (con Contabilidad)

| Línea | Cargo | Abono | Anexo y centro |
|---|---|---|---|
| Remuneraciones (básica, asignación familiar, horas extra, menos faltas) | 621101 | | Centro del contrato |
| EsSalud | 627101 | 403101 | Centro del contrato |
| ONP | | 403201 | |
| AFP (aporte, prima y comisión) | | 417101 (nueva) | |
| Renta de 5.ª | | 401731 (nueva) | |
| Adelantos y otros descuentos | | 141201 (nueva) | Trabajador |
| Neto a pagar | | 411101 | Trabajador |
| Provisión de gratificación y bonificación | 621401 | 411401 | Centro / trabajador |
| Provisión de CTS | 629101 | 415101 | Centro / trabajador |
| Provisión de vacaciones | 621501 | 411501 | Centro / trabajador |
| Destino, si el centro tiene cuenta de destino | 9x del centro | 791101 | |

## 5. Pendientes

P-71 resuelto por Pablo (D-129). Las tasas AFP se actualizan cada mes desde la SBS (scripts/actualizar_tasas_afp.py).
