"""Agroexportación A.3: precios y liquidación al productor (DDL v0.74, D-180).

Revision ID: 0066
Revises: 0065
"""
import os

from alembic import op

revision = '0066'
down_revision = '0065'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0066_agro_liquidacion_productor.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0066 no se revierte: se restaura desde respaldo')
