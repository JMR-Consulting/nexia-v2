"""GET /{ruta}: la interfaz web se sirve solo desde su carpeta (D-228, hallado en la revisión de seguridad del 18/12)."""
from tests.integration.utils.interfaz import cliente_con_interfaz


def _carpetas(tmp_path):
    dist = tmp_path / 'dist'
    (dist / 'assets').mkdir(parents=True)
    (dist / 'index.html').write_text('<!doctype html><title>NEX.IA</title>')
    (dist / 'favicon.svg').write_text('<svg/>')
    (tmp_path / 'secreto.txt').write_text('NEXIA_CLAVE_CIFRADO=no-debe-salir')
    return dist


def test_sirve_un_archivo_de_la_carpeta_y_la_pagina_en_las_demas_rutas(tmp_path):
    c = cliente_con_interfaz(str(_carpetas(tmp_path)))
    r = c.get('/favicon.svg')
    assert r.status_code == 200
    assert r.text == '<svg/>'
    r = c.get('/contabilidad/diario')
    assert r.status_code == 200
    assert r.text == '<!doctype html><title>NEX.IA</title>'


def test_una_ruta_absoluta_no_lee_archivos_del_servidor(tmp_path):
    dist = _carpetas(tmp_path)
    c = cliente_con_interfaz(str(dist))
    r = c.get('http://testserver/' + str(tmp_path / 'secreto.txt'))
    assert r.status_code == 200
    assert r.text == '<!doctype html><title>NEX.IA</title>'
    r = c.get('http://testserver//etc/passwd')
    assert r.status_code == 200
    assert r.text == '<!doctype html><title>NEX.IA</title>'


def test_subir_de_carpeta_no_sale_de_la_interfaz(tmp_path):
    c = cliente_con_interfaz(str(_carpetas(tmp_path)))
    for ruta in ('/..%2fsecreto.txt', '/%2e%2e/secreto.txt', '/%2e%2e%2fsecreto.txt'):
        r = c.get('http://testserver' + ruta)
        assert r.status_code == 200, ruta
        assert r.text == '<!doctype html><title>NEX.IA</title>', ruta
    r = c.get('http://testserver/assets/..%2f..%2fsecreto.txt')
    assert r.status_code == 404
    assert r.json() == {'detail': 'Not Found'}


def test_una_ruta_de_la_api_inexistente_responde_404_y_no_la_pagina(tmp_path):
    c = cliente_con_interfaz(str(_carpetas(tmp_path)))
    r = c.get('/api/no-existe')
    assert r.status_code == 404
    assert r.json() == {'codigo': 'RUTA', 'mensaje': 'ruta inexistente'}
