"""Kárdex desde Compras y Ventas y objetos de costo con nombre (DDL v0.18, D-108, D-109).

Revision ID: 0010
Revises: 0009
"""
import os

from alembic import op

revision = '0010'
down_revision = '0009'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0010_kardex_costos.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0010 no se revierte: se restaura desde respaldo')
