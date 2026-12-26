import os
import sys
from datetime import date

from fastapi.testclient import TestClient

from app.comun import whatsapp
from app.main import app
from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.meta_whatsapp import MetaWhatsapp

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))
from enviar_avisos_estudio import enviar_avisos  # noqa: E402


def _estudio(url, telefono=True, whatsapp_activo=True):
    """Al 11/11/2026 el PLAME de oct. de Alfa (RUC 0, del admin) vence el 16 (3 hábiles: por vencer); su IGV ya se presentó. Beta (RUC 1, sin
    responsable) vence el 17 (4 hábiles: aún no; el 12 ya son 3). Setiembre está presentado para los dos."""
    e = empresa(url, es_estudio=True)
    c = TestClient(app)
    t = token(c, e['admin'])
    a = estudio.cliente(c, t, estudio.RUC[0], 'Alfa S.A.C.', responsable=e['admin'])
    b = estudio.cliente(c, t, estudio.RUC[1], 'Beta S.A.C.', obligaciones=['igv_renta'])
    for x, obligaciones in ((a, ('igv_renta', 'plame')), (b, ('igv_renta',))):
        for o in obligaciones:
            estudio.declarar(c, t, x['id'], o, '2026-09', '2026-10-15')
    estudio.declarar(c, t, a['id'], 'igv_renta', '2026-10', '2026-11-10')
    r = c.put('/api/estudio/avisos/configuracion', headers=cabecera(t), json={'por_correo': True, 'por_whatsapp': whatsapp_activo, 'correos_generales': ['equipo@estudio.pe'],
                                                                              'telefonos': [{'responsable': e['admin'], 'telefono': '51987654321'}] if telefono else []})
    assert r.status_code == 200, r.text
    return e


def test_avisa_por_correo_y_whatsapp_una_sola_vez_y_el_mismo_dia_otra_vez(url_admin_bd, monkeypatch):
    e = _estudio(url_admin_bd)
    meta = MetaWhatsapp(monkeypatch)
    correos = []
    guardar = lambda para, asunto, texto: correos.append((para, asunto, texto)) if asunto.endswith(e['razon_social']) else None
    try:
        r = [enviar_avisos(url_admin_bd, date(2026, 11, d), guardar, whatsapp.enviar)[e['ruc']] for d in (11, 12, 13, 16, 17)]
    finally:
        meta.cerrar()
    # 11: PLAME de Alfa por vencer; 12: Beta entra por vencer (a los correos generales: no tiene responsable); 13: ya avisado; 16: Alfa
    # vence hoy (alerta); 17: Alfa vencida (alerta) y Beta vence hoy
    assert r == [{'correo': 1, 'whatsapp': 1}, {'correo': 1, 'whatsapp': 0}, {'correo': 0, 'whatsapp': 0}, {'correo': 1, 'whatsapp': 1},
                 {'correo': 2, 'whatsapp': 1}]
    assert [(p, a) for p, a, _ in correos] == [
        ([e['admin']], f"NEX.IA · 1 declaración(es) por vencer o vencidas · {e['razon_social']}"),
        (['equipo@estudio.pe'], f"NEX.IA · 1 declaración(es) por vencer o vencidas · {e['razon_social']}"),
        ([e['admin']], f"ALERTA · NEX.IA · 1 declaración(es) por vencer o vencidas · {e['razon_social']}"),
        ([e['admin']], f"ALERTA · NEX.IA · 1 declaración(es) por vencer o vencidas · {e['razon_social']}"),
        (['equipo@estudio.pe'], f"ALERTA · NEX.IA · 1 declaración(es) por vencer o vencidas · {e['razon_social']}")]
    assert f'- Alfa S.A.C. (RUC {estudio.RUC[0]}) · PLAME (PDT 601) 2026-10 · vence 16/11/2026 · por vencer' in correos[0][2]
    assert 'Beta S.A.C.' in correos[1][2] and 'VENCE HOY' in correos[2][2] and 'VENCIDA' in correos[3][2] and 'VENCE HOY' in correos[4][2]
    # la tarea recorre todos los estudios de la base: aquí se miran los mensajes de este
    propios = [x for x in meta.recibido if x['cuerpo']['template']['components'][0]['parameters'][1]['text'] == e['razon_social']]
    w = propios[0]
    assert (w['ruta'], w['cabeceras']['Authorization'], w['cuerpo']) == ('/v26.0/106540352242922/messages', 'Bearer token-de-prueba', {
        'messaging_product': 'whatsapp', 'recipient_type': 'individual', 'to': '51987654321', 'type': 'template',
        'template': {'name': 'nexia_vencimientos', 'language': {'code': 'es'}, 'components': [{'type': 'body', 'parameters': [
            {'type': 'text', 'text': w['cuerpo']['template']['components'][0]['parameters'][0]['text']}, {'type': 'text', 'text': e['razon_social']},
            {'type': 'text', 'text': '1'}, {'type': 'text', 'text': f'Alfa S.A.C. (RUC {estudio.RUC[0]}) · PLAME (PDT 601) 2026-10 · vence 16/11/2026 · por vencer'}]}]}})
    assert len(propios) == 3
    assert ejecutar(url_admin_bd, 'SELECT tipo, canal, count(*) FROM est_aviso_enviado WHERE empresa_id = %s GROUP BY 1, 2 ORDER BY 1, 2', (e['id'],)) == [
        ('por_vencer', 'correo', 2), ('por_vencer', 'whatsapp', 1), ('vence_hoy', 'correo', 2), ('vence_hoy', 'whatsapp', 1), ('vencida', 'correo', 1),
        ('vencida', 'whatsapp', 1)]


def test_sin_whatsapp_configurado_solo_correo_y_si_meta_rechaza_nada_queda_registrado(url_admin_bd, monkeypatch):
    e = _estudio(url_admin_bd)
    correos = []
    guardar = lambda para, asunto, texto: correos.append(para) if asunto.endswith(e['razon_social']) else None
    meta = MetaWhatsapp(monkeypatch, error=(400, '(#132001) Template name does not exist in the translation'))
    try:
        r = enviar_avisos(url_admin_bd, date(2026, 11, 11), guardar, whatsapp.enviar)
    finally:
        meta.cerrar()
    assert r[e['ruc']] == 'error: WhatsApp rechazó el mensaje (400): (#132001) Template name does not exist in the translation'
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_aviso_enviado WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    # el canal sin configurar en el servidor se omite: el correo sale y el WhatsApp queda para cuando se configure
    assert enviar_avisos(url_admin_bd, date(2026, 11, 11), guardar, None)[e['ruc']] == {'correo': 1, 'whatsapp': 0}
    assert ejecutar(url_admin_bd, 'SELECT canal FROM est_aviso_enviado WHERE empresa_id = %s', (e['id'],)) == [('correo',)]


def test_sin_numero_o_con_whatsapp_apagado_no_se_envia_por_whatsapp(url_admin_bd):
    for kw in ({'telefono': False}, {'whatsapp_activo': False}):
        e = _estudio(url_admin_bd, **kw)
        enviados = []
        # la tarea recorre todos los estudios de la base: aquí se miran los envíos de este
        r = enviar_avisos(url_admin_bd, date(2026, 11, 11), lambda *a: None, lambda tel, p, nombre=e['razon_social']: enviados.append(tel) if p[1] == nombre else None)
        assert (r[e['ruc']], enviados) == ({'correo': 1, 'whatsapp': 0}, [])
