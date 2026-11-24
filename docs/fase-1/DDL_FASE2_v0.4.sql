-- =====================================================================================
-- NEX.IA v2 · DDL de diseño · Fase 2 (núcleo, plataforma y contabilidad) · v0.4
-- PostgreSQL 16. Ejecutable de punta a punta sobre una base vacía:
--   psql -v ON_ERROR_STOP=1 -f DDL_FASE2_v0.4.sql
-- No es código productivo: es el esquema de diseño que se convierte en migraciones Alembic
-- al iniciar la fase 2. Cada bloque indica las observaciones de la revisión R2 que atiende.
-- =====================================================================================

CREATE EXTENSION IF NOT EXISTS btree_gist;   -- vigencias sin superposición (203, 268)
CREATE EXTENSION IF NOT EXISTS pgcrypto;     -- gen_random_uuid en pruebas; la app usa UUID v7

-- -------------------------------------------------------------------------------------
-- 0. Roles y contexto de seguridad (182–186)
-- -------------------------------------------------------------------------------------
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'nexia_app') THEN
    CREATE ROLE nexia_app LOGIN PASSWORD 'solo_pruebas' NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
  END IF;
  -- Dueño de las funciones del motor (SECURITY DEFINER): única vía para escribir kárdex, libro de costos y estados
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'nexia_motor') THEN
    CREATE ROLE nexia_motor NOLOGIN NOSUPERUSER NOBYPASSRLS;
  END IF;
END $$;

-- Lectura segura del contexto: missing_ok y conversión que nunca lanza error (183).
CREATE FUNCTION app_empresa_id() RETURNS uuid LANGUAGE sql STABLE AS $$
  SELECT CASE WHEN v ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' THEN v::uuid END
  FROM (SELECT current_setting('app.empresa_id', true) AS v) s $$;
CREATE FUNCTION app_usuario_id() RETURNS uuid LANGUAGE sql STABLE AS $$
  SELECT CASE WHEN v ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' THEN v::uuid END
  FROM (SELECT current_setting('app.usuario_id', true) AS v) s $$;

-- -------------------------------------------------------------------------------------
-- 1. Catálogos globales (sin empresa_id; la app solo los lee)
-- -------------------------------------------------------------------------------------
CREATE TABLE usuario (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  correo text NOT NULL UNIQUE CHECK (length(correo) BETWEEN 3 AND 254 AND correo LIKE '%@%'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 120),
  clave_hash text NOT NULL,
  activo boolean NOT NULL DEFAULT true
);

CREATE TABLE permiso (
  codigo text PRIMARY KEY CHECK (codigo ~ '^[a-z_]+\.[a-z_]+\.[a-z_]+$'),
  modulo text NOT NULL,
  descripcion text NOT NULL,
  sensible boolean NOT NULL DEFAULT false
);

CREATE TABLE permiso_incompatible (
  permiso_a text NOT NULL REFERENCES permiso(codigo),
  permiso_b text NOT NULL REFERENCES permiso(codigo),
  PRIMARY KEY (permiso_a, permiso_b),
  CHECK (permiso_a < permiso_b)
);

CREATE TABLE unidad (
  codigo text PRIMARY KEY CHECK (length(codigo) BETWEEN 1 AND 3),
  nombre text NOT NULL,
  magnitud text NOT NULL CHECK (magnitud IN ('masa','longitud','unidad','volumen','tiempo','servicio'))
);

-- Ediciones y módulos (260, 261)
CREATE TABLE modulo (
  codigo text PRIMARY KEY CHECK (codigo ~ '^[a-z_]{3,30}$'),
  nombre text NOT NULL,
  capa text NOT NULL CHECK (capa IN ('nucleo','plataforma','modulo'))
);
CREATE TABLE modulo_dependencia (
  modulo text NOT NULL REFERENCES modulo(codigo),
  requiere text NOT NULL REFERENCES modulo(codigo),
  obligatoria boolean NOT NULL,           -- false = integración opcional por contrato
  PRIMARY KEY (modulo, requiere),
  CHECK (modulo <> requiere)
);
CREATE TABLE edicion (
  codigo text PRIMARY KEY CHECK (codigo IN ('confeccion','textil','manufactura','comercial','contable','export','enterprise')),
  nombre text NOT NULL
);
CREATE TABLE edicion_modulo (
  edicion text NOT NULL REFERENCES edicion(codigo),
  modulo text NOT NULL REFERENCES modulo(codigo),
  incluido boolean NOT NULL,              -- true incluido; false adicional que se puede contratar
  PRIMARY KEY (edicion, modulo)
);

-- -------------------------------------------------------------------------------------
-- 2. Núcleo por empresa
-- -------------------------------------------------------------------------------------
CREATE TABLE empresa (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  ruc char(11) NOT NULL UNIQUE CHECK (ruc ~ '^(10|15|17|20)[0-9]{9}$'),
  razon_social text NOT NULL CHECK (length(razon_social) BETWEEN 1 AND 200),
  moneda_funcional char(3) NOT NULL DEFAULT 'PEN' CHECK (moneda_funcional ~ '^[A-Z]{3}$'),
  activa boolean NOT NULL DEFAULT true
);

CREATE TABLE rol (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z_]{2,40}$'),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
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
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  modulo text NOT NULL REFERENCES modulo(codigo),
  edicion text REFERENCES edicion(codigo),
  estado text NOT NULL CHECK (estado IN ('activo','en_cierre','suspendido')),
  fecha_corte date,                       -- frontera de corte al activar con historia (262)
  vigencia daterange NOT NULL,
  UNIQUE (empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, modulo WITH =, vigencia WITH &&)
);

CREATE TABLE tercero (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_documento char(1) NOT NULL CHECK (tipo_documento IN ('0','1','4','6','7','A')),
  numero_documento text NOT NULL CHECK (length(numero_documento) BETWEEN 1 AND 15),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 250),
  es_cliente boolean NOT NULL DEFAULT false,
  es_proveedor boolean NOT NULL DEFAULT false,
  es_trabajador boolean NOT NULL DEFAULT false,
  es_taller boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, tipo_documento, numero_documento), UNIQUE (empresa_id, id)
);

CREATE TABLE rubro (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  nombre text NOT NULL,
  afecta_almacen boolean NOT NULL,
  metodo_valuacion text NOT NULL CHECK (metodo_valuacion IN ('promedio','identificacion_especifica')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE item (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (length(codigo) BETWEEN 1 AND 40),
  descripcion text NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('hilo','tela','avio','prenda','servicio','suministro','otro')),
  unidad_base text NOT NULL REFERENCES unidad(codigo),
  rubro_id uuid NOT NULL,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id) REFERENCES empresa(id),
  FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)
);

-- Conversión histórica por ítem (167): sin superposición de vigencias
CREATE TABLE item_unidad (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  unidad text NOT NULL REFERENCES unidad(codigo),
  factor_a_base numeric(20,9) NOT NULL CHECK (factor_a_base > 0),
  vigencia daterange NOT NULL,
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, item_id WITH =, unidad WITH =, vigencia WITH &&)
);

CREATE TABLE centro_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  nombre text NOT NULL,
  destino text NOT NULL CHECK (destino IN ('produccion','administracion','ventas','financiero')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE almacen (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('propio','en_tercero','saldos','segundas','tienda','transito')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);
CREATE TABLE ubicacion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  almacen_id uuid NOT NULL,
  codigo text NOT NULL,
  custodio_tercero_id uuid,
  UNIQUE (empresa_id, almacen_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id),
  FOREIGN KEY (empresa_id, custodio_tercero_id) REFERENCES tercero(empresa_id, id)
);

-- -------------------------------------------------------------------------------------
-- 3. Documentos, máquina de estados y numeración (189–194)
-- -------------------------------------------------------------------------------------
CREATE TABLE tipo_documento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  modulo text NOT NULL REFERENCES modulo(codigo),
  requiere_numero boolean NOT NULL DEFAULT true,
  maquina_version integer NOT NULL DEFAULT 1 CHECK (maquina_version >= 1),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);
-- Máquina de estados relacional y versionada (194): reemplaza el JSONB libre
CREATE TABLE tipo_documento_transicion (
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  maquina_version integer NOT NULL CHECK (maquina_version >= 1),
  estado_origen text NOT NULL,
  estado_destino text NOT NULL,
  permiso text NOT NULL REFERENCES permiso(codigo),
  requiere_autorizacion boolean NOT NULL DEFAULT false,
  PRIMARY KEY (empresa_id, tipo_documento_id, maquina_version, estado_origen, estado_destino),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id),
  CHECK (estado_origen <> estado_destino)
);

CREATE TABLE correlativo (
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  serie text NOT NULL CHECK (serie ~ '^[A-Z0-9]{1,4}$'),
  ultimo_numero bigint NOT NULL DEFAULT 0 CHECK (ultimo_numero >= 0),
  PRIMARY KEY (empresa_id, tipo_documento_id, serie),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id)
);

CREATE TABLE documento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  maquina_version integer NOT NULL DEFAULT 1,
  serie text,
  numero bigint CHECK (numero > 0),                                      -- 190
  fecha_operativa date NOT NULL,
  fecha_contable date,
  tercero_id uuid,
  tercero_snapshot jsonb,
  moneda char(3) NOT NULL CHECK (moneda ~ '^[A-Z]{3}$'),                -- 191
  tipo_cambio numeric(12,6) CHECK (tipo_cambio > 0),                     -- 191, 214
  estado text NOT NULL DEFAULT 'borrador',
  UNIQUE (empresa_id, tipo_documento_id, serie, numero), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK (estado = 'borrador' OR (serie IS NOT NULL AND numero IS NOT NULL) OR estado = 'anulado_borrador') -- 189
);

CREATE TABLE documento_transicion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  estado_anterior text NOT NULL,
  estado_nuevo text NOT NULL,
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  autorizado_por uuid REFERENCES usuario(id),
  motivo text,
  ocurrido_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  CHECK (autorizado_por IS NULL OR autorizado_por <> usuario_id)          -- 192
);

-- -------------------------------------------------------------------------------------
-- 4. Eventos: outbox, secuencia por agregado, entrega por suscriptor y cursor (175–181)
-- -------------------------------------------------------------------------------------
CREATE TABLE secuencia_agregado (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  agregado_tipo text NOT NULL,
  agregado_id uuid NOT NULL,
  ultima bigint NOT NULL DEFAULT 0 CHECK (ultima >= 0),
  PRIMARY KEY (empresa_id, agregado_tipo, agregado_id)
);

CREATE TABLE evento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo text NOT NULL CHECK (tipo ~ '^[a-z_]+\.[a-z_]+$'),
  version_esquema integer NOT NULL CHECK (version_esquema >= 1),
  agregado_tipo text NOT NULL,
  agregado_id uuid NOT NULL,
  secuencia bigint NOT NULL CHECK (secuencia > 0),                       -- 181
  documento_id uuid,
  datos jsonb NOT NULL,
  compensa_evento_id uuid,
  ocurrido_en timestamptz NOT NULL,
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  UNIQUE (empresa_id, agregado_tipo, agregado_id, secuencia), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, compensa_evento_id) REFERENCES evento(empresa_id, id),   -- 175
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),      -- 178
  CHECK (compensa_evento_id IS NULL OR compensa_evento_id <> id)
);

CREATE TABLE evento_entrega (
  empresa_id uuid NOT NULL,                                                -- 176
  evento_id uuid NOT NULL,
  suscriptor text NOT NULL,
  estado text NOT NULL CHECK (estado IN ('pendiente','procesado','error','descartado')),
  intentos integer NOT NULL DEFAULT 0 CHECK (intentos >= 0),
  ultimo_error text,
  siguiente_intento timestamptz,
  procesado_en timestamptz,
  PRIMARY KEY (empresa_id, suscriptor, evento_id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),
  CHECK ((estado = 'procesado') = (procesado_en IS NOT NULL))
);

-- Cursor por suscriptor y agregado: detecta secuencias faltantes (180)
CREATE TABLE suscriptor_cursor (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  suscriptor text NOT NULL,
  agregado_tipo text NOT NULL,
  agregado_id uuid NOT NULL,
  ultima_secuencia bigint NOT NULL DEFAULT 0 CHECK (ultima_secuencia >= 0),
  PRIMARY KEY (empresa_id, suscriptor, agregado_tipo, agregado_id)
);

-- -------------------------------------------------------------------------------------
-- 5. Motor de costos (141–160, I1–I14)
-- -------------------------------------------------------------------------------------
-- Componentes de costo configurables (157); elegibilidad NIC 2 (259, I14)
CREATE TABLE componente_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z_]{2,40}$'),
  naturaleza text NOT NULL CHECK (naturaleza IN ('material','mano_obra','servicio','cif_variable','cif_fijo')),   -- 147
  capitalizable boolean NOT NULL,          -- false: capacidad ociosa, merma anormal, gasto de venta (I14)
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

