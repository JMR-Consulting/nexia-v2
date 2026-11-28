"""NEXIA Confección: recepción de cortes y avíos del cliente (DDL v0.21, D-115).

Revision ID: 0013
Revises: 0012
"""
import os

from alembic import op

revision = '0013'
down_revision = '0012'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0013_confeccion_recepcion.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0013 no se revierte: se restaura desde respaldo')
