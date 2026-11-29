"""Utilidades de Planillas (no son lo que se prueba): activar el módulo con sus valores legales y crear contratos."""
from tests.integration.utils.datos import ejecutar


def activar(url: str, e: dict) -> None:
    ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'planillas', 'contable', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'],))
    ejecutar(url, """INSERT INTO pla_parametro (empresa_id, desde, uit, rmv, essalud, onp, afp_aporte)
                     VALUES (%s, '2026-01-01', 5500, 1130, 0.09, 0.13, 0.10), (%s, '2026-10-01', 5500, 1230, 0.09, 0.13, 0.10) RETURNING desde""", (e['id'], e['id']))
    ejecutar(url, """INSERT INTO pla_afp (empresa_id, afp, desde, comision_flujo, prima, tope_prima)
                     SELECT %s, a, '2026-08', f, 0.0137, 12672.65 FROM (VALUES ('HABITAT', 0.0147), ('INTEGRA', 0.0155), ('PRIMA', 0.0160), ('PROFUTURO', 0.0169)) x(a, f)
                     RETURNING afp""", (e['id'],))


def contrato(url: str, e: dict, dni: str, nombre: str, remuneracion: str = '3000.00', regimen: str = 'general', pension: str = 'ONP', afp: str | None = None,
             comision: str | None = None, ingreso: str = '2025-01-01', centro: str = 'ADM', asignacion: bool = False, salud: str = 'essalud', pago: str = 'mensual',
             modalidad: str = 'indeterminado', fin: str | None = None, causa: str | None = None) -> str:
    t = ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_trabajador) VALUES (%s, '1', %s, %s, true)
                         ON CONFLICT (empresa_id, tipo_documento, numero_documento) DO UPDATE SET es_trabajador = true RETURNING id::text""", (e['id'], dni, nombre))[0][0]
    return ejecutar(url, """INSERT INTO pla_contrato (empresa_id, trabajador_id, regimen, cargo, centro_costo_id, remuneracion, asignacion_familiar, pension, afp, comision, ingreso, salud, pago,
                                                      modalidad, fin, causa)
                            SELECT %s, %s, %s, 'Operario', id, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s FROM centro_costo WHERE empresa_id = %s AND codigo = %s
                            RETURNING id::text""",
                    (e['id'], t, regimen, remuneracion, asignacion, pension, afp, comision, ingreso, salud, pago, modalidad, fin, causa, e['id'], centro))[0][0]


def perfil(url: str, e: dict, remype: str | None = None, desde: str | None = None, sectores: tuple = ('comercio',), dias: int = 30) -> None:
    """Perfil laboral de la empresa: domicilio y representante para los contratos y, si se indica, su acreditación en el REMYPE."""
    ejecutar(url, """INSERT INTO pla_perfil (empresa_id, sectores, remype, remype_desde, domicilio, representante, representante_documento, representante_cargo, dias_alerta)
                     VALUES (%s, %s, %s, %s, 'Av. Los Próceres 123, Lima', 'Carla Ruiz Vega', '40111222', 'Gerente General', %s) RETURNING empresa_id""",
             (e['id'], list(sectores), remype, desde, dias))