-- Tipos de objeto de costo: globales o de la misma empresa (154), indicadores efectivos (153)
CREATE TABLE tipo_objeto_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z_]{2,40}$'),
  modulo text NOT NULL REFERENCES modulo(codigo),
  puede_tener_padre boolean NOT NULL DEFAULT false,
  puede_ser_padre boolean NOT NULL DEFAULT false,
  recibe_transferencias boolean NOT NULL DEFAULT true,
  controla_inventario boolean NOT NULL DEFAULT false,
  transitorio boolean NOT NULL DEFAULT false,     -- debe quedar en cero al cerrarse (I13)
  UNIQUE NULLS NOT DISTINCT (empresa_id, codigo),  -- 267: sin UUID centinela
  UNIQUE (id, empresa_id)
);

CREATE TABLE objeto_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_id uuid NOT NULL REFERENCES tipo_objeto_costo(id),
  codigo text NOT NULL,
  referencia_id uuid,                     -- documento del módulo (OP, partida, O.S.)
  lote_id uuid,                           -- lote controlado (partida)
  estado text NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto','cerrado','cancelado')),
  cerrado_en_periodo char(7),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

-- Pertenencia versionada hijo → padre (151); sin ciclos ni concurrencia que los cree (152)
CREATE TABLE objeto_costo_pertenencia (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  hijo_id uuid NOT NULL,
  padre_id uuid NOT NULL,
  vigencia daterange NOT NULL,
  congelada boolean NOT NULL DEFAULT false,  -- true cuando el padre cerró: no se modifica
  FOREIGN KEY (empresa_id, hijo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, padre_id) REFERENCES objeto_costo(empresa_id, id),
  CHECK (hijo_id <> padre_id),
  EXCLUDE USING gist (empresa_id WITH =, hijo_id WITH =, vigencia WITH &&)
);

-- Cabecera de operación (145): una por efecto económico, con clave idempotente (142, I7)
CREATE TABLE operacion_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  clave_idempotente text NOT NULL CHECK (length(clave_idempotente) BETWEEN 3 AND 300),   -- p. ej. evento:<id>:concepto:linea
  tipo text NOT NULL CHECK (tipo IN ('acumulacion','transferencia','distribucion','venta','baja','compensacion')),
  evento_id uuid,
  documento_id uuid NOT NULL,
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  base_reparto text,                       -- distribución: kg, prendas, minutos (269)
  fuente_tipo text,                        -- acumulación: compra, planilla, conformidad, cif (143)
  fuente_id uuid,
  compensa_operacion_id uuid,
  autorizado_por uuid REFERENCES usuario(id),
  motivo text,
  registrado_por uuid NOT NULL REFERENCES usuario(id),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (empresa_id, clave_idempotente), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),          -- 177
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, compensa_operacion_id) REFERENCES operacion_costo(empresa_id, id),
  CHECK (tipo <> 'distribucion' OR base_reparto IS NOT NULL),
  CHECK (tipo <> 'acumulacion' OR (fuente_tipo IS NOT NULL AND fuente_id IS NOT NULL)),
  CHECK ((tipo = 'compensacion') = (compensa_operacion_id IS NOT NULL)),
  CHECK (tipo <> 'compensacion' OR (autorizado_por IS NOT NULL AND motivo IS NOT NULL)),       -- 149
  CHECK (compensa_operacion_id IS NULL OR compensa_operacion_id <> id)
);
-- Una operación solo se compensa una vez (I10, 149)
CREATE UNIQUE INDEX operacion_costo_compensa_uq ON operacion_costo (empresa_id, compensa_operacion_id) WHERE compensa_operacion_id IS NOT NULL;
-- Una fuente económica se reconoce una sola vez (I7, 252)
CREATE UNIQUE INDEX operacion_costo_fuente_uq ON operacion_costo (empresa_id, fuente_tipo, fuente_id) WHERE tipo = 'acumulacion';

CREATE TABLE movimiento_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  operacion_id uuid NOT NULL,
  linea smallint NOT NULL CHECK (linea >= 1),
  objeto_costo_id uuid NOT NULL,
  componente_id uuid NOT NULL,
  importe numeric(18,2) NOT NULL CHECK (importe <> 0),
  cantidad numeric(20,6),
  movimiento_inventario_id uuid,          -- vínculo atómico con el kárdex (171)
  UNIQUE (empresa_id, operacion_id, linea), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, operacion_id) REFERENCES operacion_costo(empresa_id, id),   -- 146
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, componente_id) REFERENCES componente_costo(empresa_id, id)
);
CREATE INDEX movimiento_costo_saldo_ix ON movimiento_costo (empresa_id, objeto_costo_id, componente_id);

-- -------------------------------------------------------------------------------------
-- 6. Kárdex único (161–172)
-- -------------------------------------------------------------------------------------
CREATE TABLE lote (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  codigo text NOT NULL,
  origen text NOT NULL CHECK (origen IN ('compra','partida','transformacion','cliente','saldo_inicial','ajuste')),
  propietario_tercero_id uuid,            -- NULL = la empresa
  -- Dónde vive el valor: 'kardex' para material comprado (cuentas 20, 24, 25); 'libro_costos' para producto
  -- en proceso, terminado y subproductos (cuentas 21, 22, 23): su kárdex es físico y su valor está en el objeto de costo (I9)
  valoracion text NOT NULL DEFAULT 'kardex' CHECK (valoracion IN ('kardex','libro_costos')),
  fecha date NOT NULL,
  UNIQUE (empresa_id, item_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, propietario_tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK (origen <> 'cliente' OR propietario_tercero_id IS NOT NULL)        -- 164
);
ALTER TABLE objeto_costo ADD FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id);

CREATE TABLE movimiento_inventario (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  clave_idempotente text NOT NULL,
  documento_id uuid NOT NULL,
  evento_id uuid,
  tipo text NOT NULL CHECK (tipo IN ('ingreso','consumo','transferencia','devolucion','perdida','venta','ajuste_mas','ajuste_menos','custodia','compensacion')),
  lote_id uuid NOT NULL,
  ubicacion_origen_id uuid,
  ubicacion_destino_id uuid,
  objeto_costo_id uuid,                   -- consumo: a qué objeto entra el costo
  cantidad numeric(20,6) NOT NULL CHECK (cantidad > 0),
  unidad text NOT NULL REFERENCES unidad(codigo),
  factor_aplicado numeric(20,9) NOT NULL CHECK (factor_aplicado > 0),          -- 167
  cantidad_base numeric(20,6) NOT NULL CHECK (cantidad_base > 0),
  costo_total numeric(18,2) NOT NULL CHECK (costo_total >= 0),                 -- 168: importe definitivo
  costo_unitario numeric(24,10) GENERATED ALWAYS AS (round(costo_total / cantidad_base, 10)) STORED,
  custodio_entrega uuid REFERENCES usuario(id),          -- custodia y recepción confirmada (R1-10)
  custodio_recibe uuid REFERENCES usuario(id),
  recepcion_confirmada_en timestamptz,
  compensa_movimiento_id uuid,
  fecha date NOT NULL,
  UNIQUE (empresa_id, clave_idempotente), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),                  -- 177
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_origen_id) REFERENCES ubicacion(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_destino_id) REFERENCES ubicacion(empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, compensa_movimiento_id) REFERENCES movimiento_inventario(empresa_id, id),  -- 172
  -- 165: ubicaciones según tipo
  CHECK (CASE tipo
          WHEN 'ingreso'      THEN ubicacion_origen_id IS NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'ajuste_mas'   THEN ubicacion_origen_id IS NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'consumo'      THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL AND objeto_costo_id IS NOT NULL
          WHEN 'perdida'      THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'venta'        THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'ajuste_menos' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'devolucion'   THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'transferencia' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'custodia'     THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'compensacion' THEN compensa_movimiento_id IS NOT NULL
         END),
  CHECK (ubicacion_origen_id IS DISTINCT FROM ubicacion_destino_id),           -- 166
  CHECK (compensa_movimiento_id IS NULL OR compensa_movimiento_id <> id)
);
ALTER TABLE movimiento_costo ADD FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id);

CREATE TABLE existencia (
  empresa_id uuid NOT NULL,
  lote_id uuid NOT NULL,
  ubicacion_id uuid NOT NULL,
  cantidad_base numeric(20,6) NOT NULL CHECK (cantidad_base >= 0),
  costo_total numeric(18,2) NOT NULL CHECK (costo_total >= 0),
  PRIMARY KEY (empresa_id, lote_id, ubicacion_id),
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id),
  CHECK (cantidad_base > 0 OR costo_total = 0)                                -- 170
);

-- Transformación (173)
CREATE TABLE transformacion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  proceso text NOT NULL CHECK (proceso IN ('tejido','tenido','lavado','acabado_textil','otro')),
  objeto_costo_id uuid NOT NULL,
  merma_estandar_pct numeric(7,4) NOT NULL CHECK (merma_estandar_pct BETWEEN 0 AND 100),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)
);
CREATE TABLE transformacion_entrada (
  empresa_id uuid NOT NULL,
  transformacion_id uuid NOT NULL,
  movimiento_inventario_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, transformacion_id, movimiento_inventario_id),
  FOREIGN KEY (empresa_id, transformacion_id) REFERENCES transformacion(empresa_id, id),
  FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)
);
CREATE TABLE transformacion_salida (
  empresa_id uuid NOT NULL,
  transformacion_id uuid NOT NULL,
  movimiento_inventario_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, transformacion_id, movimiento_inventario_id),
  FOREIGN KEY (empresa_id, transformacion_id) REFERENCES transformacion(empresa_id, id),
  FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)
);

-- Conteo físico (174)
CREATE TABLE conteo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  almacen_id uuid NOT NULL,
  estado text NOT NULL CHECK (estado IN ('abierto','contado','aprobado','anulado')),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id)
);
CREATE TABLE conteo_linea (
  empresa_id uuid NOT NULL,
  conteo_id uuid NOT NULL,
  lote_id uuid NOT NULL,
  ubicacion_id uuid NOT NULL,
  cantidad_sistema numeric(20,6) NOT NULL CHECK (cantidad_sistema >= 0),
  cantidad_contada numeric(20,6) NOT NULL CHECK (cantidad_contada >= 0),
  cantidad_reconteo numeric(20,6) CHECK (cantidad_reconteo >= 0),
  movimiento_ajuste_id uuid,
  PRIMARY KEY (empresa_id, conteo_id, lote_id, ubicacion_id),
  FOREIGN KEY (empresa_id, conteo_id) REFERENCES conteo(empresa_id, id),
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id),
  FOREIGN KEY (empresa_id, movimiento_ajuste_id) REFERENCES movimiento_inventario(empresa_id, id)
);

-- Evidencia solo-anexar (174, 103)
CREATE TABLE evidencia (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  expediente_ref uuid NOT NULL,
  tipo text NOT NULL,
  origen text NOT NULL CHECK (origen IN ('sistema','manual')),
  documento_id uuid,
  registrado_por uuid NOT NULL REFERENCES usuario(id),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);
CREATE TABLE evidencia_archivo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  evidencia_id uuid NOT NULL,
  version integer NOT NULL CHECK (version >= 1),
  nombre text NOT NULL,
  mime text NOT NULL,
  bytes bigint NOT NULL CHECK (bytes > 0),
  sha256 char(64) NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
  uri text NOT NULL,
  UNIQUE (empresa_id, evidencia_id, version),
  FOREIGN KEY (empresa_id, evidencia_id) REFERENCES evidencia(empresa_id, id)
);

CREATE TABLE periodo_operativo (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  modulo text NOT NULL REFERENCES modulo(codigo),
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  estado text NOT NULL CHECK (estado IN ('abierto','en_cierre','cerrado')),
  PRIMARY KEY (empresa_id, modulo, periodo)
);

-- Auditoría (187, 188): solo anexar, con origen, transacción y reloj real
CREATE TABLE auditoria (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,   -- orden de inserción, no de commit (188)
  empresa_id uuid REFERENCES empresa(id),
  origen text NOT NULL CHECK (origen IN ('usuario','sistema','migracion','tarea')),
  usuario_id uuid REFERENCES usuario(id),
  tabla text NOT NULL,
  registro_id text NOT NULL,
  operacion text NOT NULL CHECK (operacion IN ('INSERT','UPDATE','DELETE')),
  antes jsonb,
  despues jsonb,
  transaccion xid8 NOT NULL DEFAULT pg_current_xact_id(),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK (origen <> 'usuario' OR (usuario_id IS NOT NULL AND empresa_id IS NOT NULL))   -- 187
);

