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
| R4 | — | `R4_<fecha>_observaciones_revisor_sobre_v0.5.md` | Pendiente: informe del revisor |

Registro de rondas e instrucción para el revisor: `REGISTRO_E_INSTRUCCIONES.md`. El paquete se arma con `armar_paquete.sh`.

Documentos de diseño versionados en `docs/fase-1/` con el sufijo `_v0.x` (la versión mayor es la vigente): `MODELO_DATOS`, `ARQUITECTURA`, `CATALOGO_EVENTOS`, `MATRIZ_CONTABLE`, `DICCIONARIO_FASE2`, `PRUEBAS_DISENO`, `DECISIONES`, `PENDIENTES`; desde la v0.4 además `DDL_FASE2`, `RESULTADOS_PRUEBAS`, `CASO_INTEGRAL_CONTABLE` y `AUTOAUDITORIA`.
