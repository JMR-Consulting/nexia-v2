"""Tasa especial del IGV de la MYPE de restaurantes y hoteles y división IGV/IPM (DDL v1.32, D-271).

Revision ID: 0124
Revises: 0123
"""
import os

from alembic import op

revision = '0124'
down_revision = '0123'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0124_tasa_especial_igv.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0124 no se revierte: se restaura desde respaldo')
