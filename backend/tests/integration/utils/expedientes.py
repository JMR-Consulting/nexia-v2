"""Utilidad: comprobantes de compra registrados por la API de Compras y archivos de muestra para el expediente (no son lo que se prueba)."""
from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, ejecutar

PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'
XML = b'\xef\xbb\xbf<?xml version="1.0" encoding="UTF-8"?><DespatchAdvice><cbc:ID>T001-55</cbc:ID></DespatchAdvice>'
EML = (b'Return-Path: <compras@proveedor.pe>\r\nFrom: Compras <compras@proveedor.pe>\r\nTo: logistica@empresa.pe\r\nSubject: OC 4501 confirmada\r\n'
       b'Date: Mon, 2 Nov 2026 09:00:00 -0500\r\nMIME-Version: 1.0\r\n\r\nConfirmamos la OC 4501.\r\n')


def compra(cliente, url: str, e: dict, t: str, serie: str = 'F001', numero: str = '123', fecha: str = '2026-11-10', m: dict | None = None) -> dict:
    m = m or maestros(url, e)
    r = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': serie, 'numero': numero,
                                                               'fecha_emision': fecha, 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00',
                                                                                                   'centro_costo': 'ADM'}]})
    assert r.status_code == 201, r.text
    return {**r.json(), 'maestros': m}


def adjuntar(cliente, t: str, documento_id: str, clase: str, contenido: bytes = PDF, nombre: str = 'oc.pdf', **campos) -> dict:
    r = cliente.post(f'/api/contabilidad/expedientes/{documento_id}/sustentos', headers=cabecera(t), data={'clase': clase, **campos},
                     files={'archivo': (nombre, contenido, 'application/octet-stream')})
    assert r.status_code == 201, r.text
    return r.json()


def venta(cliente, url: str, e: dict, t: str, numero: str = '00000088', fecha: str = '2026-11-12') -> dict:
    rubro = ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'PTV','Prendas',false,'promedio')
                                          ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre RETURNING id)
                         INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_venta) SELECT %s, id, '702111' FROM r ON CONFLICT DO NOTHING RETURNING rubro_id""",
                     (e['id'], e['id']))
    polo = ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id)
                             SELECT %s, 'POL-' || %s, 'Polo de algodón', 'prenda', 'NIU', id FROM rubro WHERE empresa_id = %s AND codigo = 'PTV' RETURNING id::text""",
                    (e['id'], numero, e['id']))[0][0]
    cli = ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6','20100047218','Cliente S.A.C.',true)
                            ON CONFLICT (empresa_id, tipo_documento, numero_documento) DO UPDATE SET es_cliente = true RETURNING id::text""", (e['id'],))[0][0]
    del rubro
    r = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': cli, 'serie': 'F001', 'numero': numero, 'fecha_emision': fecha,
                                                              'lineas': [{'item_id': polo, 'cantidad': '100', 'base': '1000.00'}]})
    assert r.status_code == 201, r.text
    return r.json()
