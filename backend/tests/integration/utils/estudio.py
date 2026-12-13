"""Utilidad: clientes del estudio contable (D-216) para las pruebas que no tratan de crearlos."""
from tests.integration.utils.datos import cabecera

# RUC válidos (dígito verificador) por último dígito: 0, 1, 3, 4, 6 y 8
RUC = {0: '20600000030', 1: '20600000021', 3: '20600000013', 4: '20600000064', 6: '20600000056', 8: '20600000048'}


def cliente(cliente_http, t: str, ruc: str, nombre: str, **cambios) -> dict:
    r = cliente_http.post('/api/estudio/clientes', headers=cabecera(t), json={'ruc': ruc, 'nombre': nombre, 'regimen': 'general',
                                                                               'obligaciones': ['igv_renta', 'plame'], **cambios})
    assert r.status_code == 201, r.text
    return r.json()


def declarar(cliente_http, t: str, cliente_id: str, obligacion: str, periodo: str, presentada: str, orden: str = '123456') -> dict:
    r = cliente_http.post(f'/api/estudio/clientes/{cliente_id}/declaraciones', headers=cabecera(t),
                          json={'obligacion': obligacion, 'periodo': periodo, 'presentada': presentada, 'numero_orden': orden, 'pagado': '0.00'})
    assert r.status_code == 201, r.text
    return r.json()