-- -------------------------------------------------------------------------------------
-- 7. Contabilidad (195–220)
-- -------------------------------------------------------------------------------------
CREATE TABLE cuenta (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo varchar(6) NOT NULL CHECK (codigo ~ '^[0-9]{2,6}$'),
  nombre text NOT NULL,
  naturaleza text NOT NULL CHECK (naturaleza IN ('deudora','acreedora')),
  nivel smallint GENERATED ALWAYS AS (length(codigo)) STORED,             -- 197: nivel = dígitos
  padre_codigo varchar(6),
  activa boolean NOT NULL DEFAULT true,
  imputable boolean GENERATED ALWAYS AS (length(codigo) = 6) STORED,     -- 198
  pide_anexo text CHECK (pide_anexo IN ('tercero','objeto_costo','trabajador','documento')),
  pide_centro_costo boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, padre_codigo) REFERENCES cuenta(empresa_id, codigo),   -- 196
  CHECK ((length(codigo) = 2) = (padre_codigo IS NULL)),
  CHECK (padre_codigo IS NULL OR (left(codigo, length(padre_codigo)) = padre_codigo AND length(padre_codigo) < length(codigo)))
);

CREATE TABLE rubro_cuenta (
  empresa_id uuid NOT NULL,
  rubro_id uuid NOT NULL,
  cuenta_existencia varchar(6),
  cuenta_consumo varchar(6),
  PRIMARY KEY (empresa_id, rubro_id),
  FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_existencia) REFERENCES cuenta(empresa_id, codigo),     -- 201
  FOREIGN KEY (empresa_id, cuenta_consumo) REFERENCES cuenta(empresa_id, codigo)
);

CREATE TABLE plantilla_asiento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_evento text NOT NULL CHECK (tipo_evento ~ '^[a-z_]+\.[a-z_]+$'),
  condicion_clave text NOT NULL DEFAULT 'general',     -- p. ej. origen_lote=partida
  UNIQUE (empresa_id, tipo_evento, condicion_clave), UNIQUE (empresa_id, id)
);
-- Versión inmutable una vez publicada (207); vigencias sin superposición (203); prioridad (268)
CREATE TABLE plantilla_version (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  plantilla_id uuid NOT NULL,
  version integer NOT NULL CHECK (version >= 1),                               -- 204
  vigencia daterange NOT NULL CHECK (NOT isempty(vigencia) AND lower(vigencia) IS NOT NULL),
  prioridad smallint NOT NULL DEFAULT 100 CHECK (prioridad > 0),
  publicada boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, plantilla_id, version), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, plantilla_id) REFERENCES plantilla_asiento(empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, plantilla_id WITH =, vigencia WITH &&)
);
CREATE TABLE plantilla_linea (
  empresa_id uuid NOT NULL,
  plantilla_version_id uuid NOT NULL,
  orden smallint NOT NULL CHECK (orden >= 1),
  lado text NOT NULL CHECK (lado IN ('cargo','abono')),
  regla_cuenta text NOT NULL CHECK (regla_cuenta IN ('fija','rubro_existencia','rubro_consumo','centro_costo_destino','proceso_objeto')),
  cuenta_fija varchar(6),
  regla_importe text NOT NULL CHECK (regla_importe IN ('base','igv','total','costo','diferencia','costo_unidades','tc_diferencia')),   -- 205: DSL cerrado
  regla_anexo text CHECK (regla_anexo IN ('tercero','objeto_costo','objeto_costo_destino','trabajador','documento')),
  regla_centro_costo text CHECK (regla_centro_costo IN ('documento','objeto_costo','fijo')),
  PRIMARY KEY (empresa_id, plantilla_version_id, orden),
  FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_fija) REFERENCES cuenta(empresa_id, codigo),
  CHECK ((regla_cuenta = 'fija') = (cuenta_fija IS NOT NULL))                  -- 202
);

CREATE TABLE periodo_contable (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),      -- 218
  estado text NOT NULL CHECK (estado IN ('abierto','en_cierre','cerrado')),
  PRIMARY KEY (empresa_id, periodo)
);

CREATE TABLE asiento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  clave_idempotente text NOT NULL,                                             -- 206
  documento_id uuid NOT NULL,
  evento_id uuid,
  plantilla_version_id uuid,
  periodo char(7) NOT NULL,
  fecha date NOT NULL,
  origen text NOT NULL CHECK (origen IN ('automatico','manual','importado','saldo_inicial','extorno','cierre')),
  estado text NOT NULL DEFAULT 'borrador' CHECK (estado IN ('borrador','contabilizado','extornado')),
  extorna_asiento_id uuid,
  glosa text NOT NULL CHECK (length(glosa) BETWEEN 3 AND 300),
  UNIQUE (empresa_id, clave_idempotente), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),
  FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id),   -- 207
  FOREIGN KEY (empresa_id, periodo) REFERENCES periodo_contable(empresa_id, periodo),
  FOREIGN KEY (empresa_id, extorna_asiento_id) REFERENCES asiento(empresa_id, id),
  CHECK (origen <> 'automatico' OR (evento_id IS NOT NULL AND plantilla_version_id IS NOT NULL)),   -- 208
  CHECK ((origen = 'extorno') = (extorna_asiento_id IS NOT NULL)),
  CHECK (extorna_asiento_id IS NULL OR extorna_asiento_id <> id),            -- 216
  CHECK (to_char(fecha, 'YYYY-MM') = periodo OR origen IN ('cierre','extorno'))   -- 219
);
CREATE UNIQUE INDEX asiento_un_solo_extorno_uq ON asiento (empresa_id, extorna_asiento_id) WHERE extorna_asiento_id IS NOT NULL;  -- 216

CREATE TABLE asiento_linea (
  empresa_id uuid NOT NULL,
  asiento_id uuid NOT NULL,
  orden smallint NOT NULL CHECK (orden >= 1),
  cuenta_id uuid NOT NULL,
  cargo numeric(18,2) NOT NULL DEFAULT 0 CHECK (cargo >= 0),
  abono numeric(18,2) NOT NULL DEFAULT 0 CHECK (abono >= 0),
  moneda char(3) NOT NULL CHECK (moneda ~ '^[A-Z]{3}$'),
  importe_me numeric(18,2) CHECK (importe_me > 0),                            -- 213: por lado
  tipo_cambio numeric(12,6) CHECK (tipo_cambio > 0),                          -- 214
  anexo_tipo text CHECK (anexo_tipo IN ('tercero','objeto_costo','trabajador','documento')),   -- 195
  anexo_subtipo text,                                                          -- código del tipo de objeto
  anexo_id uuid,
  centro_costo_id uuid,
  PRIMARY KEY (empresa_id, asiento_id, orden),
  FOREIGN KEY (empresa_id, asiento_id) REFERENCES asiento(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_id) REFERENCES cuenta(empresa_id, id),
  FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id),   -- 200
  CHECK ((cargo > 0) <> (abono > 0)),
  CHECK ((anexo_tipo IS NULL) = (anexo_id IS NULL)),
  CHECK ((importe_me IS NULL) = (tipo_cambio IS NULL))
);  -- la exigencia de ME y TC cuando la moneda no es la funcional se valida al contabilizar (213–215)

-- =====================================================================================
-- 8. Funciones y triggers
-- =====================================================================================

-- Contexto por transacción (184): SET LOCAL vía set_config(..., true) y validación de membresía
CREATE FUNCTION set_contexto(p_empresa uuid, p_usuario uuid, p_origen text DEFAULT 'usuario') RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM set_config('app.empresa_id', p_empresa::text, true);
  PERFORM set_config('app.usuario_id', p_usuario::text, true);
  PERFORM set_config('app.origen', p_origen, true);
  IF NOT EXISTS (SELECT 1 FROM usuario_empresa_rol WHERE empresa_id = p_empresa AND usuario_id = p_usuario) THEN
    RAISE EXCEPTION 'NX001 el usuario % no pertenece a la empresa %', p_usuario, p_empresa;
  END IF;
END $$;

