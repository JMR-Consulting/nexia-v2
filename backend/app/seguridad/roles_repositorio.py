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


def permisos(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT codigo, modulo, descripcion, sensible FROM permiso ORDER BY codigo')


_USUARIO = """SELECT u.id::text AS id, u.correo, u.nombre, u.activo,
                     array(SELECT r.codigo FROM usuario_empresa_rol x JOIN rol r ON r.empresa_id = x.empresa_id AND r.id = x.rol_id
                           WHERE x.empresa_id = app_empresa_id() AND x.usuario_id = u.id ORDER BY r.codigo) AS roles
              FROM usuario u"""


def usuarios(conn: Connection) -> list[dict]:
    return filas(conn, _USUARIO + """ WHERE EXISTS (SELECT 1 FROM usuario_empresa_rol x WHERE x.empresa_id = app_empresa_id() AND x.usuario_id = u.id)
                                      ORDER BY u.correo""")


def usuario(conn: Connection, usuario_id: str) -> dict | None:
    return fila(conn, _USUARIO + ' WHERE u.id = CAST(:u AS uuid)', u=usuario_id)


def asignar_rol(conn: Connection, usuario_id: str, rol_id: str, aprobacion: str | None) -> None:
    valor(conn, 'SELECT usuario_rol_asignar(CAST(:u AS uuid), CAST(:r AS uuid), CAST(:a AS uuid))', u=usuario_id, r=rol_id, a=aprobacion)


def revocar_permiso(conn: Connection, rol_id: str, permiso: str) -> None:
    valor(conn, 'SELECT rol_permiso_revocar(CAST(:r AS uuid), :p)', r=rol_id, p=permiso)


def quitar_rol(conn: Connection, usuario_id: str, rol_id: str) -> None:
    valor(conn, 'SELECT usuario_rol_quitar(CAST(:u AS uuid), CAST(:r AS uuid))', u=usuario_id, r=rol_id)


def crear_usuario(conn: Connection, correo: str, nombre: str, clave: str, rol_id: str, aprobacion: str | None) -> str:
    return str(valor(conn, 'SELECT usuario_crear(:c, :n, :k, CAST(:r AS uuid), CAST(:a AS uuid))',
                     c=correo, n=nombre, k=clave, r=rol_id, a=aprobacion))


def sumar_usuario(conn: Connection, correo: str, rol_id: str, aprobacion: str | None) -> str:
    return str(valor(conn, 'SELECT usuario_sumar(:c, CAST(:r AS uuid), CAST(:a AS uuid))', c=correo, r=rol_id, a=aprobacion))


def restablecer_clave(conn: Connection, usuario_id: str, nueva: str) -> None:
    valor(conn, 'SELECT usuario_restablecer_clave(CAST(:u AS uuid), :n)', u=usuario_id, n=nueva)
