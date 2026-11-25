"""Aviso de RUC observado según el padrón de SUNAT (D-095, P-50): no se bloquea, pero toda operación con el tercero lo lleva."""


def aviso_sunat(ruc: str, estado: str | None, condicion: str | None) -> str | None:
    """Mensaje si el RUC no está ACTIVO o su domicilio no está HABIDO; None si está conforme o no figura en el padrón."""
    if estado is None or (estado == 'ACTIVO' and condicion == 'HABIDO'):
        return None
    partes = ([f'con estado {estado}'] if estado != 'ACTIVO' else []) + ([f'con domicilio {condicion}'] if condicion != 'HABIDO' else [])
    return f'RUC {ruc} {" y ".join(partes)} según el padrón de SUNAT: verifique antes de registrar operaciones con este contribuyente'
