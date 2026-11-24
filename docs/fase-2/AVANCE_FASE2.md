# Avance · Fase 2 · corte 24/11/2026

Rama `fase2-desarrollo` (último corte: DDL v0.9, observaciones 385 y 386). CI en GitHub Actions en verde. El porcentaje es el número de ítems de `CHECKLIST_FASE2.md` con evidencia verificable dividido entre el total de ítems de la etapa. Los ítems no pesan lo mismo, así que el porcentaje es indicativo; lo que vale es la lista de faltantes.

| Etapa | Terminado | En desarrollo o parcial | No iniciado | % con evidencia |
|---|---|---|---|---|
| 0 · R4 | 5 críticas, 369–382, 383 y 384 (v0.7–v0.8); 385 y 386 implementadas (v0.9, T121–T122) | 378–380 aprobadas para su fase; 382 abierta (cierre de fase 2) | Autorización final de fusión a main | 93 % (13/14) |
| 2.1 Infraestructura | Estructura, stack, Alembic ≡ DDL, credenciales fuera del repositorio, 87 pruebas, CI | Docker escrito y no ejecutado | Respaldo y restauración | 75 % (6/8) |
| 2.2 Núcleo | Alta de empresa, autenticación y selector, roles y segregación en la base, terceros | Seguridad (roles, permisos, usuarios y asignación con API y pantallas; faltan quitar, revocar y altas de usuarios), licencias (sin pantalla), maestros (solo consulta) | Configuración general | 50 % (4/8) |
| 2.3 Plataforma | Documentos, eventos, auditoría, kárdex y costos en la base, con el caso integral | Conciliación (sin prueba de API); periodos operativos | API de escritura de documentos, kárdex y costos | 50 % (3/6) |
| 2.4 Contabilidad | Asiento manual idempotente, contabilización inmutable, extorno, cierre de periodo, diario, mayor y balance con pruebas | Plan (falta validarlo, P-23), plantillas (sin API) | Caso integral desde la aplicación (obs. 382); ME y TC | 56 % (5/9) |
| 2.5 Interfaz | Login, selector, menú por módulos, tablero, contabilidad, trazabilidad | Mantenimiento (terceros y cuentas) | Exportación a Excel y PDF | 71 % (5/7) |

## Pruebas

| Suite | Resultado |
|---|---|
| Diseño, DDL v0.9 | 121 de 121 (dos corridas) |
| Diseño, DDL v0.8 (verificado) | 119 de 119 |
| Diseño, DDL v0.7 (verificado) | 117 de 117 |
| Diseño, DDL v0.6 (entregado a R4) | 105 de 105 |
| Caso integral v0.9 | 26 pasos, sin diferencias, igual al oráculo |
| Interfaz (prueba funcional) | 21 pantallas sin error; alta y rechazo desde la pantalla |
| Backend | 145 de 145 |
| Endpoints con prueba de integración | 23 de 35 |

## Errores pendientes

| Error | Gravedad | Plan |
|---|---|---|
| 12 endpoints sin prueba de integración (consultas de plataforma, listados de cuentas, periodos y asientos) | Media: funcionan en el recorrido con capturas, pero sin prueba que lo fije | Siguiente paso del plan |
| El límite de intentos de login vive en la memoria del proceso | Baja con un solo proceso | Pasarlo a la base antes de producción |
| Docker no se ha ejecutado | Media | Probarlo en una máquina con Docker |

No hay errores críticos de seguridad abiertos conocidos.