-- "Solo por función": las tablas del motor solo se escriben desde funciones SECURITY DEFINER cuyo dueño es
-- nexia_motor. Una bandera en una variable de sesión no sirve (cualquiera puede fijarla con set_config);
-- current_user sí: dentro de la función es el dueño, fuera es la aplicación.
CREATE FUNCTION _via(p text) RETURNS void LANGUAGE sql AS $$ SELECT set_config('app.via', p, true) $$;   -- marca informativa
CREATE FUNCTION _exigir_via(p text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  IF current_user NOT IN ('nexia_motor', 'postgres') THEN
    RAISE EXCEPTION 'NX002 escritura directa no permitida: use la función de %', p;
  END IF;
END $$;

CREATE FUNCTION tg_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'NX003 % es inmutable: corrija con una operación compensatoria', TG_TABLE_NAME;
END $$;

-- Auditoría genérica (187)
CREATE FUNCTION tg_auditar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE r jsonb := to_jsonb(coalesce(NEW, OLD));
BEGIN
  INSERT INTO auditoria (empresa_id, origen, usuario_id, tabla, registro_id, operacion, antes, despues)
  VALUES ((r->>'empresa_id')::uuid, coalesce(nullif(current_setting('app.origen', true), ''), 'usuario'),
          app_usuario_id(), TG_TABLE_NAME, coalesce(r->>'id', r->>'rol_id', r->>'usuario_id', '?'), TG_OP,
          CASE WHEN TG_OP <> 'INSERT' THEN to_jsonb(OLD) END, CASE WHEN TG_OP <> 'DELETE' THEN to_jsonb(NEW) END);
  RETURN coalesce(NEW, OLD);
END $$;

-- -------------------------------------------------------------------------------------
-- Permisos efectivos e incompatibilidades (193)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION usuario_tiene_permiso(p_empresa uuid, p_usuario uuid, p_permiso text) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT EXISTS (SELECT 1 FROM usuario_empresa_rol u JOIN rol_permiso r ON r.empresa_id = u.empresa_id AND r.rol_id = u.rol_id
                 WHERE u.empresa_id = p_empresa AND u.usuario_id = p_usuario AND r.permiso = p_permiso) $$;

CREATE FUNCTION tg_permisos_incompatibles() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v record;
BEGIN
  SELECT u.usuario_id, i.permiso_a, i.permiso_b INTO v
  FROM usuario_empresa_rol u
  JOIN permiso_incompatible i ON true
  WHERE u.empresa_id = NEW.empresa_id
    AND usuario_tiene_permiso(NEW.empresa_id, u.usuario_id, i.permiso_a)
    AND usuario_tiene_permiso(NEW.empresa_id, u.usuario_id, i.permiso_b)
  LIMIT 1;
  IF FOUND THEN
    RAISE EXCEPTION 'NX010 el usuario % tendría permisos incompatibles % y %', v.usuario_id, v.permiso_a, v.permiso_b;
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER permisos_incompatibles_uer AFTER INSERT OR UPDATE ON usuario_empresa_rol
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_permisos_incompatibles();
CREATE CONSTRAINT TRIGGER permisos_incompatibles_rp AFTER INSERT OR UPDATE ON rol_permiso
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_permisos_incompatibles();

-- -------------------------------------------------------------------------------------
-- Módulos: derechos efectivos (261) y suspensión con documentos abiertos (263)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION modulo_habilitado(p_modulo text, p_fecha date DEFAULT current_date) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT EXISTS (SELECT 1 FROM modulo m WHERE m.codigo = p_modulo AND m.capa IN ('nucleo','plataforma'))
      OR EXISTS (SELECT 1 FROM modulo_empresa e WHERE e.empresa_id = app_empresa_id() AND e.modulo = p_modulo
                 AND e.estado = 'activo' AND e.vigencia @> p_fecha) $$;

CREATE FUNCTION modulo_suspender(p_modulo text, p_motivo text, p_forzar boolean DEFAULT false) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE n int;
BEGIN
  SELECT count(*) INTO n FROM documento d JOIN tipo_documento t ON t.empresa_id = d.empresa_id AND t.id = d.tipo_documento_id
  WHERE d.empresa_id = app_empresa_id() AND t.modulo = p_modulo AND d.estado NOT IN ('confirmado','cerrado','anulado','anulado_borrador');
  IF n > 0 AND NOT p_forzar THEN
    RAISE EXCEPTION 'NX020 el módulo % tiene % documentos abiertos: liquídelos o extórnelos antes de suspender', p_modulo, n;
  END IF;
  IF p_forzar AND coalesce(length(p_motivo), 0) < 10 THEN
    RAISE EXCEPTION 'NX021 la suspensión forzada exige motivo';
  END IF;
  UPDATE modulo_empresa SET estado = 'suspendido'
  WHERE empresa_id = app_empresa_id() AND modulo = p_modulo AND vigencia @> current_date;
END $$;

-- -------------------------------------------------------------------------------------
-- Documentos: validación, numeración y transición (189–194)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION tg_documento_validar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_func char(3);
BEGIN
  SELECT moneda_funcional INTO v_func FROM empresa WHERE id = NEW.empresa_id;
  IF NEW.moneda <> v_func AND NEW.tipo_cambio IS NULL THEN
    RAISE EXCEPTION 'NX030 documento en % sin tipo de cambio', NEW.moneda;
  END IF;
  IF TG_OP = 'UPDATE' AND NEW.estado <> OLD.estado THEN
    PERFORM _exigir_via('documento');
  END IF;
  IF TG_OP = 'UPDATE' AND OLD.estado <> 'borrador' AND (NEW.serie, NEW.numero, NEW.fecha_operativa, NEW.moneda, NEW.tipo_cambio, NEW.tercero_id)
       IS DISTINCT FROM (OLD.serie, OLD.numero, OLD.fecha_operativa, OLD.moneda, OLD.tipo_cambio, OLD.tercero_id) THEN
    RAISE EXCEPTION 'NX031 un documento confirmado no se edita';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER documento_validar BEFORE INSERT OR UPDATE ON documento FOR EACH ROW EXECUTE FUNCTION tg_documento_validar();

CREATE FUNCTION documento_transicionar(p_documento uuid, p_estado text, p_serie text DEFAULT NULL,
                                       p_autorizado_por uuid DEFAULT NULL, p_motivo text DEFAULT NULL) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE d documento%ROWTYPE; t tipo_documento_transicion%ROWTYPE; v_num bigint; v_req boolean;
BEGIN
  SELECT * INTO d FROM documento WHERE empresa_id = app_empresa_id() AND id = p_documento FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX032 documento inexistente'; END IF;
  SELECT * INTO t FROM tipo_documento_transicion
  WHERE empresa_id = d.empresa_id AND tipo_documento_id = d.tipo_documento_id AND maquina_version = d.maquina_version
    AND estado_origen = d.estado AND estado_destino = p_estado;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX033 transición % → % no permitida', d.estado, p_estado; END IF;
  IF NOT usuario_tiene_permiso(d.empresa_id, app_usuario_id(), t.permiso) THEN
    RAISE EXCEPTION 'NX034 sin permiso %', t.permiso;
  END IF;
  IF t.requiere_autorizacion THEN                                                  -- 192
    IF p_autorizado_por IS NULL OR p_autorizado_por = app_usuario_id()
       OR NOT usuario_tiene_permiso(d.empresa_id, p_autorizado_por, t.permiso) THEN
      RAISE EXCEPTION 'NX035 la transición exige un autorizador distinto con el permiso %', t.permiso;
    END IF;
  END IF;
  PERFORM _via('documento');
  SELECT requiere_numero INTO v_req FROM tipo_documento WHERE empresa_id = d.empresa_id AND id = d.tipo_documento_id;
  IF d.estado = 'borrador' AND d.numero IS NULL AND v_req THEN                       -- 128, 189
    IF p_serie IS NULL THEN RAISE EXCEPTION 'NX036 falta la serie'; END IF;
    INSERT INTO correlativo (empresa_id, tipo_documento_id, serie, ultimo_numero) VALUES (d.empresa_id, d.tipo_documento_id, p_serie, 1)
    ON CONFLICT (empresa_id, tipo_documento_id, serie) DO UPDATE SET ultimo_numero = correlativo.ultimo_numero + 1
    RETURNING ultimo_numero INTO v_num;
    UPDATE documento SET serie = p_serie, numero = v_num, estado = p_estado WHERE empresa_id = d.empresa_id AND id = d.id;
  ELSE
    UPDATE documento SET estado = p_estado WHERE empresa_id = d.empresa_id AND id = d.id;
  END IF;
  INSERT INTO documento_transicion (empresa_id, documento_id, estado_anterior, estado_nuevo, usuario_id, autorizado_por, motivo)
  VALUES (d.empresa_id, d.id, d.estado, p_estado, app_usuario_id(), p_autorizado_por, p_motivo);
  PERFORM _via('');
END $$;

-- -------------------------------------------------------------------------------------
-- Eventos (179–181)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION evento_publicar(p_tipo text, p_version int, p_agregado_tipo text, p_agregado_id uuid, p_documento uuid,
                                p_datos jsonb, p_suscriptores text[], p_compensa uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_seq bigint; v_id uuid; s text;
BEGIN
  INSERT INTO secuencia_agregado (empresa_id, agregado_tipo, agregado_id, ultima) VALUES (app_empresa_id(), p_agregado_tipo, p_agregado_id, 1)
  ON CONFLICT (empresa_id, agregado_tipo, agregado_id) DO UPDATE SET ultima = secuencia_agregado.ultima + 1
  RETURNING ultima INTO v_seq;                                                   -- asignación transaccional (181)
  INSERT INTO evento (empresa_id, tipo, version_esquema, agregado_tipo, agregado_id, secuencia, documento_id, datos, compensa_evento_id, ocurrido_en, usuario_id)
  VALUES (app_empresa_id(), p_tipo, p_version, p_agregado_tipo, p_agregado_id, v_seq, p_documento, p_datos, p_compensa, clock_timestamp(), app_usuario_id())
  RETURNING id INTO v_id;
  FOREACH s IN ARRAY coalesce(p_suscriptores, '{}') LOOP
    INSERT INTO evento_entrega (empresa_id, evento_id, suscriptor, estado) VALUES (app_empresa_id(), v_id, s, 'pendiente');
  END LOOP;
  RETURN v_id;
END $$;

-- Se llama en la MISMA transacción que el efecto del suscriptor (179); exige orden por agregado (180)
CREATE FUNCTION evento_marcar_procesado(p_evento uuid, p_suscriptor text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE e evento%ROWTYPE; v_ult bigint;
BEGIN
  SELECT * INTO e FROM evento WHERE empresa_id = app_empresa_id() AND id = p_evento;
  INSERT INTO suscriptor_cursor (empresa_id, suscriptor, agregado_tipo, agregado_id) VALUES (e.empresa_id, p_suscriptor, e.agregado_tipo, e.agregado_id)
  ON CONFLICT DO NOTHING;
  SELECT ultima_secuencia INTO v_ult FROM suscriptor_cursor
  WHERE empresa_id = e.empresa_id AND suscriptor = p_suscriptor AND agregado_tipo = e.agregado_tipo AND agregado_id = e.agregado_id FOR UPDATE;
  IF e.secuencia <= v_ult THEN RETURN; END IF;                                   -- duplicado: ya procesado
  IF e.secuencia <> v_ult + 1 THEN
    RAISE EXCEPTION 'NX040 secuencia faltante para %/%: se esperaba % y llegó %', e.agregado_tipo, e.agregado_id, v_ult + 1, e.secuencia;
  END IF;
  UPDATE suscriptor_cursor SET ultima_secuencia = e.secuencia
  WHERE empresa_id = e.empresa_id AND suscriptor = p_suscriptor AND agregado_tipo = e.agregado_tipo AND agregado_id = e.agregado_id;
  UPDATE evento_entrega SET estado = 'procesado', procesado_en = clock_timestamp(), intentos = intentos + 1
  WHERE empresa_id = e.empresa_id AND evento_id = e.id AND suscriptor = p_suscriptor;
END $$;

-- -------------------------------------------------------------------------------------
-- Objetos de costo: tipo válido (154), indicadores (153), estado (160), jerarquía (151, 152)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION tg_objeto_costo_validar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE t tipo_objeto_costo%ROWTYPE; v_saldo numeric;
BEGIN
  SELECT * INTO t FROM tipo_objeto_costo WHERE id = NEW.tipo_id;
  IF NOT FOUND OR (t.empresa_id IS NOT NULL AND t.empresa_id <> NEW.empresa_id) THEN
    RAISE EXCEPTION 'NX050 el tipo de objeto de costo no es global ni de la empresa';
  END IF;
  IF TG_OP = 'UPDATE' AND NEW.estado <> OLD.estado THEN
    IF OLD.estado <> 'abierto' AND current_user <> 'nexia_motor' THEN
      RAISE EXCEPTION 'NX051 un objeto % solo se reabre con autorización (objeto_costo_reabrir)', OLD.estado;
    END IF;
    IF NEW.estado = 'cerrado' AND t.transitorio THEN                             -- I13
      SELECT coalesce(sum(importe), 0) INTO v_saldo FROM movimiento_costo WHERE empresa_id = NEW.empresa_id AND objeto_costo_id = NEW.id;
      IF v_saldo <> 0 THEN
        RAISE EXCEPTION 'NX052 el objeto transitorio % no puede cerrarse con saldo % (I13)', NEW.codigo, v_saldo;
      END IF;
    END IF;
    IF NEW.estado = 'cerrado' THEN
      UPDATE objeto_costo_pertenencia SET congelada = true WHERE empresa_id = NEW.empresa_id AND padre_id = NEW.id;
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER objeto_costo_validar BEFORE INSERT OR UPDATE ON objeto_costo FOR EACH ROW EXECUTE FUNCTION tg_objeto_costo_validar();

CREATE FUNCTION objeto_costo_reabrir(p_objeto uuid, p_autorizado_por uuid, p_motivo text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  IF p_autorizado_por IS NULL OR p_autorizado_por = app_usuario_id()
     OR NOT usuario_tiene_permiso(app_empresa_id(), p_autorizado_por, 'costos.objeto.reabrir') THEN
    RAISE EXCEPTION 'NX053 la reapertura exige un autorizador distinto con permiso costos.objeto.reabrir';
  END IF;
  PERFORM _via('reapertura');
  UPDATE objeto_costo SET estado = 'abierto' WHERE empresa_id = app_empresa_id() AND id = p_objeto;
  PERFORM _via('');
END $$;

CREATE FUNCTION tg_pertenencia_validar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE th tipo_objeto_costo%ROWTYPE; tp tipo_objeto_costo%ROWTYPE; v_actual uuid; n int := 0;
BEGIN
  IF TG_OP = 'UPDATE' AND OLD.congelada THEN RAISE EXCEPTION 'NX054 pertenencia congelada por cierre del padre'; END IF;
  SELECT t.* INTO th FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id WHERE o.empresa_id = NEW.empresa_id AND o.id = NEW.hijo_id;
  SELECT t.* INTO tp FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id WHERE o.empresa_id = NEW.empresa_id AND o.id = NEW.padre_id;
  IF NOT th.puede_tener_padre THEN RAISE EXCEPTION 'NX055 el tipo % no admite padre', th.codigo; END IF;
  IF NOT tp.puede_ser_padre THEN RAISE EXCEPTION 'NX056 el tipo % no puede ser padre', tp.codigo; END IF;
  -- Serializa cambios de jerarquía por empresa: evita ciclos creados por dos transacciones concurrentes (152)
  PERFORM pg_advisory_xact_lock(hashtextextended('jerarquia:' || NEW.empresa_id::text, 0));
  v_actual := NEW.padre_id;
  WHILE v_actual IS NOT NULL LOOP
    IF v_actual = NEW.hijo_id THEN RAISE EXCEPTION 'NX057 la pertenencia crearía un ciclo'; END IF;
    n := n + 1; IF n > 50 THEN RAISE EXCEPTION 'NX058 jerarquía demasiado profunda'; END IF;
    SELECT padre_id INTO v_actual FROM objeto_costo_pertenencia
    WHERE empresa_id = NEW.empresa_id AND hijo_id = v_actual AND vigencia && NEW.vigencia LIMIT 1;
  END LOOP;
  RETURN NEW;
END $$;
CREATE TRIGGER pertenencia_validar BEFORE INSERT OR UPDATE ON objeto_costo_pertenencia FOR EACH ROW EXECUTE FUNCTION tg_pertenencia_validar();

-- Consolidación calculada (I3, I4): nunca escribe movimientos
CREATE FUNCTION costo_consolidado(p_objeto uuid, p_fecha date DEFAULT current_date) RETURNS numeric
LANGUAGE sql STABLE AS $$
  WITH RECURSIVE arbol(id) AS (
    SELECT p_objeto
    UNION ALL
    SELECT p.hijo_id FROM objeto_costo_pertenencia p JOIN arbol a ON p.padre_id = a.id
    WHERE p.empresa_id = app_empresa_id() AND p.vigencia @> p_fecha)
  SELECT coalesce(sum(m.importe), 0) FROM movimiento_costo m JOIN arbol a ON a.id = m.objeto_costo_id
  WHERE m.empresa_id = app_empresa_id() $$;

-- -------------------------------------------------------------------------------------
-- Libro de costos: operaciones (141–160, I1, I7, I8, I10, I14)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION costo_saldo(p_objeto uuid, p_componente uuid DEFAULT NULL) RETURNS numeric
LANGUAGE sql STABLE AS $$
  SELECT coalesce(sum(importe), 0) FROM movimiento_costo
  WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_objeto AND (p_componente IS NULL OR componente_id = p_componente) $$;

CREATE FUNCTION _costo_cabecera(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text,
                                p_base text, p_fuente_tipo text, p_fuente_id uuid, p_compensa uuid,
                                p_autorizado uuid, p_motivo text, OUT o_id uuid, OUT o_nueva boolean)
LANGUAGE plpgsql AS $$
BEGIN
  SELECT id INTO o_id FROM operacion_costo WHERE empresa_id = app_empresa_id() AND clave_idempotente = p_clave;
  IF FOUND THEN o_nueva := false; RETURN; END IF;                               -- 142, 248: sin segundo efecto
  IF EXISTS (SELECT 1 FROM periodo_operativo WHERE empresa_id = app_empresa_id() AND modulo = 'costos'
             AND periodo = p_periodo AND estado <> 'abierto') THEN
    RAISE EXCEPTION 'NX060 el periodo de costos % no está abierto', p_periodo;   -- 160
  END IF;
  INSERT INTO operacion_costo (empresa_id, clave_idempotente, tipo, evento_id, documento_id, periodo, base_reparto,
                               fuente_tipo, fuente_id, compensa_operacion_id, autorizado_por, motivo, registrado_por)
  VALUES (app_empresa_id(), p_clave, p_tipo, p_evento, p_documento, p_periodo, p_base, p_fuente_tipo, p_fuente_id,
          p_compensa, p_autorizado, p_motivo, app_usuario_id())
  RETURNING id INTO o_id;
  o_nueva := true;
END $$;

CREATE FUNCTION _costo_linea(p_operacion uuid, p_linea int, p_objeto uuid, p_componente uuid, p_importe numeric,
                             p_cantidad numeric, p_mov uuid) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE o objeto_costo%ROWTYPE; t tipo_objeto_costo%ROWTYPE; c componente_costo%ROWTYPE;
BEGIN
  SELECT * INTO o FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_objeto;
  SELECT * INTO t FROM tipo_objeto_costo WHERE id = o.tipo_id;
  SELECT * INTO c FROM componente_costo WHERE empresa_id = app_empresa_id() AND id = p_componente;
  IF o.estado <> 'abierto' THEN RAISE EXCEPTION 'NX061 el objeto % está %', o.codigo, o.estado; END IF;       -- 160
  IF NOT c.capitalizable THEN RAISE EXCEPTION 'NX062 el componente % no es capitalizable (I14)', c.codigo; END IF;
  IF p_importe > 0 AND NOT t.recibe_transferencias
     AND (SELECT tipo FROM operacion_costo WHERE empresa_id = app_empresa_id() AND id = p_operacion) IN ('transferencia','distribucion') THEN
    RAISE EXCEPTION 'NX063 el tipo % no recibe transferencias', t.codigo;                                   -- 153
  END IF;
  PERFORM _via('costos');
  INSERT INTO movimiento_costo (empresa_id, operacion_id, linea, objeto_costo_id, componente_id, importe, cantidad, movimiento_inventario_id)
  VALUES (app_empresa_id(), p_operacion, p_linea, p_objeto, p_componente, round(p_importe, 2), p_cantidad, p_mov);
  PERFORM _via('');
END $$;

-- Acumulación: costo nuevo desde una fuente independiente (143, 155)
CREATE FUNCTION costo_acumular(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_fuente_tipo text, p_fuente_id uuid,
                               p_objeto uuid, p_componente uuid, p_importe numeric, p_cantidad numeric DEFAULT NULL,
                               p_mov uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean;
BEGIN
  IF p_importe <= 0 THEN RAISE EXCEPTION 'NX064 la acumulación exige importe positivo'; END IF;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, 'acumulacion', p_documento, p_evento, p_periodo, NULL,
                                                             p_fuente_tipo, p_fuente_id, NULL, NULL, NULL);
  IF v_nueva THEN PERFORM _costo_linea(v_op, 1, p_objeto, p_componente, p_importe, p_cantidad, p_mov); END IF;
  RETURN v_op;
END $$;

-- Transferencia o distribución con bloqueo del saldo de origen (141, I8). Destinos: [{objeto, importe, cantidad}]
CREATE FUNCTION costo_transferir(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text,
                                 p_origen uuid, p_componente uuid, p_destinos jsonb, p_base text DEFAULT NULL,
                                 p_mov uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean; v_total numeric := 0; v_saldo numeric; d jsonb; i int := 1;
BEGIN
  IF p_tipo NOT IN ('transferencia','distribucion') THEN RAISE EXCEPTION 'NX065 tipo inválido %', p_tipo; END IF;
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_origen FOR UPDATE;   -- 141
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, p_tipo, p_documento, p_evento, p_periodo, p_base,
                                                             NULL, NULL, NULL, NULL, NULL);
  IF NOT v_nueva THEN RETURN v_op; END IF;
  FOR d IN SELECT * FROM jsonb_array_elements(p_destinos) LOOP
    IF (d->>'importe')::numeric <= 0 THEN RAISE EXCEPTION 'NX066 importe de destino no positivo'; END IF;
    IF p_tipo = 'distribucion' AND coalesce((d->>'base')::numeric, 0) <= 0 THEN
      RAISE EXCEPTION 'NX067 la distribución exige base positiva por destino (269)';
    END IF;
    v_total := v_total + round((d->>'importe')::numeric, 2);
  END LOOP;
  v_saldo := costo_saldo(p_origen, p_componente);
  IF v_total > v_saldo THEN
    RAISE EXCEPTION 'NX068 saldo insuficiente en el origen: disponible %, solicitado % (I8)', v_saldo, v_total;
  END IF;
  PERFORM _costo_linea(v_op, i, p_origen, p_componente, -v_total, NULL, p_mov);
  FOR d IN SELECT * FROM jsonb_array_elements(p_destinos) LOOP
    i := i + 1;
    PERFORM _costo_linea(v_op, i, (d->>'objeto')::uuid, p_componente, (d->>'importe')::numeric, (d->>'cantidad')::numeric, p_mov);
  END LOOP;
  RETURN v_op;
END $$;

-- Transferencia de la composición completa por componente según fracción del origen (158, 170)
CREATE FUNCTION costo_transferir_fraccion(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_origen uuid,
                                          p_destino uuid, p_fraccion numeric, p_cantidad numeric DEFAULT NULL,
                                          p_mov uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean; r record; i int := 0; v_imp numeric;
BEGIN
  IF p_fraccion <= 0 OR p_fraccion > 1 THEN RAISE EXCEPTION 'NX069 fracción fuera de rango'; END IF;
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_origen FOR UPDATE;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, 'transferencia', p_documento, p_evento, p_periodo,
                                                             NULL, NULL, NULL, NULL, NULL, NULL);
  IF NOT v_nueva THEN RETURN v_op; END IF;
  FOR r IN SELECT componente_id, sum(importe) AS saldo FROM movimiento_costo
           WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_origen GROUP BY componente_id HAVING sum(importe) > 0
           ORDER BY componente_id LOOP
    v_imp := CASE WHEN p_fraccion = 1 THEN r.saldo ELSE round(r.saldo * p_fraccion, 2) END;   -- sin residuos (170)
    IF v_imp > 0 THEN
      i := i + 1; PERFORM _costo_linea(v_op, i, p_origen, r.componente_id, -v_imp, -p_cantidad, p_mov);
      i := i + 1; PERFORM _costo_linea(v_op, i, p_destino, r.componente_id, v_imp, p_cantidad, p_mov);
    END IF;
  END LOOP;
  RETURN v_op;
END $$;

-- Salida del sistema de costos: venta (a costo de ventas) o baja (pérdida) (150)
CREATE FUNCTION costo_salida(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_objeto uuid,
                             p_fraccion numeric, p_cantidad numeric DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean; r record; i int := 0; v_imp numeric;
BEGIN
  IF p_tipo NOT IN ('venta','baja') THEN RAISE EXCEPTION 'NX070 tipo inválido %', p_tipo; END IF;
  IF p_fraccion <= 0 OR p_fraccion > 1 THEN RAISE EXCEPTION 'NX069 fracción fuera de rango'; END IF;
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_objeto FOR UPDATE;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, p_tipo, p_documento, p_evento, p_periodo,
                                                             NULL, NULL, NULL, NULL, NULL, NULL);
  IF NOT v_nueva THEN RETURN v_op; END IF;
  FOR r IN SELECT componente_id, sum(importe) AS saldo FROM movimiento_costo
           WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_objeto GROUP BY componente_id HAVING sum(importe) > 0
           ORDER BY componente_id LOOP
    v_imp := CASE WHEN p_fraccion = 1 THEN r.saldo ELSE round(r.saldo * p_fraccion, 2) END;
    IF v_imp > 0 THEN i := i + 1; PERFORM _costo_linea(v_op, i, p_objeto, r.componente_id, -v_imp, -p_cantidad, NULL); END IF;
  END LOOP;
  RETURN v_op;
END $$;

-- Compensación referenciada, autorizada y limitada al original (149, I10)
CREATE FUNCTION costo_compensar(p_clave text, p_operacion uuid, p_autorizado uuid, p_motivo text, p_periodo text) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE o operacion_costo%ROWTYPE; v_op uuid; v_nueva boolean; r record;
BEGIN
  SELECT * INTO o FROM operacion_costo WHERE empresa_id = app_empresa_id() AND id = p_operacion;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX071 operación original inexistente'; END IF;
  IF o.tipo = 'compensacion' THEN RAISE EXCEPTION 'NX072 no se compensa una compensación'; END IF;
  IF p_autorizado IS NULL OR p_autorizado = app_usuario_id()
     OR NOT usuario_tiene_permiso(app_empresa_id(), p_autorizado, 'costos.operacion.compensar') THEN
    RAISE EXCEPTION 'NX073 la compensación exige autorizador distinto con permiso costos.operacion.compensar';
  END IF;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, 'compensacion', o.documento_id, o.evento_id, p_periodo,
                                                             o.base_reparto, NULL, NULL, o.id, p_autorizado, p_motivo);
  IF NOT v_nueva THEN RETURN v_op; END IF;
  -- Revertir una entrada exige que el destino conserve el saldo (I8)
  FOR r IN SELECT objeto_costo_id, componente_id, sum(importe) AS imp FROM movimiento_costo
           WHERE empresa_id = app_empresa_id() AND operacion_id = o.id GROUP BY 1, 2 LOOP
    IF r.imp > 0 AND costo_saldo(r.objeto_costo_id, r.componente_id) < r.imp THEN
      RAISE EXCEPTION 'NX074 el objeto ya no tiene saldo para compensar % (I8)', r.imp;
    END IF;
  END LOOP;
  FOR r IN SELECT * FROM movimiento_costo WHERE empresa_id = app_empresa_id() AND operacion_id = o.id ORDER BY linea LOOP
    PERFORM _via('costos');
    INSERT INTO movimiento_costo (empresa_id, operacion_id, linea, objeto_costo_id, componente_id, importe, cantidad, movimiento_inventario_id)
    VALUES (app_empresa_id(), v_op, r.linea, r.objeto_costo_id, r.componente_id, -r.importe, -r.cantidad, r.movimiento_inventario_id);
    PERFORM _via('');
  END LOOP;
  RETURN v_op;
END $$;

CREATE FUNCTION tg_movimiento_costo_insert() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN PERFORM _exigir_via('costos'); RETURN NEW; END $$;
CREATE TRIGGER movimiento_costo_insert BEFORE INSERT ON movimiento_costo FOR EACH ROW EXECUTE FUNCTION tg_movimiento_costo_insert();
CREATE TRIGGER movimiento_costo_inmutable BEFORE UPDATE OR DELETE ON movimiento_costo FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER operacion_costo_inmutable BEFORE UPDATE OR DELETE ON operacion_costo FOR EACH ROW EXECUTE FUNCTION tg_inmutable();

-- Cuadre diferido por operación (I1, I10) — ejecutable, sin subconsultas en CHECK (266)
CREATE FUNCTION tg_operacion_cuadre() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE o operacion_costo%ROWTYPE; v_bad int;
BEGIN
  SELECT * INTO o FROM operacion_costo WHERE empresa_id = NEW.empresa_id AND id = NEW.operacion_id;
  IF o.tipo IN ('transferencia','distribucion') THEN
    SELECT count(*) INTO v_bad FROM (SELECT componente_id FROM movimiento_costo WHERE empresa_id = o.empresa_id AND operacion_id = o.id
                                     GROUP BY componente_id HAVING sum(importe) <> 0) x;
    IF v_bad > 0 THEN RAISE EXCEPTION 'NX075 la operación % no suma cero por componente (I1)', o.clave_idempotente; END IF;
  ELSIF o.tipo = 'acumulacion' THEN
    IF EXISTS (SELECT 1 FROM movimiento_costo WHERE empresa_id = o.empresa_id AND operacion_id = o.id AND importe < 0) THEN
      RAISE EXCEPTION 'NX076 una acumulación no tiene líneas negativas';
    END IF;
  ELSIF o.tipo IN ('venta','baja') THEN
    IF EXISTS (SELECT 1 FROM movimiento_costo WHERE empresa_id = o.empresa_id AND operacion_id = o.id AND importe > 0) THEN
      RAISE EXCEPTION 'NX077 una salida no tiene líneas positivas';
    END IF;
  ELSIF o.tipo = 'compensacion' THEN
    SELECT count(*) INTO v_bad FROM (
      SELECT objeto_costo_id, componente_id, sum(importe) s FROM movimiento_costo
      WHERE empresa_id = o.empresa_id AND operacion_id IN (o.id, o.compensa_operacion_id) GROUP BY 1, 2 HAVING sum(importe) <> 0) x;
    IF v_bad > 0 THEN RAISE EXCEPTION 'NX078 la compensación no revierte exactamente al original (I10)'; END IF;
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER operacion_cuadre AFTER INSERT ON movimiento_costo
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_operacion_cuadre();

-- Saldo nunca negativo por objeto y componente (I8), verificado al commit
CREATE FUNCTION tg_saldo_no_negativo() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF (SELECT coalesce(sum(importe), 0) FROM movimiento_costo WHERE empresa_id = NEW.empresa_id
        AND objeto_costo_id = NEW.objeto_costo_id AND componente_id = NEW.componente_id) < 0 THEN
    RAISE EXCEPTION 'NX079 saldo negativo en objeto de costo (I8)';
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER saldo_no_negativo AFTER INSERT ON movimiento_costo
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_saldo_no_negativo();

-- -------------------------------------------------------------------------------------
-- Kárdex: registro atómico, idempotente y con bloqueo (161–172)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION inv_registrar(p_clave text, p_documento uuid, p_evento uuid, p_tipo text, p_lote uuid,
                              p_origen uuid, p_destino uuid, p_objeto uuid, p_cantidad numeric, p_unidad text,
                              p_costo_total numeric, p_fecha date) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_id uuid; l lote%ROWTYPE; v_item item%ROWTYPE; v_factor numeric; v_base numeric; v_costo numeric;
        e existencia%ROWTYPE;
BEGIN
  SELECT id INTO v_id FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND clave_idempotente = p_clave;
  IF FOUND THEN RETURN v_id; END IF;
  SELECT * INTO l FROM lote WHERE empresa_id = app_empresa_id() AND id = p_lote;
  SELECT * INTO v_item FROM item WHERE empresa_id = app_empresa_id() AND id = l.item_id;
  IF p_unidad = v_item.unidad_base THEN v_factor := 1;                                   -- 167
  ELSE
    SELECT factor_a_base INTO v_factor FROM item_unidad
    WHERE empresa_id = app_empresa_id() AND item_id = l.item_id AND unidad = p_unidad AND vigencia @> p_fecha;
    IF NOT FOUND THEN RAISE EXCEPTION 'NX080 sin conversión vigente de % a % al %', p_unidad, v_item.unidad_base, p_fecha; END IF;
  END IF;
  v_base := round(p_cantidad * v_factor, 6);
  IF p_tipo IN ('ingreso','ajuste_mas') THEN
    v_costo := coalesce(p_costo_total, 0);
    IF l.propietario_tercero_id IS NOT NULL AND v_costo <> 0 THEN
      RAISE EXCEPTION 'NX081 material ajeno no se valoriza (I5)';                         -- 163
    END IF;
    IF l.valoracion = 'libro_costos' AND v_costo <> 0 THEN
      RAISE EXCEPTION 'NX087 el lote % se valoriza en el libro de costos: su kárdex es físico (I9)', l.codigo;
    END IF;
  ELSE
    SELECT * INTO e FROM existencia WHERE empresa_id = app_empresa_id() AND lote_id = p_lote AND ubicacion_id = p_origen FOR UPDATE;
    IF NOT FOUND OR e.cantidad_base < v_base THEN
      RAISE EXCEPTION 'NX082 existencia insuficiente: hay %, se pide %', coalesce(e.cantidad_base, 0), v_base;
    END IF;
    v_costo := CASE WHEN e.cantidad_base = v_base THEN e.costo_total ELSE round(e.costo_total * v_base / e.cantidad_base, 2) END;  -- 162, 170
  END IF;
  PERFORM _via('inventario');
  INSERT INTO movimiento_inventario (empresa_id, clave_idempotente, documento_id, evento_id, tipo, lote_id, ubicacion_origen_id,
                                     ubicacion_destino_id, objeto_costo_id, cantidad, unidad, factor_aplicado, cantidad_base, costo_total, fecha)
  VALUES (app_empresa_id(), p_clave, p_documento, p_evento, p_tipo, p_lote, p_origen, p_destino, p_objeto, p_cantidad, p_unidad,
          v_factor, v_base, v_costo, p_fecha)
  RETURNING id INTO v_id;
  IF p_origen IS NOT NULL THEN
    UPDATE existencia SET cantidad_base = cantidad_base - v_base, costo_total = costo_total - v_costo
    WHERE empresa_id = app_empresa_id() AND lote_id = p_lote AND ubicacion_id = p_origen;
  END IF;
  IF p_destino IS NOT NULL THEN                                                                 -- 169
    INSERT INTO existencia (empresa_id, lote_id, ubicacion_id, cantidad_base, costo_total)
    VALUES (app_empresa_id(), p_lote, p_destino, v_base, v_costo)
    ON CONFLICT (empresa_id, lote_id, ubicacion_id)
    DO UPDATE SET cantidad_base = existencia.cantidad_base + EXCLUDED.cantidad_base, costo_total = existencia.costo_total + EXCLUDED.costo_total;
  END IF;
  PERFORM _via('');
  RETURN v_id;
END $$;

-- Compensación de un movimiento, limitada a lo no compensado (172)
CREATE FUNCTION inv_compensar(p_clave text, p_movimiento uuid, p_cantidad numeric) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE m movimiento_inventario%ROWTYPE; v_ya numeric; v_id uuid; v_costo numeric; e existencia%ROWTYPE;
BEGIN
  SELECT id INTO v_id FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND clave_idempotente = p_clave;
  IF FOUND THEN RETURN v_id; END IF;
  SELECT * INTO m FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND id = p_movimiento FOR UPDATE;
  IF m.tipo NOT IN ('ingreso','consumo') THEN RAISE EXCEPTION 'NX083 solo se compensan ingresos y consumos en v0.4'; END IF;
  SELECT coalesce(sum(cantidad_base), 0) INTO v_ya FROM movimiento_inventario
  WHERE empresa_id = app_empresa_id() AND compensa_movimiento_id = m.id;
  IF v_ya + p_cantidad > m.cantidad_base THEN
    RAISE EXCEPTION 'NX084 se compensaría % de %: excede lo registrado', v_ya + p_cantidad, m.cantidad_base;
  END IF;
  v_costo := CASE WHEN v_ya + p_cantidad = m.cantidad_base
                  THEN m.costo_total - coalesce((SELECT sum(costo_total) FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND compensa_movimiento_id = m.id), 0)
                  ELSE round(m.costo_total * p_cantidad / m.cantidad_base, 2) END;
  PERFORM _via('inventario');
  INSERT INTO movimiento_inventario (empresa_id, clave_idempotente, documento_id, tipo, lote_id, ubicacion_origen_id, ubicacion_destino_id,
                                     cantidad, unidad, factor_aplicado, cantidad_base, costo_total, compensa_movimiento_id, fecha)
  VALUES (app_empresa_id(), p_clave, m.documento_id, 'compensacion', m.lote_id, m.ubicacion_destino_id, m.ubicacion_origen_id,
          p_cantidad, (SELECT unidad_base FROM item i JOIN lote l ON l.empresa_id = i.empresa_id AND l.item_id = i.id WHERE l.id = m.lote_id),
          1, p_cantidad, v_costo, m.id, current_date)
  RETURNING id INTO v_id;
  IF m.tipo = 'ingreso' THEN
    SELECT * INTO e FROM existencia WHERE empresa_id = app_empresa_id() AND lote_id = m.lote_id AND ubicacion_id = m.ubicacion_destino_id FOR UPDATE;
    IF e.cantidad_base < p_cantidad THEN RAISE EXCEPTION 'NX085 la existencia ya se consumió'; END IF;
    UPDATE existencia SET cantidad_base = cantidad_base - p_cantidad, costo_total = costo_total - v_costo
    WHERE empresa_id = app_empresa_id() AND lote_id = m.lote_id AND ubicacion_id = m.ubicacion_destino_id;
  ELSE
    INSERT INTO existencia VALUES (app_empresa_id(), m.lote_id, m.ubicacion_origen_id, p_cantidad, v_costo)
    ON CONFLICT (empresa_id, lote_id, ubicacion_id) DO UPDATE SET cantidad_base = existencia.cantidad_base + EXCLUDED.cantidad_base,
                                                                 costo_total = existencia.costo_total + EXCLUDED.costo_total;
  END IF;
  PERFORM _via('');
  RETURN v_id;
END $$;

CREATE FUNCTION tg_inventario_via() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN PERFORM _exigir_via('inventario'); RETURN coalesce(NEW, OLD); END $$;
CREATE TRIGGER movimiento_inventario_via BEFORE INSERT ON movimiento_inventario FOR EACH ROW EXECUTE FUNCTION tg_inventario_via();
CREATE TRIGGER movimiento_inventario_inmutable BEFORE UPDATE OR DELETE ON movimiento_inventario FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER existencia_via BEFORE INSERT OR UPDATE OR DELETE ON existencia FOR EACH ROW EXECUTE FUNCTION tg_inventario_via();

-- Kárdex y libro de costos atómicos (171, I9): todo consumo valorizado tiene su movimiento de costo por el mismo importe
CREATE FUNCTION tg_consumo_con_costo() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v numeric;
BEGIN
  IF NEW.tipo = 'consumo' AND NEW.costo_total > 0 THEN
    SELECT coalesce(sum(importe), 0) INTO v FROM movimiento_costo
    WHERE empresa_id = NEW.empresa_id AND movimiento_inventario_id = NEW.id AND objeto_costo_id = NEW.objeto_costo_id AND importe > 0;
    IF v <> NEW.costo_total THEN
      RAISE EXCEPTION 'NX086 consumo % de % sin su movimiento de costo equivalente (I9/171): costo %', NEW.clave_idempotente, NEW.costo_total, v;
    END IF;
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER consumo_con_costo AFTER INSERT ON movimiento_inventario
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_consumo_con_costo();

-- Evidencia y auditoría: solo anexar
CREATE TRIGGER evidencia_inmutable BEFORE UPDATE OR DELETE ON evidencia FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER evidencia_archivo_inmutable BEFORE UPDATE OR DELETE ON evidencia_archivo FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER auditoria_inmutable BEFORE UPDATE OR DELETE ON auditoria FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER evento_inmutable BEFORE UPDATE OR DELETE ON evento FOR EACH ROW EXECUTE FUNCTION tg_inmutable();

-- -------------------------------------------------------------------------------------
-- Contabilidad: plantillas inmutables, asientos idempotentes, cuadre, inmutabilidad, periodos (203–220, 262)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION tg_plantilla_version_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.publicada THEN RAISE EXCEPTION 'NX090 versión de plantilla publicada: cree una versión nueva (207)'; END IF;
  RETURN coalesce(NEW, OLD);
END $$;
CREATE TRIGGER plantilla_version_inmutable BEFORE UPDATE OR DELETE ON plantilla_version FOR EACH ROW EXECUTE FUNCTION tg_plantilla_version_inmutable();
CREATE FUNCTION tg_plantilla_linea_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF (SELECT publicada FROM plantilla_version
      WHERE empresa_id = CASE WHEN TG_OP = 'DELETE' THEN OLD.empresa_id ELSE NEW.empresa_id END
        AND id = CASE WHEN TG_OP = 'DELETE' THEN OLD.plantilla_version_id ELSE NEW.plantilla_version_id END) THEN
    RAISE EXCEPTION 'NX091 las líneas de una versión publicada no se modifican';
  END IF;
  RETURN coalesce(NEW, OLD);
END $$;
CREATE TRIGGER plantilla_linea_inmutable BEFORE INSERT OR UPDATE OR DELETE ON plantilla_linea FOR EACH ROW EXECUTE FUNCTION tg_plantilla_linea_inmutable();

-- Selección determinista: rechaza ambigüedad de prioridad (268)
CREATE FUNCTION plantilla_seleccionar(p_tipo_evento text, p_condiciones text[], p_fecha date) RETURNS uuid
LANGUAGE plpgsql STABLE AS $$
DECLARE v_id uuid; v_n int;
BEGIN
  WITH c AS (SELECT v.id, v.prioridad FROM plantilla_version v JOIN plantilla_asiento p ON p.empresa_id = v.empresa_id AND p.id = v.plantilla_id
             WHERE v.empresa_id = app_empresa_id() AND p.tipo_evento = p_tipo_evento AND v.publicada AND v.vigencia @> p_fecha
               AND (p.condicion_clave = 'general' OR p.condicion_clave = ANY (p_condiciones))),
       m AS (SELECT min(prioridad) AS pr FROM c)
  SELECT min(c.id::text)::uuid, count(*) INTO v_id, v_n FROM c, m WHERE c.prioridad = m.pr;
  IF v_n = 0 THEN RAISE EXCEPTION 'NX092 sin plantilla vigente para %', p_tipo_evento; END IF;
  IF v_n > 1 THEN RAISE EXCEPTION 'NX093 plantillas ambiguas para % con la misma prioridad', p_tipo_evento; END IF;
  RETURN v_id;
END $$;

CREATE FUNCTION tg_asiento_linea_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_estado text;
BEGIN
  SELECT estado INTO v_estado FROM asiento
  WHERE empresa_id = CASE WHEN TG_OP = 'DELETE' THEN OLD.empresa_id ELSE NEW.empresa_id END
    AND id = CASE WHEN TG_OP = 'DELETE' THEN OLD.asiento_id ELSE NEW.asiento_id END;
  IF v_estado <> 'borrador' THEN RAISE EXCEPTION 'NX100 líneas de un asiento % no se modifican (217)', v_estado; END IF;
  RETURN coalesce(NEW, OLD);
END $$;
CREATE TRIGGER asiento_linea_guard BEFORE INSERT OR UPDATE OR DELETE ON asiento_linea FOR EACH ROW EXECUTE FUNCTION tg_asiento_linea_guard();

CREATE FUNCTION _asiento_validar(a asiento) RETURNS void LANGUAGE plpgsql AS $$
DECLARE v_estado text; v_func char(3); v_n int; v_c numeric; v_a numeric; r record; v_monedas int; v_me_c numeric; v_me_a numeric;
BEGIN
  SELECT estado INTO v_estado FROM periodo_contable WHERE empresa_id = a.empresa_id AND periodo = a.periodo FOR SHARE;   -- 220
  IF v_estado IS DISTINCT FROM 'abierto' THEN RAISE EXCEPTION 'NX101 periodo % no abierto (%)', a.periodo, v_estado; END IF;
  SELECT count(*), coalesce(sum(cargo), 0), coalesce(sum(abono), 0) INTO v_n, v_c, v_a FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
  IF v_n < 2 OR v_c = 0 OR v_a = 0 THEN RAISE EXCEPTION 'NX102 el asiento exige al menos dos líneas con cargo y abono (209)'; END IF;
  IF v_c <> v_a THEN RAISE EXCEPTION 'NX103 asiento descuadrado: cargo % abono % (212)', v_c, v_a; END IF;
  SELECT moneda_funcional INTO v_func FROM empresa WHERE id = a.empresa_id;
  FOR r IN SELECT l.*, c.codigo, c.activa, c.imputable, c.pide_anexo, c.pide_centro_costo FROM asiento_linea l
           JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id WHERE l.empresa_id = a.empresa_id AND l.asiento_id = a.id LOOP
    IF NOT r.activa OR NOT r.imputable THEN RAISE EXCEPTION 'NX104 cuenta % inactiva o no imputable (198)', r.codigo; END IF;
    IF r.pide_anexo IS NOT NULL AND r.anexo_tipo IS DISTINCT FROM r.pide_anexo THEN
      RAISE EXCEPTION 'NX105 la cuenta % exige anexo % (199)', r.codigo, r.pide_anexo; END IF;
    IF r.pide_centro_costo AND r.centro_costo_id IS NULL THEN RAISE EXCEPTION 'NX106 la cuenta % exige centro de costo (199)', r.codigo; END IF;
    IF r.anexo_tipo = 'tercero' AND NOT EXISTS (SELECT 1 FROM tercero WHERE empresa_id = a.empresa_id AND id = r.anexo_id)
       OR r.anexo_tipo = 'objeto_costo' AND NOT EXISTS (SELECT 1 FROM objeto_costo WHERE empresa_id = a.empresa_id AND id = r.anexo_id)
       OR r.anexo_tipo = 'documento' AND NOT EXISTS (SELECT 1 FROM documento WHERE empresa_id = a.empresa_id AND id = r.anexo_id) THEN
      RAISE EXCEPTION 'NX107 anexo inexistente en la empresa (200)'; END IF;
    IF r.moneda <> v_func AND r.importe_me IS NULL THEN RAISE EXCEPTION 'NX108 línea en % sin importe ME y TC (213)', r.moneda; END IF;
  END LOOP;
  -- Cuadre en moneda original cuando todas las líneas están en la misma moneda extranjera (215)
  SELECT count(DISTINCT moneda) INTO v_monedas FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
  IF v_monedas = 1 AND (SELECT min(moneda) FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id) <> v_func THEN
    SELECT sum(CASE WHEN cargo > 0 THEN importe_me ELSE 0 END), sum(CASE WHEN abono > 0 THEN importe_me ELSE 0 END) INTO v_me_c, v_me_a
    FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
    IF v_me_c <> v_me_a THEN RAISE EXCEPTION 'NX109 descuadre en moneda original (215)'; END IF;
  END IF;
END $$;

CREATE FUNCTION tg_asiento_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_corte date; v_fecha_doc date;
BEGIN
  IF TG_OP = 'INSERT' THEN
    IF NEW.estado <> 'borrador' THEN RAISE EXCEPTION 'NX110 el asiento nace en borrador (211)'; END IF;
    IF NEW.origen = 'automatico' THEN                                                                   -- 262
      SELECT fecha_corte INTO v_corte FROM modulo_empresa WHERE empresa_id = NEW.empresa_id AND modulo = 'contabilidad' AND vigencia @> NEW.fecha;
      SELECT fecha_operativa INTO v_fecha_doc FROM documento WHERE empresa_id = NEW.empresa_id AND id = NEW.documento_id;
      IF v_corte IS NOT NULL AND v_fecha_doc < v_corte THEN
        RAISE EXCEPTION 'NX111 documento anterior a la fecha de corte %: ya está en saldos iniciales (262)', v_corte;
      END IF;
    END IF;
    RETURN NEW;
  ELSIF TG_OP = 'DELETE' THEN
    IF OLD.estado <> 'borrador' THEN RAISE EXCEPTION 'NX112 un asiento % no se elimina (217)', OLD.estado; END IF;
    RETURN OLD;
  END IF;
  IF OLD.estado = 'borrador' AND NEW.estado = 'contabilizado' THEN
    PERFORM _asiento_validar(NEW);
  ELSIF OLD.estado = 'contabilizado' AND NEW.estado = 'extornado' AND current_user = 'nexia_motor' THEN
    NULL;
  ELSIF OLD.estado <> 'borrador' THEN
    RAISE EXCEPTION 'NX113 asiento % inmutable (217)', OLD.estado;
  ELSIF NEW.estado <> 'borrador' THEN
    RAISE EXCEPTION 'NX114 transición de asiento no permitida';
  END IF;
  IF OLD.estado <> 'borrador' AND (to_jsonb(NEW) - 'estado') <> (to_jsonb(OLD) - 'estado') THEN
    RAISE EXCEPTION 'NX113 asiento % inmutable (217)', OLD.estado;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER asiento_guard BEFORE INSERT OR UPDATE OR DELETE ON asiento FOR EACH ROW EXECUTE FUNCTION tg_asiento_guard();

-- Registro idempotente (206): misma clave devuelve el asiento existente
CREATE FUNCTION asiento_registrar(p_clave text, p_documento uuid, p_evento uuid, p_plantilla_version uuid, p_fecha date,
                                  p_origen text, p_glosa text, p_lineas jsonb) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_id uuid; l jsonb; i int := 0;
BEGIN
  SELECT id INTO v_id FROM asiento WHERE empresa_id = app_empresa_id() AND clave_idempotente = p_clave;
  IF FOUND THEN RETURN v_id; END IF;
  INSERT INTO asiento (empresa_id, clave_idempotente, documento_id, evento_id, plantilla_version_id, periodo, fecha, origen, glosa)
  VALUES (app_empresa_id(), p_clave, p_documento, p_evento, p_plantilla_version, to_char(p_fecha, 'YYYY-MM'), p_fecha, p_origen, p_glosa)
  RETURNING id INTO v_id;
  FOR l IN SELECT * FROM jsonb_array_elements(p_lineas) LOOP
    i := i + 1;
    INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, importe_me, tipo_cambio,
                               anexo_tipo, anexo_subtipo, anexo_id, centro_costo_id)
    SELECT app_empresa_id(), v_id, i, c.id, coalesce((l->>'cargo')::numeric, 0), coalesce((l->>'abono')::numeric, 0),
           coalesce(l->>'moneda', (SELECT moneda_funcional FROM empresa WHERE id = app_empresa_id())),
           (l->>'importe_me')::numeric, (l->>'tc')::numeric, l->>'anexo_tipo', l->>'anexo_subtipo', (l->>'anexo_id')::uuid,
           (SELECT id FROM centro_costo WHERE empresa_id = app_empresa_id() AND codigo = l->>'cc')
    FROM cuenta c WHERE c.empresa_id = app_empresa_id() AND c.codigo = l->>'cuenta';
    IF NOT FOUND THEN RAISE EXCEPTION 'NX115 cuenta % inexistente', l->>'cuenta'; END IF;
  END LOOP;
  UPDATE asiento SET estado = 'contabilizado' WHERE empresa_id = app_empresa_id() AND id = v_id;
  RETURN v_id;
END $$;

-- Extorno: uno por asiento, nunca de sí mismo (216)
CREATE FUNCTION asiento_extornar(p_asiento uuid, p_clave text, p_fecha date, p_glosa text) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE a asiento%ROWTYPE; v_id uuid;
BEGIN
  SELECT * INTO a FROM asiento WHERE empresa_id = app_empresa_id() AND id = p_asiento FOR UPDATE;
  IF a.estado <> 'contabilizado' THEN RAISE EXCEPTION 'NX116 solo se extorna un asiento contabilizado'; END IF;
  INSERT INTO asiento (empresa_id, clave_idempotente, documento_id, evento_id, periodo, fecha, origen, extorna_asiento_id, glosa)
  VALUES (a.empresa_id, p_clave, a.documento_id, a.evento_id, to_char(p_fecha, 'YYYY-MM'), p_fecha, 'extorno', a.id, p_glosa)
  RETURNING id INTO v_id;
  INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, importe_me, tipo_cambio, anexo_tipo, anexo_subtipo, anexo_id, centro_costo_id)
  SELECT empresa_id, v_id, orden, cuenta_id, abono, cargo, moneda, importe_me, tipo_cambio, anexo_tipo, anexo_subtipo, anexo_id, centro_costo_id
  FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
  UPDATE asiento SET estado = 'contabilizado' WHERE empresa_id = a.empresa_id AND id = v_id;
  PERFORM _via('extorno');
  UPDATE asiento SET estado = 'extornado' WHERE empresa_id = a.empresa_id AND id = a.id;
  PERFORM _via('');
  RETURN v_id;
END $$;

-- Cierre de periodo: toma el bloqueo exclusivo que espera a las contabilizaciones en curso (220)
CREATE FUNCTION periodo_cerrar(p_periodo text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  UPDATE periodo_contable SET estado = 'cerrado' WHERE empresa_id = app_empresa_id() AND periodo = p_periodo;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX117 periodo inexistente'; END IF;
END $$;

-- Auditoría de maestros y configuración sensible
CREATE TRIGGER auditar_tercero AFTER INSERT OR UPDATE OR DELETE ON tercero FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_item AFTER INSERT OR UPDATE OR DELETE ON item FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_cuenta AFTER INSERT OR UPDATE OR DELETE ON cuenta FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_objeto_costo AFTER INSERT OR UPDATE OR DELETE ON objeto_costo FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_modulo_empresa AFTER INSERT OR UPDATE OR DELETE ON modulo_empresa FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_rol_permiso AFTER INSERT OR UPDATE OR DELETE ON rol_permiso FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_usuario_empresa_rol AFTER INSERT OR UPDATE OR DELETE ON usuario_empresa_rol FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_plantilla_version AFTER INSERT OR UPDATE OR DELETE ON plantilla_version FOR EACH ROW EXECUTE FUNCTION tg_auditar();

-- -------------------------------------------------------------------------------------
-- Balances (144, 150, 161, R1-74): calculados, nunca almacenados
-- -------------------------------------------------------------------------------------
CREATE FUNCTION costo_balance_periodo(p_periodo text)
RETURNS TABLE (objeto text, tipo text, saldo_inicial numeric, acumulado numeric, recibido numeric, transferido numeric,
               vendido numeric, bajas numeric, compensado numeric, saldo_final numeric)
LANGUAGE sql STABLE AS $$
  SELECT o.codigo, t.codigo,
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo < p_periodo), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'acumulacion'), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo IN ('transferencia','distribucion') AND m.importe > 0), 0),
         coalesce(-sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo IN ('transferencia','distribucion') AND m.importe < 0), 0),
         coalesce(-sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'venta'), 0),
         coalesce(-sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'baja'), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'compensacion'), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo <= p_periodo), 0)
  FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
  LEFT JOIN movimiento_costo m ON m.empresa_id = o.empresa_id AND m.objeto_costo_id = o.id
  LEFT JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
  WHERE o.empresa_id = app_empresa_id()
  GROUP BY o.codigo, t.codigo $$;

