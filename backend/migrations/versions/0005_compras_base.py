"""Base de Compras (DDL v0.13, D-101): tasas tributarias, catálogos SUNAT, guarda de módulo y tablas compra y compra_linea.

Revision ID: 0005
Revises: 0004
"""
import os

from alembic import op

revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0005_compras_base.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0005 no se revierte: se restaura desde respaldo')
