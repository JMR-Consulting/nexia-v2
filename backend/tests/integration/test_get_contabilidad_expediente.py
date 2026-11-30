import uuid

from tests.integration.utils import expedientes as x
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_detalle_del_expediente_con_sus_archivos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    x.adjuntar(cliente, t, c['id'], 'orden_compra', numero='OC-4501', fecha='2026-11-02', descripcion='OC firmada por logística')
    s, registrado = ejecutar(url_admin_bd, 'SELECT id::text, registrado::text FROM ctb_sustento WHERE documento_id = %s', (c['id'],))[0]
    r = cliente.get(f"/api/contabilidad/expedientes/{c['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'id': c['id'], 'lado': 'compra', 'tipo': '01', 'comprobante': 'F001-123', 'ruc': '20131312955', 'tercero': 'Proveedor S.A.C.',
                                               'fecha': '2026-11-10', 'periodo': '2026-11', 'moneda': 'PEN', 'total': '1180.00', 'estado': 'confirmado',
                                               'sustentos': 1, 'faltantes': ['guia_remitente', 'constancia_pago'],
                                               'archivos': [{'id': s, 'clase': 'orden_compra', 'numero': 'OC-4501', 'fecha': '2026-11-02',
                                                             'descripcion': 'OC firmada por logística', 'nombre': 'oc.pdf', 'mime': 'application/pdf',
                                                             'bytes': len(x.PDF), 'sha256': '5a838678058f6de375e8635b5f2fea47a4e5f07cb1a882a44b10f39abc6f34ff',
                                                             'registrado': registrado, 'usuario': 'Administrador', 'en_otros': 0}]})


def test_comprobante_de_otra_empresa_o_inexistente_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    c = x.compra(cliente, url_admin_bd, otra, token(cliente, otra['admin']))
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for i in (c['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/contabilidad/expedientes/{i}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante inexistente'})
    r = cliente.get("/api/contabilidad/expedientes/1' OR '1'='1", headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert cliente.get(f"/api/contabilidad/expedientes/{c['id']}").status_code == 401
