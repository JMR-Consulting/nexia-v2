# Plan · Fase 2 (Núcleo)

Autorización del 23/11/2026: diseño aprobado, sin R5. Se trabaja en la rama `fase2-desarrollo`. La fusión a `main` requiere las cinco críticas de R4 cerradas, con su regresión. No incluye la implementación funcional de Manufactura, Textil, Confección, Compras, Ventas ni Exportaciones.

| Etapa | Contenido | Criterio de cierre | Estado |
|---|---|---|---|
| 0 · R4 | Críticas 367, 368, 370, 371 y 377 antes de consolidar el DDL y Alembic | Pruebas positivas, negativas y concurrentes; regresión de 95 | Hecha: v0.6 (105 de 105); verificación del cierre y 369–382 en v0.7 (117 de 117). Falta la verificación técnica definitiva del revisor |
| 2.1 Infraestructura | Repositorio, stack, Alembic, Docker, credenciales, pruebas, CI | CI en verde; migración igual al DDL; ninguna credencial versionada | Casi cerrada: falta ejecutar Docker y el respaldo/restauración |
| 2.2 Núcleo | Empresas, usuarios y autenticación, roles y permisos, segregación, licencias y ediciones, terceros, catálogo, rubros, unidades, centros, almacenes, configuración | API y pantalla de cada maestro con pruebas por endpoint | En desarrollo |
| 2.3 Plataforma | Documentos, numeración, estados, eventos, auditoría, evidencias, kárdex, lotes, existencias, motor de costos, periodos, conciliaciones | API de escritura de documentos y kárdex sobre el motor ya probado en la base | Base hecha; API en desarrollo |
| 2.4 Contabilidad | PCGE de 6 dígitos, anexos, centros, plantillas, motor por eventos, manuales y automáticos, aprobación, contabilización, extorno, libros, periodos, ME/TC, conciliación | Caso integral regenerado por el motor desde la aplicación; plan validado (P-23) antes de publicar las plantillas definitivas | En desarrollo |
| 2.5 Interfaz | Login, selector, menú por módulos, tablero, mantenimiento, consultas, contabilidad, trazabilidad | Recorrido de usuario con datos reales y capturas | Primera versión hecha |

Orden siguiente:
1. Pruebas de integración de los 16 endpoints que aún no las tienen.
2. API y pantalla de roles, usuarios y licencias.
3. Alta y edición de maestros.
4. API de plantillas y de documentos con efectos, para regenerar el caso integral desde la aplicación.
5. ME y TC.
6. Exportación a Excel y PDF.
7. Docker ejecutado, y respaldo y restauración.
