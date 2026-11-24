# Avance · Fase 2 · corte 24/11/2026

Rama `fase2-culminacion` desde `main` (fusión 25cd964, R4 cerrada, DDL v0.9). CI en GitHub Actions en verde. El porcentaje es el número de ítems de `CHECKLIST_FASE2.md` con evidencia verificable dividido entre el total de ítems de la etapa. Los ítems no pesan lo mismo, así que el porcentaje es indicativo; lo que vale es la lista de faltantes.

| Etapa | Terminado | En desarrollo o parcial | No iniciado | % con evidencia |
|---|---|---|---|---|
| 0 · R4 | Cerrada definitivamente; fusionada a main (25cd964) | Etiqueta v0.9 sin publicar en GitHub (403 del entorno) | — | 94 % (15/16) |
| 2.1 Infraestructura | Estructura, stack, Alembic ≡ DDL, credenciales fuera del repositorio, pruebas, CI, respaldo y restauración probados | Docker escrito y no ejecutado; Windows documentado y no ejecutado | — | 80 % (8/10) |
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
| Backend | 146 de 146 |
| Endpoints con prueba de integración | 23 de 35 |

## Errores pendientes

| Error | Gravedad | Plan |
|---|---|---|
| 12 endpoints sin prueba de integración (consultas de plataforma, listados de cuentas, periodos y asientos) | Media: funcionan en el recorrido con capturas, pero sin prueba que lo fije | Siguiente paso del plan |
| El límite de intentos de login vive en la memoria del proceso | Baja con un solo proceso | Pasarlo a la base antes de producción |
| Docker no se ha ejecutado | Media | Probarlo en una máquina con Docker |

No hay errores críticos de seguridad abiertos conocidos.

## Avance por componente (24/11, tras la fusión)

Cada columna se marca solo si hay evidencia verificable:
- **Diseño:** DDL y pruebas de diseño.
- **Programación:** API o lógica en la base.
- **Integración:** pantalla, API y PostgreSQL funcionando juntas.
- **Pruebas:** integración o módulo.
- **Aceptación:** validada por Pablo o Melanie.

Nada tiene aceptación funcional todavía.

| Componente | Diseño | Programación | Integración | Pruebas | Aceptación | Falta |
|---|---|---|---|---|---|---|
| Sesión, selector de empresa, seguridad (roles, permisos, usuarios) | Hecho | Hecho | Hecho | Hecho | — | Quitar roles, revocar permisos, alta de usuarios, matriz gráfica, aprobaciones desde la UI |
| Empresas, licencias y activación de módulos | Hecho | En la base | — | Diseño | — | API y pantallas |
| Maestros (terceros, ítems, rubros, unidades, centros, almacenes) | Hecho | Terceros completo; resto solo consulta | Parcial | Parcial | — | Alta y edición del resto |
| Documentos, numeración, estados, eventos, líneas y fuentes | Hecho | En la base | Solo consulta y trazabilidad | Diseño | — | API de registro y confirmación de documentos |
| Kárdex, lotes, motor de costos, conciliación | Hecho | En la base | Solo consulta | Diseño y caso integral | — | API de escritura |
| Contabilidad manual: asientos, extorno, periodos, diario, mayor, balance | Hecho | Hecho | Hecho | Hecho | — | ME y TC, exportación a Excel y PDF, saldos por anexo |
| Motor de plantillas (obs. 382) | Hecho (DSL, selección, guardas) | Falta la proyección | — | — | — | Proyección de reglas sobre el evento y regeneración de los 26 pasos |
| Interfaz | — | 21 pantallas | Hecho | Recorrido automatizado | — | Filtros, paginación, exportación, tablero ejecutivo |
| Infraestructura: CI, migraciones, respaldo | Hecho | Hecho | — | Hecho | — | Docker y Windows ejecutados |
