# Diccionario de datos físico · Fase 2 (núcleo, plataforma y contabilidad) · v0.3

> Historial: versión v0.3. **Reemplazada por `DICCIONARIO_FASE2_v0.4.md`.**

Responde a la observación 124 para lo que se programa en la fase 2. El esquema físico de Manufactura se emite antes de iniciar la fase 3 (regla "esquema primero").

Convenciones:
- PostgreSQL 16 o superior. `id uuid` generado por la aplicación (UUID v7), sin depender de funciones del motor.
- `empresa_id uuid NOT NULL` en toda tabla de negocio, con RLS (`ARQUITECTURA_v0.3.md` §3).
- Auditoría de fila: `creado_en timestamptz NOT NULL DEFAULT now()`, `creado_por uuid NOT NULL`; en tablas editables también `actualizado_en`, `actualizado_por`, `version integer NOT NULL DEFAULT 1` (bloqueo optimista). Se omiten abajo para abreviar.
- Montos `NUMERIC(18,2)`, cantidades `NUMERIC(18,6)`, tipo de cambio `NUMERIC(12,6)`, factores `NUMERIC(18,9)`.
- Textos con `CHECK` de longitud; estados como `text` con `CHECK` de valores (no ENUM de PostgreSQL, para migrar sin bloqueo).
- Cada tabla lleva `COMMENT ON TABLE ... IS 'capa=…;modulo=…'` (ARQ §2).

## Núcleo

