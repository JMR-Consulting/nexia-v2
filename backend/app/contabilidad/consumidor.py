"""Contabilidad como suscriptor de eventos (D-013): proyecta el asiento con la plantilla vigente del tipo de evento y, de los
comprobantes de Compras, Ventas y Agro (D-247), arma el índice del expediente tributario (D-146) con lo que publican, sin leer sus tablas."""
from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir

TIPO_SUNAT = {'factura': '01', 'honorarios': '02', 'boleta': '03', 'nota_credito': '07', 'nota_debito': '08'}


AGRO = {'liquidacion': '01', 'liquidacion_compra': '04'}   # D-247: factura del productor y liquidación de compra de Agro son compras


def _indexar(conn: Connection, evento_id: str, tipo: str) -> None:
    modulo, _, clase = tipo.partition('.')
    if modulo == 'agro' and clase in AGRO:
        tipo_sunat = AGRO[clase]
    elif modulo in ('compras', 'ventas') and clase in TIPO_SUNAT:
        tipo_sunat = TIPO_SUNAT[clase]
    else:
        return
    e = fila(conn, """SELECT e.documento_id::text AS documento, e.datos -> 'cartera' AS c, e.datos ->> 'total' AS total, to_char(d.fecha_operativa, 'YYYY-MM') AS periodo,
                             ARRAY(SELECT DISTINCT l ->> 'rubro_id' FROM jsonb_array_elements(coalesce(e.datos -> 'lineas', '[]')) l WHERE l ? 'rubro_id') AS rubros
                      FROM evento e JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id WHERE e.id = CAST(:e AS uuid)""", e=evento_id)
    c = e['c'] if e else None
    if not c:
        return
    valor(conn, """INSERT INTO ctb_comprobante (empresa_id, documento_id, lado, tipo, comprobante, tercero_id, fecha, periodo, moneda, total, rubros)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), :lado, :tipo, :comprobante, CAST(:tercero AS uuid), CAST(:fecha AS date), :periodo, :moneda,
                           CAST(:total AS numeric), CAST(:rubros AS uuid[]))
                   ON CONFLICT DO NOTHING RETURNING 1""",
          d=e['documento'], lado='venta' if modulo == 'ventas' else 'compra', tipo=tipo_sunat, comprobante=c['comprobante'], tercero=c['tercero_id'],
          fecha=c['fecha'], periodo=e['periodo'], moneda=c['moneda'], total=e['total'] or c['total'], rubros=e['rubros'])


@suscribir('contabilidad')
def proyectar(conn: Connection, evento_id: str, tipo: str) -> dict:
    _indexar(conn, evento_id, tipo)
    # la glosa la propone el módulo que publica (p. ej. «Factura F001-123 · Proveedor S.A.C.»)
    a = valor(conn, "SELECT asiento_proyectar(CAST(:e AS uuid), (SELECT datos ->> 'glosa' FROM evento WHERE id = CAST(:e AS uuid)))::text", e=evento_id)
    if a is not None:
        valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'contabilidad')", e=evento_id)
    return {'asiento_id': a}
