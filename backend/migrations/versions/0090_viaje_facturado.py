"""Margen del viaje contra el flete facturado: objeto de costo en la línea de venta y facturado por viaje (DDL v0.98, D-215).

Revision ID: 0090
Revises: 0089
"""
import os

from alembic import op

revision = '0090'
down_revision = '0089'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0090_viaje_facturado.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0090 no se revierte: se restaura desde respaldo')
