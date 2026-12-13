"""Construcción civil: turno nocturno, contacto con agua y asignación por escolaridad (DDL v1.03, D-221).

Revision ID: 0095
Revises: 0094
"""
import os

from alembic import op

revision = '0095'
down_revision = '0094'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0095_construccion_nocturno_agua_escolaridad.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0095 no se revierte: se restaura desde respaldo')
