from datetime import date

from app.comun.calendario import habil
from tests.integration.utils.datos import cabecera, empresa, token


def test_cronograma_2026_de_sunat_por_ultimo_digito_del_ruc(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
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


def test_cronograma_2027_por_la_regla_de_dias_habiles_de_la_rs_281_2022(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    r = cliente.get('/api/estudio/cronograma', params={'anio': 2027}, headers=cabecera(t))
    x = r.json()
    grupos = ('0', '1', '2-3', '4-5', '6-7', '8-9', 'buc')
    # Anexo I: del 11.° al 17.° día hábil del mes siguiente; agosto salta los feriados del 6 y del 30
    assert (r.status_code, len(x), x[:7], x[42:49], x[-1]) == (200, 84,
        [{'periodo': '2027-01', 'grupo': g, 'vence': f'2027-02-{d}'} for g, d in zip(grupos, (15, 16, 17, 18, 19, 22, 23))],
        [{'periodo': '2027-07', 'grupo': g, 'vence': f'2027-08-{d}'} for g, d in zip(grupos, (17, 18, 19, 20, 23, 24, 25))],
        {'periodo': '2027-12', 'grupo': 'buc', 'vence': '2028-01-25'})
    assert all(habil(date.fromisoformat(v['vence'])) for v in x)
    # Anexo II: del 10.° al 16.° día hábil
    r = cliente.get('/api/estudio/cronograma', params={'anio': 2027, 'anexo': 'II'}, headers=cabecera(t))
    y = r.json()
    assert (r.status_code, len(y), y[:7]) == (200, 84, [{'periodo': '2027-01', 'grupo': g, 'vence': f'2027-02-{d}'} for g, d in zip(grupos, (12, 15, 16, 17, 18, 19, 22))])
    assert all(habil(date.fromisoformat(v['vence'])) for v in y)
    assert all(a['vence'] < b['vence'] for a, b in zip(y, x))


def test_sin_modulo_403_anio_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.get('/api/estudio/cronograma', params={'anio': 2026}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Estudio contable'})
    f = empresa(url_admin_bd, es_estudio=True)
    for anio in ('x', '1999', "2026' OR '1'='1"):
        assert cliente.get('/api/estudio/cronograma', params={'anio': anio}, headers=cabecera(token(cliente, f['admin']))).status_code == 422
    assert cliente.get('/api/estudio/cronograma', params={'anio': 2026}).status_code == 401
