"""Utilidades de preparación que no son lo que se prueba: empresas configuradas, usuarios y sesiones.

Cada prueba crea su propia empresa con un RUC único para no depender de otras pruebas.
"""
import itertools
import os
import random
import sys
import uuid

import psycopg2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))
from configurar_empresa import configurar  # noqa: E402

_seq = itertools.count(random.randint(1, 9_000_000))


def ruc_nuevo() -> str:
    return f'20{next(_seq) % 1_000_000_000:09d}'


def ruc_padron() -> str:
    """RUC con dígito verificador válido y prefijo 209 (no usado por otras pruebas) para filas del padrón de SUNAT, que es global."""
    from app.comun.ruc import ruc_valido
    base = f'209{random.randint(0, 9_999_999):07d}'
    return next(base + str(d) for d in range(10) if ruc_valido(base + str(d)))


def correo_nuevo(prefijo='usuario') -> str:
    return f'{prefijo}.{uuid.uuid4().hex[:10]}@prueba.pe'


def admin(url):
    return psycopg2.connect(url)


def empresa(url, clave='Clave-prueba-123', supervisor=True, edicion='contable', anio=2026, es_estudio=False) -> dict:
    """Empresa con administrador-contador y supervisor; devuelve sus datos de acceso. es_estudio activa Estudio contable (D-230)."""
    ruc, a, s = ruc_nuevo(), correo_nuevo('admin'), correo_nuevo('super')
    c = admin(url)
    eid = configurar(c, ruc, f'Empresa {ruc} S.A.C.', a, clave, 'Administrador', s if supervisor else None, clave if supervisor else None, edicion, anio, es_estudio)
    c.commit(); c.close()
    return {'id': str(eid), 'ruc': ruc, 'admin': a, 'supervisor': s, 'clave': clave, 'razon_social': f'Empresa {ruc} S.A.C.'}


def usuario_con_rol(url, empresa_id, rol='consulta', clave='Clave-prueba-123') -> str:
    correo = correo_nuevo(rol)
    c = admin(url); k = c.cursor()
    k.execute("INSERT INTO usuario (correo, nombre, clave_hash) VALUES (%s,%s,crypt(%s, gen_salt('bf',4))) RETURNING id", (correo, rol, clave)); u = k.fetchone()[0]
    k.execute("INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE empresa_id=%s AND codigo=%s", (empresa_id, u, empresa_id, rol))
    c.commit(); c.close()
    return correo


def token(cliente, correo, clave='Clave-prueba-123') -> str:
    r = cliente.post('/api/auth/login', json={'correo': correo, 'clave': clave})
    assert r.status_code == 200, r.text
    return r.json()['token']


def cabecera(t: str) -> dict:
    return {'Authorization': f'Bearer {t}'}


def ejecutar(url, sql_texto, args=()):
    c = admin(url); k = c.cursor(); k.execute(sql_texto, args)
    r = k.fetchall() if k.description else None
    c.commit(); c.close()
    return r
