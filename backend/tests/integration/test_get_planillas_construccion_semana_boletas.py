import io
import uuid

import pdfplumber

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_boletas_semanales_en_pdf_una_por_obrero(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    k1 = planillas.obrero(url_admin_bd, e, obra, '45678901', 'Juan Huamán', 'operario')
    k2 = planillas.obrero(url_admin_bd, e, obra, '45678902', 'Pedro Quispe', 'peon')
    t = token(cliente, e['admin'])
    cliente.put(f'/api/planillas/construccion/tareo/{obra}/2026-11-16', headers=cabecera(t), json={'lineas': [{'contrato_id': k1, 'dias': '6'}, {'contrato_id': k2, 'dias': '3'}]})
    s = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(t), json={'obra_id': obra, 'semana': '2026-11-16'}).json()
    r = cliente.get(f"/api/planillas/construccion/semanas/{s['id']}/boletas", headers=cabecera(t))
    with pdfplumber.open(io.BytesIO(r.content)) as pdf:
        texto = pdf.pages[0].extract_text()
        paginas = len(pdf.pages)
    # peón, 3 días: básico 188.40, dominical 31.40, BUC 56.52, movilidad 25.80; ONP 35.92 y Conafovicer 4.40; neto 261.80
    assert (r.status_code, r.headers['content-type'], paginas) == (200, 'application/pdf', 1)
    assert [texto.count('BOLETA DE PAGO DE REMUNERACIONES'), 'Juan Huamán' in texto, 'Pedro Quispe' in texto, 'Semana del 16/11/2026 al 22/11/2026 · PCC-1' in texto,
            'Peón' in texto, 'Movilidad (no remunerativa) 25.80' in texto, 'Conafovicer 4.40' in texto, 'Total ingresos 302.12' in texto,
            'NETO A PAGAR S/ 261.80' in texto] == [2, True, True, True, True, True, True, True, True]


def test_semana_de_otra_empresa_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(f'/api/planillas/construccion/semanas/{uuid.uuid4()}/boletas', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'planilla semanal inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/planillas/construccion/semanas/{uuid.uuid4()}/boletas')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
