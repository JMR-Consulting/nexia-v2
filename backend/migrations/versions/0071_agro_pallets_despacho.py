"""Agroexportación A.6: pallets y despacho (DDL v0.79, D-185).

Revision ID: 0071
Revises: 0070
"""
import os

from alembic import op

revision = '0071'
down_revision = '0070'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0071_agro_pallets_despacho.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0071 no se revierte: se restaura desde respaldo')
