"""Tasas del SPP publicadas por la SBS (D-129, P-71: «automáticamente SBS»). La página de comisiones y primas muestra, para el mes
de devengue, por AFP: comisión sobre flujo, comisión anual sobre saldo, prima de seguros, aporte obligatorio y remuneración máxima
asegurable. Se lee el texto de la página (sin depender de su HTML) y se guarda por AFP y devengue."""
import html
import re
from decimal import Decimal

URL = 'https://www.sbs.gob.pe/app/spp/empleadores/comisiones_spp/paginas/comision_prima.aspx'
AFPS = ('HABITAT', 'INTEGRA', 'PRIMA', 'PROFUTURO')
NUM = r'([0-9]{1,3}(?:[ . ][0-9]{3})*(?:,[0-9]+)?)\s*%?'


def _dec(texto: str) -> Decimal:
    return Decimal(re.sub(r'[ . ]', '', texto).replace(',', '.'))


def leer(pagina: str) -> dict:
    """{'devengue': 'AAAA-MM', 'afp': {AFP: {comision_flujo, prima, aporte, tope_prima}}} en tasas (no porcentajes). ValueError si falta algo."""
    texto = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' | ', pagina)))
    m = re.search(r'devengue\D{0,40}?([0-9]{4})-(0[1-9]|1[0-2])', texto, re.I)
    if not m:
        raise ValueError('la página de la SBS no trae el mes de devengue')
    tasas = {}
    for afp in AFPS:
        f = re.search(afp + r'[\s|]*' + r'[\s|]*'.join([NUM] * 5), texto)
        if not f:
            raise ValueError(f'la página de la SBS no trae la fila de {afp}')
        flujo, _saldo, prima, aporte, tope = (_dec(x) for x in f.groups())
        tasas[afp] = {'comision_flujo': flujo / 100, 'prima': prima / 100, 'aporte': aporte / 100, 'tope_prima': tope}
    return {'devengue': f'{m.group(1)}-{m.group(2)}', 'afp': tasas}


def descargar(timeout: float = 30) -> str:
    import httpx
    r = httpx.get(URL, timeout=timeout, follow_redirects=True, headers={'User-Agent': 'NEXIA/2 (planillas; tasas SPP)'})
    r.raise_for_status()
    return r.text
