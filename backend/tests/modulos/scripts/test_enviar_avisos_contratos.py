import os
import sys
from datetime import date

from tests.integration.utils import planillas
from tests.integration.utils.datos import ejecutar, empresa

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))
from enviar_avisos_contratos import enviar_avisos  # noqa: E402

CAUSA = 'Incremento coyuntural de pedidos de exportación de la campaña 2027.'


def test_envia_los_avisos_nuevos_una_sola_vez_a_los_destinatarios_del_perfil(url_admin_bd):
    con, sin = empresa(url_admin_bd), empresa(url_admin_bd)
    for e in (con, sin):
        planillas.activar(url_admin_bd, e)
        planillas.perfil(url_admin_bd, e)
        planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2026-12-15', causa=CAUSA)
    ejecutar(url_admin_bd, "UPDATE pla_perfil SET correos_avisos = '{rrhh@empresa.pe,gerencia@empresa.pe}' WHERE empresa_id = %s RETURNING 1", (con['id'],))
    enviados = []
    # otras empresas de la base de pruebas (las demos de D-246 tienen planillas) reciben sus propios avisos: aquí se miran los de las dos empresas de la prueba
    guardar = lambda para, asunto, texto: enviados.append((para, asunto, texto)) if asunto.endswith((con['razon_social'], sin['razon_social'])) else None
    primero = enviar_avisos(url_admin_bd, date(2026, 11, 29), guardar)
    segundo = enviar_avisos(url_admin_bd, date(2026, 11, 30), guardar)
    assert (primero[con['ruc']], segundo[con['ruc']], sin['ruc'] in primero) == (1, 0, False)
    assert [(p, a) for p, a, _ in enviados] == [(['rrhh@empresa.pe', 'gerencia@empresa.pe'], f"NEX.IA · 1 aviso(s) de contratos · {con['razon_social']}")]
    assert 'Ana Torres (Operario), contrato por necesidades del mercado: contrato sin presentar a la Autoridad de Trabajo' in enviados[0][2]
    assert ejecutar(url_admin_bd, 'SELECT tipo, fecha::text FROM pla_aviso_enviado WHERE empresa_id = %s ORDER BY fecha', (con['id'],)) == [('sin_registro', '2026-06-16')]


def test_el_vencimiento_se_avisa_faltando_3_dias_y_el_mismo_dia_si_no_se_atendio(url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.perfil(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2026-12-15', causa=CAUSA)
    ejecutar(url_admin_bd, "UPDATE pla_perfil SET correos_avisos = '{rrhh@empresa.pe}' WHERE empresa_id = %s RETURNING 1", (e['id'],))
    ejecutar(url_admin_bd, "UPDATE pla_contrato SET registro_aat = '2026-06-05' WHERE empresa_id = %s RETURNING 1", (e['id'],))
    enviados = []
    guardar = lambda para, asunto, texto: enviados.append((para, asunto, texto)) if asunto.endswith(e['razon_social']) else None
    assert [enviar_avisos(url_admin_bd, date(2026, 12, d), guardar)[e['ruc']] for d in (11, 12, 13, 14, 15, 16)] == [0, 1, 0, 0, 1, 1]
    assert [a for _, a, _ in enviados] == [f"NEX.IA · 1 aviso(s) de contratos · {e['razon_social']}", f"ALERTA · NEX.IA · 1 aviso(s) de contratos · {e['razon_social']}",
                                           f"ALERTA · NEX.IA · 1 aviso(s) de contratos · {e['razon_social']}"]
    assert 'vence en 3 días' in enviados[0][2] and 'VENCE HOY sin prórroga ni cese' in enviados[1][2]
    assert ejecutar(url_admin_bd, 'SELECT tipo, fecha::text FROM pla_aviso_enviado WHERE empresa_id = %s ORDER BY enviado_en', (e['id'],)) == [
        ('por_vencer', '2026-12-15'), ('vence_hoy', '2026-12-15'), ('vencido', '2026-12-15')]


def test_si_el_envio_falla_los_avisos_quedan_para_la_corrida_siguiente(url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.perfil(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2026-12-15', causa=CAUSA)
    ejecutar(url_admin_bd, "UPDATE pla_perfil SET correos_avisos = '{rrhh@empresa.pe}' WHERE empresa_id = %s RETURNING 1", (e['id'],))

    def falla(para, asunto, texto):
        raise OSError('servidor de correo no disponible')
    r = enviar_avisos(url_admin_bd, date(2026, 11, 29), falla)
    assert r[e['ruc']] == 'error: servidor de correo no disponible'
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_aviso_enviado WHERE empresa_id = %s', (e['id'],)) == [(0,)]
