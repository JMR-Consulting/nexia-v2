"""Alta de usuarios desde la aplicación (DDL v0.12, D-097).

Función usuario_crear (SECURITY DEFINER del motor) que crea el usuario con su primer rol en la empresa.

Revision ID: 0004
Revises: 0003
"""
import os

from alembic import op

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0004_alta_usuarios.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0004 no se revierte: se restaura desde respaldo')
