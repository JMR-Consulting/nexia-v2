from datetime import date

from app.estudio import avisos

ALFA = {'cliente_id': 'a', 'ruc': '20600000030', 'cliente': 'Alfa S.A.C.', 'responsable': 'Ana@Estudio.pe', 'obligacion': 'plame', 'periodo': '2026-10',
        'vence': '2026-11-16', 'estado': 'por_vencer'}
BETA = {**ALFA, 'cliente_id': 'b', 'cliente': 'Beta S.A.C.', 'responsable': None, 'obligacion': 'igv_renta', 'vence': '2026-11-17'}


def test_periodos_y_tipo_de_aviso():
    assert avisos.periodos(date(2026, 1, 10)) == ['2025-11', '2025-12']
    hoy = date(2026, 11, 16)
    assert [avisos.tipo({**ALFA, 'estado': e}, hoy) for e in ('por_vencer', 'vencida', 'pendiente', 'presentada')] == ['vence_hoy', 'vencida', None, None]
    assert avisos.tipo(BETA, hoy) == 'por_vencer'


def test_destinatarios_por_canal_y_responsable():
    lista = [{**ALFA, 'tipo': 'vence_hoy'}, {**BETA, 'tipo': 'por_vencer'}]
    tel = [{'correo': 'ana@estudio.pe', 'nombre': 'Ana', 'telefono': '51987654321'}]
    d = avisos.destinatarios(lista, {'por_correo': True, 'por_whatsapp': True, 'correos_generales': ['equipo@estudio.pe', 'jefe@estudio.pe']}, tel)
    assert [(x['canal'], x['destinatario'], [a['cliente'] for a in x['avisos']]) for x in d] == [
        ('correo', 'ana@estudio.pe', ['Alfa S.A.C.']), ('whatsapp', '51987654321', ['Alfa S.A.C.']),
        ('correo', 'equipo@estudio.pe', ['Beta S.A.C.']), ('correo', 'jefe@estudio.pe', ['Beta S.A.C.'])]
    solo_wa = avisos.destinatarios(lista, {'por_correo': False, 'por_whatsapp': True, 'correos_generales': ['equipo@estudio.pe']}, tel)
    assert [(x['canal'], x['destinatario']) for x in solo_wa] == [('whatsapp', '51987654321')]


def test_texto_del_correo_y_parametros_de_whatsapp():
    lista = [{**ALFA, 'tipo': 'vence_hoy'}, {**BETA, 'tipo': 'por_vencer'}]
    asunto, texto = avisos.correo('Estudio Uno', date(2026, 11, 16), lista)
    assert asunto == 'ALERTA · NEX.IA · 2 declaración(es) por vencer o vencidas · Estudio Uno'
    assert texto.splitlines()[:4] == ['Declaraciones de los clientes de Estudio Uno al 16/11/2026:', '',
                                      '- Alfa S.A.C. (RUC 20600000030) · PLAME (PDT 601) 2026-10 · vence 16/11/2026 · VENCE HOY',
                                      '- Beta S.A.C. (RUC 20600000030) · PDT 621 IGV-Renta mensual 2026-10 · vence 17/11/2026 · por vencer']
    assert avisos.correo('Estudio Uno', date(2026, 11, 16), lista[1:])[0] == 'NEX.IA · 1 declaración(es) por vencer o vencidas · Estudio Uno'
    assert avisos.whatsapp(None, 'Estudio Uno', lista) == ['equipo', 'Estudio Uno', '2', 'Alfa S.A.C. (RUC 20600000030) · PLAME (PDT 601) 2026-10 · vence 16/11/2026 · VENCE HOY']
