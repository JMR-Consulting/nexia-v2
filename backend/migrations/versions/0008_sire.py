"""Conexión con SUNAT SIRE: credenciales cifradas y propuesta cargada (DDL v0.16, D-106).

Revision ID: 0008
Revises: 0007
"""
import os

from alembic import op

revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0008_sire.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0008 no se revierte: se restaura desde respaldo')