CREATE VIEW inv_balance_lote WITH (security_invoker = true) AS
  SELECT l.empresa_id, l.codigo AS lote, l.valoracion,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo IN ('ingreso','ajuste_mas')), 0) AS ingresos,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo = 'consumo'), 0) AS consumos,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo IN ('venta','devolucion')), 0) AS ventas_y_devoluciones,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo IN ('perdida','ajuste_menos')), 0) AS perdidas,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo = 'compensacion'), 0) AS compensaciones,
         (SELECT coalesce(sum(e.cantidad_base), 0) FROM existencia e WHERE e.empresa_id = l.empresa_id AND e.lote_id = l.id) AS existencia
  FROM lote l LEFT JOIN movimiento_inventario m ON m.empresa_id = l.empresa_id AND m.lote_id = l.id
  GROUP BY l.empresa_id, l.id, l.codigo, l.valoracion;
GRANT SELECT ON inv_balance_lote TO nexia_app;

-- =====================================================================================
-- 9. Seguridad: RLS completa y forzada (182, 185, 186)
-- =====================================================================================
DO $$
DECLARE t text;
BEGIN
  FOR t IN SELECT c.table_name FROM information_schema.columns c JOIN information_schema.tables x
             ON x.table_name = c.table_name AND x.table_schema = c.table_schema AND x.table_type = 'BASE TABLE'
           WHERE c.table_schema = 'public' AND c.column_name = 'empresa_id'
             AND c.table_name NOT IN ('tipo_objeto_costo','auditoria') LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY aislamiento ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
  END LOOP;
