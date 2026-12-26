"""POST /api/cobranza-cuotas/cargos/generacion: carga las cuotas del mes y las del día a los asociados activos, sin repetir (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/cobranza-cuotas/cargos/generacion'


def test_genera_mensuales_y_diarias_en_sus_dias_sin_repetir(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    cbc.junta(cliente, t)
    cliente.post('/api/cobranza-cuotas/cuotas', headers=cabecera(t), json={'nombre': 'Cuota diaria', 'importe': '15.00', 'periodicidad': 'diaria', 'dias': [1, 2, 3, 4, 5, 6]})
    inactivo = cliente.post('/api/cobranza-cuotas/asociados', headers=cabecera(t), json={'codigo': 'A-03', 'nombre': 'Puesto cerrado'}).json()['id']
    cliente.put(f'/api/cobranza-cuotas/asociados/{inactivo}', headers=cabecera(t), json={'codigo': 'A-03', 'nombre': 'Puesto cerrado', 'activo': False})
    # sábado 19/12: cuota diaria sí; domingo 20/12: no
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-19'})
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-12-19', 'mensuales': 4, 'diarias': 2})
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20'})
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-12-20', 'mensuales': 0, 'diarias': 0})
    assert ejecutar(url_admin_bd, """SELECT c.nombre, g.fecha::text, count(*) FROM cbc_cargo g JOIN cbc_cuota c ON c.id = g.cuota_id
                                     WHERE g.empresa_id = %s GROUP BY 1, 2 ORDER BY 1""", (e['id'],)) == [
        ('Cuota diaria', '2026-12-19', 2), ('Mantenimiento', '2026-12-01', 2), ('Vigilancia', '2026-12-01', 2)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cbc_cargo WHERE asociado_id = %s', (inactivo,)) == [(0,)]


def test_datos_invalidos_fecha_futura_permisos_y_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    for cuerpo in ({}, {'fecha': '19-12-2026'}, {'fecha': '2026-12-19', 'extra': 1}):
        assert cliente.post(URL, headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2099-01-01'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser posterior a hoy'})
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'fecha': '2026-12-19'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json={'fecha': '2026-12-19'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.post(URL, json={'fecha': '2026-12-19'}).status_code == 401
