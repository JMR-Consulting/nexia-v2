from tests.integration.utils import ordenes_compra as oc
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

URL = '/api/compras/ordenes'


def test_lista_las_pendientes_por_defecto_y_todas_a_pedido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = oc.emitir(cliente, t, m)
    oc.recibir(cliente, t, a['id'], cantidad='60')
    b = oc.emitir(cliente, t, m, fecha='2026-11-03')
    cliente.post(f"{URL}/{b['id']}/anulacion", headers=cabecera(t), json={'motivo': 'Pedido duplicado'})
    r = cliente.get(URL, headers=cabecera(t))
    assert r.status_code == 200
    assert r.json() == [{'id': a['id'], 'numero': 'OCP-000001', 'fecha': '2026-11-02', 'moneda': 'PEN', 'estado_documento': 'confirmado', 'proveedor_id': m['proveedor'],
                         'proveedor_documento': '20131312955', 'proveedor': 'Proveedor S.A.C.', 'entrega': '2026-11-10', 'condicion_pago': 'Crédito 30 días',
                         'almacen': 'PRINCIPAL', 'observacion': 'Pedido de campaña escolar', 'cierre': None, 'motivo_cierre': None, 'valor': '2950.00',
                         'estado': 'en_curso', 'recibido': '1530.00'}]
    r = cliente.get(URL, headers=cabecera(t), params={'estado': 'todas'})
    assert [(x['numero'], x['estado']) for x in r.json()] == [('OCP-000002', 'anulada'), ('OCP-000001', 'en_curso')]


def test_filtra_por_proveedor_y_no_muestra_las_de_otra_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = oc.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    oc.emitir(cliente, t, m)
    otro = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor) VALUES (%s,'6','20999990011','Otro S.A.C.',true) RETURNING id::text", (e['id'],))[0][0]
    assert cliente.get(URL, headers=cabecera(t), params={'proveedor_id': otro}).json() == []
    assert len(cliente.get(URL, headers=cabecera(t), params={'proveedor_id': m['proveedor']}).json()) == 1
    otra = empresa(url_admin_bd)
    oc.maestros(url_admin_bd, otra)
    assert cliente.get(URL, headers=cabecera(token(cliente, otra['admin']))).json() == []


def test_datos_invalidos_y_sesion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(URL, headers=cabecera(t), params={'estado': 'otras'}).status_code == 422
    assert cliente.get(URL, headers=cabecera(t), params={'proveedor_id': 'x'}).status_code == 422
    assert cliente.get(URL).status_code == 401
