from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_lista_los_roles_de_la_empresa_con_permisos_y_usuarios(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ids = dict(ejecutar(url_admin_bd, 'SELECT codigo, id::text FROM rol WHERE empresa_id = %s', (e['id'],)))
    r = cliente.get('/api/seguridad/roles', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    assert r.json() == [
        {'id': ids['administrador'], 'codigo': 'administrador', 'usuarios': 1,
         'permisos': ['activo_fijo.activo.administrar', 'activo_fijo.depreciacion.registrar', 'agro.calidad.registrar', 'agro.liquidacion.registrar', 'agro.maestro.administrar', 'agro.recepcion.registrar',
                      'caja_negocio.maestro.administrar', 'caja_negocio.movimiento.anular', 'caja_negocio.movimiento.registrar', 'cobranza_cuotas.cobro.anular', 'cobranza_cuotas.cobro.registrar', 'cobranza_cuotas.maestro.administrar',
                      'comercial.pedido.registrar', 'compras.orden.registrar', 'compras.recepcion.registrar', 'confeccion.maestro.administrar', 'configuracion.documento.administrar', 'configuracion.periodo.administrar',
                      'contabilidad.plan.administrar', 'contabilidad.plantilla.administrar', 'costos.configuracion.administrar', 'estudio.cartera.administrar', 'estudio.clave_sol.administrar', 'estudio.declaracion.registrar',
                      'manufactura.op.registrar', 'mi_puesto.cierre.anular', 'mi_puesto.cierre.registrar', 'mi_puesto.maestro.administrar', 'nucleo.auditoria.consultar', 'nucleo.maestro.administrar',
                      'nucleo.sire.administrar', 'seguridad.rol.administrar', 'textil.partida.registrar', 'textil.rollo.auditar', 'transporte.unidad.administrar', 'transporte.viaje.registrar',
                      'ventas.cpe.administrar', 'visitas_campo.maestro.administrar', 'visitas_campo.tablero.ver']},
        {'id': ids['consulta'], 'codigo': 'consulta', 'usuarios': 0, 'permisos': []},
        {'id': ids['contador'], 'codigo': 'contador', 'usuarios': 1,
         'permisos': ['activo_fijo.depreciacion.registrar', 'agro.calidad.registrar', 'agro.liquidacion.registrar', 'agro.recepcion.registrar', 'almacenes.movimiento.registrar', 'caja_negocio.movimiento.anular',
                      'caja_negocio.movimiento.registrar', 'cobranza_cuotas.cobro.anular', 'cobranza_cuotas.cobro.registrar', 'comercial.pedido.registrar', 'compras.comprobante.registrar', 'compras.orden.registrar',
                      'compras.recepcion.registrar', 'confeccion.orden.registrar', 'confeccion.planilla.cerrar', 'confeccion.produccion.registrar', 'configuracion.periodo.administrar', 'contabilidad.asiento.extornar',
                      'contabilidad.asiento.registrar', 'contabilidad.expediente.registrar', 'contabilidad.periodo.cerrar', 'costos.objeto.administrar', 'costos.periodo.cerrar', 'documentos.documento.confirmar',
                      'estudio.cartera.administrar', 'estudio.declaracion.registrar', 'manufactura.op.registrar', 'mi_puesto.cierre.anular', 'mi_puesto.cierre.registrar', 'planillas.planilla.cerrar',
                      'planillas.planilla.consultar', 'planillas.trabajador.administrar', 'tesoreria.cuenta.administrar', 'tesoreria.movimiento.registrar', 'textil.partida.registrar', 'textil.rollo.auditar',
                      'transporte.viaje.registrar', 'ventas.comprobante.registrar']},
        {'id': ids['digitador'], 'codigo': 'digitador', 'usuarios': 0, 'permisos': ['confeccion.produccion.registrar']},
        {'id': ids['jefe_taller'], 'codigo': 'jefe_taller', 'usuarios': 0, 'permisos': ['confeccion.orden.registrar', 'confeccion.produccion.registrar']},
        {'id': ids['supervisor'], 'codigo': 'supervisor', 'usuarios': 1,
         'permisos': ['configuracion.periodo.reabrir', 'costos.objeto.reabrir', 'costos.operacion.compensar', 'documentos.documento.anular',
                      'documentos.evento.descartar', 'nucleo.auditoria.consultar', 'plataforma.licencia.administrar', 'seguridad.rol.administrar', 'visitas_campo.tablero.ver']},
        {'id': ids['visitador'], 'codigo': 'visitador', 'usuarios': 0, 'permisos': ['visitas_campo.visita.marcar']}]


def test_no_muestra_roles_de_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    ids_b = {x for (x,) in ejecutar(url_admin_bd, 'SELECT id::text FROM rol WHERE empresa_id = %s', (b['id'],))}
    r = cliente.get('/api/seguridad/roles', headers=cabecera(token(cliente, a['admin'])))
    assert r.status_code == 200
    assert {x['id'] for x in r.json()} & ids_b == set()


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/seguridad/roles')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
