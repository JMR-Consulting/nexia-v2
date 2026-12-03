"""Agroexportación A.1 y A.2: maestros, recepción en balanza y calidad (DDL v0.73, D-178).

Revision ID: 0065
Revises: 0064
"""
import os

from alembic import op

revision = '0065'
down_revision = '0064'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0065_agro_recepcion_calidad.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0065 no se revierte: se restaura desde respaldo')
