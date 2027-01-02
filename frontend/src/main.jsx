import { CompraNueva, Compras } from './compras.jsx'
import { OrdenesCompra } from './ordenes_compra.jsx'
import { SireConciliacion, SireCredenciales } from './sire.jsx'
import { CapitalTitulos, CuentasEfectivo, EstadosFinancieros, RubrosEeff } from './eeff.jsx'
import { ComunicacionesBaja, EmisionElectronica, VentaNueva, Ventas } from './ventas.jsx'
import { GuiasRemision } from './guias.jsx'
import { ComprobantesPercepcion, ComprobantesRetencion, ReversionesCre } from './retenciones.jsx'
import { Existencias, InventarioFisico, InventarioInicial, KardexValorizado, TransferenciaAlmacen, ValeSalida } from './almacen.jsx'
import { ManoObraCif, OrdenDetalle, Ordenes } from './costos.jsx'
import { ModeloFicha, Modelos, Operaciones, Operarios, OrdenServicioDetalle, OrdenServicioNueva, OrdenesServicio, ParametrosTaller, RecepcionNueva, RegistroCupones, HorasDia, Destajo, Calidad, PlanillaDestajo, PlanillaDetalle, RiesgoLaboral, TableroTaller, RequerimientosComercial } from './confeccion.jsx'
import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { api, fijarToken, sesionActual, soles, tokenActual } from './api.js'
import { Login, SelectorEmpresa } from './acceso.jsx'
import { Error } from './comunes.jsx'
import { DiferenciaCambio, DocumentoPlantilla, PlantillaDetalle, Plantillas } from './motor.jsx'
import { AsientoDetalle, AsientoNuevo, Asientos, Balance, Consulta, Diario, Documentos, Items, Maestro, Mayor, Periodos, PlanCuentas, Roles, Tablero, Usuarios, MiClave, Terceros, Trazabilidad } from './paginas.jsx'
import { Bancarizacion, CajaBancos, Cartera, ConciliacionBancaria, ControlCartera, PagoTributos } from './tesoreria.jsx'
import { Beneficios, Liquidaciones, ConstruccionCivil, DescansosMedicos, ParametrosPlanilla, PerfilLaboral, PlanillaMes, TRegistro, Trabajadores, VencimientosContratos } from './planillas.jsx'
import { DatosEmpresa } from './empresa.jsx'
import { ActivosFijos, ClasesActivo, CuadroDepreciacion, DepreciacionActivos } from './activo_fijo.jsx'
import { CostoKilometro, MantenimientoTransporte, TarifasTransporte, UnidadesTransporte, ViajesTransporte } from './transporte.jsx'
import { Pedidos, RectificacionesDam, TableroComercial, ToleranciasEmbarque } from './comercial.jsx'
import { Drawback } from './drawback.jsx'
import { Expedientes } from './expedientes.jsx'
import { CargaInicial } from './carga_inicial.jsx'
import { GuiasSinFactura, NoHabidos, Requerimientos, MisVencimientos } from './requerimientos.jsx'
import { EtapasProduccion, OrdenesProduccion } from './manufactura.jsx'
import { DescuentosTaller, OrdenesServicioTaller } from './talleres.jsx'
import { OrdenesCorte } from './corte.jsx'
import { ControlProduccion, CostoMinuto, MinutosColaborador, PedidosPorProducir, ProductosEnProceso, TableroManufactura } from './produccion.jsx'
import { CalidadProduccion } from './calidad_produccion.jsx'
import { DefectosTextil, IngresoHilo, Partidas, TableroTextil, ToleranciasMerma } from './textil.jsx'
import { CampoCosecha, FichaProducto, Fundos, LiquidacionesProductor, PalletsDespacho, Presentaciones, ProcesoPacking, RecepcionBalanza, TableroAgro } from './agro.jsx'
import { Licencias } from './licencias.jsx'
import { AvisosEstudio, CalendarioEstudio, ClientesEstudio, PanelEstudio, TareasEstudio } from './estudio.jsx'
import { CajaNegocio, ConfigCajaNegocio } from './caja_negocio.jsx'
import { CobranzaCuotas, ConfigCobranzaCuotas, HojaCobranza } from './cobranza_cuotas.jsx'
import { AuditoriaPle } from './auditoria_ple.jsx'
import { ConfigMiPuesto, DeudasPuesto, MiPuesto } from './mi_puesto.jsx'
import { LugaresVisitas, MapaVisitas, MiRutaVisitas, ReporteVisitas, RutasVisitas } from './visitas_campo.jsx'
import './estilos.css'

