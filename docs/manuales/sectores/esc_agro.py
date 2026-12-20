"""Escenario de MAN-NX-18: campaña propia con su cosecha, acopio liquidado, orden de proceso cerrada, dos pallets despachados y un ticket por evaluar."""
RAZON, N = 'Agroexportadora Demostración S.A.C.', 5
def cargar(c, url, e, token, cabecera, ejecutar):
    from tests.integration.utils import agro as ag
    t = token(c, e['admin']); H = cabecera(t)
    def ok(r):
        assert r.status_code in (200, 201), r.text
        return r.json()
    m = ag.campo(url, c, e, t)
    ag.vale_campana(c, t, m)
    ok(c.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-03', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL', 'valor_kilo': '9.5'}, headers=H))
    p = ag.producido(c, t, ag.proceso(c, t, m))
    p = ok(c.post(f"/api/agro/procesos/{p['id']}/cierre", json={'fecha': '2026-12-06', 'almacen': 'PRINCIPAL', 'descarte_item_id': m['descarte'], 'valor_kilo_nacional': '4.5'}, headers=H))
    a = ag.pallet(c, t, p, 'PL-001', 20); b = ag.pallet(c, t, p, 'PL-002', 10)
    ok(c.post('/api/agro/despachos', json={**ag.DESPACHO, 'observacion': 'Frío a 4 °C', 'pallets': [a['id'], b['id']]}, headers=H))
    ag.recepcion(c, t, m, guia='EG01-141', fecha='2026-12-10')   # ticket por evaluar en calidad
