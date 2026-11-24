# Bitácora

## 2026-11-23 · Apertura del repositorio

- Repositorio creado por Pablo en JMR-Consulting, privado.
- Estructura inicial: README, plan, decisiones D-001 a D-010, reglas de trabajo (CLAUDE.md).
- Fase 0 iniciada. Primer barrido de la v31 (commit 989a319):
  - 42 módulos, 3 vacíos (`portal_web`, `portal_comercial`, `demo`).
  - 512 endpoints frente a 20 pantallas React (`page1` a `page9` sin nombre de negocio).
  - 147 tablas, 176 migraciones.
  - `tributario`: 9 tablas, 3 endpoints. `rrhh`: 10 tablas, 7 endpoints. `documentos_oficiales` y `sunat`: endpoints sin tablas propias.
  - 22 sentencias SQL escritas a mano en 9 archivos; 3 arman la consulta con texto variable (por revisar).
  - 867 pruebas en 191 archivos, aún no ejecutadas.
- Siguiente: ejecutar las pruebas de v31, seguir los 33 documentos hasta su asiento, uso real de cada tabla.
