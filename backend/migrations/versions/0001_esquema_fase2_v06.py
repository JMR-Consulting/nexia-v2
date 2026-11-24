"""Esquema de la fase 2: núcleo, plataforma y contabilidad (DDL aprobado v0.6, tras R4).

La migración ejecuta el DDL aprobado sin traducirlo, para que la base migrada sea idéntica a la del diseño
(284; prueba de equivalencia en tests/modulos/test_migraciones_equivalencia.py).

Revision ID: 0001
Revises:
"""
import os

from alembic import op

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0001_esquema_fase2_v06.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros: el DDL tiene % y :
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('El esquema base no se revierte: se restaura desde respaldo')
