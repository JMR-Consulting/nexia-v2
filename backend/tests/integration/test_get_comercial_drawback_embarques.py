from datetime import date

from app.comun import calendario
from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/comercial/drawback/embarques'


def test_embarques_con_su_plazo_de_180_dias_habiles_y_su_estado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    # 180 días hábiles desde el 21/11/2026, sin sábados, domingos ni feriados nacionales: 17/08/2027
    quedan = calendario.habiles_entre(date.today(), date(2027, 8, 17))
    fila = {'id': x['id'], 'registro': 'EMB-1', 'estado': 'embarcado', 'dam': '118-2026-40-012345', 'dam_embarque': '2026-11-21', 'moneda': 'USD',
            'cliente': 'Importadora del Norte S.A.C.', 'solicitud': None, 'limite': '2027-08-17', 'dias_habiles': quedan, 'estado_drawback': 'por_solicitar'}
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [fila])
    assert cliente.get(URL, params={'estado': 'solicitado'}, headers=cabecera(t)).json() == []
    comercial.drawback(cliente, t, x['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    r = cliente.get(URL, params={'estado': 'solicitado'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{**fila, 'solicitud': '118-2026-13-000123', 'dias_habiles': None, 'estado_drawback': 'solicitado'}])


def test_embarque_sin_dam_no_aparece_y_filtro_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    comercial.embarque(cliente, url_admin_bd, e, t)
    assert cliente.get(URL, headers=cabecera(t)).json() == []
    r = cliente.get(URL, params={'estado': 'perdido'}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert cliente.get(URL).status_code == 401
