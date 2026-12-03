"""Contratos de trabajo sujetos a modalidad (TUO del D. Leg. 728, D-131): plazos máximos, tope de cinco años y alertas.
Funciones puras, sin base de datos."""
from calendar import monthrange
from datetime import date, timedelta

# meses máximos de un mismo contrato con sus prórrogas (arts. 57, 58 y 74, 59, 60); las demás duran lo que dure su causa
MAXIMO_MESES = {'inicio_actividad': 36, 'necesidad_mercado': 60, 'reconversion': 24, 'ocasional': 6}
TOPE_MESES = 60                                    # art. 74: contratos sucesivos sujetos a modalidad con el mismo trabajador
FUERA_DEL_TOPE = ('intermitente', 'suplencia')      # Cas. 1911-2017 y 18910-2021
NOMBRES = {'indeterminado': 'a plazo indeterminado', 'inicio_actividad': 'por inicio o incremento de actividad', 'necesidad_mercado': 'por necesidades del mercado',
           'reconversion': 'por reconversión empresarial', 'ocasional': 'ocasional', 'suplencia': 'de suplencia', 'emergencia': 'de emergencia',
           'especifico': 'para obra determinada o servicio específico', 'intermitente': 'intermitente', 'temporada': 'de temporada',
           'exportacion': 'de exportación no tradicional (D. L. 22342)'}
PLAZO_REGISTRO = 15                                 # art. 73: días naturales para presentarlo a la Autoridad de Trabajo


def sumar_meses(d: date, meses: int) -> date:
    m = d.month - 1 + meses
    a, m = d.year + m // 12, m % 12 + 1
    return date(a, m, min(d.day, monthrange(a, m)[1]))


def limite(modalidad: str, desde: date) -> date | None:
    """Último día que puede durar el contrato (con sus prórrogas) según su modalidad; None si no tiene plazo máximo propio."""
    meses = MAXIMO_MESES.get(modalidad)
    return sumar_meses(desde, meses) - timedelta(days=1) if meses else None


def meses_modales(tramos: list[tuple[str, date, date]]) -> int:
    """Meses (redondeados hacia arriba) de los contratos sujetos a modalidad que cuentan para el tope de cinco años."""
    dias = sum((h - d).days + 1 for m, d, h in tramos if m not in FUERA_DEL_TOPE and m != 'indeterminado')
    return -(-dias * 12 // 365)


def alertas(hoy: date, dias: int, k: dict, prorrogas: list[dict], meses_tope: int) -> list[dict]:
    """Avisos de un contrato vigente: vencimiento cercano o pasado, presentación pendiente a la Autoridad de Trabajo,
    fin del periodo de prueba y tope de cinco años."""
    if k['cese'] is not None and k['cese'] <= hoy:
        return []
    salida = []
    vence = max([p['hasta'] for p in prorrogas] + ([k['fin']] if k['fin'] else []), default=None)
    if vence and vence < hoy:
        salida.append(('vencido', vence, 'venció sin cese ni prórroga: si sigue trabajando, el contrato se considera de duración indeterminada (art. 77)'))
    elif vence and vence == hoy:                                       # D-173: segundo aviso, el mismo día, si no se atendió
        salida.append(('vence_hoy', vence, 'VENCE HOY sin prórroga ni cese: prorróguelo o comunique su término hoy mismo; si sigue trabajando, '
                                           'el contrato se considera de duración indeterminada (art. 77)'))
    elif vence and (vence - hoy).days <= dias:
        salida.append(('por_vencer', vence, f'vence en {(vence - hoy).days} días: prorróguelo o comunique su término'))
    if k['modalidad'] != 'indeterminado':
        for etiqueta, inicio, registro in [('contrato', k['ingreso'], k['registro_aat'])] + [(f"prórroga {p['numero']}", p['desde'], p['registro_aat']) for p in prorrogas]:
            plazo = inicio + timedelta(days=PLAZO_REGISTRO)
            if registro is None and hoy > plazo:
                salida.append(('sin_registro', plazo, f'{etiqueta} sin presentar a la Autoridad de Trabajo (plazo: {PLAZO_REGISTRO} días naturales, art. 73)'))
    fin_prueba = sumar_meses(k['ingreso'], k['prueba_meses']) - timedelta(days=1)
    if hoy <= fin_prueba and (fin_prueba - hoy).days <= dias:
        salida.append(('fin_prueba', fin_prueba, f"termina su periodo de prueba de {k['prueba_meses']} meses"))
    if meses_tope > TOPE_MESES:
        salida.append(('tope_cinco_anios', vence or hoy, f'suma {meses_tope} meses en contratos sujetos a modalidad: supera el tope de cinco años (art. 74)'))
    return [{'tipo': t, 'fecha': f, 'mensaje': m} for t, f, m in salida]