```sql
CREATE TABLE empresa (
  id uuid PRIMARY KEY,
  ruc char(11) NOT NULL UNIQUE CHECK (ruc ~ '^(10|15|17|20)[0-9]{9}$'),
  razon_social text NOT NULL CHECK (length(razon_social) BETWEEN 1 AND 200),
  moneda_funcional char(3) NOT NULL DEFAULT 'PEN',
  regimen text NOT NULL CHECK (regimen IN ('general','mype','especial','rus')),
  zona_horaria text NOT NULL DEFAULT 'America/Lima',
  activa boolean NOT NULL DEFAULT true
);

CREATE TABLE usuario (
  id uuid PRIMARY KEY,
  correo text NOT NULL UNIQUE CHECK (length(correo) <= 254),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 120),
  clave_hash text NOT NULL,
  activo boolean NOT NULL DEFAULT true,
  ultimo_acceso timestamptz
);

CREATE TABLE rol (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (length(codigo) BETWEEN 1 AND 40),
  nombre text NOT NULL,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE permiso (            -- catálogo global, sembrado por migración
  codigo text PRIMARY KEY CHECK (codigo ~ '^[a-z_]+\.[a-z_]+\.[a-z_]+$'),  -- modulo.recurso.accion
  modulo text NOT NULL,
  descripcion text NOT NULL,
  sensible boolean NOT NULL DEFAULT false   -- pide doble autorización
);

CREATE TABLE permiso_incompatible (
  permiso_a text NOT NULL REFERENCES permiso(codigo),
  permiso_b text NOT NULL REFERENCES permiso(codigo),
  PRIMARY KEY (permiso_a, permiso_b), CHECK (permiso_a < permiso_b)
);

CREATE TABLE rol_permiso (
  empresa_id uuid NOT NULL,
  rol_id uuid NOT NULL,
  permiso text NOT NULL REFERENCES permiso(codigo),
  PRIMARY KEY (empresa_id, rol_id, permiso),
  FOREIGN KEY (empresa_id, rol_id) REFERENCES rol(empresa_id, id)
);

CREATE TABLE usuario_empresa_rol (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  rol_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, usuario_id, rol_id),
  FOREIGN KEY (empresa_id, rol_id) REFERENCES rol(empresa_id, id)
);

CREATE TABLE modulo_empresa (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  modulo text NOT NULL,
  edicion text CHECK (edicion IN ('confeccion','textil','manufactura','comercial','contable','export','enterprise')),
  estado text NOT NULL CHECK (estado IN ('activo','en_cierre','suspendido')),
  fecha_corte date,
  vigente_desde date NOT NULL,
  vigente_hasta date,
  UNIQUE (empresa_id, modulo, vigente_desde)
);

CREATE TABLE tercero (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_documento char(1) NOT NULL CHECK (tipo_documento IN ('0','1','4','6','7','A')),  -- catálogo 06 SUNAT
  numero_documento text NOT NULL CHECK (length(numero_documento) BETWEEN 1 AND 15),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 250),
  pais char(2) NOT NULL DEFAULT 'PE',
  es_cliente boolean NOT NULL DEFAULT false,
  es_proveedor boolean NOT NULL DEFAULT false,
  es_trabajador boolean NOT NULL DEFAULT false,
  es_taller boolean NOT NULL DEFAULT false,
  es_transportista boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, tipo_documento, numero_documento), UNIQUE (empresa_id, id)
);

CREATE TABLE tercero_consulta_ruc (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  tercero_id uuid NOT NULL,
  consultado_en timestamptz NOT NULL,
  estado text NOT NULL,          -- ACTIVO, BAJA DE OFICIO, …
  condicion text NOT NULL,       -- HABIDO, NO HABIDO, …
  fuente text NOT NULL,
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)
);

CREATE TABLE contrato_cliente (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  cliente_id uuid NOT NULL,
  numero text NOT NULL,
  version integer NOT NULL CHECK (version >= 1),
  vigente_desde date NOT NULL,
  vigente_hasta date,
  retencion_saldos_meses integer NOT NULL CHECK (retencion_saldos_meses >= 0),
  esquemas_exigidos text[] NOT NULL DEFAULT '{}',
  formato_trazabilidad text,
  UNIQUE (empresa_id, numero, version), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)
);

CREATE TABLE unidad (               -- catálogo 03 SUNAT, global
  codigo text PRIMARY KEY CHECK (length(codigo) <= 3),
  nombre text NOT NULL,
  magnitud text NOT NULL CHECK (magnitud IN ('masa','longitud','unidad','volumen','tiempo','servicio'))
);

CREATE TABLE rubro (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  nombre text NOT NULL,
  afecta_almacen boolean NOT NULL,
  maneja_lote boolean NOT NULL,
  metodo_valuacion text NOT NULL CHECK (metodo_valuacion IN ('promedio','identificacion_especifica','peps')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE item (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (length(codigo) BETWEEN 1 AND 40),
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 250),
  tipo text NOT NULL CHECK (tipo IN ('hilo','tela','avio','prenda','servicio','envase','suministro','otro')),
  unidad_base text NOT NULL REFERENCES unidad(codigo),
  rubro_id uuid NOT NULL,
  activo boolean NOT NULL DEFAULT true,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)
);

CREATE TABLE item_unidad (
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  unidad text NOT NULL REFERENCES unidad(codigo),
  factor_a_base numeric(18,9) NOT NULL CHECK (factor_a_base > 0),
  PRIMARY KEY (empresa_id, item_id, unidad),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);

CREATE TABLE centro_costo (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  nombre text NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('proceso','sede','area')),
  planta text,
  destino text NOT NULL CHECK (destino IN ('produccion','administracion','ventas','financiero')),
  activo boolean NOT NULL DEFAULT true,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE almacen (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  nombre text NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('propio','en_tercero','saldos','segundas','tienda','transito')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE ubicacion (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  almacen_id uuid NOT NULL,
  codigo text NOT NULL,
  custodio_tercero_id uuid,           -- NULL = la propia empresa
  UNIQUE (empresa_id, almacen_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id),
  FOREIGN KEY (empresa_id, custodio_tercero_id) REFERENCES tercero(empresa_id, id)
);
```

## Plataforma

