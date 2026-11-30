"""Construcción civil según el convenio 2026 (DDL v0.45, D-141).

Revision ID: 0037
Revises: 0036
"""
import os

from alembic import op

revision = '0037'
down_revision = '0036'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0037_construccion_civil_convenio.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0037 no se revierte: se restaura desde respaldo')
