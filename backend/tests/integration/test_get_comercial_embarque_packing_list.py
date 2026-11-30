import io
import uuid

from pypdf import PdfReader

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_pdf_del_packing_list_con_cajas_pesos_volumen_y_valor_fob(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    r = cliente.get(f"/api/comercial/embarques/{x['id']}/packing-list", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition'], r.headers['x-content-type-options']) == (
        200, 'application/pdf', "attachment; filename*=UTF-8''Packing%20list%20EMB-1.pdf", 'nosniff')
    texto = PdfReader(io.BytesIO(r.content)).pages[0].extract_text()
    for dato in ('PACKING LIST', 'Embarque EMB-1', 'PO PO-4501', 'MSCU1234567', 'DAM: por numerar', '1-12', '13-32', '166.400 kg', '185.600 kg', '2.304 m3', '3,360.00'):
        assert dato in texto, dato


def test_otra_empresa_404_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    x = comercial.embarque(cliente, url_admin_bd, e, token(cliente, e['admin']))
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/comercial/embarques/{i}/packing-list', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'embarque inexistente'})
    assert cliente.get(f"/api/comercial/embarques/{x['id']}/packing-list").status_code == 401
