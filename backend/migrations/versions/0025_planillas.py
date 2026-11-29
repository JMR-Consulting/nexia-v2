"""Planillas: parámetros, contratos y planilla mensual (DDL v0.33, D-128).

Revision ID: 0025
Revises: 0024
"""
import os

from alembic import op

revision = '0025'
down_revision = '0024'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0025_planillas.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0025 no se revierte: se restaura desde respaldo')
