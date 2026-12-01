"""Textil como suscriptor de eventos (D-013, D-154): la factura de un servicio que Compras carga a una partida (tejido, teñido o lavado)
queda para controlarla contra los kilos que el taller recibió y el precio pactado. Sin leer tablas de otros módulos."""
from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir
from app.textil import repositorio as repo


@suscribir('textil')
def consumir(conn: Connection, evento_id: str, tipo: str) -> dict:
    e = fila(conn, """SELECT datos -> 'costos' AS costos, datos -> 'cartera' AS cartera, documento_id::text AS documento FROM evento WHERE id = CAST(:e AS uuid)""",
             e=evento_id)
    servicios = 0
    if tipo.startswith('compras.') and e['cartera'] and e['cartera'].get('signo') == 1:
        for c in e['costos'] or []:
            if c['componente'] != 'servicio':
                continue
            servicios += repo.factura_servicio(conn, {'d': e['documento'], 'l': c['linea'], 'o': c['objeto_id'], 't': e['cartera']['tercero_id'],
                                                      'c': e['cartera']['comprobante'], 'f': e['cartera']['fecha'], 'q': c.get('cantidad', '0'), 'i': c['importe']})
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'textil')", e=evento_id)
    return {'servicios': servicios}
