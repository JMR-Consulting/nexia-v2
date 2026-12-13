import uuid

from tests.integration.utils import plataforma
from tests.integration.utils.datos import cabecera, empresa, token


def test_traza_el_documento_por_sus_estados_eventos_kardex_costos_y_asientos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = plataforma.movimiento(cliente, url_admin_bd, e, t)
    r = cliente.get(f"/api/documentos/{m['vale']['id']}/trazabilidad", headers=cabecera(t))
    y = r.json()
    ev = y['eventos'][0]['id']
    assert (r.status_code, y) == (200, {
        'id': m['vale']['id'], 'tipo': 'VS', 'modulo': 'almacenes', 'efectos': [], 'serie': 'VS', 'numero': 1, 'fecha': '2026-11-10', 'moneda': 'PEN', 'tipo_cambio': None,
        'estado': 'confirmado', 'maquina_version': 1,
        'transiciones': [{'estado_anterior': 'borrador', 'estado_nuevo': 'confirmado', 'ocurrido_en': y['transiciones'][0]['ocurrido_en'], 'usuario': 'Administrador',
                          'motivo': None}],
        'eventos': [{'id': ev, 'tipo': 'almacenes.salida', 'secuencia': 1, 'ocurrido_en': y['eventos'][0]['ocurrido_en'],
                     'entregas': [{'suscriptor': s, 'estado': 'procesado'} for s in ('activo_fijo', 'almacenes', 'contabilidad', 'costos', 'estudio', 'tesoreria')]}],
        'kardex': [{'fecha': '2026-11-10', 'tipo': 'consumo', 'lote': 'GENERAL', 'cantidad_base': '3.000000', 'costo_total': '36.00', 'evento_id': ev}],
        'costos': [{'tipo': 'acumulacion', 'clave': f"costo:{m['vale']['id']}:1", 'objeto': 'PRY-001', 'componente': 'material', 'importe': '36.00', 'evento_id': ev}],
        'asientos': [{'id': m['vale']['asiento_id'], 'fecha': '2026-11-10', 'estado': 'contabilizado', 'origen': 'automatico', 'glosa': 'Vale de salida a PRY-001',
                      'total': '72.00'}]})


def test_documento_de_otra_empresa_o_inexistente_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = plataforma.movimiento(cliente, url_admin_bd, e, t)
    otra = empresa(url_admin_bd)
    for i in (m['vale']['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/documentos/{i}/trazabilidad', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'documento inexistente'})
    assert cliente.get("/api/documentos/1' OR '1'='1/trazabilidad", headers=cabecera(t)).status_code in (404, 422)
    assert cliente.get('/api/documentos/abc/trazabilidad', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/documentos/{m['vale']['id']}/trazabilidad").status_code == 401
