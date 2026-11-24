"""Andamiaje de pruebas de la v0.9 (observación 385): hace de módulo dueño de los documentos de prueba.

En producción cada módulo instala, en su propia migración, su tabla operativa y las funciones con que registra sus
operaciones fuente, de su propiedad y con su rol (nexia_mod_<módulo>). Contabilidad ya lo hace en el DDL
(contabilidad_fuente_asiento_manual). Los demás módulos no se implementan en la fase 2, así que estas pruebas
instalan, solo en la base de prueba, un equivalente mínimo por módulo:
- prueba_operacion_modulo: registro operativo del módulo (lo que en Compras sería la línea de la OC);
- prueba_fuente_<módulo>(documento, tipo, referencia): verifica que el registro exista en su tabla y que el usuario
  pueda confirmar el documento, y registra la operación fuente con el rol del módulo.
Nada de esto está en el DDL.
"""
import uuid

MODULOS = ['almacenes', 'comercial', 'compras', 'confeccion', 'contabilidad', 'control', 'exportacion', 'manufactura',
           'planillas', 'tesoreria', 'textil', 'ventas']
FUENTES = {}     # (documento, efecto, concepto, línea) -> (tipo, id) de la operación fuente registrada


def instalar(a):
    """Instala el andamiaje con una conexión de administrador (sin contexto de usuario)."""
    k = a.cursor()
    k.execute("""CREATE TABLE IF NOT EXISTS prueba_operacion_modulo (
                   empresa_id uuid NOT NULL, modulo text NOT NULL, referencia text NOT NULL,
                   PRIMARY KEY (empresa_id, modulo, referencia))""")
    k.execute("GRANT SELECT, INSERT ON prueba_operacion_modulo TO nexia_app")
    # como cualquier tabla con empresa_id: RLS habilitada y forzada (T61 lo exige)
    k.execute("ALTER TABLE prueba_operacion_modulo ENABLE ROW LEVEL SECURITY")
    k.execute("ALTER TABLE prueba_operacion_modulo FORCE ROW LEVEL SECURITY")
    k.execute("DROP POLICY IF EXISTS aislamiento ON prueba_operacion_modulo")
    k.execute("CREATE POLICY aislamiento ON prueba_operacion_modulo USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())")
    for m in MODULOS:
        k.execute(f"""CREATE OR REPLACE FUNCTION prueba_fuente_{m}(p_documento uuid, p_tipo text, p_referencia text) RETURNS uuid
                      LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
                      DECLARE v uuid;
                      BEGIN
                        IF NOT EXISTS (SELECT 1 FROM prueba_operacion_modulo WHERE empresa_id = app_empresa_id() AND modulo = '{m}' AND referencia = p_referencia) THEN
                          RAISE EXCEPTION 'NX129 el registro % no existe en el módulo {m} (385)', p_referencia;
                        END IF;
                        IF NOT usuario_tiene_permiso(app_empresa_id(), app_usuario_id(), 'documentos.documento.confirmar') THEN
                          RAISE EXCEPTION 'NX011 el módulo {m} exige el permiso de confirmar para registrar su operación';
                        END IF;
                        BEGIN
                          INSERT INTO operacion_fuente (empresa_id, modulo, tipo, referencia, documento_id, registrado_por)
                          VALUES (app_empresa_id(), '{m}', p_tipo, p_referencia, p_documento, app_usuario_id()) RETURNING id INTO v;
                        EXCEPTION WHEN unique_violation THEN
                          RAISE EXCEPTION 'NX128 la operación {m}.% % ya está registrada (385)', p_tipo, p_referencia;
                        END;
                        RETURN v;
                      END $$""")
        k.execute(f"ALTER FUNCTION prueba_fuente_{m}(uuid,text,text) OWNER TO nexia_mod_{m}")
        k.execute(f"REVOKE ALL ON FUNCTION prueba_fuente_{m}(uuid,text,text) FROM PUBLIC")
        k.execute(f"GRANT EXECUTE ON FUNCTION prueba_fuente_{m}(uuid,text,text) TO nexia_app")
    k.execute("GRANT SELECT ON prueba_operacion_modulo TO " + ', '.join(f'nexia_mod_{m}' for m in MODULOS))
    a.commit()


def modulo_de(k, d):
    k.execute("SELECT t.modulo FROM documento x JOIN tipo_documento t ON t.empresa_id = x.empresa_id AND t.id = x.tipo_documento_id WHERE x.id=%s", (d,))
    return k.fetchone()[0]


def registrar_fuente(k, d, tipo, referencia, modulo=None):
    """El módulo dueño crea su registro operativo y registra la operación fuente; devuelve el id que generó la base."""
    m = modulo or modulo_de(k, d)
    k.execute("INSERT INTO prueba_operacion_modulo VALUES (app_empresa_id(), %s, %s) ON CONFLICT DO NOTHING", (m, referencia))
    k.execute(f"SELECT prueba_fuente_{m}(%s,%s,%s)", (d, tipo, referencia))
    return str(k.fetchone()[0])


def declarar(k, d, efecto, concepto, linea, cantidad, importe, valorizacion=None, fuente=None, modulo=None):
    """Línea económica (370, 374, 383, 384, 385): el módulo dueño registra la operación fuente y declara la línea.
    fuente=(tipo, id) usa una operación ya registrada."""
    m = modulo_de(k, d)
    if fuente is None:
        tipo = 'compra' if efecto == 'costo' else 'linea'
        fuente = (tipo, registrar_fuente(k, d, tipo, f'{d}:{efecto}:{concepto}:{linea}', m))
    FUENTES[(str(d), efecto, concepto, linea)] = fuente
    k.execute("SELECT documento_linea_declarar(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
              (modulo or m, d, efecto, concepto, linea, valorizacion or ('declarada' if importe is not None else 'motor'), cantidad, importe,
               f'{m}.{fuente[0]}', fuente[1]))


def fuente_de(d, efecto, concepto, linea):
    return FUENTES.get((str(d), efecto, concepto, linea), (None, None))[1]


def fuente_linea(d, efecto, concepto, linea):
    """Compatibilidad con las pruebas de v0.8: la fuente es la registrada para esa línea."""
    return fuente_de(d, efecto, concepto, linea) or str(uuid.uuid4())