```sql
CREATE TABLE tipo_documento (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  modulo text NOT NULL,
  nombre text NOT NULL,
  estados jsonb NOT NULL,            -- máquina de estados: {estado: [transiciones permitidas con permiso y evento]}
  codigo_sunat char(2),              -- catálogo 01 si es comprobante
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE correlativo (
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  serie text NOT NULL CHECK (length(serie) BETWEEN 1 AND 4),
  ultimo_numero bigint NOT NULL DEFAULT 0 CHECK (ultimo_numero >= 0),
  PRIMARY KEY (empresa_id, tipo_documento_id, serie),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id)
);  -- se toma con SELECT … FOR UPDATE en la transacción de confirmación

CREATE TABLE documento (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  serie text,
  numero bigint,                     -- NULL mientras es borrador
  fecha_operativa date NOT NULL,
  fecha_contable date,
  tercero_id uuid,
  tercero_snapshot jsonb,            -- RUC, nombre, dirección al emitir
  moneda char(3) NOT NULL,
  importe_original numeric(18,2),
  tipo_cambio numeric(12,6) CHECK (tipo_cambio > 0),
  estado text NOT NULL,
  anula_documento_id uuid,
  UNIQUE (empresa_id, tipo_documento_id, serie, numero), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, anula_documento_id) REFERENCES documento(empresa_id, id)
);

CREATE TABLE documento_transicion (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  estado_anterior text,
  estado_nuevo text NOT NULL,
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  autorizado_por uuid REFERENCES usuario(id),   -- doble autorización
  motivo text,
  ocurrido_en timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  CHECK (autorizado_por IS NULL OR autorizado_por <> usuario_id)
);

CREATE TABLE evento (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo text NOT NULL,
  version_esquema integer NOT NULL CHECK (version_esquema >= 1),
  agregado_tipo text NOT NULL,
  agregado_id uuid NOT NULL,
  secuencia bigint NOT NULL,
  documento_id uuid,
  datos jsonb NOT NULL,
  compensa_evento_id uuid REFERENCES evento(id),
  ocurrido_en timestamptz NOT NULL,
  registrado_en timestamptz NOT NULL DEFAULT now(),
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  UNIQUE (empresa_id, agregado_tipo, agregado_id, secuencia)
);

CREATE TABLE evento_entrega (
  evento_id uuid NOT NULL REFERENCES evento(id),
  suscriptor text NOT NULL,
  estado text NOT NULL CHECK (estado IN ('pendiente','procesado','error','descartado')),
  intentos integer NOT NULL DEFAULT 0,
  ultimo_error text,
  siguiente_intento timestamptz,
  procesado_en timestamptz,
  PRIMARY KEY (suscriptor, evento_id)   -- idempotencia
);

CREATE TABLE lote (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  codigo text NOT NULL,
  origen text NOT NULL CHECK (origen IN ('compra','partida','transformacion','cliente','saldo_inicial','ajuste')),
  propietario_tercero_id uuid,         -- NULL = la empresa
  costo_unitario numeric(18,6) NOT NULL DEFAULT 0 CHECK (costo_unitario >= 0),
  lote_proveedor text,
  fecha date NOT NULL,
  UNIQUE (empresa_id, item_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, propietario_tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK (propietario_tercero_id IS NULL OR costo_unitario = 0)   -- material ajeno sin valor
);

CREATE TABLE movimiento_inventario (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  evento_id uuid REFERENCES evento(id),
  tipo text NOT NULL CHECK (tipo IN ('ingreso','salida','transferencia','ajuste','custodia')),
  lote_id uuid NOT NULL,
  ubicacion_origen_id uuid,
  ubicacion_destino_id uuid,
  cantidad numeric(18,6) NOT NULL CHECK (cantidad > 0),
  unidad text NOT NULL REFERENCES unidad(codigo),
  cantidad_base numeric(18,6) NOT NULL CHECK (cantidad_base > 0),
  costo_unitario numeric(18,6) NOT NULL CHECK (costo_unitario >= 0),
  custodio_entrega uuid REFERENCES usuario(id),
  custodio_recibe uuid REFERENCES usuario(id),
  guia_documento_id uuid,
  recepcion_confirmada_en timestamptz,
  compensa_movimiento_id uuid,
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_origen_id) REFERENCES ubicacion(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_destino_id) REFERENCES ubicacion(empresa_id, id),
  CHECK (ubicacion_origen_id IS NOT NULL OR ubicacion_destino_id IS NOT NULL)
);  -- sin UPDATE ni DELETE (trigger)

CREATE TABLE existencia (
  empresa_id uuid NOT NULL,
  lote_id uuid NOT NULL,
  ubicacion_id uuid NOT NULL,
  cantidad_base numeric(18,6) NOT NULL CHECK (cantidad_base >= 0),
  costo_total numeric(18,2) NOT NULL CHECK (costo_total >= 0),
  PRIMARY KEY (empresa_id, lote_id, ubicacion_id),
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)
);  -- se actualiza solo en el servicio de inventario, con FOR UPDATE

CREATE TABLE tipo_objeto_costo (     -- catálogo configurable (D-044): global si empresa_id es NULL
  id uuid PRIMARY KEY,
  empresa_id uuid REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z_]{2,40}$'),
  nombre text NOT NULL,
  modulo text NOT NULL,
  puede_tener_padre boolean NOT NULL DEFAULT false,
  puede_ser_padre boolean NOT NULL DEFAULT false,
  recibe_transferencias boolean NOT NULL DEFAULT true,
  controla_inventario boolean NOT NULL DEFAULT false,   -- la 23 se lleva por anexo de este objeto
  transitorio boolean NOT NULL DEFAULT false            -- debe quedar en cero al transferir (O.S.)
);
CREATE UNIQUE INDEX tipo_objeto_costo_codigo_uq
  ON tipo_objeto_costo (COALESCE(empresa_id, '00000000-0000-0000-0000-000000000000'::uuid), codigo);
-- Semilla global: grupo_produccion, op, partida, orden_servicio, orden_recibida, proyecto.

CREATE TABLE objeto_costo (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_id uuid NOT NULL REFERENCES tipo_objeto_costo(id),
  padre_id uuid,                       -- solo para consolidar (OP → grupo); validado por trigger contra el tipo y sin ciclos
  referencia_id uuid NOT NULL,         -- documento de su módulo (OP, partida, O.S., …)
  modulo text NOT NULL,
  estado text NOT NULL CHECK (estado IN ('abierto','cerrado','cancelado')),
  UNIQUE (empresa_id, tipo_id, referencia_id), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, padre_id) REFERENCES objeto_costo(empresa_id, id),
  CHECK (padre_id IS NULL OR padre_id <> id)
);

CREATE TABLE movimiento_costo (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  objeto_costo_id uuid NOT NULL,
  operacion text NOT NULL CHECK (operacion IN ('acumulacion','transferencia_salida','transferencia_entrada',
                                               'distribucion_salida','distribucion_entrada','perdida','venta','compensacion')),
  grupo_movimiento_id uuid,            -- une la salida con sus entradas; suman cero
  base_reparto text,                   -- en distribuciones: kg, prendas, minutos, …
  cantidad_base numeric(18,6),
  proceso text NOT NULL,
  rubro text NOT NULL CHECK (rubro IN ('material','mano_obra','servicio','indirecto','perdida')),
  documento_id uuid NOT NULL,
  evento_id uuid REFERENCES evento(id),
  importe numeric(18,2) NOT NULL,
  cantidad numeric(18,6),
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  compensa_movimiento_id uuid,
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  CHECK (operacion NOT IN ('transferencia_salida','distribucion_salida','perdida','venta') OR importe <= 0),
  CHECK (operacion NOT IN ('acumulacion','transferencia_entrada','distribucion_entrada') OR importe >= 0),
  CHECK ((operacion LIKE 'transferencia%' OR operacion LIKE 'distribucion%') = (grupo_movimiento_id IS NOT NULL)),
  CHECK (operacion NOT LIKE 'distribucion%' OR base_reparto IS NOT NULL)
);  -- sin UPDATE ni DELETE (trigger). Trigger de restricción diferido: SUM(importe) = 0 por grupo_movimiento_id.
    -- No existe la operación "consolidación": el consolidado se calcula (invariante I4).

CREATE TABLE periodo_operativo (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  modulo text NOT NULL,
  periodo char(7) NOT NULL,
  estado text NOT NULL CHECK (estado IN ('abierto','cerrado')),
  cerrado_por uuid REFERENCES usuario(id),
  cerrado_en timestamptz,
  PRIMARY KEY (empresa_id, modulo, periodo)
);

CREATE TABLE auditoria (
  id bigserial PRIMARY KEY,           -- solo anexar; orden estricto
  empresa_id uuid,
  usuario_id uuid,
  tabla text NOT NULL,
  registro_id uuid NOT NULL,
  operacion text NOT NULL CHECK (operacion IN ('insert','update','delete','transicion')),
  antes jsonb,
  despues jsonb,
  motivo text,
  ocurrido_en timestamptz NOT NULL DEFAULT now()
);
```

