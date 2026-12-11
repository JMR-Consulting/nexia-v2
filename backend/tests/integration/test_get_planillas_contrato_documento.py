import io
import uuid

from docx import Document

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token

CAUSA = 'Incremento coyuntural de pedidos de exportación de la campaña 2027.'


def test_arma_el_contrato_y_su_prorroga_en_word(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.perfil(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2026-11-30', causa=CAUSA)
    r = cliente.get(f'/api/planillas/contratos/{k}/documento', headers=cabecera(t))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (
        200, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'attachment; filename="contrato-41234567.docx"')
    texto = '\n'.join(p.text for p in Document(io.BytesIO(r.content)).paragraphs)
    assert e['razon_social'] in texto and 'Carla Ruiz Vega' in texto and 'Ana Torres, identificado con DNI N.° 41234567' in texto and CAUSA in texto
    cliente.post(f'/api/planillas/contratos/{k}/prorrogas', headers=cabecera(t), json={'hasta': '2027-05-31', 'causa': CAUSA})
    r = cliente.get(f'/api/planillas/contratos/{k}/documento', headers=cabecera(t), params={'prorroga': 1})
    assert (r.status_code, r.headers['content-disposition']) == (200, 'attachment; filename="prorroga-1-41234567.docx"')
    r = cliente.get(f'/api/planillas/contratos/{k}/documento', headers=cabecera(t), params={'prorroga': 2})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'el contrato no tiene la prórroga 2'})


def test_sin_perfil_no_arma_el_contrato(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    r = cliente.get(f'/api/planillas/contratos/{k}/documento', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PERFIL', 'mensaje': 'registre el domicilio y el representante legal en Configuración › Datos de la empresa para armar el contrato'})


def test_contrato_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, b)
    k = planillas.contrato(url_admin_bd, b, '41234567', 'Ana Torres')
    r = cliente.get(f'/api/planillas/contratos/{k}/documento', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'contrato inexistente'})


def test_identificador_invalido_responde_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    assert cliente.get('/api/planillas/contratos/x/documento', headers=cabecera(token(cliente, e['admin']))).status_code == 422
    r = cliente.get(f'/api/planillas/contratos/{uuid.uuid4()}/documento')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
