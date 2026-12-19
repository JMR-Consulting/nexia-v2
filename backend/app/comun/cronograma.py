"""Obligaciones mensuales ante SUNAT y su vencimiento por el último dígito del RUC (R.S. 281-2022/SUNAT). Lo usan Estudio contable, para la
cartera de clientes, y Contabilidad, para los vencimientos de la propia empresa (D-230). El cronograma vive en el núcleo (cronograma_tributario)."""
from datetime import date

from app.comun import calendario

OBLIGACION = {'igv_renta': 'PDT 621 IGV-Renta mensual', 'plame': 'PLAME (PDT 601)', 'registros': 'Registros electrónicos RVIE y RCE'}
ANEXO = {'igv_renta': 'I', 'plame': 'I', 'registros': 'II'}   # Anexo I obligaciones mensuales; Anexo II registros electrónicos
POR_VENCER = 3                                                 # días hábiles


def grupo(ruc: str, buen_contribuyente: bool) -> str:
    """Columna del cronograma: buenos contribuyentes, o el último dígito del RUC (0, 1, 2-3, 4-5, 6-7, 8-9)."""
    if buen_contribuyente:
        return 'buc'
    d = int(ruc[-1])
    return str(d) if d < 2 else f'{d - d % 2}-{d - d % 2 + 1}'


def plazo(vence: date | None, hoy: date) -> str:
    """Estado del plazo sin saber si ya se presentó: vencido, por vencer (tres días hábiles o menos), en plazo o sin cronograma."""
    if vence is None:
        return 'sin_cronograma'
    if hoy > vence:
        return 'vencido'
    return 'por_vencer' if calendario.habiles_entre(hoy, vence) <= POR_VENCER else 'en_plazo'
