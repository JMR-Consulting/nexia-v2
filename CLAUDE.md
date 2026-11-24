# Reglas de trabajo — NEX.IA v2

## Al iniciar cada sesión
1. Leer `docs/PLAN.md`, `docs/DECISIONES.md`, `docs/PENDIENTES.md` y las últimas entradas de `docs/BITACORA.md`.
2. Trabajar solo en la fase en curso. Lo que se descubra de otra fase se anota en la bitácora, no se programa. Toda duda de proceso o información que falte se anota en `docs/PENDIENTES.md` con quién puede darla y qué fase detiene.
3. Al terminar, registrar en la bitácora qué se hizo, qué falló y qué sigue.

## Reglas del sistema (lecciones de la v31)
- **Esquema primero.** Ninguna tabla se usa en código sin estar en el diccionario de datos y en una migración. Una sola cadena de migraciones Alembic; la prueba de arquitectura falla si hay más de una cabeza, un modelo sin migración o SQL que nombre una tabla inexistente.
- **Un solo tipo de identificador** (UUID) para todas las entidades.
- **Una tabla por concepto.** Nada de tablas duplicadas ni alias de tablas eliminadas.
- **Todo es desmontable (D-013).** Un módulo no consulta ni escribe tablas de otro módulo; se comunica por documentos y eventos. Cada módulo debe funcionar y pasar sus pruebas con los demás apagados, salvo el núcleo (empresas, usuarios y permisos, terceros, ítems).
- **Sin tablas por sector.** Los sectores son configuración sobre el núcleo genérico (ver D-005).
- **SQL solo en repositorios**, parametrizado. Prohibido armar SQL con f-strings o concatenación.
- **La contabilidad nace de la operación.** Cada tipo de documento declara su plantilla de asiento; el motor contable genera el asiento con cuenta de 6 dígitos, anexo y centro de costo.
- **Un módulo existe solo si está completo:** tablas migradas, endpoints, pruebas, pantalla y presencia en el catálogo de ediciones. Nada de módulos vacíos.
- **Nombres de negocio** en archivos, pantallas y tablas (nada de `page1`).
- **Terminología PCGE** en código y documentos: cargo, abono, línea del asiento, extorno.
- Ninguna credencial en el repositorio.

## Como escribir tests de integracion.
### Organizacion
- Un archivo por endpoint. No por url ni por caso. No mezclar endpoints distintos en un archivo.  Antes de crear un archivo, buscar si el endpoint ya tiene uno.
### Estilo de cada test
- El setup va explicito dentro del test, fixtures ni helpers compartidos para armar datos. Si bien ya existen utils para crea usuarios, obtener db session, etc. son cosas que no so relevantes para el test. La idea es no ocultar la funcionalidad que se esta testeando. Si se testea que un usuario no pueda acceder a los recursos del otro entonces la creacion es una util pero si se testea la creacion del usuario como tal entonces la creacion queda explicita. Las utils/helpers, etc van dentro de el respectivo folder dentro de tests/integration no dentro del archivo de test. 
- Sin lineas en blanco dentro del test.  Se conservan los comentarios. Sí van saltos de línea entre imports, funciones y tests.
### Que se verifica
- Response: Exactamente el status esperado (no intervalo) y body estricto. (Comparacion exacta, no "incluye", comparacion exacta del body de manera que propiedades extra o faltantes hagan que el test falle a futuro)
- Persistencia (cambios en la base de datos). Operaciones sensibles o destructivas debe probarse que no altere otros datos.
- Autenticacion: Token invalido, token no proporcionado, usuario en token no existe, etc. solo un par para asegurar la capa de verificacion de token esta presente.
- Autorizacion: Usuario no perteneciente a la empresa, acceso cruzado, empresa no tiene el modulo contrato, roles insuficientes. Solo unos cuantos para asegurar que la capa de autorizacion y tenant estan presentes. Se pueden agregar aun mas en operaciones sensibles.
- Bad input: Un par de test mandando longitudes invalidas, formatos invalidos, propiedad faltante o extra para asegurar que la capa dto esta presente. Reforzando en endpoints que dependen mucho de datos como uuid y su validez.
- Conflictos en db.
- Inconsistencias: Usuario no existe, item no existe, etc.
- Rate limiting
- Adicionales: XSS, SQL Injection, etc. 

### Notas
- No exportar `DATABASE_URL`, `ENVIRONMENT` ni `CORS_ORIGINS` en el shell al correr tests ya que afectan al entorno. 

## Como escribir test unitarios

### Organizacion
- Un archivo por clase o por funcion reflejando la misma estructura de directorios que el archivo original a testear.
### Estilo de cada test
- Solo testear logica aislada. No dbs, no conexiones. Por ejemplo: DTOs, funciones puras, clases que no necesitan conexiones, etc. 
- No usar mocks para alterar comportamientos. Solo stubs para saltarse ciertas funcionalidades pero que el test no dependa del mock.


## Como escribir test de modulo

### Organizacion
- Un archivo por clase o por funcion reflejando la misma estructura de directorios que el archivo original a testear.
### Estilo de cada test
- Se testea logica aislada. Pero esta permitido usar dependencias como bases de datos entre otros. Sirve como capa intermedia entre unitario e integracion reduciendo el numero de tests de este ultimo. Por ejemplo, en lugar de agregar 50 test sobre autenticacion en cada test, se agregan unos cuantos para asegurar que la capa esta presente y se testea a fondo el guard dentro del test de modulos. Aqui va todo lo que seria incorrecto testear en unitario pero que sobrecargaria de tests en integracion.

