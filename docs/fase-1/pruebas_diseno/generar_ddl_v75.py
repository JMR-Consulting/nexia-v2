"""Arma DDL_FASE2_v0.75.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0060 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V74 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.74.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0067_manufactura_orden_servicio_taller.sql')
V75 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.75.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.75',
    '-- v0.75 (migración 0067, D-181): Manufactura, orden de servicio al taller y tabla de descuentos.',
]

if __name__ == '__main__':
    v26 = open(V74).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V75, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.75.sql')
