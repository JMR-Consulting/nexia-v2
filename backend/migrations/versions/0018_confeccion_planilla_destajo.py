"""NEXIA Confección: planilla semanal del destajo (DDL v0.26, D-120).

Revision ID: 0018
Revises: 0017
"""
import os

from alembic import op

revision = '0018'
down_revision = '0017'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0018_confeccion_planilla_destajo.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0018 no se revierte: se restaura desde respaldo')
