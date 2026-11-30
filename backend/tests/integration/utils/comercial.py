"""Utilidad: empresa con el módulo Comercial y exportación activo, su cliente del exterior y un pedido en negociación (no son lo que se prueba)."""
from tests.integration.utils.datos import cabecera, ejecutar

LINEAS = [{'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'M', 'cantidad': 1200, 'precio': '6.5000'},
          {'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'L', 'cantidad': 800, 'precio': '6.5000'}]
PEDIDO = {'ruc_cliente': '20100047218', 'po_numero': 'PO-4501', 'po_fecha': '2026-11-02', 'incoterm': 'FOB', 'puerto': 'Callao', 'moneda': 'USD',
          'embarque': '2027-01-15', 'condiciones': 'Pago a 60 días de la fecha de embarque; tolerancia de cantidad 3%', 'lineas': LINEAS}


def activar(url: str, e: dict) -> None:
    ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'comercial', 'comercial', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'],))


def cliente(url: str, e: dict, ruc: str = '20100047218', nombre: str = 'Importadora del Norte S.A.C.') -> str:
    return ejecutar(url, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6',%s,%s,true) RETURNING id::text",
                    (e['id'], ruc, nombre))[0][0]


def pedido(cliente_http, t: str, **cambios) -> dict:
    r = cliente_http.post('/api/comercial/pedidos', json={**PEDIDO, **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()
