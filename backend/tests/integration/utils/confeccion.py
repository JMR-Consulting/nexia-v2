"""Utilidad: empresa con el módulo Confección activo y maestros mínimos del taller (no son lo que se prueba)."""
from tests.integration.utils.datos import ejecutar


def activar(url: str, e: dict) -> None:
    ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'confeccion', 'confeccion', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'],))


def operacion(url: str, e: dict, codigo: str, nombre: str, maquina: str = 'recta', minutos: str = '0.500', tarifa: str = '0.0800') -> str:
    return ejecutar(url, """INSERT INTO conf_operacion (empresa_id, codigo, nombre, maquina, minutos, tarifa) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id::text""",
                    (e['id'], codigo, nombre, maquina, minutos, tarifa))[0][0]


def linea(url: str, e: dict, codigo: str = 'L1') -> str:
    return ejecutar(url, "INSERT INTO conf_linea (empresa_id, codigo, nombre) VALUES (%s,%s,'Línea 1') RETURNING id::text", (e['id'], codigo))[0][0]


def modelo(url: str, e: dict, codigo: str, operaciones: list[str]) -> str:
    m = ejecutar(url, "INSERT INTO conf_modelo (empresa_id, codigo, nombre, tallas) VALUES (%s,%s,'Polo básico','{S,M,L}') RETURNING id::text", (e['id'], codigo))[0][0]
    for n, o in enumerate(operaciones, 1):
        ejecutar(url, """INSERT INTO conf_modelo_operacion (empresa_id, modelo_id, secuencia, operacion_id, minutos, tarifa)
                         SELECT %s, %s, %s, id, minutos, tarifa FROM conf_operacion WHERE id = %s RETURNING secuencia""", (e['id'], m, n, o))
    return m
