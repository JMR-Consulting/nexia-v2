"""Seguridad: catálogo de permisos, roles con sus permisos y usuarios con sus roles (etapa 2.2)."""
from fastapi import APIRouter, Depends, Path, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import lectura, token_actual
from app.db import transaccion
from app.seguridad import roles_repositorio as repo

router = APIRouter(prefix='/api/seguridad', dependencies=[Depends(lectura('seguridad.rol.administrar'))], tags=['seguridad'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class RolNuevo(Estricto):
    codigo: str = Field(pattern=r'^[a-z_]{2,40}$')


class PermisoOtorgado(Estricto):
    permiso: str = Field(pattern=r'^[a-z_]+(\.[a-z_]+){1,3}$', max_length=80)
    aprobacion_id: str | None = Field(default=None, pattern=UUID_RE)


@router.get('/roles')
def listar_roles(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.roles(conn)


@router.post('/roles', status_code=201)
def crear_rol(datos: RolNuevo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.rol(conn, repo.crear_rol(conn, datos.codigo))


@router.post('/roles/{rol_id}/permisos')
def otorgar_permiso(datos: PermisoOtorgado, rol_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        if repo.rol(conn, rol_id) is None:
            raise ErrorNegocio(404, 'NX013', 'rol inexistente')
        if not repo.permiso_existe(conn, datos.permiso):
            raise ErrorNegocio(422, 'DATOS', 'permiso inexistente')
        repo.otorgar_permiso(conn, rol_id, datos.permiso, datos.aprobacion_id)
        return repo.rol(conn, rol_id)


class RolAsignado(Estricto):
    rol_id: str = Field(pattern=UUID_RE)
    aprobacion_id: str | None = Field(default=None, pattern=UUID_RE)


@router.get('/permisos')
def catalogo_permisos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.permisos(conn)


@router.get('/usuarios')
def listar_usuarios(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.usuarios(conn)


@router.post('/usuarios/{usuario_id}/roles')
def asignar_rol(datos: RolAsignado, usuario_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        if repo.usuario(conn, usuario_id) is None:
            raise ErrorNegocio(404, 'NX013', 'usuario inexistente')
        if repo.rol(conn, datos.rol_id) is None:
            raise ErrorNegocio(404, 'NX013', 'rol inexistente')
        repo.asignar_rol(conn, usuario_id, datos.rol_id, datos.aprobacion_id)
        return repo.usuario(conn, usuario_id)


@router.delete('/roles/{rol_id}/permisos/{permiso}')
def revocar_permiso(rol_id: str = Path(pattern=UUID_RE), permiso: str = Path(pattern=r'^[a-z_]+(\.[a-z_]+){1,3}$', max_length=80),
                    token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        if repo.rol(conn, rol_id) is None:
            raise ErrorNegocio(404, 'NX013', 'rol inexistente')
        repo.revocar_permiso(conn, rol_id, permiso)
        return repo.rol(conn, rol_id)


@router.delete('/usuarios/{usuario_id}/roles/{rol_id}')
def quitar_rol(usuario_id: str = Path(pattern=UUID_RE), rol_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        if repo.usuario(conn, usuario_id) is None:
            raise ErrorNegocio(404, 'NX013', 'usuario inexistente')
        repo.quitar_rol(conn, usuario_id, rol_id)
        return repo.usuario(conn, usuario_id)


class UsuarioNuevo(Estricto):
    correo: str = Field(pattern=r'^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$', max_length=254)
    nombre: str = Field(min_length=1, max_length=120)
    clave: str = Field(min_length=10, max_length=72)
    rol_id: str = Field(pattern=UUID_RE)
    aprobacion_id: str | None = Field(default=None, pattern=UUID_RE)

    @field_validator('correo')
    @classmethod
    def minusculas(cls, v: str) -> str:
        return v.lower()


@router.post('/usuarios', status_code=201)
def crear_usuario(datos: UsuarioNuevo, token: str = Depends(token_actual)):
    """D-097: alta de un usuario con su primer rol en la empresa de la sesión; la clave se guarda solo como hash (bcrypt)."""
    with transaccion(token) as conn:
        if repo.rol(conn, datos.rol_id) is None:
            raise ErrorNegocio(404, 'NX013', 'rol inexistente')
        nuevo = repo.crear_usuario(conn, datos.correo, datos.nombre, datos.clave, datos.rol_id, datos.aprobacion_id)
        return repo.usuario(conn, nuevo)


class UsuarioExistente(Estricto):
    correo: str = Field(pattern=r'^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$', max_length=254)
    rol_id: str = Field(pattern=UUID_RE)
    aprobacion_id: str | None = Field(default=None, pattern=UUID_RE)

    @field_validator('correo')
    @classmethod
    def minusculas(cls, v: str) -> str:
        return v.lower()


@router.post('/usuarios/asignacion', status_code=201)
def sumar_usuario(datos: UsuarioExistente, token: str = Depends(token_actual)):
    """D-173 (P-53, Pablo 03/12): un usuario que ya está en NEX.IA (p. ej. el contador externo) se suma a la empresa de la sesión con un rol,
    por su correo y sin invitación; entra con su misma clave y elige la empresa al ingresar."""
    with transaccion(token) as conn:
        if repo.rol(conn, datos.rol_id) is None:
            raise ErrorNegocio(404, 'NX013', 'rol inexistente')
        return repo.usuario(conn, repo.sumar_usuario(conn, datos.correo, datos.rol_id, datos.aprobacion_id))


class ClaveRestablecida(Estricto):
    nueva: str = Field(min_length=10, max_length=72)


@router.post('/usuarios/{usuario_id}/clave', status_code=204)
def restablecer_clave(datos: ClaveRestablecida, usuario_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """D-229 (P-106): el administrador restablece la clave de un usuario de su empresa y le cierra todas las sesiones."""
    with transaccion(token) as conn:
        repo.restablecer_clave(conn, usuario_id, datos.nueva)
    return Response(status_code=204)
