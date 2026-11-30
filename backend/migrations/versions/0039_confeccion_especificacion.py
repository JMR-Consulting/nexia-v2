"""Confección 4.3b: OC del cliente y hoja de especificaciones (DDL v0.47, D-143).

Revision ID: 0039
Revises: 0038
"""
import os

from alembic import op

revision = '0039'
down_revision = '0038'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0039_confeccion_especificacion.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0039 no se revierte: se restaura desde respaldo')
