"""Comercial y exportación C.1: pedido del cliente y su negociación (DDL v0.49, D-145).

Revision ID: 0041
Revises: 0040
"""
import os

from alembic import op

revision = '0041'
down_revision = '0040'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0041_comercial_pedidos.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0041 no se revierte: se restaura desde respaldo')
