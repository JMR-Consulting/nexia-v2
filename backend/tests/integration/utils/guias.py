"""Utilidad: guía de remisión electrónica lista para enviar (preparación de pruebas que no prueban la generación en sí)."""
from tests.integration.utils.datos import cabecera, ejecutar

CONDUCTOR = {'tipo': '1', 'numero': '45678912', 'nombres': 'Juan Carlos', 'apellidos': 'Pérez Soto', 'licencia': 'Q45678912'}
PARTIDA = {'ubigeo': '150101', 'direccion': 'Av. Argentina 1234, Cercado de Lima'}
LLEGADA = {'ubigeo': '150132', 'direccion': 'Jr. Los Pinos 456, San Juan de Lurigancho'}


def cuerpo(m: dict, fecha_traslado: str, **extra) -> dict:
    """m: maestros de tests.integration.utils.ventas. Venta de 10 polos en vehículo propio."""
    return {'serie': 'T001', 'motivo': '01', 'destinatario_id': m['cliente'], 'peso_bruto': '12.500', 'modalidad': '02', 'fecha_traslado': fecha_traslado,
            'conductor': CONDUCTOR, 'placa': 'ABC-123', 'partida': PARTIDA, 'llegada': LLEGADA, 'lineas': [{'item_id': m['polo'], 'cantidad': '10'}], **extra}


def guia(cliente, t: str, m: dict, fecha_traslado: str, **extra) -> dict:
    r = cliente.post('/api/ventas/guias', headers=cabecera(t), json=cuerpo(m, fecha_traslado, **extra))
    assert r.status_code == 201, r.text
    return r.json()


def credenciales(cliente, t: str, url: str) -> None:
    r = cliente.put('/api/ventas/guias/credenciales', headers=cabecera(t), json={'client_id': 'e73c9bdb-8a64-4e3e-ab6e-e4f4d71b6570',
                                                                              'client_secret': 'secreto-de-prueba-123', 'url_token': url + '/v1/clientessol',
                                                                              'url_api': url + '/v1'})
    assert r.status_code == 200, r.text


def destinatario(url_admin_bd: str, e: dict) -> str:
    """Tercero destinatario de la carga (otro cliente de la empresa)."""
    return ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s, '6', '20512345671', 'Destino S.A.C.', true) RETURNING id::text",
                    (e['id'],))[0][0]


def cuerpo_transportista(m: dict, destinatario_id: str, fecha_traslado: str, **extra) -> dict:
    """Guía del transportista: el cliente de los maestros es el remitente y paga el flete; 40 cajas en el vehículo propio."""
    return {'serie': 'V001', 'remitente_id': m['cliente'], 'destinatario_id': destinatario_id, 'pagador': 'remitente', 'registro_mtc': '1500123CNG',
            'peso_bruto': '850.000', 'fecha_traslado': fecha_traslado, 'placa': 'ABC-123', 'tuce': '15M21028456E', 'conductor': CONDUCTOR,
            'partida': PARTIDA, 'llegada': LLEGADA, 'documentos': [{'tipo': '09', 'numero': 'T001-25', 'emisor_ruc': '20131312955'}],
            'lineas': [{'descripcion': 'Cajas de polos de algodón', 'cantidad': '40', 'unidad': 'BX'}], **extra}


def guia_transportista(cliente, t: str, m: dict, destinatario_id: str, fecha_traslado: str, **extra) -> dict:
    r = cliente.post('/api/ventas/guias/transportista', headers=cabecera(t), json=cuerpo_transportista(m, destinatario_id, fecha_traslado, **extra))
    assert r.status_code == 201, r.text
    return r.json()
