# NEXIA-V2 — CIERRE DEFINITIVO DE R4 Y AUTORIZACIÓN DE FUSIÓN A MAIN

**Fecha:** 24/11/2026  
**Versión aprobada:** v0.9  
**Repositorio:** JMR-Consulting/nexia-v2  
**Responsable:** CPC. Mg. Pablo Quiroz Aquino — JMR Consulting

## 1. Autorización definitiva

La dirección del proyecto, sobre la base del dictamen del revisor técnico, declara:

- Arquitectura de la fase 1: APROBADA.
- Revisión R4: CERRADA.
- Observaciones 384, 385 y 386: CERRADAS.
- Pruebas de diseño reportadas: 121/121 satisfactorias.
- Pruebas del backend reportadas: 145/145 satisfactorias.
- Equivalencia Alembic y DDL v0.9: CONFORME.
- Caso integral contable: SIN DIFERENCIAS.
- Nuevos bloqueantes: NINGUNO.
- Fusión de fase2-desarrollo a main: AUTORIZADA.

No se requiere una revisión R5 ni reabrir las observaciones anteriores.

## 2. Ejecutar la fusión

Procede inmediatamente a:

1. Verificar el estado del repositorio y los commits pendientes.
2. Confirmar que GitHub Actions esté satisfactorio.
3. Verificar que no existan cambios locales sin registrar ni credenciales expuestas.
4. Fusionar fase2-desarrollo a main.
5. Registrar el cierre definitivo de R4.
6. Crear una etiqueta de versión estable correspondiente a v0.9.
7. Crear una nueva rama de desarrollo para culminar la fase 2.
8. Conservar el historial completo del proyecto.

No utilizar operaciones destructivas ni sobrescribir el historial de main.

La fusión no significa que la fase 2 esté terminada ni que el sistema esté autorizado para operar en producción.

## 3. Prioridad principal: culminar la fase 2

A partir de este momento, concentrar los esfuerzos en programación funcional, integración, experiencia de usuario y pruebas de procesos empresariales completos.

No dedicar nuevas rondas de trabajo a revisar integralmente la arquitectura aprobada.

### 3.1. Núcleo administrativo y seguridad

Completar:

- Administración multiempresa.
- Creación y administración de usuarios.
- Asignación de roles.
- Matriz gráfica de permisos.
- Solicitudes y aprobaciones de permisos sensibles.
- Licenciamiento por módulo.
- Activación y suspensión de módulos.
- Configuración independiente por empresa.
- Maestros generales.
- Terceros, clientes y proveedores.
- Productos y servicios.
- Rubros contables.
- Unidades de medida.
- Centros de costo.
- Almacenes y ubicaciones.

### 3.2. Plataforma transaccional

Completar:

- Registro, edición y confirmación de documentos.
- Numeración automática y series documentales.
- Flujos de aprobación.
- Anulación y reversión.
- Eventos transaccionales.
- Registro de operaciones fuente legítimas.
- Kárdex físico y valorizado.
- Control de lotes.
- Motor genérico de costos.
- Transferencias y acumulaciones de costos.
- Conciliaciones.
- Auditoría.
- Trazabilidad integral.

Los mecanismos utilizados como andamiaje de pruebas en fuentes_v09.py no deben trasladarse directamente a los módulos productivos.

Cada módulo deberá implementar sus propias operaciones fuente autorizadas, respetando los contratos aprobados.

### 3.3. Módulo de Contabilidad

Este módulo constituye una prioridad estratégica de NEXIA-V2.

Completar:

- Plan contable PCGE de seis dígitos.
- Anexos contables.
- Centros de costo.
- Configuración de cuentas por rubro.
- Plantillas contables.
- Asientos automáticos.
- Asientos manuales.
- Asientos pendientes de aprobación.
- Extornos.
- Libro diario.
- Libro mayor.
- Balance de comprobación.
- Saldos por cuenta y anexo.
- Apertura y cierre de periodos.
- Reapertura autorizada.
- Operaciones en moneda extranjera.
- Diferencias de cambio.
- Conciliaciones contables.
- Exportación de reportes a Excel y PDF.

Mantener la aprobación definitiva del plan contable P-23 como decisión funcional pendiente del contador responsable.

No presentar reportes contables con datos simulados como si fueran resultados reales del sistema.

## 4. Cierre de la observación 382

La observación 382 permanece abierta como condición obligatoria para aceptar la fase 2.

Desarrollar el motor automático de plantillas contables y conseguir que los 26 pasos del caso integral sean generados mediante operaciones y eventos reales del sistema.

No utilizar asientos previamente programados para simular el funcionamiento del motor.

Comparar automáticamente contra el oráculo independiente:

- Cuentas contables.
- Cargos y abonos.
- Anexos.
- Centros de costo.
- Importes.
- Saldos.
- Costos acumulados.
- Valorización de existencias.
- Costo de ventas.
- Resultados contables.

El resultado esperado es cero diferencias.

## 5. Mejoramiento comercial de la interfaz

Evolucionar las pantallas actuales hacia una interfaz profesional de ERP comercial.

Mantener la identidad visual de NEX.IA, mejorando:

