"""SQL de sesiones y contexto (solo en repositorios, parametrizado)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def abrir_sesion(conn: Connection, correo: str, clave: str, horas: int) -> str:
    return valor(conn, 'SELECT sesion_abrir_predeterminada(:c, :k, :h)', c=correo, k=clave, h=horas)


def empresas_de_sesion(conn: Connection, token: str) -> list[dict]:
    return filas(conn, 'SELECT empresa_id::text AS id, ruc, razon_social, actual FROM sesion_empresas(:t)', t=token)


def cambiar_empresa(conn: Connection, token: str, ruc: str) -> str:
    return valor(conn, 'SELECT sesion_cambiar_empresa(:t, :r)', t=token, r=ruc)


def cerrar_sesion(conn: Connection, token: str) -> None:
    valor(conn, 'SELECT sesion_cerrar(:t)', t=token)


def usuario_actual(conn: Connection) -> dict:
    return fila(conn, 'SELECT id::text AS id, correo, nombre FROM usuario WHERE id = app_usuario_id()')


def empresa_actual(conn: Connection) -> dict:
    return fila(conn, 'SELECT id::text AS id, ruc, razon_social, moneda_funcional FROM empresa WHERE id = app_empresa_id()')


def modulos(conn: Connection) -> list[dict]:
    """D-155: el submódulo se muestra con su familia (Manufactura · Costura); la familia trae «familia» en verdadero y no se contrata sola."""
    return filas(conn, """SELECT m.codigo, coalesce(f.nombre || ' · ', '') || m.nombre AS nombre, m.capa, modulo_habilitado(m.codigo) AS habilitado, m.padre,
                                 EXISTS (SELECT 1 FROM modulo s WHERE s.padre = m.codigo) AS familia
                          FROM modulo m LEFT JOIN modulo f ON f.codigo = m.padre
                          ORDER BY CASE m.capa WHEN 'nucleo' THEN 0 WHEN 'plataforma' THEN 1 ELSE 2 END, m.codigo""")


def permisos(conn: Connection) -> list[str]:
    return [r['permiso'] for r in filas(conn, """SELECT DISTINCT r.permiso FROM usuario_empresa_rol u
                                                 JOIN rol_permiso r ON r.empresa_id = u.empresa_id AND r.rol_id = u.rol_id
                                                 WHERE u.empresa_id = app_empresa_id() AND u.usuario_id = app_usuario_id()
                                                 ORDER BY 1""")]


def cambiar_clave(conn: Connection, actual: str, nueva: str) -> None:
    valor(conn, 'SELECT usuario_cambiar_clave(:a, :n)', a=actual, n=nueva)
