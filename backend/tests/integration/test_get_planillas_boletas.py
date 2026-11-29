import io
import uuid

import pdfplumber

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_boletas_en_pdf_una_por_trabajador(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for dni, nombre in (('41234567', 'Ana Torres'), ('42345678', 'Luis Quispe'), ('43456789', 'Rosa Mamani')):
        planillas.contrato(url_admin_bd, e, dni, nombre, '3000.00')
    p = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'}).json()
    r = cliente.get(f"/api/planillas/planillas/{p['id']}/boletas", headers=cabecera(t))
    with pdfplumber.open(io.BytesIO(r.content)) as pdf:
        textos = [pg.extract_text() for pg in pdf.pages]
    assert (r.status_code, r.headers['content-type'], len(textos)) == (200, 'application/pdf', 2)
    assert [textos[0].count('BOLETA DE PAGO DE REMUNERACIONES'), 'Ana Torres' in textos[0], 'Luis Quispe' in textos[0], 'Rosa Mamani' in textos[1],
            'NETO A PAGAR S/ 2,610.00' in textos[1], 'Noviembre de 2026 · PLA-1' in textos[0]] == [2, True, True, True, True, True]


def test_boleta_del_regimen_agrario_muestra_gratificacion_cts_y_beta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00', regimen='agrario')
    p = cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'}).json()
    r = cliente.get(f"/api/planillas/planillas/{p['id']}/boletas", headers=cabecera(t))
    with pdfplumber.open(io.BytesIO(r.content)) as pdf:
        texto = pdf.pages[0].extract_text()
    # gratificación 16.66 % y CTS 9.72 % de 3000 prorrateadas; BETA 30 % de la RMV de 1230
    assert (r.status_code, ['Régimen agrario' in texto, 'Gratificación (Ley 31110) 499.80' in texto, 'CTS (Ley 31110) 291.60' in texto,
                            'BETA (no remunerativa) 369.00' in texto]) == (200, [True, True, True, True])


def test_planilla_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(f'/api/planillas/planillas/{uuid.uuid4()}/boletas', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'planilla inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/planillas/planillas/{uuid.uuid4()}/boletas')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
