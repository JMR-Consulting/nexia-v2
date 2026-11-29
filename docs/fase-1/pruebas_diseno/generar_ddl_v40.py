"""Arma DDL_FASE2_v0.40.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0032 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V39 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.39.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0032_confeccion_subcontratos.sql')
V40 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.40.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.40',
    '-- v0.40 (migración 0032, D-135): Confección: taller externo con RUC ligado a la orden y control de su factura.',
]

if __name__ == '__main__':
    v26 = open(V39).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V40, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.40.sql')
