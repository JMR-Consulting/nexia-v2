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
    primero = enviar_avisos(url_admin_bd, date(2026, 11, 29), lambda para, asunto, texto: enviados.append((para, asunto, texto)))
    segundo = enviar_avisos(url_admin_bd, date(2026, 11, 30), lambda para, asunto, texto: enviados.append((para, asunto, texto)))
    assert (primero[con['ruc']], segundo[con['ruc']], sin['ruc'] in primero) == (2, 0, False)
    assert [(p, a) for p, a, _ in enviados] == [(['rrhh@empresa.pe', 'gerencia@empresa.pe'], f"NEX.IA · 2 aviso(s) de contratos · {con['razon_social']}")]
    assert 'Ana Torres (Operario), contrato por necesidades del mercado: vence en 16 días' in enviados[0][2]
    assert ejecutar(url_admin_bd, 'SELECT tipo, fecha::text FROM pla_aviso_enviado WHERE empresa_id = %s ORDER BY fecha', (con['id'],)) == [
        ('sin_registro', '2026-06-16'), ('por_vencer', '2026-12-15')]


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
