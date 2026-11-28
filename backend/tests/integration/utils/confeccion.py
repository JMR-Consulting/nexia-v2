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


def parametros(url: str, e: dict, costo_minuto: str = '0.2500', eficiencia: str = '80', margen: str = '20') -> None:
    ejecutar(url, "INSERT INTO conf_parametro (empresa_id, costo_minuto, eficiencia, margen) VALUES (%s,%s,%s,%s) RETURNING empresa_id",
             (e['id'], costo_minuto, eficiencia, margen))


def cliente(url: str, e: dict, ruc: str = '20100047218') -> str:
    return ejecutar(url, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6',%s,'Exportadora S.A.C.',true) RETURNING id::text",
                    (e['id'], ruc))[0][0]


def polo(url: str, e: dict) -> str:
    """Modelo de 2 operaciones: 3.200 minutos y S/ 0.4500 de destajo por prenda; tallas S, M y L."""
    return modelo(url, e, 'POLO-B01', [operacion(url, e, 'OP1', 'Cerrar costados', minutos='2.000', tarifa='0.3000'),
                                         operacion(url, e, 'OP2', 'Pegar cuello', minutos='1.200', tarifa='0.1500')])
