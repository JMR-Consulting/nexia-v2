"""Confección como suscriptor de eventos (D-013): lo que la planilla mensual no pudo retener al trabajador a destajo se le
descuenta en la siguiente planilla de destajo (D-130), por su DNI; y la factura de un servicio que Compras carga a una orden
de servicio queda para controlarla contra las prendas que devolvió el taller (D-135); y lo que Comercial pide producir de un pedido
llega como requerimiento (D-147). Sin leer tablas de otros módulos."""
import json

from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('confeccion')
def consumir(conn: Connection, evento_id: str, tipo: str) -> dict:
    e = fila(conn, """SELECT datos -> 'retener' AS retener, datos -> 'costos' AS costos, datos -> 'cartera' AS cartera, documento_id::text AS documento,
                             datos ->> 'glosa' AS glosa, (SELECT fecha_operativa::text FROM documento WHERE id = evento.documento_id) AS fecha
                      FROM evento WHERE id = CAST(:e AS uuid)""", e=evento_id)
    faltan = []
    for x in e['retener'] or []:
        o = valor(conn, "SELECT id::text FROM conf_operario WHERE dni = :d AND pago = 'destajo'", d=x['dni'])
        if o is None:
            faltan.append(x['dni'])
            continue
        valor(conn, """INSERT INTO conf_ajuste (empresa_id, operario_id, tipo, motivo, fecha, importe, detalle)
                       VALUES (app_empresa_id(), CAST(:o AS uuid), 'descuento', 'planilla', CAST(:f AS date) + 1, CAST(:i AS numeric), :g) RETURNING id""",
              o=o, f=e['fecha'], i=x['importe'], g=f"Retenciones no cubiertas · {e['glosa']}"[:200])
    servicios = 0
    if tipo.startswith('compras.') and e['cartera'] and e['cartera'].get('signo') == 1:
        for c in e['costos'] or []:
            orden = valor(conn, 'SELECT documento_id::text FROM conf_orden WHERE objeto_costo_id = CAST(:o AS uuid)', o=c['objeto_id'])
            if orden is None or c['componente'] != 'servicio':
                continue
            valor(conn, """INSERT INTO conf_servicio_factura (empresa_id, documento_id, linea, orden_id, tercero_id, comprobante, fecha, cantidad, importe)
                           VALUES (app_empresa_id(), CAST(:d AS uuid), :l, CAST(:o AS uuid), CAST(:t AS uuid), :c, CAST(:f AS date), CAST(:q AS numeric),
                                   CAST(:i AS numeric)) ON CONFLICT DO NOTHING RETURNING 1""",
                  d=e['documento'], l=c['linea'], o=orden, t=e['cartera']['tercero_id'], c=e['cartera']['comprobante'], f=e['cartera']['fecha'],
                  q=c.get('cantidad', '0'), i=c['importe'])
            servicios += 1
    requerimiento = None
    if tipo == 'comercial.produccion':                                    # D-147: lo que Comercial pide producir, por estilo del pedido
        x = fila(conn, "SELECT datos -> 'produccion' AS p FROM evento WHERE id = CAST(:e AS uuid)", e=evento_id)['p']
        requerimiento = valor(conn, """INSERT INTO conf_requerimiento (empresa_id, evento_id, pedido_id, pedido, po, cliente_id, estilo, descripcion, destino,
                                                                    tercero_id, servicio, precio_servicio, entrega, lineas)
                                       VALUES (app_empresa_id(), CAST(:e AS uuid), CAST(:pedido_id AS uuid), :pedido, :po, CAST(:cliente_id AS uuid), :estilo,
                                               :descripcion, :destino, CAST(:tercero_id AS uuid), :servicio, CAST(:precio_servicio AS numeric),
                                               CAST(:entrega AS date), CAST(:lineas AS jsonb))
                                       ON CONFLICT DO NOTHING RETURNING id::text""",
                              e=evento_id, **{**{k: x.get(k) for k in ('pedido_id', 'pedido', 'po', 'cliente_id', 'estilo', 'descripcion', 'destino', 'tercero_id',
                                                                          'servicio', 'precio_servicio', 'entrega')}, 'lineas': json.dumps(x['lineas'])})
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'confeccion')", e=evento_id)
    return {'sin_operario': faltan, 'servicios': servicios, 'requerimiento': requerimiento}