// Menú por área de trabajo, en el lenguaje del negocio. Cada grupo declara el módulo que lo habilita: lo no contratado no se
// muestra (D-053). Las rutas no cambian; solo el orden y los nombres.
// D-229: consultas que exigen permiso de lectura; sin él no aparecen en el menú
const PERMISO_GRUPO = { Planillas: 'planillas.planilla.consultar' }
const PERMISO_ITEM = { 'mi-ruta': 'visitas_campo.visita.marcar', 'mapa-visitas': 'visitas_campo.tablero.ver', 'reporte-visitas': 'visitas_campo.tablero.ver',
  'rutas-visitas': 'visitas_campo.maestro.administrar', 'lugares-visitas': 'visitas_campo.maestro.administrar', auditoria: 'nucleo.auditoria.consultar', usuarios: 'seguridad.rol.administrar', roles: 'seguridad.rol.administrar' }

const MENU = [
  { grupo: 'Inicio', icono: 'inicio', modulo: 'nucleo', items: [['tablero', 'Tablero']] },
  { grupo: 'Caja del negocio', icono: 'tesoreria', modulo: 'caja_negocio', items: [['caja-negocio', 'Caja del día'], ['configurar-caja-negocio', 'Configurar mi negocio']] },
  { grupo: 'Cobranza de cuotas', icono: 'tesoreria', modulo: 'cobranza_cuotas', items: [['cobranza-cuotas', 'Cobranza del día'], ['hoja-cobranza-cuotas', 'Hoja de control'], ['configurar-cobranza-cuotas', 'Configurar la cobranza']] },
  { grupo: 'Mi Puesto', icono: 'tesoreria', modulo: 'mi_puesto', items: [['mi-puesto', 'Mi día'], ['mi-puesto-deudas', 'Deudas'], ['configurar-mi-puesto', 'Configurar el puesto']] },
  { grupo: 'Visitas de campo', icono: 'transporte', modulo: 'visitas_campo', items: [['mi-ruta', 'Mi ruta de hoy'], ['mapa-visitas', 'Mapa del día'], ['rutas-visitas', 'Rutas del día'], ['reporte-visitas', 'Reporte de visitas'], ['lugares-visitas', 'Lugares a visitar']] },
  { grupo: 'Estudio contable', icono: 'contabilidad', modulo: 'estudio', items: [['panel-estudio', 'Panel de declaraciones'], ['calendario-estudio', 'Calendario'], ['tareas-estudio', 'Tareas'], ['clientes-estudio', 'Clientes del estudio'], ['avisos-estudio', 'Avisos de vencimiento']] },
  { grupo: 'Textil', icono: 'textil', modulo: 'textil', items: [['tablero-textil', 'Tablero textil'], ['partidas', 'Partidas'], ['ingreso-hilo', 'Ingreso de hilo'], ['tolerancias-merma', 'Tolerancias de merma'], ['defectos-textil', 'Tabla de defectos']] },
  { grupo: 'Manufactura', icono: 'taller', modulo: 'manufactura', items: [['tablero-manufactura', 'Tablero de manufactura'], ['pedidos-producir', 'Pedidos por producir'], ['ordenes-produccion', 'Órdenes de producción'], ['ordenes-servicio-taller', 'Órdenes de servicio a talleres'], ['control-produccion', 'Control de producción'], ['minutos-colaborador', 'Minutos por colaborador'], ['costo-minuto', 'Costo minuto del mes'], ['productos-proceso', 'Productos en proceso'], ['etapas-produccion', 'Etapas de producción'], ['descuentos-taller', 'Descuentos y cláusulas para talleres']] },
  { grupo: 'Manufactura · Corte', icono: 'taller', modulo: 'corte', items: [['ordenes-corte', 'Órdenes de corte']] },
  { grupo: 'Manufactura · Calidad', icono: 'taller', modulo: 'calidad', items: [['calidad-produccion', 'Inspecciones y defectos']] },
  { grupo: 'Manufactura · Costura', icono: 'taller', modulo: 'confeccion', items: [['tablero-taller', 'Tablero del taller'], ['pedidos-por-producir', 'Pedidos por producir'], ['ordenes-servicio', 'Órdenes de servicio'], ['cupones', 'Registro de cupones'], ['horas', 'Horas del día'], ['destajo', 'Destajo de la semana'], ['planilla-destajo', 'Planilla del destajo'], ['riesgo-laboral', 'Riesgo laboral del destajo'], ['calidad', 'Calidad interna'], ['modelos', 'Modelos'], ['operaciones', 'Operaciones de costura'], ['operarios', 'Operarios y líneas'], ['parametros-taller', 'Parámetros del taller']] },
  { grupo: 'Agroexportación', icono: 'agro', modulo: 'agro', items: [['tablero-agro', 'Tablero de agroexportación'], ['recepcion-balanza', 'Recepción en balanza'], ['liquidacion-productor', 'Liquidación al productor'], ['proceso-packing', 'Proceso y empaque'], ['pallets-despacho', 'Pallets y despacho'], ['fundos', 'Fundos, lotes y campañas'], ['campo-cosecha', 'Campo y cosecha propia'], ['ficha-producto', 'Ficha, precios y defectos'], ['presentaciones', 'Presentaciones de caja']] },
  { grupo: 'Comercial y exportación', icono: 'comercial', modulo: 'comercial', items: [['tablero-comercial', 'Tablero comercial'], ['pedidos', 'Pedidos de clientes'], ['tolerancias-embarque', 'Tolerancia de embarque'], ['rectificaciones-dam', 'Rectificación de la DAM'], ['drawback', 'Drawback']] },
  { grupo: 'Ventas', icono: 'ventas', modulo: 'ventas', items: [['venta-nueva', 'Registrar venta'], ['ventas', 'Comprobantes de venta'], ['sire-ventas', 'Conciliación con SIRE'], ['emision-electronica', 'Emisión electrónica'], ['bajas', 'Comunicaciones de baja'], ['guias', 'Guías de remisión'], ['retenciones', 'Comprobantes de retención'], ['percepciones', 'Comprobantes de percepción'], ['reversiones', 'Reversión de retenciones y percepciones']] },
  { grupo: 'Compras', icono: 'compras', modulo: 'compras', items: [['ordenes-compra', 'Órdenes de compra'], ['compra-nueva', 'Registrar compra'], ['compras', 'Comprobantes de compra'], ['sire-compras', 'Conciliación con SIRE']] },
  { grupo: 'Tesorería', icono: 'tesoreria', modulo: 'tesoreria', items: [['por-cobrar', 'Por cobrar'], ['por-pagar', 'Por pagar'], ['caja-bancos', 'Caja y bancos'], ['conciliacion-bancaria', 'Conciliación bancaria'], ['pago-tributos', 'Pago de tributos'], ['control-cartera', 'Cartera contra contabilidad'], ['bancarizacion', 'Bancarización']] },
  { grupo: 'Planillas', icono: 'planillas', modulo: 'planillas', items: [['planilla-mes', 'Planilla del mes'], ['construccion-civil', 'Construcción civil'], ['beneficios', 'Gratificaciones y CTS'], ['liquidaciones', 'Liquidaciones'], ['descansos-medicos', 'Descansos médicos'], ['trabajadores', 'Trabajadores'], ['t-registro', 'T-Registro'], ['vencimientos', 'Vencimientos de contratos'], ['perfil-laboral', 'Perfil laboral'], ['parametros-planilla', 'Parámetros']] },
  { grupo: 'Almacén', icono: 'almacen', modulo: 'almacenes', items: [['existencias', 'Existencias'], ['kardex-valorizado', 'Kárdex valorizado'], ['vale-salida', 'Vale de salida'], ['transferencia-almacen', 'Transferencia entre almacenes'], ['inventario-inicial', 'Inventario inicial'], ['inventario-fisico', 'Inventario físico']] },
  { grupo: 'Costos', icono: 'costos', modulo: 'costos', items: [['ordenes', 'Órdenes y proyectos'], ['mano-obra-cif', 'Mano de obra y CIF'], ['costos', 'Resumen de costos del periodo']] },
  { grupo: 'Transporte', icono: 'transporte', modulo: 'transporte', items: [['viajes-transporte', 'Viajes'], ['costo-kilometro', 'Costo por kilómetro'], ['tarifas-transporte', 'Tarifas por ruta'], ['mantenimiento-transporte', 'Mantenimiento preventivo'], ['unidades-transporte', 'Unidades de la flota']] },
  { grupo: 'Activo fijo', icono: 'activo', modulo: 'activo_fijo', items: [['activos-fijos', 'Registro de activos'], ['depreciacion-activos', 'Depreciación del periodo'], ['cuadro-depreciacion', 'Cuadro de depreciación'], ['clases-activo', 'Clases de activo']] },
  { grupo: 'Contabilidad', icono: 'contabilidad', modulo: 'contabilidad', items: [['asientos', 'Asientos'], ['expedientes', 'Expediente tributario'], ['requerimientos-sunat', 'Requerimientos de SUNAT'], ['no-habidos', 'Proveedores no habidos'], ['guias-sin-factura', 'Guías sin comprobante'], ['mis-vencimientos', 'Mis vencimientos'], ['estados-financieros', 'Estados financieros'], ['rubros-eeff', 'Rubros de los estados financieros'], ['cuentas-efectivo', 'Cuentas de efectivo y rubros de flujos'], ['capital-titulos', 'Capital, accionistas e inversiones'], ['documento-contable', 'Asiento por plantilla'], ['diferencia-cambio', 'Diferencia de cambio'],
    ['diario', 'Libro diario'], ['mayor', 'Libro mayor'], ['auditoria-ple', 'Auditoría preventiva del PLE'], ['balance', 'Balance de comprobación'], ['cuentas', 'Plan de cuentas'], ['plantillas', 'Plantillas de asiento'], ['periodos', 'Periodos']] },
  { grupo: 'Maestros', icono: 'maestros', modulo: 'nucleo', items: [['carga-inicial', 'Carga inicial'], ['terceros', 'Clientes y proveedores'], ['items', 'Productos y servicios'], ['rubros', 'Rubros'], ['almacenes', 'Almacenes'], ['centros', 'Centros de costo'], ['unidades', 'Unidades de medida']] },
  { grupo: 'Control', icono: 'control', modulo: 'documentos', items: [['documentos', 'Documentos y trazabilidad'], ['kardex', 'Movimientos de kárdex'], ['conciliacion', 'Conciliación entre módulos'], ['auditoria', 'Auditoría']] },
  { grupo: 'Configuración', icono: 'configuracion', modulo: 'nucleo', items: [['datos-empresa', 'Datos de la empresa'], ['usuarios', 'Usuarios'], ['roles', 'Roles y permisos'], ['licencias', 'Módulos contratados'], ['sire-credenciales', 'Credenciales SIRE']] },
]
// Pantallas de detalle: a qué opción del menú pertenecen (para resaltarla y armar la ruta de migas)
const PADRE = { planilla: 'planilla-destajo', 'orden-servicio': 'ordenes-servicio', 'recepcion-orden': 'ordenes-servicio', modelo: 'modelos', asiento: 'asientos', 'asiento-nuevo': 'asientos', plantilla: 'plantillas', documento: 'documentos', orden: 'ordenes' }

