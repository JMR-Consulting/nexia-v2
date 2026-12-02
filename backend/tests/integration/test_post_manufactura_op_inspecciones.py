import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _inspeccionar(cliente, t, x, **d):
    return cliente.post(f"/api/manufactura/ops/{x['id']}/inspecciones", json={'fecha': '2026-12-03', 'etapa': 'COSTURA', 'inspector': 'Q-01', 'revisadas': 200,
                        'resultado': 'observado', **d}, headers=cabecera(t))


def test_registra_la_inspeccion_y_saca_segundas_y_merma_del_proceso_de_la_etapa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    manufactura.con_defectos(cliente, t)
    x = manufactura.op(cliente, t, m)
    for etapa, entra, sale in (('CORTE', '1000', '1000'), ('COSTURA', '1000', '0')):
        cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-12-02', 'etapa': etapa, 'entra': entra, 'sale': sale}, headers=cabecera(t))
    r = _inspeccionar(cliente, t, x, etapa='costura', inspector='q-01', observacion='Lote de la línea 2',
                      defectos=[{'defecto': 'cos', 'cantidad': 12, 'destino': 'reproceso'}, {'defecto': 'MAN', 'cantidad': 5, 'destino': 'segunda'},
                                {'defecto': 'MED', 'cantidad': 2, 'destino': 'merma'}])
    y = r.json()
    assert (r.status_code, y) == (201, {
        'inspecciones': [{'id': y['inspecciones'][0]['id'], 'fecha': '2026-12-03', 'op': 'OPR-1', 'etapa': 'COSTURA', 'inspector': 'Q-01', 'revisadas': 200, 'resultado': 'observado',
                          'observacion': 'Lote de la línea 2', 'defectuosas': 19,
                          'defectos': [{'defecto': 'COS', 'cantidad': 12, 'destino': 'reproceso'}, {'defecto': 'MAN', 'cantidad': 5, 'destino': 'segunda'},
                                       {'defecto': 'MED', 'cantidad': 2, 'destino': 'merma'}]}],
        'por_etapa': [{'etapa': 'COSTURA', 'inspecciones': 1, 'revisadas': 200, 'defectuosas': 19, 'defecto_pct': '9.50', 'reprocesos': 12, 'segundas': 5, 'mermas': 2,
                       'rechazadas': 0}],
        'por_defecto': [{'defecto': 'COS', 'nombre': 'Costura abierta', 'cantidad': 12}, {'defecto': 'MAN', 'nombre': 'Mancha', 'cantidad': 5},
                        {'defecto': 'MED', 'nombre': 'Fuera de medida', 'cantidad': 2}]})
    # Persistencia: un parte de avance ligado a la inspección saca 5 segundas y 2 de merma de Costura; el reproceso sigue en proceso
    costura = next(r for r in cliente.get(f"/api/manufactura/ops/{x['id']}", headers=cabecera(t)).json()['ruta'] if r['etapa'] == 'COSTURA')
    assert (costura['segunda'], costura['merma'], costura['en_proceso']) == ('5.000', '2.000', '993.000')
    assert ejecutar(url_admin_bd, 'SELECT segunda::text, merma::text, observacion FROM mfg_avance WHERE op_id = %s AND inspeccion_id IS NOT NULL', (x['id'],)) == [
        ('5.000', '2.000', 'Calidad: inspección de Q-01')]
    r = _inspeccionar(cliente, t, x, resultado='aprobado', revisadas=50)
    assert (r.status_code, r.json()['inspecciones'][-1]['defectuosas'], r.json()['por_etapa'][0]['inspecciones']) == (201, 0, 2)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_avance WHERE op_id = %s AND inspeccion_id IS NOT NULL', (x['id'],)) == [(1,)]


def test_no_saca_mas_de_lo_que_esta_en_proceso_ni_usa_defectos_inactivos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    manufactura.con_defectos(cliente, t)
    cliente.put('/api/manufactura/defectos', json={'defectos': [{'codigo': 'MED', 'nombre': 'Fuera de medida', 'activo': False}]}, headers=cabecera(t))
    x = manufactura.op(cliente, t, m)
    r = _inspeccionar(cliente, t, x, defectos=[{'defecto': 'MAN', 'cantidad': 1, 'destino': 'segunda'}])
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'en Costura hay 0 en proceso y la inspección saca 1 como segunda o merma'})
    r = _inspeccionar(cliente, t, x, defectos=[{'defecto': 'MED', 'cantidad': 1, 'destino': 'reproceso'}, {'defecto': 'XYZ', 'cantidad': 1, 'destino': 'reproceso'}])
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'defecto inexistente o inactivo: MED, XYZ'})
    r = _inspeccionar(cliente, t, x, etapa='BORDADO', resultado='aprobado')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la etapa BORDADO no está en la ruta de la OP OPR-1'})
    r = _inspeccionar(cliente, t, x, resultado='aprobado', fecha='2026-11-30')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la inspección no puede ser anterior a la OP'})
    for cuerpo in ({'revisadas': 0, 'resultado': 'aprobado'}, {'resultado': 'observado'}, {'resultado': 'regular'},
                   {'revisadas': 5, 'defectos': [{'defecto': 'MAN', 'cantidad': 6, 'destino': 'reproceso'}]},
                   {'defectos': [{'defecto': 'MAN', 'cantidad': 1, 'destino': 'reproceso'}, {'defecto': 'man', 'cantidad': 1, 'destino': 'reproceso'}]},
                   {'defectos': [{'defecto': 'MAN', 'cantidad': 1, 'destino': 'tienda'}]}, {'resultado': 'aprobado', 'inspector': 'Juan Pérez'},
                   {'resultado': 'aprobado', 'observacion': '<'}, {'resultado': 'aprobado', 'etapa': "C'--"}, {'resultado': 'aprobado', 'extra': 1}):
        assert (_inspeccionar(cliente, t, x, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    cliente.post(f"/api/manufactura/ops/{x['id']}/anulacion", json={'motivo': 'El cliente canceló el pedido'}, headers=cabecera(t))
    r = _inspeccionar(cliente, t, x, resultado='aprobado')
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-1 está anulada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_inspeccion WHERE op_id = %s', (x['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = _inspeccionar(cliente, token(cliente, otra['admin']), {'id': i}, resultado='aprobado')
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert _inspeccionar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), x, resultado='aprobado').status_code == 403
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/inspecciones", json={'fecha': '2026-12-03', 'etapa': 'COSTURA', 'inspector': 'Q-01', 'revisadas': 1,
                        'resultado': 'aprobado'}).status_code == 401


def test_sin_el_submodulo_calidad_403(cliente, url_admin_bd):
    # D-168: Calidad se contrata y se desmonta por separado
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    manufactura.sin_submodulo(url_admin_bd, e, 'calidad')
    r = _inspeccionar(cliente, t, x, resultado='aprobado')
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura · Calidad'})
    for ruta in ('/api/manufactura/defectos', '/api/manufactura/calidad?desde=2026-12-01&hasta=2026-12-02'):
        assert (cliente.get(ruta, headers=cabecera(t)).status_code, ruta) == (403, ruta)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_inspeccion WHERE op_id = %s', (x['id'],)) == [(0,)]
