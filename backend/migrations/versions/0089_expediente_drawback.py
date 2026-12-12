"""Expediente del drawback: insumo importado por DAM, vale de almacén y archivos de la revisión documentaria (DDL v0.97, D-214).

Revision ID: 0089
Revises: 0088
"""
import os

from alembic import op

revision = '0089'
down_revision = '0088'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0089_expediente_drawback.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0089 no se revierte: se restaura desde respaldo')
