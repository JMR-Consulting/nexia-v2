"""Utilidad: puesto configurado, cierre del día y clientes o proveedores para las pruebas de Mi Puesto (D-264) que no tratan de crearlos."""
from tests.integration.utils.datos import cabecera


def puesto(cliente_http, t: str, rubro: str = 'polleria') -> None:
    r = cliente_http.put('/api/mi-puesto/configuracion', headers=cabecera(t), json={'nombre': 'Puesto 14', 'rubro': rubro})
    assert r.status_code == 200, r.text


def cerrar(cliente_http, t: str, fecha: str, **cuerpo) -> dict:
    r = cliente_http.put(f'/api/mi-puesto/cierres/{fecha}', headers=cabecera(t), json={'efectivo': '0', 'billetera': '0', 'compras': '0', **cuerpo})
    assert r.status_code == 200, r.text
    return r.json()


def persona(cliente_http, t: str, nombre: str, tipo: str = 'cliente', telefono: str | None = None) -> str:
    r = cliente_http.post('/api/mi-puesto/personas', headers=cabecera(t), json={'tipo': tipo, 'nombre': nombre, 'telefono': telefono})
    assert r.status_code == 201, r.text
    return r.json()['id']


def anotar(cliente_http, t: str, persona_id: str, tipo: str, importe: str, fecha: str = '2026-12-20') -> dict:
    r = cliente_http.post('/api/mi-puesto/deudas', headers=cabecera(t), json={'persona_id': persona_id, 'fecha': fecha, 'tipo': tipo, 'importe': importe})
    assert r.status_code == 201, r.text
    return r.json()
