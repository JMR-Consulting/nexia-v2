# Respuesta a la revisión externa 4 · críticas 367, 368, 370, 371, 377

Rama `fase2-desarrollo` (commit 910d449 y siguientes). DDL `docs/fase-1/DDL_FASE2_v0.6.sql`, idéntico a la migración Alembic `backend/migrations/sql/0001_esquema_fase2_v06.sql`; la igualdad la verifica `tests/modulos/test_migraciones_equivalencia.py`.
Toda la evidencia se obtuvo ejecutando como `nexia_app`, el rol sin privilegios de la aplicación, en PostgreSQL 16.15. Las pruebas están en `docs/fase-1/pruebas_diseno/pruebas_r4_v06.py` y los resultados en `resultados_v06.json`: **105 de 105** pruebas pasan (95 de regresión de v0.5 y 10 nuevas).

## Críticas

| Obs. | Problema | Corrección en v0.6 | Pruebas positivas | Pruebas negativas | Pruebas concurrentes | Estado |
|---|---|---|---|---|---|---|
| 368 | Autenticación con credenciales nulas | `sesion_abrir` rechaza correo, clave o RUC nulos o vacíos, claves de menos de 8 caracteres y hashes vacíos o cortos. La comparación usa `IS DISTINCT FROM crypt(...)`, de modo que un NULL nunca equivale a verdadero. | T97: la credencial válida abre sesión | T97: 9 combinaciones devuelven NX004. En la API, `test_post_auth_login`: correo o clave faltante devuelve 422; clave incorrecta, usuario inexistente o de otra empresa devuelven 401 | — | Cerrada |
| 367 | Escritura directa de roles, permisos, licencias y configuración sensible | Se revocan INSERT, UPDATE y DELETE de `nexia_app` sobre `rol`, `rol_permiso`, `usuario_empresa_rol`, `modulo_empresa`, `periodo_contable` y `periodo_operativo`. Todo cambio pasa por funciones SECURITY DEFINER que exigen permiso (`rol_crear`, `rol_permiso_otorgar`/`revocar`, `usuario_rol_asignar`/`quitar`, `periodo_crear`/`reabrir`, `modulo_activar`/`suspender`). Las funciones prohíben autoasignarse un rol o ampliar el propio, y exigen aprobación de un tercero, ligada al contenido, para los permisos sensibles. El trigger `tg_config_sensible` exige permiso por tabla en tipos de documento, plan, plantillas, configuración de costos y maestros | T99 y T100: con permiso y aprobación de U3 pasa; 3 cambios auditados | T98: 7 escrituras directas rechazadas por privilegio. T99: NX011 sin permiso, NX012 al autoasignarse o autoampliarse, NX035 sin aprobación. T100: cuatro tablas de configuración rechazan sin permiso y la reapertura sin aprobación también se rechaza | T101: dos administradores asignan a la vez roles incompatibles; una asignación pasa y la otra devuelve NX010 | Cerrada |
| 370 | Integridad semántica y monetaria de los efectos obligatorios | Nuevo campo `tipo_documento.eventos_confirmacion`, con un CHECK que lo exige si el tipo declara el efecto evento. `tg_documento_efectos` comprueba tres cosas. NX120: falta un efecto, el evento no es del tipo declarado, o falta el asiento cuando la regla lo exige. NX121: un efecto no tiene evento propio o el evento es de otro documento. NX122: por evento y objeto, el libro debe igualar a la cuenta 2x con su anexo, el kárdex valorizado a su cuenta de existencia, y las líneas en ME deben usar el TC del documento | T102: el documento íntegro confirma | T102: evento de otro tipo devuelve NX120; kárdex sin evento, NX121; kárdex de 100 contra 241101 por 90, NX122; libro de 7 contra 231201 por 8, NX122 | Diferidos al COMMIT (trigger diferido) | Cerrada |
| 371 | Reglas dispersas de obligación contable, fecha de corte y activación | Una sola función, `contabilidad_regla(empresa, documento)`, devuelve exigible, fecha mínima y motivo. La usan tanto la confirmación del documento (`tg_documento_efectos`) como la validación del asiento automático (`tg_asiento_guard`: NX130 si no es exigible, NX111 si la fecha es anterior al corte) | T103: el asiento del 02/11 confirma | T103: un histórico sin asiento devuelve NX120; un asiento del 25/10 (antes del corte del 01/11) devuelve NX111 | — | Cerrada |
| 377 | Escritura contable con Contabilidad suspendida | `tg_contabilidad_activa`, SECURITY DEFINER, toma `modulo_empresa` con FOR SHARE y rechaza con NX130 cualquier escritura en asiento, líneas, plan, rubro_cuenta, plantillas y periodo contable. Con el módulo suspendido, la regla única declara no exigible el asiento | T104: el documento confirma sin asiento | T104: 5 escrituras rechazadas con NX130 | T105, en los dos órdenes. Si la suspensión va primero, el registro espera y se rechaza (0 asientos). Si el registro va primero, la suspensión espera (1 asiento) | Cerrada |

## Brechas adicionales encontradas y cerradas, fuera de R4

| Hallazgo | Corrección | Prueba |
|---|---|---|
| Un usuario de consulta podía registrar asientos manuales y extornar | `tg_asiento_guard` exige `contabilidad.asiento.registrar` para los asientos no automáticos y `contabilidad.asiento.extornar` para los extornos | T106; integración `test_post_contabilidad_asientos::test_usuario_sin_permiso_no_registra` y equivalente en extorno |
| La aplicación podía escribir terceros, ítems y otros maestros sin permiso | `tg_config_sensible('nucleo.maestro.administrar')` en tercero, item, item_unidad, rubro, centro_costo, almacén y ubicación | `test_post_terceros`, `test_put_terceros` (403 sin permiso) |
| Extornar el asiento de otra empresa terminaba en un error interno | `asiento_extornar` devuelve NX132 «asiento inexistente», que la API traduce a 404 | `test_post_contabilidad_asiento_extorno` |
| Al revocar la escritura directa, la aplicación perdió el bloqueo FOR SHARE del periodo | Función definer `_periodo_contable_tomar` | Regresión T01–T96 |

## Observaciones 369–382 no críticas

La autorización ordena incorporarlas a la fase 2 o a la fase funcional que corresponda «según R4». No tengo en este repositorio el texto del informe R4 con esas observaciones; en el paquete solo constan las cinco críticas. Se registra como **P-44**: Pablo debe adjuntar el informe R4 completo. Con el texto se responderá cada observación individualmente, como en R2 y R3. No se inventan respuestas.

## Condición de fusión a `main`

Están cerradas las cinco críticas y la regresión pasa: 105 de 105 en el diseño y 87 de 87 en el backend, este último corrido también en GitHub Actions (CI en verde sobre `fase2-desarrollo`). La fusión queda a decisión de Pablo; no se ha hecho.
