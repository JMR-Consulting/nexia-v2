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
    """Perfil laboral de la empresa y, si se indica, su acreditación en el REMYPE; con los datos de la empresa (domicilio y representante, D-202) para los contratos."""
    ejecutar(url, """INSERT INTO pla_perfil (empresa_id, sectores, remype, remype_desde, dias_alerta) VALUES (%s, %s, %s, %s, %s) RETURNING empresa_id""",
             (e['id'], list(sectores), remype, desde, dias))
    ejecutar(url, """INSERT INTO empresa_perfil (empresa_id, domicilio, representante, representante_documento, representante_cargo)
                     VALUES (%s, 'Av. Los Próceres 123, Lima', 'Carla Ruiz Vega', '40111222', 'Gerente General') RETURNING empresa_id""", (e['id'],))


def construccion(url: str, e: dict, valor: str = '500000.00') -> str:
    """Perfil con el sector construcción, tabla 2026 del convenio y la obra OB-01 (centro ADM) de S/ 500,000 desde el 1/11/2026."""
    perfil(url, e, sectores=('construccion',))
    for cat, jornal, buc in (('operario', '89.30', '0.32'), ('oficial', '69.75', '0.30'), ('peon', '62.80', '0.30')):
        ejecutar(url, "INSERT INTO pla_cc_jornal (empresa_id, desde, categoria, jornal, buc, movilidad) VALUES (%s, '2026-01-01', %s, %s, %s, 8.60) RETURNING desde",
                 (e['id'], cat, jornal, buc))
    ejecutar(url, """INSERT INTO pla_cc_tasa (empresa_id, desde, cts, vacaciones, gratificacion, conafovicer, capacitacion, extra_1, extra_2)
                     VALUES (%s, '2026-01-01', 0.15, 0.10, 0.2222, 0.02, 0.0045, 0.60, 1.00) RETURNING desde""", (e['id'],))
    return ejecutar(url, """INSERT INTO pla_obra (empresa_id, codigo, nombre, ubicacion, valor, centro_costo_id, inicio)
                            SELECT %s, 'OB-01', 'Edificio Los Álamos', 'Av. Arequipa 1200, Lince', %s, id, '2026-11-01' FROM centro_costo
                            WHERE empresa_id = %s AND codigo = 'ADM' RETURNING id::text""", (e['id'], valor, e['id']))[0][0]


def obrero(url: str, e: dict, obra: str, dni: str, nombre: str, categoria: str = 'operario', pension: str = 'ONP') -> str:
    t = ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_trabajador) VALUES (%s, '1', %s, %s, true)
                         RETURNING id::text""", (e['id'], dni, nombre))[0][0]
    return ejecutar(url, """INSERT INTO pla_contrato (empresa_id, trabajador_id, regimen, cargo, centro_costo_id, pago, remuneracion, pension, ingreso, modalidad, fin, causa,
                                                      categoria, obra_id)
                            SELECT %s, %s, 'construccion', initcap(%s), id, 'jornal', 0, %s, '2026-11-01', 'especifico', '2027-06-30',
                                   'Ejecución de la obra Edificio Los Álamos hasta su culminación.', %s, %s FROM centro_costo
                            WHERE empresa_id = %s AND codigo = 'ADM' RETURNING id::text""", (e['id'], t, categoria, pension, categoria, obra, e['id']))[0][0]


FICHA = {'apellido_paterno': 'Torres', 'apellido_materno': 'Vega', 'nombres': 'Ana María', 'nacimiento': '1990-05-14', 'sexo': '2', 'celular': '987654321',
         'correo': 'ana.torres@correo.pe', 'via_tipo': '2', 'via_nombre': 'Los Pinos', 'via_numero': '123', 'zona_tipo': '1', 'zona_nombre': 'Santa Rosa',
         'ubigeo': '140108', 'situacion_educativa': '07', 'ocupacion': '771003', 'categoria_ocupacional': '02', 'tipo_pago': '2'}


def trabajador_id(url: str, e: dict, dni: str) -> str:
    return ejecutar(url, 'SELECT id::text FROM tercero WHERE empresa_id = %s AND numero_documento = %s', (e['id'], dni))[0][0]


def descanso(url: str, e: dict, contrato_id: str, tipo: str, citt: str, desde: str, hasta: str) -> str:
    """Descanso médico con su CITT (D-188)."""
    return ejecutar(url, """INSERT INTO pla_descanso (empresa_id, contrato_id, tipo, citt, desde, hasta) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id::text""",
                    (e['id'], contrato_id, tipo, citt, desde, hasta))[0][0]
