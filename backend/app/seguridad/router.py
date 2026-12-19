"""Autenticación: inicio de sesión, selector de empresa, cierre y datos de la sesión (menú dinámico)."""
from fastapi import APIRouter, Depends, Request, Response

from app.comun.limite import registrar_intento
from app.comun.sesion import token_actual
from app.config import configuracion
from app.db import transaccion
from app.seguridad import repositorio as repo
from app.seguridad.esquemas import CambioClave, CambioEmpresa, Login

router = APIRouter(prefix='/api/auth', tags=['autenticación'])


@router.post('/login')
def login(datos: Login, request: Request):
    cfg = configuracion()
    registrar_intento(f'{request.client.host if request.client else "-"}:{datos.correo.lower()}', cfg.intentos_login_por_minuto)
    # D-228: la IP la informa el proxy y se puede falsear; el correo tiene además su propio tope, sea cual sea la IP
    registrar_intento(f'correo:{datos.correo.lower()}', cfg.intentos_login_por_minuto * 2)
    with transaccion() as conn:
        token = repo.abrir_sesion(conn, datos.correo, datos.clave, cfg.horas_sesion)
    with transaccion() as conn:
        empresas = repo.empresas_de_sesion(conn, token)
    return {'token': token, 'empresas': empresas}


@router.post('/empresa')
def elegir_empresa(datos: CambioEmpresa, token: str = Depends(token_actual)):
    with transaccion() as conn:
        nuevo = repo.cambiar_empresa(conn, token, datos.ruc)
    with transaccion() as conn:
        empresas = repo.empresas_de_sesion(conn, nuevo)
    return {'token': nuevo, 'empresas': empresas}


@router.get('/empresas')
def empresas(token: str = Depends(token_actual)):
    with transaccion() as conn:
        return repo.empresas_de_sesion(conn, token)


@router.post('/logout', status_code=204)
def logout(token: str = Depends(token_actual)):
    with transaccion() as conn:
        repo.cerrar_sesion(conn, token)
    return Response(status_code=204)


@router.get('/sesion')
def sesion(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return {'usuario': repo.usuario_actual(conn), 'empresa': repo.empresa_actual(conn),
                'modulos': repo.modulos(conn), 'permisos': repo.permisos(conn)}


@router.post('/clave', status_code=204)
def cambiar_clave(datos: CambioClave, token: str = Depends(token_actual)):
    """D-229 (P-106): el usuario cambia su clave con la actual; se cierran todas sus sesiones, también esta."""
    with transaccion(token) as conn:
        repo.cambiar_clave(conn, datos.actual, datos.nueva)
    return Response(status_code=204)
