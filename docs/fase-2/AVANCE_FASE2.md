# Avance · Fase 2 · corte 24/11/2026

Rama `fase2-desarrollo`, commits 910d449, c52503e y 0df1277. CI en GitHub Actions en verde. El porcentaje es el número de ítems de `CHECKLIST_FASE2.md` con evidencia verificable dividido entre el total de ítems de la etapa. Los ítems no pesan lo mismo, así que el porcentaje es indicativo; lo que vale es la lista de faltantes.

| Etapa | Terminado | En desarrollo o parcial | No iniciado | % con evidencia |
|---|---|---|---|---|
| 0 · R4 | Las 5 críticas con la evidencia que pidió la verificación (T107–T111, T117, T118); 369–382 respondidas una por una, 11 implementadas con prueba (DDL v0.7) | 378–380 registradas para su fase (D-080 a D-082) | Verificación técnica definitiva del revisor sobre v0.7 | 89 % (8/9) |
| 2.1 Infraestructura | Estructura, stack, Alembic ≡ DDL, credenciales fuera del repositorio, 87 pruebas, CI | Docker escrito y no ejecutado | Respaldo y restauración | 75 % (6/8) |
| 2.2 Núcleo | Alta de empresa, autenticación y selector, roles y segregación en la base, terceros | Licencias (sin pantalla); maestros (solo consulta) | API y UI de roles y usuarios; configuración | 50 % (4/8) |
| 2.3 Plataforma | Documentos, eventos, auditoría, kárdex y costos en la base, con el caso integral | Conciliación (sin prueba de API); periodos operativos | API de escritura de documentos, kárdex y costos | 50 % (3/6) |
| 2.4 Contabilidad | Asiento manual idempotente, contabilización inmutable, extorno, cierre de periodo, diario, mayor y balance con pruebas | Plan (falta validarlo, P-23), plantillas (sin API) | Caso integral desde la aplicación (obs. 382); ME y TC | 56 % (5/9) |
| 2.5 Interfaz | Login, selector, menú por módulos, tablero, contabilidad, trazabilidad | Mantenimiento (terceros y cuentas) | Exportación a Excel y PDF | 71 % (5/7) |

## Pruebas

| Suite | Resultado |
|---|---|
| Diseño, DDL v0.7 | 117 de 117 (dos corridas) |
| Diseño, DDL v0.6 (entregado a R4) | 105 de 105 |
| Caso integral v0.7 | 26 pasos, sin diferencias, igual al oráculo |
| Backend | 113 de 113 |
| Endpoints con prueba de integración | 17 de 29 |

## Errores pendientes

| Error | Gravedad | Plan |
|---|---|---|
| 12 endpoints sin prueba de integración (consultas de plataforma, cuentas, periodos y asientos) | Media: funcionan en el recorrido con capturas, pero sin prueba que lo fije | Siguiente paso del plan |
| El límite de intentos de login vive en la memoria del proceso | Baja con un solo proceso | Pasarlo a la base antes de producción |
| Docker no se ha ejecutado | Media | Probarlo en una máquina con Docker |

No hay errores críticos de seguridad abiertos conocidos.
