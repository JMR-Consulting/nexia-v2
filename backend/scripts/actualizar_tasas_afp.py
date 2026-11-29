"""Tasas del SPP desde la SBS para todas las empresas con Planillas (D-129). Pensado para correr cada mes como tarea programada:
    NEXIA_MIGRACION_URL=... python scripts/actualizar_tasas_afp.py          (descarga la página de la SBS)
    NEXIA_MIGRACION_URL=... python scripts/actualizar_tasas_afp.py pagina.html   (lee una copia guardada)
Agrega las tasas del mes de devengue que publica la SBS; no toca las que ya existen."""
import os
import sys

import psycopg2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from app.planillas import sbs  # noqa: E402


def guardar(conn, lectura: dict) -> dict:
    """Inserta las tasas del devengue en cada empresa con Planillas activo. Devuelve {ruc: filas nuevas}."""
    k = conn.cursor()
    k.execute("""SELECT e.id::text, e.ruc FROM empresa e JOIN modulo_empresa m ON m.empresa_id = e.id
                 WHERE m.modulo = 'planillas' AND m.estado = 'activo' ORDER BY e.ruc""")
    nuevas = {}
    for eid, ruc in k.fetchall():
        k.execute("SELECT set_config('app.empresa_id', %s, true)", (eid,))
        n = 0
        for afp, t in lectura['afp'].items():
            k.execute("""INSERT INTO pla_afp (empresa_id, afp, desde, comision_flujo, prima, tope_prima) VALUES (%s,%s,%s,%s,%s,%s)
                         ON CONFLICT DO NOTHING RETURNING afp""", (eid, afp, lectura['devengue'], t['comision_flujo'], t['prima'], t['tope_prima']))
            n += len(k.fetchall())
        nuevas[ruc] = n
    conn.commit()
    return nuevas


if __name__ == '__main__':
    url = os.environ.get('NEXIA_MIGRACION_URL') or sys.exit('Defina NEXIA_MIGRACION_URL')
    pagina = open(sys.argv[1], encoding='utf-8').read() if len(sys.argv) > 1 else sbs.descargar()
    lectura = sbs.leer(pagina)
    with psycopg2.connect(url) as c:
        r = guardar(c, lectura)
    print(f"Devengue {lectura['devengue']}: " + ', '.join(f'{ruc} +{n}' for ruc, n in r.items()) if r else 'Ninguna empresa con Planillas')
