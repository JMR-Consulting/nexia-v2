"""NEXIA Confección: liquidación y devolución de avíos, calidad interna (DDL v0.23, D-117).

Revision ID: 0015
Revises: 0014
"""
import os

from alembic import op

revision = '0015'
down_revision = '0014'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0015_confeccion_avios_calidad.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0015 no se revierte: se restaura desde respaldo')