END $$;
ALTER TABLE empresa ENABLE ROW LEVEL SECURITY;
ALTER TABLE empresa FORCE ROW LEVEL SECURITY;
CREATE POLICY aislamiento ON empresa USING (id = app_empresa_id());
GRANT SELECT ON empresa TO nexia_app;

ALTER TABLE tipo_objeto_costo ENABLE ROW LEVEL SECURITY;
ALTER TABLE tipo_objeto_costo FORCE ROW LEVEL SECURITY;
CREATE POLICY lectura ON tipo_objeto_costo FOR SELECT USING (empresa_id IS NULL OR empresa_id = app_empresa_id());    -- 186
CREATE POLICY escritura ON tipo_objeto_costo FOR INSERT WITH CHECK (empresa_id = app_empresa_id());
CREATE POLICY cambio ON tipo_objeto_costo FOR UPDATE USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
GRANT SELECT, INSERT, UPDATE ON tipo_objeto_costo TO nexia_app;

ALTER TABLE auditoria ENABLE ROW LEVEL SECURITY;
ALTER TABLE auditoria FORCE ROW LEVEL SECURITY;
CREATE POLICY lectura ON auditoria FOR SELECT USING (empresa_id = app_empresa_id());
CREATE POLICY anexar ON auditoria FOR INSERT WITH CHECK (empresa_id = app_empresa_id() OR (empresa_id IS NULL AND origen <> 'usuario'));
GRANT SELECT, INSERT ON auditoria TO nexia_app;

