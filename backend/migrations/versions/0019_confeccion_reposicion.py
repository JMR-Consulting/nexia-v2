"""NEXIA Confección: reposición de piezas (DDL v0.27, D-121).

Revision ID: 0019
Revises: 0018
"""
import os

from alembic import op

revision = '0019'
down_revision = '0018'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0019_confeccion_reposicion.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0019 no se revierte: se restaura desde respaldo')
