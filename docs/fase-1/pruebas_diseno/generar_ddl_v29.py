"""Arma DDL_FASE2_v0.29.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0021 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V28 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.28.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0021_edicion_confeccion_ventas.sql')
V29 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.29.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.29',
    '-- v0.29 (migración 0021, D-123): la edición NEXIA Confección incluye Ventas (alcance registro) para facturar el servicio con detracción (P-70).',
]

if __name__ == '__main__':
    v26 = open(V28).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V29, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.29.sql')
