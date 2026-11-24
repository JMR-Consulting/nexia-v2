"""SQL de administración de roles (solo en repositorios, parametrizado). Toda escritura pasa por las funciones de la base
que exigen seguridad.rol.administrar, impiden ampliar un rol propio y piden aprobación para permisos sensibles (367)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

_ROL = """SELECT r.id::text AS id, r.codigo,
                 coalesce(array(SELECT p.permiso FROM rol_permiso p WHERE p.empresa_id = r.empresa_id AND p.rol_id = r.id ORDER BY p.permiso), '{}') AS permisos,
                 (SELECT count(*) FROM usuario_empresa_rol u WHERE u.empresa_id = r.empresa_id AND u.rol_id = r.id)::int AS usuarios
          FROM rol r"""


def roles(conn: Connection) -> list[dict]:
    return filas(conn, _ROL + ' ORDER BY r.codigo')


def rol(conn: Connection, rol_id: str) -> dict | None:
    return fila(conn, _ROL + ' WHERE r.id = CAST(:r AS uuid)', r=rol_id)


def crear_rol(conn: Connection, codigo: str) -> str:
    return str(valor(conn, 'SELECT rol_crear(:c)', c=codigo))


def otorgar_permiso(conn: Connection, rol_id: str, permiso: str, aprobacion: str | None) -> None:
    valor(conn, 'SELECT rol_permiso_otorgar(CAST(:r AS uuid), :p, CAST(:a AS uuid))', r=rol_id, p=permiso, a=aprobacion)


def permiso_existe(conn: Connection, permiso: str) -> bool:
    return bool(valor(conn, 'SELECT EXISTS (SELECT 1 FROM permiso WHERE codigo = :p)', p=permiso))
