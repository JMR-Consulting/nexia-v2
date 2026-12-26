"""PUT /api/cobranza-cuotas/cuotas/{id}: cambia el importe para lo que se genere después, o desactiva la cuota (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/cobranza-cuotas/cuotas/{}'


def test_nuevo_importe_rige_para_lo_que_se_genere_despues(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    cbc.generar(cliente, t, '2026-11-05')
    r = cliente.put(URL.format(ids['mantenimiento']), headers=cabecera(t), json={'nombre': 'Mantenimiento', 'importe': '45.00', 'activo': True})
    assert (r.status_code, r.json()) == (200, {'id': ids['mantenimiento'], 'nombre': 'Mantenimiento', 'importe': '45.00', 'periodicidad': 'mensual', 'dias': None, 'activo': True})
    cliente.put(URL.format(ids['vigilancia']), headers=cabecera(t), json={'nombre': 'Vigilancia', 'importe': '15.00', 'activo': False})
    cbc.generar(cliente, t, '2026-12-05')
    assert ejecutar(url_admin_bd, """SELECT c.nombre, g.fecha::text, g.importe::text FROM cbc_cargo g JOIN cbc_cuota c ON c.id = g.cuota_id
                                     WHERE g.asociado_id = %s ORDER BY 2, 1""", (ids['a01'],)) == [
        ('Mantenimiento', '2026-11-01', '40.00'), ('Vigilancia', '2026-11-01', '15.00'), ('Mantenimiento', '2026-12-01', '45.00')]
    r = cliente.put(URL.format(ids['mantenimiento']), headers=cabecera(t), json={'nombre': 'vigilancia', 'importe': '1.00', 'activo': True})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe la cuota vigilancia'})


def test_de_otra_empresa_404_datos_invalidos_y_permisos(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    cuerpo = {'nombre': 'Mantenimiento', 'importe': '50.00', 'activo': True}
    r = cliente.put(URL.format(ids['mantenimiento']), headers=cabecera(token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])), json=cuerpo)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cuota inexistente'})
    for cambio in ({'importe': '0'}, {'periodicidad': 'diaria'}, {'activo': 'si'}):
        assert cliente.put(URL.format(ids['mantenimiento']), headers=cabecera(t), json={**cuerpo, **cambio}).status_code == 422, cambio
    r = cliente.put(URL.format(ids['mantenimiento']), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(URL.format(ids['mantenimiento']), json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT importe::text FROM cbc_cuota WHERE id = %s', (ids['mantenimiento'],)) == [('40.00',)]