const ICONOS = {
  activo: 'M3 21h18M5 21V8l7-5 7 5v13M9 21v-6h6v6',
  transporte: 'M1 16V6h13v10M14 9h4l3 4v3h-7M5.5 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM17.5 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z',
  planillas: 'M16 11a4 4 0 1 0-8 0M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1',
  tesoreria: 'M3 7h18v12H3zM3 11h18M7 15h3M17 4H7',
  comercial: 'M2 18h20M4 18l2-8h12l2 8M9 10V6h6v4M12 3v3',
  taller: 'M6 3h12l-2 5H8zM8 8v13h8V8M10 12h4M10 16h4',
  textil: 'M4 6c4-3 12-3 16 0M4 12c4-3 12-3 16 0M4 18c4-3 12-3 16 0',
  agro: 'M12 21V10M12 10C12 6 9 3 4 3c0 5 3 7 8 7zM12 13c0-4 3-6 8-6 0 5-3 7-8 7',
  inicio: 'M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z', ventas: 'M4 4h16v16H4zM8 9h8M8 13h8M8 17h5',
  compras: 'M3 4h2l2.4 11h11.2L21 7H6.2M9 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2zM18 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2z',
  almacen: 'M3 9l9-5 9 5v11H3zM7 20v-7h10v7M7 16h10', costos: 'M4 19V9M10 19V5M16 19v-8M22 19H2',
  contabilidad: 'M5 3h11l4 4v14H5zM9 12h7M9 16h7M9 8h3', maestros: 'M4 6h16M4 12h16M4 18h10',
  control: 'M12 3l8 3v6c0 4.4-3.4 8.1-8 9-4.6-.9-8-4.6-8-9V6zM9 12l2 2 4-4', configuracion: 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19 12h2M3 12h2M12 3v2M12 19v2M17 7l1.5-1.5M5.5 18.5 7 17M17 17l1.5 1.5M5.5 5.5 7 7',
}
const Icono = ({ nombre }) => <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={ICONOS[nombre]} /></svg>

