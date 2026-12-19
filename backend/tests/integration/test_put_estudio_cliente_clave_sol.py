import os
import uuid

from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CLAVE = {'usuario_sol': 'alfa2026', 'clave_sol': 'claveSOL-Alfa#1'}


def test_guarda_cifrada_con_la_llave_del_servidor_y_no_la_devuelve(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.')
    r = cliente.put(f"/api/estudio/clientes/{a['id']}/clave-sol", headers=cabecera(t), json=CLAVE)
    x = r.json()
    assert (r.status_code, x) == (200, {'cliente_id': a['id'], 'ruc': '20600000030', 'cliente': 'Alfa S.A.C.', 'configurada': True, 'usuario_sol': 'ALFA2026',
                                        'actualizado_en': x['actualizado_en']})
    # cifrada: el texto no aparece en la base y solo la llave del servidor la descifra
    assert ejecutar(url_admin_bd, """SELECT usuario_sol, position('claveSOL-Alfa' in encode(clave_sol, 'escape')) = 0, pgp_sym_decrypt(clave_sol, %s)
                                     FROM est_clave_sol WHERE tercero_id = %s""", (os.environ['NEXIA_CLAVE_CIFRADO'], a['id'])) == [('ALFA2026', True, 'claveSOL-Alfa#1')]
    r = cliente.put(f"/api/estudio/clientes/{a['id']}/clave-sol", headers=cabecera(t), json={**CLAVE, 'clave_sol': 'nuevaClave-2'})
    assert r.status_code == 200
    assert ejecutar(url_admin_bd, 'SELECT count(*), max(pgp_sym_decrypt(clave_sol, %s)) FROM est_clave_sol WHERE empresa_id = %s',
                    (os.environ['NEXIA_CLAVE_CIFRADO'], e['id'])) == [(1, 'nuevaClave-2')]


def test_solo_con_el_permiso_sensible_cliente_ajeno_404_datos_invalidos_422_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd, es_estudio=True), empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.')
    ajeno = estudio.cliente(cliente, token(cliente, f['admin']), estudio.RUC[1], 'Beta S.A.C.')
    url = f"/api/estudio/clientes/{a['id']}/clave-sol"
    r = cliente.put(url, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))), json=CLAVE)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    for i in (ajeno['id'], str(uuid.uuid4())):
        r = cliente.put(f'/api/estudio/clientes/{i}/clave-sol', headers=cabecera(t), json=CLAVE)
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente del estudio inexistente'})
    for cambio in ({'usuario_sol': "x'; --"}, {'clave_sol': 'abc'}, {'clave_sol': 'x' * 61}, {'ruc': estudio.RUC[0]}):
        assert cliente.put(url, headers=cabecera(t), json={**CLAVE, **cambio}).status_code == 422, cambio
    assert cliente.put(url, json=CLAVE).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_clave_sol WHERE empresa_id IN (%s, %s)', (e['id'], f['id'])) == [(0,)]
