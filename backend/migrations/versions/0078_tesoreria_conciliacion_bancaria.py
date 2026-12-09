"""Tesorería: conciliación bancaria (DDL v0.86, D-196).

Revision ID: 0078
Revises: 0077
"""
import os

from alembic import op

revision = '0078'
down_revision = '0077'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0078_tesoreria_conciliacion_bancaria.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0078 no se revierte: se restaura desde respaldo')
