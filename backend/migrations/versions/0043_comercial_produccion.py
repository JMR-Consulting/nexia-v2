"""Comercial y exportación C.2: producción del pedido en planta o tercero (DDL v0.51, D-147).

Revision ID: 0043
Revises: 0042
"""
import os

from alembic import op

revision = '0043'
down_revision = '0042'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0043_comercial_produccion.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0043 no se revierte: se restaura desde respaldo')
