"""NEXIA Confección: maestros del taller (DDL v0.19, D-113).

Revision ID: 0011
Revises: 0010
"""
import os

from alembic import op

revision = '0011'
down_revision = '0010'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0011_confeccion_maestros.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0011 no se revierte: se restaura desde respaldo')
