"""Rectificación de la DAM por notas de exportación, cargos del banco y datos generales de la empresa (DDL v0.89, D-201 a D-203).

Revision ID: 0081
Revises: 0080
"""
import os

from alembic import op

revision = '0081'
down_revision = '0080'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0081_rectificacion_dam_cargos_banco_empresa.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0081 no se revierte: se restaura desde respaldo')
