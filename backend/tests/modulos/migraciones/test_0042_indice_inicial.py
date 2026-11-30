"""La migración 0042 arma el índice del expediente con los eventos de los comprobantes ya registrados: el mismo resultado que el
consumidor de Contabilidad da de ahí en adelante."""
import os

from tests.integration.utils import expedientes as x
from tests.integration.utils.datos import ejecutar, empresa, token

SQL = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'migrations', 'sql', '0042_expediente_tributario.sql')


def _carga_inicial() -> str:
    texto = open(SQL, encoding='utf-8').read()
    inicio = texto.index('INSERT INTO ctb_comprobante')
    return texto[inicio:texto.index(';', inicio) + 1]


def test_la_carga_inicial_reproduce_el_indice_del_consumidor(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    x.compra(cliente, url_admin_bd, e, t, numero='9', fecha='2026-10-05', m=c['maestros'])
    x.venta(cliente, url_admin_bd, e, t)
    consulta = 'SELECT documento_id, lado, tipo, comprobante, tercero_id, fecha, periodo, moneda, total FROM ctb_comprobante WHERE empresa_id = %s ORDER BY documento_id'
    esperado = ejecutar(url_admin_bd, consulta, (e['id'],))
    ejecutar(url_admin_bd, 'DELETE FROM ctb_comprobante WHERE empresa_id = %s', (e['id'],))
    ejecutar(url_admin_bd, _carga_inicial().replace('%', '%%').replace('WHERE split_part', 'WHERE e.empresa_id = %s AND split_part'), (e['id'],))
    assert (len(esperado), ejecutar(url_admin_bd, consulta, (e['id'],))) == (3, esperado)
