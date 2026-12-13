from datetime import date

from tests.integration.utils.datos import cabecera, empresa, token


def test_cronograma_2026_de_sunat_por_ultimo_digito_del_ruc(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/estudio/cronograma', params={'anio': 2026}, headers=cabecera(token(cliente, e['admin'])))
    x = r.json()
    # 12 periodos × 7 grupos (0, 1, 2-3, 4-5, 6-7, 8-9 y buenos contribuyentes)
    assert (r.status_code, len(x), x[:7], x[-1]) == (200, 84, [
        {'periodo': '2026-01', 'grupo': g, 'vence': f'2026-02-{d}'} for g, d in zip(('0', '1', '2-3', '4-5', '6-7', '8-9', 'buc'), (16, 17, 18, 19, 20, 23, 24))],
        {'periodo': '2026-12', 'grupo': 'buc', 'vence': '2027-01-26'})
    # cada vencimiento cae en día de semana, en el mes siguiente al periodo, y el orden de los grupos no retrocede
    assert all(date.fromisoformat(v['vence']).weekday() < 5 for v in x)
    assert all(v['vence'][:7] == (f"{int(v['periodo'][:4]) + 1}-01" if v['periodo'][5:] == '12' else f"{v['periodo'][:5]}{int(v['periodo'][5:]) + 1:02d}") for v in x)
    assert all(x[i]['vence'] < x[i + 1]['vence'] for i in range(84 - 1) if x[i]['periodo'] == x[i + 1]['periodo'])
    assert cliente.get('/api/estudio/cronograma', params={'anio': 2031}, headers=cabecera(token(cliente, e['admin']))).json() == []
    # Anexo II: fecha máxima de atraso de los registros electrónicos (RVIE y RCE), unos días antes que el Anexo I
    r = cliente.get('/api/estudio/cronograma', params={'anio': 2026, 'anexo': 'II'}, headers=cabecera(token(cliente, e['admin'])))
    y = r.json()
    assert (r.status_code, len(y), y[:7], y[-1]) == (200, 84, [
        {'periodo': '2026-01', 'grupo': g, 'vence': f'2026-02-{d}'} for g, d in zip(('0', '1', '2-3', '4-5', '6-7', '8-9', 'buc'), (13, 16, 17, 18, 19, 20, 23))],
        {'periodo': '2026-12', 'grupo': 'buc', 'vence': '2027-01-25'})
    assert all(date.fromisoformat(v['vence']).weekday() < 5 for v in y)
    assert all(a['vence'] <= b['vence'] for a, b in zip(y, x))
    assert cliente.get('/api/estudio/cronograma', params={'anio': 2026, 'anexo': 'III'}, headers=cabecera(token(cliente, e['admin']))).status_code == 422


def test_sin_modulo_403_anio_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.get('/api/estudio/cronograma', params={'anio': 2026}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Estudio contable'})
    f = empresa(url_admin_bd)
    for anio in ('x', '1999', "2026' OR '1'='1"):
        assert cliente.get('/api/estudio/cronograma', params={'anio': anio}, headers=cabecera(token(cliente, f['admin']))).status_code == 422
    assert cliente.get('/api/estudio/cronograma', params={'anio': 2026}).status_code == 401
