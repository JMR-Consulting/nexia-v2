# Avance · Fase 2 · corte 25/11/2026

Rama `fase2-culminacion` desde `main` (fusión 25cd964, R4 cerrada). DDL v0.12 = v0.9 + migraciones 0002 (motor de plantillas, obs. 382), 0003 (padrón de SUNAT, D-095) y 0004 (alta de usuarios, D-097). CI en GitHub Actions en verde. El porcentaje es el número de ítems de `CHECKLIST_FASE2.md` con evidencia verificable dividido entre el total de ítems de la etapa. Los ítems no pesan lo mismo, así que el porcentaje es indicativo; lo que vale es la lista de faltantes.

| Etapa | Terminado | En desarrollo o parcial | No iniciado | % con evidencia |
|---|---|---|---|---|
| 0 · R4 | Cerrada definitivamente; fusionada a main (25cd964) | Etiqueta v0.9 sin publicar en GitHub (403 del entorno) | — | 94 % (15/16) |
| 2.1 Infraestructura | Estructura, stack, Alembic ≡ DDL (0001 + 0002), credenciales fuera del repositorio, pruebas, CI, respaldo y restauración probados, instalación en Windows ejecutada por Pablo | Docker escrito y no ejecutado | — | 90 % (9/10) |
| 2.2 Núcleo | Alta de empresa, autenticación y selector, roles y segregación en la base, terceros con verificación en el padrón de SUNAT | Seguridad (roles, permisos y usuarios con alta, asignación, retiro y revocación en API y pantallas; faltan aprobaciones desde la UI), licencias (sin pantalla), maestros (alta y cambio de centros, rubros e ítems; faltan almacenes) | Configuración general | 50 % (4/8) |
| 2.3 Plataforma | Documentos, eventos, auditoría, kárdex y costos en la base, con el caso integral | Conciliación (sin prueba de API); periodos operativos | API de escritura de documentos, kárdex y costos | 50 % (3/6) |
| 2.4 Contabilidad | Asiento manual idempotente, contabilización inmutable, extorno, cierre de periodo, diario, mayor y balance con pruebas | Plan (falta validarlo, P-23); motor de plantillas en la base con el caso integral regenerado por él (falta que la API de documentos lo invoque al confirmar, y la API y UI de plantillas); ME y TC en el motor (reexpresión y cancelación por partidas; falta API y UI) | — | 56 % (5/9) |
| 2.5 Interfaz | Login, selector, menú por módulos, tablero, contabilidad, trazabilidad | Mantenimiento (terceros, cuentas, maestros, usuarios); exportación a Excel y PDF de diario, mayor y balance | — | 71 % (5/7) |

## Pruebas

| Suite | Resultado |
|---|---|
| Diseño, DDL v0.10 | 127 de 127 (T123–T128 del motor; dos corridas) |
| Diseño, DDL v0.9 (verificado) | 121 de 121 |
| Diseño, DDL v0.8 (verificado) | 119 de 119 |
| Diseño, DDL v0.7 (verificado) | 117 de 117 |
| Diseño, DDL v0.6 (entregado a R4) | 105 de 105 |
| Caso integral v0.10 | 26 pasos; los 21 asientos los genera el motor; 0 diferencias con el oráculo contable; conciliación y oráculo de cifras sin diferencias |
| Caso integral v0.9 (regresión) | 26 pasos, sin diferencias, igual al oráculo |
| Interfaz (prueba funcional) | 24 pantallas sin error; alta de rol, rechazo de permiso sensible, documento por plantilla con su asiento, diferencia de cambio y alta de tercero con el padrón de SUNAT |
| Backend | 2115 de 2115 en el CI (20/12, D-239) |
| Endpoints con prueba de integración | 37 de 49 |

## Errores pendientes

| Error | Gravedad | Plan |
|---|---|---|
| 12 endpoints sin prueba de integración (consultas de plataforma, listados de cuentas, periodos y asientos) | Media: funcionan en el recorrido con capturas, pero sin prueba que lo fije | Siguiente paso del plan |
| El límite de intentos de login vive en la memoria del proceso | Baja con un solo proceso | Pasarlo a la base antes de producción |
| Docker no se ha ejecutado | Media | Probarlo en una máquina con Docker |
| El control NX122 «total declarado = total contabilizado» obliga al módulo a declarar el total de un asiento compuesto que no conoce de antemano (P-49) | Media: en el caso lo declara el oráculo, no el motor | Rediseñarlo con los contratos de fase 3 |

No hay errores críticos de seguridad abiertos conocidos.

## Avance por componente (25/11)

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
| Motor de plantillas (obs. 382) | Hecho (DSL por hechos, v0.10) | Hecho (`asiento_proyectar`, cuenta del objeto, reclasificación, ME por documento) | Hecho para Contabilidad: documento por plantilla y diferencia de cambio desde la pantalla; los documentos de los módulos operativos lo invocarán en la fase 3 | Hecho (T123–T128; caso v10 con 0 diferencias; 4 archivos de integración; recorrido) | — | Versionado de plantillas y editor en la pantalla |
| Interfaz | — | 21 pantallas | Hecho | Recorrido automatizado | — | Filtros, paginación, exportación, tablero ejecutivo |
| Infraestructura: CI, migraciones, respaldo, instalación Windows | Hecho | Hecho | Windows ejecutado por Pablo (PostgreSQL 16.16, Python 3.14.5) | Hecho | — | Docker ejecutado |