GRANT DELETE ON asiento_linea, asiento TO nexia_app;           -- solo borradores (trigger)
GRANT SELECT ON usuario, permiso, permiso_incompatible, unidad, modulo, modulo_dependencia, edicion, edicion_modulo TO nexia_app, nexia_motor;

-- El motor escribe; la aplicación no escribe directo en kárdex, libro de costos ni secuencias (185)
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO nexia_motor;
REVOKE INSERT, UPDATE ON movimiento_costo, operacion_costo, movimiento_inventario, existencia, secuencia_agregado,
                         suscriptor_cursor, correlativo, documento_transicion FROM nexia_app;
DO $$
DECLARE f text;
BEGIN
  FOREACH f IN ARRAY ARRAY[
    'inv_registrar(text,uuid,uuid,text,uuid,uuid,uuid,uuid,numeric,text,numeric,date)',
    'inv_compensar(text,uuid,numeric)',
    '_costo_cabecera(text,text,uuid,uuid,text,text,text,uuid,uuid,uuid,text)',
    '_costo_linea(uuid,integer,uuid,uuid,numeric,numeric,uuid)',
    'costo_acumular(text,uuid,uuid,text,text,uuid,uuid,uuid,numeric,numeric,uuid)',
    'costo_transferir(text,text,uuid,uuid,text,uuid,uuid,jsonb,text,uuid)',
    'costo_transferir_fraccion(text,uuid,uuid,text,uuid,uuid,numeric,numeric,uuid)',
    'costo_salida(text,text,uuid,uuid,text,uuid,numeric,numeric)',
    'costo_compensar(text,uuid,uuid,text,text)',
    'documento_transicionar(uuid,text,text,uuid,text)',
    'evento_publicar(text,integer,text,uuid,uuid,jsonb,text[],uuid)',
    'evento_marcar_procesado(uuid,text)',
    'objeto_costo_reabrir(uuid,uuid,text)',
    'asiento_extornar(uuid,text,date,text)'] LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO nexia_motor', f);
    EXECUTE format('ALTER FUNCTION %s SECURITY DEFINER SET search_path = public, pg_temp', f);
  END LOOP;
