"""Clientes de la Caja del negocio y quiénes deben volver (DDL v1.28, D-265).

Revision ID: 0120
Revises: 0119
"""
import os

from alembic import op

revision = '0120'
down_revision = '0119'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0120_clientes_caja.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0120 no se revierte: se restaura desde respaldo')
