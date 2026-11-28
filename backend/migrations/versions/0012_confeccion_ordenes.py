"""NEXIA Confección: orden de servicio y cotizador (DDL v0.20, D-114).

Revision ID: 0012
Revises: 0011
"""
import os

from alembic import op

revision = '0012'
down_revision = '0011'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0012_confeccion_ordenes.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0012 no se revierte: se restaura desde respaldo')