function useRuta() {
  const leer = () => window.location.hash.replace(/^#\/?/, '') || 'tablero'
  const [ruta, setRuta] = useState(leer())
  useEffect(() => { const f = () => setRuta(leer()); window.addEventListener('hashchange', f); return () => window.removeEventListener('hashchange', f) }, [])
  return [ruta, (r) => { window.location.hash = '/' + r }]
}

function Pagina({ ruta, ir, sesion }) {
  const [base, id] = ruta.split('/')
  const c = (campo, titulo, extra = {}) => ({ campo, titulo, ...extra })
  switch (base) {
    case 'tablero': return <Tablero sesion={sesion} />
    case 'terceros': return <Terceros />
    case 'carga-inicial': return <CargaInicial />
    case 'roles': return <Roles />
    case 'usuarios': return <Usuarios />
    case 'items': return <Items />
    case 'rubros': return <Maestro nombre="rubros" titulo="Rubros" nota="El código, la valuación y si afecta almacén se fijan al crear. Las cuentas deben ser imputables (6 dígitos)."
      columnas={[c('codigo', 'Código'), c('nombre', 'Nombre'), c('metodo_valuacion', 'Valuación'), c('tipo_existencia', 'Existencia'), c('afecta_almacen', 'Afecta almacén', { ver: (r) => (r.afecta_almacen ? 'sí' : 'no') }),
        c('cuenta_compra', 'Compra'), c('cuenta_existencia', 'Existencia'), c('cuenta_consumo', 'Consumo'), c('cuenta_variacion', 'Variación'), c('cuenta_venta', 'Venta')]}
      campos={[{ campo: 'codigo', titulo: 'Código', alta: true, requerido: true, patron: '[A-Z0-9_]{1,12}', ejemplo: 'HIL' }, { campo: 'nombre', titulo: 'Nombre', requerido: true, ancho: true },
        { campo: 'afecta_almacen', titulo: 'Afecta almacén', tipo: 'casilla', alta: true },
        { campo: 'metodo_valuacion', titulo: 'Valuación', tipo: 'opciones', alta: true, requerido: true, defecto: 'promedio', opciones: [['promedio', 'Promedio'], ['identificacion_especifica', 'Identificación específica']] },
        { campo: 'tipo_existencia', titulo: 'Tipo de existencia (PLE 13.1)', tipo: 'opciones', opciones: [['', '—'], ['01', '01 Mercaderías'], ['02', '02 Productos terminados'],
          ['03', '03 Materias primas'], ['04', '04 Envases'], ['05', '05 Materiales auxiliares'], ['06', '06 Suministros'], ['07', '07 Repuestos'], ['08', '08 Embalajes'],
          ['09', '09 Subproductos'], ['10', '10 Desechos y desperdicios'], ['99', '99 Otros']] },
        ...[['cuenta_compra', 'Cuenta de compra', '602101'], ['cuenta_existencia', 'Cuenta de existencia', '241101'], ['cuenta_consumo', 'Cuenta de consumo', '621101'], ['cuenta_variacion', 'Cuenta de variación', '612101'], ['cuenta_venta', 'Cuenta de venta', '702111']]
          .map(([campo, titulo, ejemplo]) => ({ campo, titulo, ejemplo, patron: '[0-9]{6}' }))]} />
    case 'unidades': return <Maestro nombre="unidades" titulo="Unidades de medida" columnas={[c('codigo', 'Código'), c('nombre', 'Nombre'), c('magnitud', 'Magnitud')]} />
    case 'centros': return <Maestro nombre="centros_costo" titulo="Centros de costo" columnas={[c('codigo', 'Código'), c('nombre', 'Nombre'), c('destino', 'Destino'), c('cuenta_destino', 'Cuenta de destino'), c('cif', 'CIF', { ver: (x) => (x.cif ? 'sí' : '') })]}
      campos={[{ campo: 'codigo', titulo: 'Código', alta: true, requerido: true, patron: '[A-Z0-9_]{1,12}', ejemplo: 'AUD' }, { campo: 'nombre', titulo: 'Nombre', requerido: true, ancho: true },
        { campo: 'destino', titulo: 'Destino', tipo: 'opciones', requerido: true, opciones: [['produccion', 'Producción'], ['administracion', 'Administración'], ['ventas', 'Ventas'], ['financiero', 'Financiero']] },
        { campo: 'cuenta_destino', titulo: 'Cuenta de destino', ejemplo: '941101', patron: '[0-9]{6}' },
        { campo: 'cif', titulo: 'Costos indirectos de producción (CIF)', tipo: 'casilla' }]} />
    case 'almacenes': return <Maestro nombre="almacenes" titulo="Almacenes" columnas={[c('codigo', 'Código'), c('tipo', 'Tipo'), c('ubicaciones', 'Ubicaciones', { num: true })]} />
    case 'documentos': return <Documentos ir={ir} />
    case 'documento': return <Trazabilidad id={id} ir={ir} />
    case 'kardex': return <Consulta titulo="Kárdex" ruta="/kardex" columnas={[c('fecha', 'Fecha'), c('item', 'Ítem'), c('lote', 'Lote'), c('valoracion', 'Valora en'), c('tipo', 'Movimiento'), c('cantidad_base', 'Cantidad', { num: true }), c('unidad_base', 'Unidad'), c('costo_total', 'Costo', { num: true, ver: (k) => soles(k.costo_total) })]} />
    case 'costos': return <Consulta titulo="Libro de costos" ruta="/costos/balance" conPeriodo nota="Saldo de cada objeto de costo: lo acumulado, recibido, transferido, vendido y dado de baja en el periodo." columnas={[c('objeto', 'Objeto'), c('tipo', 'Tipo'), ...['saldo_inicial', 'acumulado', 'recibido', 'transferido', 'vendido', 'bajas', 'saldo_final'].map((k) => c(k, k.replace('_', ' '), { num: true, ver: (x) => soles(x[k]) }))]} />
    case 'conciliacion': return <Consulta titulo="Conciliación kárdex · costos · contabilidad" ruta="/conciliacion" conPeriodo nota="Por objeto, por fuente (evento) y por cuenta de material. Toda diferencia distinta de cero es una alerta." columnas={[c('control', 'Control'), c('clave', 'Clave'), c('libro', 'Libro de costos', { num: true, ver: (x) => soles(x.libro) }), c('contabilidad', 'Contabilidad', { num: true, ver: (x) => soles(x.contabilidad) }), c('kardex', 'Kárdex', { num: true, ver: (x) => soles(x.kardex) }), c('diferencia', 'Diferencia', { num: true, ver: (x) => <b style={{ color: Number(x.diferencia) ? '#b42318' : undefined }}>{soles(x.diferencia)}</b> })]} />
    case 'auditoria': return <Consulta titulo="Auditoría" ruta="/auditoria" columnas={[c('registrado_en', 'Cuándo'), c('origen', 'Origen'), c('usuario', 'Usuario'), c('tabla', 'Tabla'), c('operacion', 'Operación'), c('registro_id', 'Registro')]} />
    case 'asientos': return <Asientos ir={ir} />
    case 'asiento-nuevo': return <AsientoNuevo ir={ir} />
    case 'asiento': return <AsientoDetalle id={id} ir={ir} />
    case 'plantillas': return <Plantillas ir={ir} />
    case 'plantilla': return <PlantillaDetalle id={id} ir={ir} />
    case 'documento-contable': return <DocumentoPlantilla ir={ir} />
    case 'compras': return <Compras ir={ir} />
    case 'compra-nueva': return <CompraNueva key={id || 'nueva'} ir={ir} orden={id} />
    case 'ordenes-compra': return <OrdenesCompra ir={ir} />
    case 'sire-compras': return <SireConciliacion ir={ir} libro="compras" />
    case 'ventas': return <Ventas ir={ir} />
    case 'venta-nueva': return <VentaNueva key={id || 'nueva'} ir={ir} embarque={id} />
    case 'emision-electronica': return <EmisionElectronica ir={ir} />
    case 'bajas': return <ComunicacionesBaja />
    case 'guias': return <GuiasRemision />
    case 'retenciones': return <ComprobantesRetencion />
    case 'percepciones': return <ComprobantesPercepcion />
    case 'reversiones': return <ReversionesCre />
    case 'estados-financieros': return <EstadosFinancieros ir={ir} />
    case 'rubros-eeff': return <RubrosEeff />
    case 'cuentas-efectivo': return <CuentasEfectivo />
    case 'capital-titulos': return <CapitalTitulos />
    case 'sire-ventas': return <SireConciliacion ir={ir} libro="ventas" />
    case 'sire-credenciales': return <SireCredenciales ir={ir} />
    case 'diferencia-cambio': return <DiferenciaCambio ir={ir} />
    case 'existencias': return <Existencias ir={ir} />
    case 'kardex-valorizado': return <KardexValorizado id={id} ir={ir} />
    case 'vale-salida': return <ValeSalida ir={ir} />
    case 'transferencia-almacen': return <TransferenciaAlmacen ir={ir} />
    case 'inventario-inicial': return <InventarioInicial ir={ir} />
    case 'inventario-fisico': return <InventarioFisico />
    case 'ordenes': return <Ordenes ir={ir} />
    case 'mano-obra-cif': return <ManoObraCif />
    case 'ordenes-servicio': return <OrdenesServicio ir={ir} />
    case 'orden-servicio': return id === 'nueva' ? <OrdenServicioNueva ir={ir} /> : <OrdenServicioDetalle id={id} ir={ir} />
    case 'recepcion-orden': return <RecepcionNueva id={id} ir={ir} />
    case 'parametros-taller': return <ParametrosTaller />
    case 'cupones': return <RegistroCupones />
    case 'horas': return <HorasDia />
    case 'destajo': return <Destajo />
    case 'calidad': return <Calidad />
    case 'planilla-destajo': return <PlanillaDestajo ir={ir} />
    case 'riesgo-laboral': return <RiesgoLaboral />
    case 'tablero-taller': return <TableroTaller ir={ir} />
    case 'pedidos-por-producir': return <RequerimientosComercial ir={ir} />
    case 'por-cobrar': return <Cartera key="cobrar" lado="cobrar" />
    case 'por-pagar': return <Cartera key="pagar" lado="pagar" />
    case 'caja-bancos': return <CajaBancos />
    case 'pago-tributos': return <PagoTributos />
    case 'bancarizacion': return <Bancarizacion />
    case 'control-cartera': return <ControlCartera />
    case 'conciliacion-bancaria': return <ConciliacionBancaria />
    case 'planilla-mes': return <PlanillaMes />
    case 'trabajadores': return <Trabajadores />
    case 't-registro': return <TRegistro />
    case 'vencimientos': return <VencimientosContratos />
    case 'descansos-medicos': return <DescansosMedicos />
    case 'construccion-civil': return <ConstruccionCivil />
    case 'beneficios': return <Beneficios />
    case 'liquidaciones': return <Liquidaciones />
    case 'pedidos': return <Pedidos />
    case 'tolerancias-embarque': return <ToleranciasEmbarque />
    case 'tablero-comercial': return <TableroComercial />
    case 'rectificaciones-dam': return <RectificacionesDam />
    case 'drawback': return <Drawback />
    case 'partidas': return <Partidas />
    case 'ingreso-hilo': return <IngresoHilo />
    case 'tolerancias-merma': return <ToleranciasMerma />
    case 'defectos-textil': return <DefectosTextil />
    case 'tablero-textil': return <TableroTextil />
    case 'licencias': return <Licencias />
    case 'datos-empresa': return <DatosEmpresa />
    case 'viajes-transporte': return <ViajesTransporte />
    case 'panel-estudio': return <PanelEstudio />
    case 'calendario-estudio': return <CalendarioEstudio />
    case 'tareas-estudio': return <TareasEstudio />
    case 'avisos-estudio': return <AvisosEstudio />
    case 'caja-negocio': return <CajaNegocio />
    case 'configurar-caja-negocio': return <ConfigCajaNegocio />
    case 'cobranza-cuotas': return <CobranzaCuotas />
    case 'hoja-cobranza-cuotas': return <HojaCobranza />
    case 'configurar-cobranza-cuotas': return <ConfigCobranzaCuotas />
    case 'mi-puesto': return <MiPuesto />
    case 'mi-ruta': return <MiRutaVisitas />
    case 'mapa-visitas': return <MapaVisitas />
    case 'rutas-visitas': return <RutasVisitas />
    case 'reporte-visitas': return <ReporteVisitas />
    case 'lugares-visitas': return <LugaresVisitas />
    case 'mi-puesto-deudas': return <DeudasPuesto />
    case 'configurar-mi-puesto': return <ConfigMiPuesto />
    case 'clientes-estudio': return <ClientesEstudio />
    case 'costo-kilometro': return <CostoKilometro />
    case 'unidades-transporte': return <UnidadesTransporte />
    case 'tarifas-transporte': return <TarifasTransporte />
    case 'mantenimiento-transporte': return <MantenimientoTransporte />
    case 'activos-fijos': return <ActivosFijos />
    case 'depreciacion-activos': return <DepreciacionActivos />
    case 'cuadro-depreciacion': return <CuadroDepreciacion />
    case 'clases-activo': return <ClasesActivo />
    case 'recepcion-balanza': return <RecepcionBalanza />
    case 'liquidacion-productor': return <LiquidacionesProductor />
    case 'fundos': return <Fundos />
    case 'ficha-producto': return <FichaProducto />
    case 'proceso-packing': return <ProcesoPacking />
    case 'tablero-agro': return <TableroAgro />
    case 'campo-cosecha': return <CampoCosecha />
    case 'pallets-despacho': return <PalletsDespacho />
    case 'presentaciones': return <Presentaciones />
    case 'ordenes-produccion': return <OrdenesProduccion />
    case 'etapas-produccion': return <EtapasProduccion />
    case 'ordenes-servicio-taller': return <OrdenesServicioTaller />
    case 'descuentos-taller': return <DescuentosTaller />
    case 'ordenes-corte': return <OrdenesCorte />
    case 'control-produccion': return <ControlProduccion />
    case 'minutos-colaborador': return <MinutosColaborador />
    case 'calidad-produccion': return <CalidadProduccion />
    case 'pedidos-producir': return <PedidosPorProducir />
    case 'tablero-manufactura': return <TableroManufactura />
    case 'costo-minuto': return <CostoMinuto />
    case 'productos-proceso': return <ProductosEnProceso />
    case 'expedientes': return <Expedientes />
    case 'requerimientos-sunat': return <Requerimientos />
    case 'no-habidos': return <NoHabidos />
    case 'guias-sin-factura': return <GuiasSinFactura />
    case 'mis-vencimientos': return <MisVencimientos />
    case 'perfil-laboral': return <PerfilLaboral />
    case 'parametros-planilla': return <ParametrosPlanilla />
    case 'planilla': return <PlanillaDetalle id={id} ir={ir} />
    case 'modelos': return <Modelos ir={ir} />
    case 'modelo': return <ModeloFicha id={id} ir={ir} />
    case 'operaciones': return <Operaciones />
    case 'operarios': return <Operarios />
    case 'orden': return <OrdenDetalle id={id} ir={ir} />
    case 'diario': return <Diario />
    case 'auditoria-ple': return <AuditoriaPle />
    case 'mayor': return <Mayor />
    case 'balance': return <Balance />
    case 'cuentas': return <PlanCuentas />
    case 'periodos': return <Periodos />
    default: return <div className="vacio">Página no encontrada</div>
  }
}

function App() {
  const [estado, setEstado] = useState(tokenActual() ? 'cargando' : 'login')
  const [empresas, setEmpresas] = useState([])
  const [sesion, setSesion] = useState(null)
  const [error, setError] = useState(null)
  const [ruta, ir] = useRuta()
  const cargarSesion = () => api('/auth/sesion').then((s) => { sesionActual.modulos = s.modulos; setSesion(s); setEstado('dentro') }).catch((ex) => { setError(ex); salirLocal() })
  const salirLocal = () => { fijarToken(null); setSesion(null); setEstado('login') }
  const salir = async () => { try { await api('/auth/logout', { metodo: 'POST' }) } catch { /* ya vencida */ } salirLocal() }
  useEffect(() => { if (estado === 'cargando') cargarSesion() }, [estado])
  useEffect(() => { const f = () => salirLocal(); window.addEventListener('nexia:sesion-vencida', f); return () => window.removeEventListener('nexia:sesion-vencida', f) }, [])
  if (estado === 'login') return <Login alEntrar={(es) => { setEmpresas(es); setError(null); es.length > 1 ? setEstado('empresa') : setEstado('cargando') }} />
  if (estado === 'empresa') return <SelectorEmpresa empresas={empresas} alElegir={() => setEstado('cargando')} alCancelar={salir} />
  if (!sesion) return <div className="contenido"><Error error={error} />Cargando…</div>
  const habilitado = (m) => sesion.modulos.find((x) => x.codigo === m)?.habilitado
  const base = ruta.split('/')[0]
  const actual = PADRE[base] || base
  const puede = (p) => (sesion.permisos || []).includes(p)
  const menu = MENU.filter((g) => habilitado(g.modulo) && (!PERMISO_GRUPO[g.grupo] || puede(PERMISO_GRUPO[g.grupo])))
    .map((g) => ({ ...g, items: g.items.filter(([r]) => !PERMISO_ITEM[r] || puede(PERMISO_ITEM[r])) }))
  const grupo = menu.find((g) => g.items.some(([r]) => r === actual))
  const pagina = grupo?.items.find(([r]) => r === actual)?.[1]
  const iniciales = sesion.usuario.nombre.split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase()
  const noContratados = sesion.modulos.filter((m) => m.capa === 'modulo' && !m.habilitado).map((m) => m.nombre)
  return (
    <div className="marco">
      <nav className="lateral">
        <div className="marca">NEX<b>.</b>IA <small>v2</small></div>
        <div className="menu">
          {menu.map((g) => <Grupo key={g.grupo} g={g} abierto={g === grupo} actual={actual} />)}
        </div>
        {noContratados.length > 0 && <div className="no-contratados" title={noContratados.join(', ')}>{noContratados.length} módulos no contratados</div>}
      </nav>
      <main>
        <header className="cabecera">
          <div className="migas">{grupo && <><span>{grupo.grupo}</span><span className="sep">›</span></>}<b>{pagina || 'NEX.IA'}</b></div>
          <div className="sesion">
            <div className="empresa-chip"><b>{sesion.empresa.razon_social}</b><small>RUC {sesion.empresa.ruc}</small></div>
            <button className="enlace" onClick={async () => { try { setEmpresas(await api('/auth/empresas')); setSesion(null); setEstado('empresa') } catch (ex) { setError(ex) } }}>Cambiar empresa</button>
            <button className="enlace" onClick={() => ir('mi-clave')}>Cambiar clave</button>
            <span className="avatar" title={sesion.usuario.nombre}>{iniciales}</span>
            <button className="secundario" onClick={salir}>Salir</button>
          </div>
        </header>
        <section className="contenido">{actual === 'mi-clave' ? <MiClave alCambiar={salirLocal} /> : <Pagina ruta={ruta} ir={ir} sesion={sesion} />}</section>
      </main>
    </div>
  )
}

function Grupo({ g, abierto, actual }) {
  const [ver, setVer] = useState(abierto)
  useEffect(() => { setVer(abierto) }, [abierto])
  if (g.items.length === 1) return <a href={`#/${g.items[0][0]}`} className={`grupo-solo ${abierto ? 'activo' : ''}`}><Icono nombre={g.icono} />{g.items[0][1]}</a>
  return (
    <div className={`grupo ${ver ? 'abierto' : ''}`}>
      <button className="grupo-titulo" onClick={() => setVer(!ver)}><Icono nombre={g.icono} /><span>{g.grupo}</span><span className="flecha">›</span></button>
      {ver && <div className="grupo-items">{g.items.map(([r, t]) => <a key={r} href={`#/${r}`} className={actual === r ? 'activo' : ''}>{t}</a>)}</div>}
    </div>
  )
}

createRoot(document.getElementById('raiz')).render(<StrictMode><App /></StrictMode>)
