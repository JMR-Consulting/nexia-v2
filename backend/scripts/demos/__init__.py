"""Escenarios de demostración por sector (D-241): los usan los pantallazos de los manuales (docs/manuales/sectores/cargar.py) y las empresas de
demostración para prospectos (scripts/demo_sectores.py). Cada escenario (esc_*.py) define RAZON, N y cargar(cliente, url, empresa, token,
cabecera, ejecutar), y carga sus datos por la API con los ayudantes de las pruebas de integración, como lo haría un usuario."""
from scripts.demo_empresa import ruc


def rotular(url: str, e: dict, razon: str, ruc_empresa: str, base_terceros: int, ejecutar) -> None:
    """Pone la razón social y el RUC de la demostración y cambia los RUC de prueba de los terceros por RUC ficticios (rango 2099999…)."""
    ejecutar(url, "UPDATE empresa SET razon_social = %s, ruc = %s WHERE id = %s RETURNING 1", (razon, ruc_empresa, e['id']))
    filas = ejecutar(url, "SELECT id::text FROM tercero WHERE empresa_id = %s AND tipo_documento = '6' AND numero_documento NOT LIKE '2099999%%' ORDER BY nombre",
                     (e['id'],))
    for i, (tid,) in enumerate(filas):
        ejecutar(url, "UPDATE tercero SET numero_documento = %s WHERE id = %s RETURNING 1", (ruc(base_terceros + i), tid))
