"""Importe en letras para la leyenda 1000 del comprobante electrónico: «CIENTO DIECIOCHO CON 00/100 SOLES»."""
from decimal import ROUND_HALF_UP, Decimal

UNIDADES = ['', 'UNO', 'DOS', 'TRES', 'CUATRO', 'CINCO', 'SEIS', 'SIETE', 'OCHO', 'NUEVE', 'DIEZ', 'ONCE', 'DOCE', 'TRECE', 'CATORCE',
            'QUINCE', 'DIECISÉIS', 'DIECISIETE', 'DIECIOCHO', 'DIECINUEVE', 'VEINTE', 'VEINTIUNO', 'VEINTIDÓS', 'VEINTITRÉS', 'VEINTICUATRO',
            'VEINTICINCO', 'VEINTISÉIS', 'VEINTISIETE', 'VEINTIOCHO', 'VEINTINUEVE']
DECENAS = ['', '', '', 'TREINTA', 'CUARENTA', 'CINCUENTA', 'SESENTA', 'SETENTA', 'OCHENTA', 'NOVENTA']
CENTENAS = ['', 'CIENTO', 'DOSCIENTOS', 'TRESCIENTOS', 'CUATROCIENTOS', 'QUINIENTOS', 'SEISCIENTOS', 'SETECIENTOS', 'OCHOCIENTOS',
            'NOVECIENTOS']
MONEDAS = {'PEN': 'SOLES', 'USD': 'DÓLARES AMERICANOS'}


def _menor_mil(n: int) -> str:
    if n == 100:
        return 'CIEN'
    c, r = divmod(n, 100)
    if r < 30:
        resto = UNIDADES[r]
    else:
        d, u = divmod(r, 10)
        resto = DECENAS[d] + (f' Y {UNIDADES[u]}' if u else '')
    return ' '.join(x for x in (CENTENAS[c], resto) if x)


def _apocope(texto: str) -> str:
    """«UNO» delante de mil o de millones se dice «UN» (VEINTIUN MIL, UN MILLÓN)."""
    if texto.endswith('VEINTIUNO'):
        return texto[:-1]
    return texto[:-3] + 'UN' if texto.endswith('UNO') else texto


def entero(n: int) -> str:
    if n == 0:
        return 'CERO'
    millones, resto = divmod(n, 1_000_000)
    miles, unidades = divmod(resto, 1000)
    partes = []
    if millones:
        partes.append('UN MILLÓN' if millones == 1 else f'{_apocope(entero(millones))} MILLONES')
    if miles:
        partes.append('MIL' if miles == 1 else f'{_apocope(_menor_mil(miles))} MIL')
    if unidades:
        partes.append(_menor_mil(unidades))
    return ' '.join(partes)


def importe(monto: Decimal, moneda: str) -> str:
    monto = monto.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    soles, centimos = divmod(int(monto * 100), 100)
    return f'{entero(soles)} CON {centimos:02d}/100 {MONEDAS[moneda]}'
