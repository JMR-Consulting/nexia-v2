"""Textil X.3: rollos crudos, auditoría por defectos y merma de tejido (DDL v0.54, D-152).

Revision ID: 0046
Revises: 0045
"""
import os

from alembic import op

revision = '0046'
down_revision = '0045'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0046_textil_rollos_crudos.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0046 no se revierte: se restaura desde respaldo')