END $$;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO nexia_app, nexia_motor;


-- Capa y módulo dueño de cada tabla (ARQ §2): la prueba de arquitectura de la fase 2 los lee
COMMENT ON TABLE usuario IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE permiso IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE permiso_incompatible IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE unidad IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE modulo IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE modulo_dependencia IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE edicion IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE edicion_modulo IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE empresa IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE rol IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE rol_permiso IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE usuario_empresa_rol IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE modulo_empresa IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE tercero IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE rubro IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE item IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE item_unidad IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE centro_costo IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE almacen IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE ubicacion IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE tipo_documento IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE tipo_documento_transicion IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE correlativo IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE documento IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE documento_transicion IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE secuencia_agregado IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE evento IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE evento_entrega IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE suscriptor_cursor IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE componente_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE tipo_objeto_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE objeto_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE objeto_costo_pertenencia IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE operacion_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE movimiento_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE lote IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE movimiento_inventario IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE existencia IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE transformacion IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE transformacion_entrada IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE transformacion_salida IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE conteo IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE conteo_linea IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE evidencia IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE evidencia_archivo IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE periodo_operativo IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE auditoria IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE cuenta IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE rubro_cuenta IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE plantilla_asiento IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE plantilla_version IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE plantilla_linea IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE periodo_contable IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE asiento IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE asiento_linea IS 'capa=modulo;modulo=contabilidad';

-- =====================================================================================
-- 10. Semillas globales
-- =====================================================================================
INSERT INTO modulo (codigo, nombre, capa) VALUES
 ('nucleo','Núcleo','nucleo'), ('documentos','Documentos y eventos','plataforma'), ('inventario','Kárdex único','plataforma'),
 ('costos','Motor de costos','plataforma'), ('contabilidad','Contabilidad','modulo'), ('compras','Compras','modulo'),
 ('almacenes','Almacenes','modulo'), ('ventas','Ventas','modulo'), ('tesoreria','Tesorería','modulo'), ('planillas','Planillas','modulo'),
 ('comercial','Comercial','modulo'), ('textil','Textil','modulo'), ('manufactura','Manufactura','modulo'),
 ('confeccion','Confección','modulo'), ('exportacion','Exportación','modulo'), ('control','Control tributario e interno','modulo');

-- Dependencias: solo Exportación exige Ventas; el resto se integra por contrato opcional (autonomía, D-013)
INSERT INTO modulo_dependencia VALUES
 ('exportacion','ventas',true), ('manufactura','compras',false), ('manufactura','contabilidad',false), ('manufactura','textil',false),
 ('confeccion','contabilidad',false), ('textil','contabilidad',false), ('comercial','manufactura',false), ('planillas','contabilidad',false),
 ('tesoreria','contabilidad',false), ('control','contabilidad',false);

INSERT INTO edicion VALUES ('confeccion','NEXIA Confección'), ('textil','NEXIA Textil'), ('manufactura','NEXIA Manufactura'),
 ('comercial','NEXIA Comercial'), ('contable','NEXIA Contable'), ('export','NEXIA Export'), ('enterprise','NEXIA Enterprise');

-- Composición propuesta (P-36): incluido = true; adicional contratable = false
INSERT INTO edicion_modulo
SELECT e.codigo, m.codigo,
       CASE WHEN e.codigo = 'enterprise' THEN true
            WHEN (e.codigo, m.codigo) IN (('confeccion','confeccion'),('textil','textil'),('manufactura','manufactura'),('comercial','comercial'),
                                         ('contable','contabilidad'),('contable','tesoreria'),('export','exportacion'),('export','ventas')) THEN true
            ELSE false END
FROM edicion e CROSS JOIN modulo m WHERE m.capa = 'modulo';

INSERT INTO permiso VALUES
 ('costos.objeto.reabrir','costos','Reabrir un objeto de costo cerrado',true),
 ('costos.operacion.compensar','costos','Autorizar compensación de una operación de costo',true),
 ('contabilidad.asiento.extornar','contabilidad','Extornar asientos',true),
 ('contabilidad.periodo.cerrar','contabilidad','Cerrar periodos',true),
 ('documentos.documento.confirmar','documentos','Confirmar documentos',false),
 ('documentos.documento.anular','documentos','Anular documentos',true),
 ('inventario.ajuste.registrar','inventario','Registrar ajustes de inventario',false),
 ('inventario.ajuste.aprobar','inventario','Aprobar ajustes de inventario',true);
INSERT INTO permiso_incompatible VALUES ('inventario.ajuste.aprobar','inventario.ajuste.registrar');

INSERT INTO unidad VALUES ('KGM','Kilogramo','masa'), ('MTR','Metro','longitud'), ('NIU','Unidad','unidad'),
 ('DZN','Docena','unidad'), ('ZZ','Servicio','servicio'), ('MIN','Minuto','tiempo');

-- Tipos de objeto de costo globales (D-044)
INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo, puede_tener_padre, puede_ser_padre, recibe_transferencias, controla_inventario, transitorio) VALUES
 (NULL,'grupo_produccion','manufactura', false, true,  false, false, false),
 (NULL,'op',             'manufactura', true,  false, true,  true,  false),
 (NULL,'terminado',      'manufactura', true,  false, true,  true,  false),
 (NULL,'subproducto',    'manufactura', false, false, true,  true,  false),
 (NULL,'partida',        'textil',      false, false, true,  true,  false),
 (NULL,'orden_servicio', 'costos',      false, false, true,  false, true),
 (NULL,'orden_recibida', 'confeccion',  false, false, true,  false, false),
 (NULL,'proyecto',       'costos',      true,  true,  true,  false, false);
