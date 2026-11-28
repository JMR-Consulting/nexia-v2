"""Costos: mano de obra directa y CIF (DDL v0.25, D-119).

Revision ID: 0017
Revises: 0016
"""
import os

from alembic import op

revision = '0017'
down_revision = '0016'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0017_costos_mano_obra_cif.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0017 no se revierte: se restaura desde respaldo')
