"""SQL del SIRE (núcleo): credenciales por funciones del motor y propuesta cargada sin duplicados."""
from sqlalchemy.engine import Connection

from app.db import fila, valor


def estado(conn: Connection) -> dict | None:
    return fila(conn, 'SELECT usuario_sol, client_id, actualizado_en FROM sire_credencial_estado()')


def guardar(conn: Connection, usuario: str, clave: str, client_id: str, secreto: str, llave: str) -> None:
    valor(conn, 'SELECT sire_credencial_guardar(:u, :c, :i, :s, :k)', u=usuario, c=clave, i=client_id, s=secreto, k=llave)


def usar(conn: Connection, llave: str) -> dict | None:
    return fila(conn, 'SELECT ruc, usuario_sol, clave_sol, client_id, client_secret FROM sire_credencial_usar(:k)', k=llave)


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('nucleo.sire.administrar')")


def cargar(conn: Connection, libro: str, filas: list[dict], origen: str) -> int:
    """Inserta o actualiza cada comprobante (SUNAT puede corregir importes); devuelve cuántos son nuevos."""
    nuevos = 0
    for f in filas:
        nuevos += valor(conn, """INSERT INTO sire_comprobante (empresa_id, libro, periodo, tipo_documento_contraparte, documento_contraparte,
                                     nombre_contraparte, tipo_comprobante, serie, numero, fecha_emision, moneda, tipo_cambio, base_gravada, igv,
                                     no_gravado, exportacion, otros, total, origen)
                                 VALUES (app_empresa_id(), :libro, :periodo, :tipo_documento_contraparte, :documento_contraparte, :nombre_contraparte,
                                         :tipo_comprobante, :serie, :numero, :fecha_emision, :moneda, :tipo_cambio, :base_gravada, :igv, :no_gravado,
                                         :exportacion, :otros, :total, :origen)
                                 ON CONFLICT (empresa_id, libro, documento_contraparte, tipo_comprobante, serie, numero) DO UPDATE SET
                                   periodo = EXCLUDED.periodo, nombre_contraparte = EXCLUDED.nombre_contraparte, fecha_emision = EXCLUDED.fecha_emision,
                                   moneda = EXCLUDED.moneda, tipo_cambio = EXCLUDED.tipo_cambio, base_gravada = EXCLUDED.base_gravada,
                                   igv = EXCLUDED.igv, no_gravado = EXCLUDED.no_gravado,
                                   exportacion = EXCLUDED.exportacion, otros = EXCLUDED.otros, total = EXCLUDED.total,
                                   origen = EXCLUDED.origen, cargado_en = clock_timestamp()
                                 RETURNING (xmax = 0)::int""", libro=libro, origen=origen, **f)
    return nuevos
