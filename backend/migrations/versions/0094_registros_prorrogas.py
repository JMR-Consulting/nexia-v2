"""Registros electrónicos (Anexo II) y prórrogas por cliente en el estudio contable (DDL v1.02, D-219).

Revision ID: 0094
Revises: 0093
"""
import os

from alembic import op

revision = '0094'
down_revision = '0093'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0094_registros_prorrogas.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0094 no se revierte: se restaura desde respaldo')
