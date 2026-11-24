# NEXIA-V2 — CIERRE DEFINITIVO DE R4 Y CONTINUIDAD DE LA FASE 2

**Fecha:** 24/11/2026  
**Rama:** fase2-desarrollo  
**Versión base:** v0.7  
**Responsable:** CPC. Mg. Pablo Quiroz Aquino — JMR Consulting

## 1. Dictamen del revisor

La arquitectura de NEXIA-V2 permanece aprobada. La verificación técnica definitiva de R4 presenta el siguiente resultado:

- 10 de 12 observaciones cerradas.
- 4 de 5 observaciones críticas cerradas.
- 117 de 117 pruebas de diseño satisfactorias, según los resultados reportados.
- 87 de 87 pruebas del backend satisfactorias, según los resultados reportados.
- Dos observaciones bloqueantes pendientes: 383 y 384.

No se requiere una revisión integral R5 ni un nuevo rediseño del sistema.

## 2. Correcciones obligatorias

### Observación 383 — Crítica: integridad de las líneas económicas

**Objetos afectados:** documento_linea y tg_documento_efectos.

Actualmente, las restricciones permiten que determinadas líneas económicas tengan simultáneamente cantidad e importe NULL.

Implementar:

- Cantidad obligatoria para las líneas de kárdex.
- Importe obligatorio para las líneas de costos y asientos.
- Diferenciación explícita entre operaciones valorizadas y no valorizadas.
- Tratamiento correcto de materiales de propiedad del cliente, sin capitalización indebida.
- Validación de cantidades e importes contra los efectos registrados.
- Rechazo transaccional completo cuando existan inconsistencias.

Crear la prueba T119, incluyendo casos positivos, negativos, valores NULL, importes cero legítimos, diferencias económicas y rollback completo.

No confundir un importe cero válido con un importe no informado.

### Observación 384 — Alta y bloqueante: autorización de la fuente económica

**Objetos afectados:** documento_linea, _efecto_linea y tg_documento_linea.

La existencia de una línea económica persistida no garantiza que corresponda a una operación legítima del módulo propietario.

Implementar:

- Declaración de líneas económicas mediante funciones autorizadas.
- Validación del permiso funcional del usuario.
- Validación del módulo propietario del documento.
- Restricción de escrituras directas no autorizadas.
- Vinculación de la identidad económica con la operación fuente.
- Protección contra duplicidad, modificación indebida y suplantación de operaciones.
- Conservación de la independencia de los módulos y del aislamiento multiempresa.

Crear la prueba T120, incluyendo usuarios autorizados y no autorizados, escrituras directas, módulos incorrectos, operaciones duplicadas y concurrencia con la confirmación del documento.

## 3. Observaciones cuyo diferimiento queda aprobado

- 378 — D-080: tratamiento de errores materiales de ejercicios anteriores conforme a NIC 8. Implementar en las fases 4/6.
- 379 — D-081: reversión de desvalorización de existencias conforme a NIC 2.34. Implementar en fase 3.
- 380 — D-082: devolución a proveedores, costo histórico, nota de crédito, IGV y diferencia económica. Implementar en fase 5.

La observación 382 permanece abierta como criterio obligatorio de aceptación de la fase 2: regenerar los 26 pasos del caso integral mediante el motor automático de plantillas contables.

La observación 382 no bloquea esta fusión, pero sí el cierre definitivo de la fase 2.

## 4. Pruebas obligatorias

Después de implementar las correcciones:

1. Ejecutar T119 y T120 sobre PostgreSQL 16.
2. Ejecutar las 117 pruebas anteriores de regresión.
3. Ejecutar las 87 pruebas del backend.
4. Verificar la equivalencia entre el DDL y las migraciones Alembic.
5. Ejecutar nuevamente el caso integral contable y su comparación con el oráculo independiente.
6. Verificar que no existan regresiones de seguridad, atomicidad, concurrencia, costos ni contabilidad.
7. Ejecutar las pruebas con el rol real nexia_app, sin privilegios administrativos.

Resultado mínimo esperado: 119 pruebas de diseño satisfactorias, las pruebas del backend satisfactorias y cero regresiones.

No modificar las pruebas anteriores para ocultar defectos. Toda adaptación deberá estar documentada y justificada.

## 5. Entregables

Generar únicamente los documentos y archivos necesarios para acreditar las correcciones:

- RESPUESTA_CIERRE_DEFINITIVO_R4.md
- DDL_FASE2_v0.8.sql
- DDL_FASE2_v0.7_a_v0.8.diff
- Script de pruebas T119 y T120.
- RESULTADOS_PRUEBAS_FASE2.md, actualizado y sin recortes.
- Migraciones Alembic actualizadas.
- CHECKLIST_FASE2.md, actualizado.
- AVANCE_FASE2.md, actualizado.

No regenerar documentación ni componentes que no hayan cambiado.

## 6. Autorización para continuar programando

Se autoriza expresamente continuar el desarrollo funcional de la fase 2 en la rama fase2-desarrollo.

Avanzar progresivamente con:

- Núcleo multiempresa.
- Usuarios, roles y permisos.
- Licenciamiento y activación modular.
- Maestros generales.
- Gestión documental.
- Kárdex e inventarios.
- Motor genérico de costos.
- Motor de plantillas contables.
- Contabilidad automática y manual.
- Libro diario, mayor y balance de comprobación.
- Interfaces web funcionales.
- Trazabilidad de operaciones y documentos.
- Pruebas de integración.

Mantener las siete ediciones comerciales aprobadas y todas las decisiones de arquitectura previamente ratificadas.

No detener la programación por decisiones de negocio correspondientes a fases posteriores.

## 7. Condición para fusionar a main

La fusión queda condicionada exclusivamente a la verificación satisfactoria de las observaciones 383 y 384 y sus pruebas de regresión.

Presentar la evidencia para la autorización final de la fusión. No fusionar automáticamente antes de recibirla.

No iniciar una R5 integral. No rediseñar la arquitectura. No reiniciar el proyecto.

## 8. Orden de ejecución

Procede inmediatamente con las correcciones y continúa la programación funcional.

Trabaja sobre el repositorio existente, conserva los avances, realiza commits incrementales y mantén actualizados los indicadores de progreso.

No te limites a elaborar otro plan de trabajo. El objetivo es construir software ejecutable, probado y con pantallas funcionales.

**FASE 1: ARQUITECTURA APROBADA.**

**FASE 2: PROGRAMACIÓN AUTORIZADA.**

**R4: PENDIENTE ÚNICAMENTE DEL CIERRE DE LAS OBSERVACIONES 383 Y 384.**