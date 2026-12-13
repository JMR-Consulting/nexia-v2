"""Cobranzas y detracciones de los honorarios del estudio (DDL v1.01, D-218).

Revision ID: 0093
Revises: 0092
"""
import os

from alembic import op

revision = '0093'
down_revision = '0092'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0093_honorarios_estudio.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0093 no se revierte: se restaura desde respaldo')
