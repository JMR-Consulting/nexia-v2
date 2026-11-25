import uuid

from tests.integration.utils.datos import cabecera, empresa, token


def _id(cliente, t, tipo):
    return next(x['id'] for x in cliente.get('/api/contabilidad/plantillas', headers=cabecera(t)).json() if x['tipo_evento'] == tipo)


def test_detalle_con_sus_reglas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    pid = _id(cliente, t, 'contabilidad.servicio_por_pagar')
    r = cliente.get(f'/api/contabilidad/plantillas/{pid}', headers=cabecera(t))
    base = {'filtro_tipo': None, 'filtro_naturaleza': None, 'filtro_fuente': None, 'filtro_signo': None, 'filtro_entre_clases': None,
            'hecho': 'dato', 'regla_cuenta': 'fija', 'regla_importe': 'dato', 'regla_centro_costo': None, 'centro_costo_codigo': None}
    assert r.status_code == 200
    assert r.json() == {'id': pid, 'tipo_evento': 'contabilidad.servicio_por_pagar', 'version': 1, 'vigente_desde': '2000-01-01', 'publicada': True,
                        'datos': ['base', 'igv', 'total'], 'n_lineas': 3,
                        'lineas': [{**base, 'orden': 1, 'lado': 'cargo', 'cuenta_fija': '639101', 'dato': 'base', 'regla_centro_costo': 'fijo', 'centro_costo_codigo': 'ADM'},
                                   {**base, 'orden': 2, 'lado': 'cargo', 'cuenta_fija': '401111', 'dato': 'igv'},
                                   {**base, 'orden': 3, 'lado': 'abono', 'cuenta_fija': '421201', 'dato': 'total'}]}


def test_plantilla_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    pid = _id(cliente, token(cliente, a['admin']), 'contabilidad.reexpresion')
    r = cliente.get(f'/api/contabilidad/plantillas/{pid}', headers=cabecera(token(cliente, b['admin'])))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'plantilla inexistente'}


def test_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(f'/api/contabilidad/plantillas/{uuid.uuid4()}', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NO_EXISTE', 'mensaje': 'plantilla inexistente'}


def test_identificador_mal_formado_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get("/api/contabilidad/plantillas/1' OR '1'='1", headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 422
    assert r.json()['codigo'] == 'DATOS' and [d['campo'] for d in r.json()['detalle']] == ['version_id']


def test_token_invalido_responde_401(cliente):
    r = cliente.get(f'/api/contabilidad/plantillas/{uuid.uuid4()}', headers=cabecera('0' * 64))
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'sesión inválida, vencida o revocada'}
