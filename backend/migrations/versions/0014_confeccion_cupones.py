"""NEXIA Confección: tramos, cupones, horas y destajo (DDL v0.22, D-116).

Revision ID: 0014
Revises: 0013
"""
import os

from alembic import op

revision = '0014'
down_revision = '0013'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0014_confeccion_cupones.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0014 no se revierte: se restaura desde respaldo')