- Menú lateral desplegable por módulos.
- Tablero ejecutivo.
- Indicadores de gestión.
- Formularios uniformes.
- Tablas con filtros y búsquedas.
- Paginación.
- Ordenamiento de columnas.
- Exportaciones.
- Consultas detalladas.
- Mensajes de validación comprensibles.
- Diseño adaptable a laptops, monitores y tablets.
- Navegación consistente entre módulos.
- Accesos según permisos del usuario.

Evitar que los usuarios tengan que conocer códigos técnicos, UUID, nombres de tablas o identificadores internos.

Cada pantalla debe estar conectada al backend y a PostgreSQL.

No desarrollar únicamente maquetas HTML.

## 6. Trazabilidad como ventaja comercial

Desarrollar una pantalla de trazabilidad integral que permita navegar desde un documento hasta sus efectos operativos, económicos y contables.

La navegación deberá permitir, según el proceso:

Documento fuente → operación → evento → movimiento de inventario → objeto de costo → asiento contable → libro mayor → balance de comprobación.

También deberá permitir la navegación inversa, desde una cuenta contable hasta el documento que originó el movimiento.

Esta funcionalidad deberá convertirse en una característica comercial diferenciadora de NEXIA-V2.

## 7. Arquitectura y decisiones empresariales ratificadas

Mantener:

- Arquitectura modular.
- Independencia funcional de los módulos.
- Multiempresa.
- Licenciamiento independiente.
- Integración mediante eventos y contratos.
- Seguridad PostgreSQL RLS.
- Contabilidad originada desde las operaciones.
- Motor genérico de costos.
- Producción propia, tercerizada y mixta.
- Grupo de producción, orden de producción, partida y orden de servicio como posibles objetos de costo.
- Prevención de duplicidad de costos en consolidaciones.

Conservar las siete ediciones comerciales:

1. NEXIA Confección.
2. NEXIA Textil.
3. NEXIA Manufactura.
4. NEXIA Comercial.
5. NEXIA Contable.
6. NEXIA Export.
7. NEXIA Enterprise.

No modificar NEXIA v31.

## 8. Preparación de la fase 3

Mientras se culmina la fase 2, preparar los contratos funcionales y las dependencias necesarias para los siguientes módulos.

Considerar el flujo empresarial completo:

Pedido del cliente o PO → comercial → planeamiento → ingeniería → compras → almacenes → producción textil → corte → confección → acabado → calidad → packing list → exportación → facturación → contabilidad.

No iniciar una implementación masiva de estos módulos antes de estabilizar el núcleo y los motores comunes.

Respetar las decisiones D-080, D-081 y D-082 en sus respectivas fases.

## 9. Pruebas y calidad permanente

Mantener como base de regresión:

- Las 121 pruebas de diseño.
- Las 145 pruebas del backend.
- Las pruebas de seguridad y concurrencia.
- La equivalencia de migraciones.
- Las pruebas funcionales del frontend.
- El caso integral contable.

Agregar nuevas pruebas conforme se desarrollen funcionalidades.

Ampliar las aserciones de T122 para verificar también la ausencia de efectos residuales en kárdex y asientos cuando corresponda.

Completar las pruebas de instalación, respaldo y restauración de la base de datos.

No confundir pruebas satisfactorias con funcionalidades terminadas: cada componente debe acreditar integración y aceptación funcional.

## 10. Control del avance

Actualizar permanentemente:

- AVANCE_FASE2.md
- CHECKLIST_FASE2.md
- RESULTADOS_PRUEBAS_FASE2.md
- DECISIONES.md
- Manual técnico.
- Manual funcional.
- Diccionario de datos.

Presentar el avance por componente, diferenciando:

- Diseño.
- Programación.
- Integración.
- Pruebas.
- Aceptación funcional.

Los porcentajes deben sustentarse en funcionalidades efectivamente desarrolladas y verificadas.

## 11. Siguiente entregable

La siguiente entrega deberá incluir:

1. Evidencia de la fusión a main.
2. Identificación del commit y etiqueta estable.
3. Código actualizado del backend y frontend.
4. Base de datos operativa.
5. Instrucciones de instalación y ejecución en Windows.
6. Nuevas pantallas funcionales.
7. Demostración de procesos integrados.
8. Estado del motor de plantillas contables.
9. Resultados de pruebas.
10. Porcentaje real de avance de la fase 2.
11. Relación de funcionalidades pendientes.

## 12. Orden final

Procede inmediatamente con la fusión autorizada y continúa programando.

No reinicies el proyecto.
No rediseñes la arquitectura.
No reabras R4.
No inicies una revisión R5 integral.
No solicites autorizaciones para decisiones técnicas ordinarias.

Consulta únicamente las decisiones empresariales, contables o funcionales que requieran aprobación de la dirección del proyecto.

Trabaja incrementalmente, conserva los avances y realiza commits por bloques funcionales.

El objetivo es culminar la fase 2 con un ERP ejecutable, integrado, seguro, comercialmente presentable y contablemente confiable.

**FASE 1: APROBADA.**

**R4: CERRADA DEFINITIVAMENTE.**

**FUSIÓN A MAIN: AUTORIZADA.**

**FASE 2: CONTINUAR HASTA SU CULMINACIÓN FUNCIONAL.**

PROCEDE CON LA PROGRAMACIÓN.