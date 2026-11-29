"""Planillas: avisos de contratos por correo (DDL v0.37, D-132).

Revision ID: 0029
Revises: 0028
"""
import os

from alembic import op

revision = '0029'
down_revision = '0028'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0029_avisos_correo.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0029 no se revierte: se restaura desde respaldo')
