# Fase 0 · Inventario de la v31

Base revisada: `JMR-Consulting/nexia`, commit `989a319` (23/11/2026).
Entorno de prueba: Python 3.12, PostgreSQL 16 local con la función `uuidv7()` agregada (la v31 exige PostgreSQL 18). Esquema creado con las 176 migraciones Alembic desde cero.

## 1. Resultado de las pruebas

| Grupo | Resultado | Causa de las fallas |
|---|---|---|
| Unitarias | 619 de 619 pasan | — |
| Integración (con migraciones) | 480 de 480 pasan | — |
| Módulo (auth: guardas, permisos, sesiones, login) | 110 no llegan a correr | La tabla `diferencias_cambio` está declarada dos veces como modelo (`app/core/diferencia_cambio.py` y `app/modules/contabilidad/services/diferencia_cambio_service.py`). Al crear el esquema desde los modelos, el índice `ix_diferencias_cambio_empresa_id` se duplica y la creación falla. Las pruebas de la capa de seguridad no se están ejecutando. |
| Arquitectura | 10 fallan | Routers que llaman al repositorio o a SQLAlchemy sin pasar por el servicio: `contabilidad/reportes`, `tesoreria`, `documentos` (12 llamadas), `ventas`, `mobile_api`, `soporte`, `edicion`. Una prueba apunta a `auditoria/service.py`, que ya no existe. |

## 2. Esquema

| Hallazgo | Evidencia |
|---|---|
| Migraciones | 176 migraciones crean 140 tablas. Hoy funcionan desde cero (se probó). |
| Modelos sin tabla | 4 modelos no tienen migración: `conceptos_planilla`, `config_detracciones`, `config_retenciones`, `usuario_empresa_acceso`. Ninguno se usa fuera de su propio archivo. |
| Modelo duplicado | `diferencias_cambio` (ver pruebas). |
| Tablas que nadie usa | 12 tablas no se leen ni escriben fuera de su modelo: `depreciaciones_activos`, `conciliaciones_bancarias`, `comprobante_items`, `tipos_afectacion_igv`, `workflow_approvals`, `workflow_instances`, `comentarios_ticket`, `intentos_login`, más las 4 sin migración. Consecuencia: la depreciación de activos y la conciliación bancaria no se guardan como registro. |
| Identificadores | 100 tablas con UUID y 26 catálogos con entero. `empresa_id` es UUID en todas. Unificación correcta desde el 26/10. |

## 3. Motor contable

| Hallazgo | Evidencia |
|---|---|
| Un solo motor | `DTOEngineV14` (`contabilidad/services/dto_engine.py`) recibe un asiento armado y lo contabiliza o lo deja pendiente. Es la pieza más sólida. |
| Plantillas en código | Las plantillas de asiento (`AsientosAutomaticos`) están escritas en Python con códigos cortos (`"121"`, `"421"`, `"201"`, `"681"`) que se convierten a 6 dígitos al guardar. No se pueden configurar por empresa ni por tipo de documento sin programar. |
| Plantillas sin uso | De 16 plantillas, 9 no se llaman desde ninguna parte: entrada de inventario, depreciación, producción MP, producción MO, notas de abono y cargo, y las 4 de notas de compra (las notas de venta sí se usan). |
| Lógica contable en lugares equivocados | Asientos generados desde modelos (`rrhh/models/planilla.py`, `activos_fijos/models/activo.py`) y desde un repositorio (`compras/repository.py`). La planilla genera asiento en dos lugares distintos. |
| Producción | Al cerrar una OP genera un solo asiento: cargo 21 / abono 71 por el costo total, con códigos de 2 dígitos. No hay producto en proceso (23), ni consumo por proceso, ni liquidación. Si el asiento falla, solo se escribe una advertencia en el log y la OP queda cerrada sin asiento. |
| Errores silenciados | 137 bloques `except Exception`; en 13 el error solo se registra o se ignora. En el tablero financiero, si falla la consulta, el inventario se muestra como 0. |

