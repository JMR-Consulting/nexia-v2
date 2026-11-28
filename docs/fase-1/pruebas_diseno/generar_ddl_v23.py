"""Arma DDL_FASE2_v0.23.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0015 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V22 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.22.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0015_confeccion_avios_calidad.sql')
V23 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.23.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.23',
    '-- v0.23 (migración 0015, D-117): NEXIA Confección, devolución de avíos al cliente con guía del taller y defectos de calidad por cupón.',
]

if __name__ == '__main__':
    v22 = open(V22).read().split('\n')
    cuerpo = v22[:1] + CABECERA + v22[1:]
    with open(V23, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.23.sql')
