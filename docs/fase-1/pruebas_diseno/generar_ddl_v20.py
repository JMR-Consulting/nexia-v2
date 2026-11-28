"""Arma DDL_FASE2_v0.20.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0012 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V19 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.19.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0012_confeccion_ordenes.sql')
V20 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.20.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.20',
    '-- v0.20 (migración 0012, D-114): NEXIA Confección, orden de servicio con matriz talla × color, parámetros del taller y cotizador.',
]

if __name__ == '__main__':
    v19 = open(V19).read().split('\n')
    cuerpo = v19[:1] + CABECERA + v19[1:]
    with open(V20, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.20.sql')
