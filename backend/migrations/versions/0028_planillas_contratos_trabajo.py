"""Planillas: perfil laboral de la empresa y contratos de trabajo (DDL v0.36, D-131).

Revision ID: 0028
Revises: 0027
"""
import os

from alembic import op

revision = '0028'
down_revision = '0027'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0028_planillas_contratos_trabajo.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0028 no se revierte: se restaura desde respaldo')
