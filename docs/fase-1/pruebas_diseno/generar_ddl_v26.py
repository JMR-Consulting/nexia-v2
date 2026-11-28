"""Arma DDL_FASE2_v0.26.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0018 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V25 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.25.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0018_confeccion_planilla_destajo.sql')
V26 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.26.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.26',
    '-- v0.26 (migración 0018, D-120): NEXIA Confección, planilla semanal del destajo con defectos, adelantos y descuentos.',
]

if __name__ == '__main__':
    v25 = open(V25).read().split('\n')
    cuerpo = v25[:1] + CABECERA + v25[1:]
    with open(V26, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.26.sql')
