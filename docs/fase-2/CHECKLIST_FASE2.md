# Checklist · Fase 2

Estados: **H** = hecho, con evidencia verificable; **P** = parcial; **N** = no iniciado. Un ítem solo se marca H si se puede comprobar con un archivo, una prueba o una captura citada en la columna «Evidencia».

| # | Etapa | Ítem | Estado | Evidencia o faltante |
|---|---|---|---|---|
| 1 | 0 · R4 | 368 credenciales nulas | H | T97; test_post_auth_login |
| 2 | 0 · R4 | 367 escrituras directas y roles por función | H | T98–T101 |
| 3 | 0 · R4 | 370 integridad de efectos | H | T102 |
| 4 | 0 · R4 | 371 regla contable única | H | T103 |
| 5 | 0 · R4 | 377 Contabilidad suspendida | H | T104, T105 |
| 6 | 0 · R4 | Regresión de las 95 pruebas previas | H | resultados_v06.json, 105 de 105 |
| 7 | 0 · R4 | Respuesta a las observaciones 369–382 | H | RESPUESTA_VERIFICACION_R4.md §2; 11 implementadas con prueba (T107–T118), 3 registradas para su fase (378–380) |
| 7a | 0 · R4 | Verificación del cierre: evidencia de lo que quedó parcial en 367, 368, 370, 371, 377 | H | T107–T111, T117, T118; DDL v0.7 y arnés entregados |
| 7b | 0 · R4 | Verificación técnica definitiva del revisor sobre v0.7 | H | 24/11: 10 de 12 cerradas; 383 y 384 bloqueantes |
| 7c | 0 · R4 | 383 integridad de las líneas económicas (crítica) | H | DDL v0.8; T119 |
| 7d | 0 · R4 | 384 autorización de la fuente económica (bloqueante) | H | DDL v0.8; T120 |
| 7e | 0 · R4 | 383 aprobada; 384 condicionada a 385 y 386 | H | Instrucción del 24/11 (tarde) |
| 7f | 0 · R4 | 385 autenticidad de la fuente económica | H | DDL v0.9 (operacion_fuente, roles de módulo); T121 |
| 7g | 0 · R4 | 386 correspondencia tipo + id de la fuente de costos | H | DDL v0.9; T122 |
| 7h | 0 · R4 | Autorización final de fusión a main | H | Autorizada el 24/11 (`revisiones/R4_2026-11-24_cierre_y_autorizacion_fusion.md`); fusión con etiqueta v0.9 |
| 8 | 2.1 | Estructura del repositorio: backend, frontend, docs | H | árbol en la rama |
| 9 | 2.1 | Python, FastAPI, SQLAlchemy 2 y PostgreSQL 16 | H | backend/requirements.txt |
| 10 | 2.1 | Alembic con una sola cabeza, igual al DDL vigente (v0.9) | H | test_migraciones_equivalencia |
| 11 | 2.1 | Credenciales fuera del repositorio | H | .env.example, preparar_bd.sh, rol NOLOGIN en el DDL |
| 12 | 2.1 | Pruebas automatizadas: unitarias, de módulo e integración | H | 87 pasan |
| 13 | 2.1 | CI | H | GitHub Actions run 45327935332 en verde |
| 14 | 2.1 | Docker y entornos | P | Dockerfile y compose escritos; no ejecutados aquí, sin demonio Docker |
| 15 | 2.1 | Respaldo y restauración probados | H | scripts/respaldo.py; tests/modulos/test_respaldo_restauracion.py (datos, objetos y seguridad iguales) |
| 16 | 2.2 | Empresas: alta configurada por script | H | scripts/configurar_empresa.py |
| 17 | 2.2 | Autenticación, sesión con token y selector de empresa | H | 5 archivos de integración auth; captura 01 |
| 18 | 2.2 | Roles, permisos y segregación en la base | H | T99–T101 |
| 19 | 2.2 | API y pantalla de administración de roles y usuarios | P | Roles (listar, crear, otorgar, revocar), catálogo de permisos, usuarios (alta con rol, asignar y quitar roles): 9 endpoints con pruebas (D-097), pantallas «Roles y permisos» y «Usuarios» con recorrido. Falta emitir aprobaciones desde la UI y sumar usuarios existentes (P-53) |
| 20 | 2.2 | Licencias y ediciones: activar y suspender módulos | P | Funciones en la base y menú por módulos contratados; falta pantalla de administración |
| 21 | 2.2 | Terceros: CRUD | H | 4 archivos de integración; pantalla; RUC verificado con el padrón de SUNAT (D-095, test_get_sunat_ruc) |
| 22 | 2.2 | Catálogo, rubros, unidades, centros y almacenes | P | Alta y cambio de centros de costo, rubros con cuentas e ítems: 6 endpoints con pruebas (D-098) y pantallas con recorrido. Unidades son un catálogo común. Falta alta de almacenes y ubicaciones (con Compras) |
| 23 | 2.2 | Configuración general | N | Hecho: datos generales de la empresa en pantalla (D-202) |
| 24 | 2.3 | Motor de documentos, numeración y estados en la base, con líneas económicas autorizadas, valorizadas y con fuente auténtica (370, 374, 383–386) | H | DDL v0.9, T01–T122 |
| 25 | 2.3 | Eventos, auditoría y evidencias en la base | H | DDL v0.6; consulta de auditoría en la UI |
| 26 | 2.3 | Kárdex, lotes, existencias y motor de costos en la base | H | DDL v0.6, caso integral v0.6 |
| 27 | 2.3 | API de escritura de documentos, kárdex y costos | N | Solo hay consultas |
| 28 | 2.3 | Conciliación kárdex–costos–contabilidad | P | Función en la base, endpoint y pantalla; el caso integral la cuadra en 26 pasos; sin prueba de integración |
| 29 | 2.3 | Periodos operativos | P | Función en la base; sin API |
| 30 | 2.4 | Plan PCGE de 6 dígitos con agrupadores | P | Plan de referencia de unas 65 cuentas; falta validarlo (P-23) |
| 31 | 2.4 | Asientos manuales con anexo, centro e idempotencia | H | test_post_contabilidad_asientos, con concurrencia de 4 hilos |
| 32 | 2.4 | Aprobación y contabilización; inmutabilidad posterior | H | DDL T-series; registro y confirmación en la API |
| 33 | 2.4 | Extorno | H | test_post_contabilidad_asiento_extorno |
| 34 | 2.4 | Diario, mayor y balance de comprobación | H | Endpoints, pantallas y pruebas de integración de los tres libros |
| 35 | 2.4 | Cierre de periodo contable | H | test_post_contabilidad_periodo_cierre |
| 36 | 2.4 | Plantillas automáticas y motor por eventos | P | Motor y DSL en la base (DDL v0.10, T123–T128); API de plantillas (listar, ver, crear y publicar) con 3 archivos de integración; pantalla de consulta de plantillas; documento contable por plantilla desde la pantalla. Falta: nueva versión de una plantilla existente (cierre de vigencia) y editor de plantillas en la pantalla |
| 37 | 2.4 | Caso integral regenerado por el motor de plantillas desde la aplicación (obs. 382) | P | `caso_integral_v10.py`: los 21 asientos los genera el motor desde operaciones y eventos reales y se comparan con el oráculo (0 diferencias); falta que la API de documentos invoque el motor al confirmar |
| 38 | 2.4 | ME y TC | P | Reexpresión de cuentas monetarias por documento a TC compra/venta y cancelación por documento en el motor (T127, D-091); pantalla «Diferencia de cambio» y API con prueba de integración. Falta la cancelación desde Tesorería (fase 3) y el reporte de saldos en ME por documento |
| 39 | 2.5 | Login y selector de empresa | H | Capturas 01 y 02 |
| 40 | 2.5 | Menú dinámico por módulos contratados | H | main.jsx; /auth/sesion entrega los módulos |
| 41 | 2.5 | Tablero | H | Captura 02 |
| 42 | 2.5 | Formularios de mantenimiento | P | Terceros, cuentas, centros de costo, rubros, ítems, usuarios y roles; faltan almacenes |
| 43 | 2.5 | Pantallas contables | H | Capturas 03–05 |
| 44 | 2.5 | Trazabilidad documental | H | Captura 06 |
| 45 | 2.5 | Consultas y reportes exportables (PDF y Excel) | P | Diario, mayor y balance de comprobación en Excel y PDF (D-099) con pruebas y descarga en el recorrido. Falta PLE (P-54) y exportar el resto de consultas |
| 46 | Transversal | Pruebas de integración para todos los endpoints | P | 23 de 35 endpoints tienen archivo |
| 47 | Transversal | Manuales de instalación y de usuario | H | MANUAL_INSTALACION.md, MANUAL_USUARIO_FASE2.md |
| 48 | Transversal | Prueba funcional automatizada de la interfaz | H | frontend/pruebas_funcionales/recorrido.py: 24 pantallas, alta de rol, rechazo de permiso sensible, documento por plantilla con asiento generado y diferencia de cambio sin saldos |
| 49 | 2.1 | Instalación en Windows | H | Ejecutada por Pablo el 24/11 (PostgreSQL 16.16, Python 3.14.5, `INICIAR_NEXIA.bat`): base creada, migraciones aplicadas, empresa de prueba e ingreso a la pantalla. Corregidos en el lanzador: detección de Python, claves con teclas especiales, mensaje de clave rechazada |
| 50 | 0 · R4 | Fusión a main con etiqueta estable | P | Fusión 25cd964 en main (CI en verde); etiqueta v0.9 creada, pero su envío a GitHub lo rechazó la política del entorno (403) |
