import json
import logging

from tests.integration.utils.datos import cabecera, empresa


class _Lista(logging.Handler):
    def __init__(self):
        super().__init__(); self.lineas = []

    def emit(self, r):
        self.lineas.append(self.format(r))


def _capturar():
    from app.comun.registro import _Json
    h = _Lista(); h.setFormatter(_Json())
    logging.getLogger('nexia.acceso').addHandler(h)
    return h


def test_responde_ok_con_cabeceras_de_seguridad_e_id_de_peticion(cliente):
    h = _capturar()
    r = cliente.get('/api/salud')
    logging.getLogger('nexia.acceso').removeHandler(h)
    assert (r.status_code, r.json()['estado']) == (200, 'ok')
    assert (r.headers['x-content-type-options'], r.headers['x-frame-options'], r.headers['cache-control'], len(r.headers['x-peticion-id'])) == ('nosniff', 'DENY', 'no-store', 12)
    assert "frame-ancestors 'none'" in r.headers['content-security-policy']
    linea = json.loads(h.lineas[-1])
    assert ({k: linea[k] for k in ('peticion', 'metodo', 'ruta', 'estado')}, sorted(linea)) == (
        {'peticion': r.headers['x-peticion-id'], 'metodo': 'GET', 'ruta': '/api/salud', 'estado': 200},
        ['estado', 'fecha', 'ip', 'metodo', 'ms', 'nivel', 'peticion', 'registro', 'ruta'])


def test_el_registro_no_guarda_token_ni_parametros(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/auth/login', json={'correo': e['admin'], 'clave': e['clave']})
    t = r.json()['token']
    h = _capturar()
    cliente.get('/api/salud', params={'correo': e['admin']}, headers=cabecera(t))
    logging.getLogger('nexia.acceso').removeHandler(h)
    assert [x for x in (t, e['admin'], e['clave']) if x in h.lineas[-1]] == []
