from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

MODULOS = [('nucleo', 'Núcleo', 'nucleo'), ('costos', 'Motor de costos', 'plataforma'), ('documentos', 'Documentos y eventos', 'plataforma'),
           ('inventario', 'Kárdex único', 'plataforma'), ('acabado', 'Manufactura · Acabado', 'modulo'), ('activo_fijo', 'Activo fijo', 'modulo'), ('agro', 'Agroexportación', 'modulo'), ('almacenes', 'Almacenes', 'modulo'),
           ('caja_negocio', 'Caja del negocio', 'modulo'), ('calidad', 'Manufactura · Calidad', 'modulo'), ('cobranza_cuotas', 'Cobranza de cuotas', 'modulo'), ('comercial', 'Comercial y exportación', 'modulo'),
           ('compras', 'Compras', 'modulo'), ('confeccion', 'Manufactura · Costura', 'modulo'), ('contabilidad', 'Contabilidad', 'modulo'),
           ('corte', 'Manufactura · Corte', 'modulo'), ('estudio', 'Estudio contable', 'modulo'), ('manufactura', 'Manufactura', 'modulo'), ('mi_puesto', 'Mi Puesto', 'modulo'),
           ('planillas', 'Planillas', 'modulo'), ('tesoreria', 'Tesorería', 'modulo'), ('textil', 'Textil', 'modulo'), ('transporte', 'Transporte', 'modulo'), ('ventas', 'Ventas', 'modulo'),
           ('visitas_campo', 'Visitas de campo', 'modulo')]
PERMISOS_ADMIN = sorted({'seguridad.rol.administrar', 'configuracion.documento.administrar', 'configuracion.periodo.administrar', 'contabilidad.plan.administrar',
                         'contabilidad.plantilla.administrar', 'costos.configuracion.administrar', 'documentos.documento.confirmar', 'contabilidad.periodo.cerrar',
                         'contabilidad.asiento.extornar', 'contabilidad.asiento.registrar', 'costos.periodo.cerrar',
                         'nucleo.maestro.administrar', 'compras.comprobante.registrar', 'compras.orden.registrar', 'compras.recepcion.registrar', 'ventas.comprobante.registrar',
                         'nucleo.sire.administrar', 'almacenes.movimiento.registrar', 'costos.objeto.administrar',
                         'confeccion.maestro.administrar', 'confeccion.orden.registrar', 'confeccion.planilla.cerrar', 'confeccion.produccion.registrar',
                         'tesoreria.cuenta.administrar', 'tesoreria.movimiento.registrar', 'planillas.planilla.cerrar',
                         'planillas.trabajador.administrar', 'comercial.pedido.registrar', 'contabilidad.expediente.registrar', 'textil.partida.registrar', 'textil.rollo.auditar', 'manufactura.op.registrar',
                         'agro.maestro.administrar', 'agro.recepcion.registrar', 'agro.calidad.registrar', 'agro.liquidacion.registrar', 'ventas.cpe.administrar',
                         'activo_fijo.activo.administrar', 'activo_fijo.depreciacion.registrar', 'transporte.unidad.administrar', 'transporte.viaje.registrar',
                         'estudio.cartera.administrar', 'estudio.declaracion.registrar', 'estudio.clave_sol.administrar',
                         'caja_negocio.movimiento.registrar', 'caja_negocio.movimiento.anular', 'caja_negocio.maestro.administrar',   # D-259
                         'cobranza_cuotas.cobro.registrar', 'cobranza_cuotas.cobro.anular', 'cobranza_cuotas.maestro.administrar',   # D-260
                         'mi_puesto.cierre.registrar', 'mi_puesto.cierre.anular', 'mi_puesto.maestro.administrar',   # D-264
                         'planillas.planilla.consultar', 'nucleo.auditoria.consultar',  # D-229
                         'visitas_campo.maestro.administrar', 'visitas_campo.tablero.ver'})  # D-270


def test_sesion_devuelve_usuario_empresa_menu_y_permisos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    uid = ejecutar(url_admin_bd, 'SELECT id::text FROM usuario WHERE correo = %s', (e['admin'],))[0][0]
    r = cliente.get('/api/auth/sesion', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    assert r.json() == {'usuario': {'id': uid, 'correo': e['admin'], 'nombre': 'Administrador'},
                        'empresa': {'id': e['id'], 'ruc': e['ruc'], 'razon_social': e['razon_social'], 'moneda_funcional': 'PEN'},
                        'modulos': [{'codigo': c, 'nombre': n, 'capa': k, 'habilitado': k != 'modulo' or c in ('activo_fijo', 'compras', 'contabilidad', 'tesoreria', 'ventas', 'visitas_campo'),
                                     'padre': 'manufactura' if c in ('confeccion', 'corte', 'acabado', 'calidad') else None, 'familia': c == 'manufactura'} for c, n, k in MODULOS],
                        'permisos': PERMISOS_ADMIN}


def test_sesion_menu_refleja_modulo_suspendido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'suspendido' WHERE empresa_id = %s AND modulo = 'tesoreria'", (e['id'],))
    r = cliente.get('/api/auth/sesion', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    # D-103: Compras y Ventas (alcance registro) vienen con Contabilidad
    assert [m['codigo'] for m in r.json()['modulos'] if m['habilitado'] and m['capa'] == 'modulo'] == ['activo_fijo', 'compras', 'contabilidad', 'ventas', 'visitas_campo']


def test_sesion_sin_token_responde_401(cliente):
    r = cliente.get('/api/auth/sesion')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_sesion_con_token_mal_formado_responde_401(cliente):
    r = cliente.get('/api/auth/sesion', headers={'Authorization': 'Bearer abc'})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'token de sesión inválido'}


def test_sesion_de_usuario_que_perdio_el_acceso_responde_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    ejecutar(url_admin_bd, 'DELETE FROM usuario_empresa_rol WHERE usuario_id = (SELECT id FROM usuario WHERE correo = %s)', (e['admin'],))
    r = cliente.get('/api/auth/sesion', headers=cabecera(t))
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX006', 'mensaje': 'el usuario ya no tiene acceso a la empresa'}


def test_la_edicion_contable_activa_estudio_contable_solo_si_la_empresa_es_un_estudio(cliente, url_admin_bd):
    # D-230: una empresa con la edición Contable no ve Estudio contable; un estudio sí, sin costo adicional
    e, est = empresa(url_admin_bd), empresa(url_admin_bd, es_estudio=True)
    modulos = lambda x: [m['codigo'] for m in cliente.get('/api/auth/sesion', headers=cabecera(token(cliente, x['admin']))).json()['modulos']
                         if m['habilitado'] and m['capa'] == 'modulo']
    assert modulos(e) == ['activo_fijo', 'compras', 'contabilidad', 'tesoreria', 'ventas', 'visitas_campo']
    assert modulos(est) == ['activo_fijo', 'compras', 'contabilidad', 'estudio', 'tesoreria', 'ventas', 'visitas_campo']
    assert ejecutar(url_admin_bd, "SELECT edicion, estado FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'estudio'", (est['id'],)) == [('contable', 'activo')]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'estudio'", (e['id'],)) == [(0,)]
