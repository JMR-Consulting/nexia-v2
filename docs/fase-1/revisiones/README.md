# Historial de revisiones externas · Fase 1

Convención de nombres: `R<ronda>_<fecha>_<contenido>_v<versión del diseño>.md`. Nada se sobrescribe: cada ronda guarda lo que se envió, lo que respondió el revisor y la respuesta.

| Ronda | Fecha | Archivo | Contenido |
|---|---|---|---|
| R1 | 23/11/2026 | `R1_2026-11-23_paquete_v0.1.md` | Paquete enviado al revisor (diseño v0.1) |
| R1 | 23/11/2026 | `R1_2026-11-23_observaciones_revisor_sobre_v0.1.md` | Informe del revisor: 140 observaciones |
| R1 | 23/11/2026 | `R1_2026-11-23_respuesta_y_v0.2.md` | Respuesta a las 140 observaciones (v0.2, actualizada con D-044) |
| R2 | 23/11/2026 | `R2_2026-11-23_paquete_v0.3.md` | Paquete para la segunda revisión (diseño v0.3) |
| R2 | 23/11/2026 | `R2_2026-11-23_observaciones_revisor_sobre_v0.3.md` | Informe del revisor: verificación de R1 y 130 observaciones nuevas |
| R2 | 23/11/2026 | `R2_2026-11-23_respuesta.md` | Respuesta (copia de `RESPUESTA_REVISION_2.md`) |
| R3 | 23/11/2026 | `../PAQUETE_REVISION_FASE1_R3_v0.4.md` | Paquete para la tercera revisión (diseño v0.4) |
| R3 | 23/11/2026 | `R3_2026-11-23_observaciones_revisor_sobre_v0.4.md` | Informe del revisor: 96 observaciones (271–366) y aprobación condicionada |
| R3 | 23/11/2026 | `R3_2026-11-23_instrucciones_y_autorizacion_v0.5.md` | Instrucción de Pablo posterior a R3 (prioridades, decisiones aprobadas, alcance autorizado) |
| R3 | 23/11/2026 | `R3_2026-11-23_respuesta.md` | Respuesta (copia de `RESPUESTA_REVISION_3.md`) |
| R4 | 23/11/2026 | `../PAQUETE_REVISION_FASE1_R4_v0.5.md` | Paquete para la cuarta revisión (diseño v0.5), armado con `armar_paquete_r4.sh` |
| R4 | 23/11/2026 | (sin archivo) | El informe R4 no llegó al repositorio; Pablo lo resumió en la autorización de la fase 2 (críticas 367, 368, 370, 371, 377) |
| R4 | 23/11/2026 | `../../fase-2/RESPUESTA_REVISION_4.md` | Respuesta a las cinco críticas (DDL v0.6, T97–T106) |
| R4 | 24/11/2026 | `R4_2026-11-24_verificacion_cierre_y_observaciones_369-382.md` | Verificación focalizada del cierre de las críticas y transcripción íntegra de 369–382 |
| R4 | 24/11/2026 | `../../fase-2/RESPUESTA_VERIFICACION_R4.md` | Respuesta a la verificación y a 369–382 (DDL v0.7, T107–T118) |

Registro de rondas e instrucción para el revisor: `REGISTRO_E_INSTRUCCIONES.md`. El paquete se arma con `armar_paquete.sh`.

Documentos de diseño versionados en `docs/fase-1/` con el sufijo `_v0.x` (la versión mayor es la vigente): `MODELO_DATOS`, `ARQUITECTURA`, `CATALOGO_EVENTOS`, `MATRIZ_CONTABLE`, `DICCIONARIO_FASE2`, `PRUEBAS_DISENO`, `DECISIONES`, `PENDIENTES`; desde la v0.4 además `DDL_FASE2`, `RESULTADOS_PRUEBAS`, `CASO_INTEGRAL_CONTABLE` y `AUTOAUDITORIA`.
| R4 | 24/11/2026 | `R4_2026-11-24_cierre_definitivo_383_384.md` | Verificación técnica definitiva: 10 de 12 cerradas; 383 y 384 bloqueantes; 378–380 diferidas aprobadas |
| R4 | 24/11/2026 | `../../fase-2/RESPUESTA_CIERRE_DEFINITIVO_R4.md` | Respuesta: DDL v0.8, T119–T120 (119/119) |
| R4 | 24/11/2026 | `R4_2026-11-24_continuidad_385_386.md` | 383 aprobada; 384 condicionada a 385 y 386; continuidad de la fase 2 (texto cortado en §4.4) |
| R4 | 24/11/2026 | `../../fase-2/RESPUESTA_OBSERVACIONES_385_386.md` | Respuesta: DDL v0.9, T121–T122 (121/121) |
| R4 | 24/11/2026 | `R4_2026-11-24_cierre_y_autorizacion_fusion.md` | **R4 cerrada definitivamente.** 384, 385 y 386 cerradas; sin bloqueantes; fusión a main autorizada |