## Contabilidad (módulo)

```sql
CREATE TABLE cuenta (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo varchar(6) NOT NULL CHECK (codigo ~ '^[0-9]{2,6}$'),
  nombre text NOT NULL,
  naturaleza text NOT NULL CHECK (naturaleza IN ('deudora','acreedora')),
  nivel smallint NOT NULL CHECK (nivel BETWEEN 2 AND 6),
  padre_codigo varchar(6),
  acepta_movimiento boolean NOT NULL,   -- solo las de 6 dígitos
  pide_anexo text CHECK (pide_anexo IN ('tercero','op','trabajador','documento')),
  pide_centro_costo boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id),
  CHECK (NOT acepta_movimiento OR length(codigo) = 6)
);

CREATE TABLE rubro_cuenta (
  empresa_id uuid NOT NULL,
  rubro_id uuid NOT NULL,              -- referencia al núcleo
  cuenta_existencia varchar(6),
  cuenta_consumo varchar(6),
  cuenta_gasto varchar(6),
  PRIMARY KEY (empresa_id, rubro_id)
);

CREATE TABLE plantilla_asiento (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_evento text NOT NULL,
  condicion jsonb NOT NULL DEFAULT '{}',   -- p. ej. origen del lote
  version integer NOT NULL,
  vigente_desde date NOT NULL,
  vigente_hasta date,
  UNIQUE (empresa_id, tipo_evento, condicion, version), UNIQUE (empresa_id, id)
);

CREATE TABLE plantilla_linea (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  plantilla_id uuid NOT NULL,
  orden smallint NOT NULL,
  lado text NOT NULL CHECK (lado IN ('cargo','abono')),
  regla_cuenta text NOT NULL CHECK (regla_cuenta IN ('fija','rubro_existencia','rubro_consumo','rubro_gasto','centro_costo_destino','tercero','proceso')),
  cuenta_fija varchar(6),
  regla_importe text NOT NULL,
  regla_anexo text,
  regla_centro_costo text,
  UNIQUE (empresa_id, plantilla_id, orden),
  FOREIGN KEY (empresa_id, plantilla_id) REFERENCES plantilla_asiento(empresa_id, id)
);

CREATE TABLE periodo_contable (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  periodo char(7) NOT NULL,
  estado text NOT NULL CHECK (estado IN ('abierto','cerrado')),
  PRIMARY KEY (empresa_id, periodo)
);

CREATE TABLE asiento (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,          -- referencia a plataforma
  evento_id uuid,
  plantilla_id uuid,
  plantilla_version integer,
  periodo char(7) NOT NULL,
  fecha date NOT NULL,
  origen text NOT NULL CHECK (origen IN ('automatico','manual','importado','saldo_inicial','extorno')),
  estado text NOT NULL CHECK (estado IN ('pendiente','contabilizado','extornado')),
  extorna_asiento_id uuid,
  glosa text NOT NULL,
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, periodo) REFERENCES periodo_contable(empresa_id, periodo),
  FOREIGN KEY (empresa_id, extorna_asiento_id) REFERENCES asiento(empresa_id, id)
);

CREATE TABLE asiento_linea (
  id uuid PRIMARY KEY,
  empresa_id uuid NOT NULL,
  asiento_id uuid NOT NULL,
  orden smallint NOT NULL,
  cuenta_id uuid NOT NULL,
  cargo numeric(18,2) NOT NULL DEFAULT 0 CHECK (cargo >= 0),
  abono numeric(18,2) NOT NULL DEFAULT 0 CHECK (abono >= 0),
  moneda char(3) NOT NULL,
  importe_me numeric(18,2),
  tipo_cambio numeric(12,6),
  anexo_tipo text,
  anexo_id uuid,
  centro_costo_id uuid,               -- referencia al núcleo
  UNIQUE (empresa_id, asiento_id, orden),
  FOREIGN KEY (empresa_id, asiento_id) REFERENCES asiento(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_id) REFERENCES cuenta(empresa_id, id),
  CHECK ((cargo = 0) <> (abono = 0))  -- cada línea es cargo o abono, no ambos ni ninguno
);
-- Cuadre: trigger de restricción diferida (DEFERRABLE INITIALLY DEFERRED) que al commit verifica,
-- por asiento contabilizado, SUM(cargo) = SUM(abono). El redondeo se ajusta en la última línea.
```

## Restricciones transversales

| Regla | Mecanismo |
|---|---|
| Inmutabilidad de `movimiento_inventario`, `movimiento_costo`, `evento`, `auditoria`, `evidencia` | Trigger que rechaza UPDATE y DELETE; correcciones con fila compensatoria |
| Aislamiento por empresa | RLS con `current_setting('app.empresa_id')` en todas las tablas con `empresa_id` |
| Periodo cerrado | El servicio rechaza asientos con periodo cerrado; prueba de integración |
| Existencia no negativa | `CHECK (cantidad_base >= 0)` + `FOR UPDATE` en el servicio |