## 4. SQL escrito a mano

22 sentencias en 9 archivos. Las 3 con texto variable (`tablero_financiero.py` ×2, `dto_engine.py` ×1) interpolan nombres internos (filtro armado por el propio código, nombre de tabla de origen), no datos del usuario: el riesgo de inyección es bajo, pero el patrón está prohibido en la v2.

## 5. Interfaz

| Hallazgo | Evidencia |
|---|---|
| Tamaño | 20 pantallas React para 512 endpoints. |
| Nombres | `page1.jsx` a `page9.jsx`, de 503 a 1,470 líneas cada una. |
| Llamadas a rutas retiradas | El frontend todavía llama a `observabilidad`, `saas`, `pasarelas` y `onboarding`, que se desmontaron del backend el 02/10. |
| Sesión | Los tokens se guardan en `localStorage` (expuestos si hay XSS). |

## 6. Módulos

42 módulos. Vacíos: `portal_web`, `portal_comercial`, `demo`. Casi vacíos: `workflow` (119 líneas, ofrecido en Enterprise), `mobile_api`. Duplicados de concepto: `crm` y `crm_comercial`; `documentos` y `documentos_oficiales`.

## 7. Qué se rescata, qué se rediseña, qué se descarta

| Decisión | Qué | Por qué |
|---|---|---|
| Rescatar (lógica y conocimiento) | Catálogo PCGE 2026 y plan de 6 dígitos; catálogos SUNAT (tablas 07 y 09 de anexos); subdiarios; tipo de cambio normado y diferencia de cambio (una sola vez); registro manual por tipo de diario; rubros de compra ligados a cuenta; circuito OC → factura → almacén; numeración y PDF de guía de remisión; conocimiento del API SIRE | Validado en la v31 por Pablo y Melanie |
| Rescatar (seguridad) | Argon2id, rotación de refresh token, tope de sesiones, límite de cuerpo, rate limiting, pruebas de auth | Ya probado y documentado |
| Rescatar (método) | Convenciones de pruebas del equipo y pruebas de arquitectura | Detectaron problemas reales; se refuerzan en la v2 |
| Rediseñar | Motor contable: plantillas como datos por tipo de documento, cuentas de 6 dígitos directas, anexo y centro de costo obligatorios donde corresponda, y ningún documento se confirma si su asiento falla | Hoy las plantillas están en código y la producción falla en silencio |
| Rediseñar | Producción y costos: motor genérico con producto en proceso por ubicación (D-005 a D-008) | El modelo actual solo registra 21/71 al cerrar |
| Rediseñar | Planillas (una sola generación de asiento), activos fijos (depreciación guardada), tesorería (conciliación guardada) | Lógica duplicada o tablas sin uso |
| Rediseñar | Interfaz: una pantalla por circuito de negocio, con nombre de negocio; sesión fuera de `localStorage` | Mantenimiento y seguridad |
| Descartar | `portal_web`, `portal_comercial`, `demo`, `workflow`, `mobile_api`, `copilot`, `casos_exito`, `rag_corporativo`, `ia_nexia`, `ia_financiera`, `crm` duplicado, `k8s`, `monitoring`, tablas por sector (`lotes_agro`, `pesajes_lote`, `parametros_variedad`) | Fuera del alcance de la v2 (D-011) o vacíos |

## 8. Defectos que afectan hoy a la v31 en producción

Para que Pablo decida si los pasa a los técnicos:

1. `diferencias_cambio` declarada dos veces: las pruebas de seguridad no corren.
2. Cierre de OP sin asiento cuando el motor falla (solo queda en el log).
3. Frontend que llama a rutas retiradas.
4. Depreciación y conciliación bancaria sin registro guardado.

## 9. Pendiente para cerrar la fase 0

- Seguir los 33 documentos uno por uno hasta su asiento y su pantalla.
- Cobertura de pantallas por circuito: qué endpoints usa realmente el frontend.
- Estructura de datos de Yataco y Gomero para planear la migración v31 → v2.
