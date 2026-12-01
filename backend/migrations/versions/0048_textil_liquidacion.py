"""Textil X.5 y X.6: liquidación de la partida y control de la factura del taller (DDL v0.56, D-154).

Revision ID: 0048
Revises: 0047
"""
import os

from alembic import op

revision = '0048'
down_revision = '0047'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0048_textil_liquidacion.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0048 no se revierte: se restaura desde respaldo')
