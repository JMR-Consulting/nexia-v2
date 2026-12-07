"""Agroexportación: cuentas del campo y edición NEXIA Agro (DDL v0.82, D-190).

Revision ID: 0074
Revises: 0073
"""
import os

from alembic import op

revision = '0074'
down_revision = '0073'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0074_agro_cuentas_campana.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0074 no se revierte: se restaura desde respaldo')
