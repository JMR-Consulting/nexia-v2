"""Planillas: SIS de la microempresa y ajustes de P-71 (DDL v0.34, D-129).

Revision ID: 0026
Revises: 0025
"""
import os

from alembic import op

revision = '0026'
down_revision = '0025'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0026_planillas_sis_cts.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0026 no se revierte: se restaura desde respaldo')
