"""Escenario del taller de confección (edición Confección): orden de servicio de 1,000 polos recibida con su guía, cupones de destajo, auditoría
del cliente aprobada, despacho y factura del servicio, y la planilla de destajo de la semana cerrada con recibo simple y su asiento (639101 contra 469905)."""
RAZON, N = 'Taller de Confección Demostración S.A.C.', 7


def cargar(c, url, e, token, cabecera, ejecutar):
    from tests.integration.utils import confeccion as cf
    cf.activar(url, e)
    t = token(c, e['admin'])
    cf.facturada(c, url, e, t)
    ejecutar(url, "UPDATE conf_operario SET modalidad = 'recibo_simple' WHERE empresa_id = %s AND ficha = 1 RETURNING id", (e['id'],))
    ejecutar(url, "UPDATE conf_parametro SET centro_costo = 'ADM' WHERE empresa_id = %s RETURNING 1", (e['id'],))
    r = c.post('/api/confeccion/planillas', headers=cabecera(t), json={'desde': '2026-11-16', 'hasta': '2026-11-21'})
    assert r.status_code == 201, r.text
