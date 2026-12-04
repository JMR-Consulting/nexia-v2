import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.archivos import texto_pdf
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_pdf_de_la_orden_para_el_taller_con_tallas_clausulas_y_descuentos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_tallas(cliente, t, o)
    manufactura.con_descuentos_taller(cliente, t)
    cliente.put('/api/manufactura/clausulas-taller', json={'clausulas': ['La guía y la factura deben indicar el número de la orden de servicio.']}, headers=cabecera(t))
    s = manufactura.orden_servicio(cliente, t, o)
    r = cliente.get(f"/api/manufactura/ordenes-servicio/{s['id']}/pdf", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (200, 'application/pdf', 'inline; filename="orden_servicio_OST-1.pdf"')
    texto = texto_pdf(r.content)
    esperados = ('Orden de servicio OST-1', e['razon_social'], 'Taller: Confecciones Norte S.A.C. (RUC 20512345671)', 'Etapa: Costura · OP OPR-1 · pedido PO-4501',
                 'Valor venta US$ 1,340.00', 'IGV 18 % US$ 241.20', 'Total US$ 1,581.20', 'NAVY M 400',
                 '1. La guía y la factura deben indicar el número de la orden de servicio.', 'Prendas faltantes: se descuentan al precio FOB de US$ 8.50 por prenda',
                 'Manchas leves: US$ 0.05 por prenda', 'Manchas de aceite o grasa: US$ 0.08 por prenda', 'Prendas falladas: se descuentan al precio FOB de US$ 8.50 por prenda (se cobra lo que pase el 1 %', 'Conformidad del taller')
    assert [x for x in esperados if x not in texto] == []


def test_inexistente_404_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    r = cliente.get(f'/api/manufactura/ordenes-servicio/{uuid.uuid4()}/pdf', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    sin = empresa(url_admin_bd)
    r = cliente.get(f'/api/manufactura/ordenes-servicio/{uuid.uuid4()}/pdf', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    r = cliente.get(f'/api/manufactura/ordenes-servicio/{uuid.uuid4()}/pdf')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
