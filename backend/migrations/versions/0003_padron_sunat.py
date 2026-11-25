"""Padrón reducido del RUC de SUNAT (DDL v0.11, D-095).

Tablas globales de solo lectura para la aplicación con los datos públicos de SUNAT; se cargan con
scripts/importar_padron_sunat.py. Sirven para completar y verificar clientes y proveedores.

Revision ID: 0003
Revises: 0002
"""
import os

from alembic import op

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0003_padron_sunat.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0003 no se revierte: se restaura desde respaldo')
