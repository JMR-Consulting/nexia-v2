import { CompraNueva, Compras } from './compras.jsx'
import { SireConciliacion, SireCredenciales } from './sire.jsx'
import { VentaNueva, Ventas } from './ventas.jsx'
import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { api, fijarToken, soles, tokenActual } from './api.js'
import { Login, SelectorEmpresa } from './acceso.jsx'
import { Error } from './comunes.jsx'
import { DiferenciaCambio, DocumentoPlantilla, PlantillaDetalle, Plantillas } from './motor.jsx'
import { AsientoDetalle, AsientoNuevo, Asientos, Balance, Consulta, Diario, Documentos, Items, Maestro, Mayor, Periodos, PlanCuentas, Roles, Tablero, Usuarios, Terceros, Trazabilidad } from './paginas.jsx'
import './estilos.css'

// Menú: cada entrada declara el módulo que la habilita; lo no contratado no se muestra (D-053)
const MENU = [
  { grupo: 'General', modulo: 'nucleo', items: [['tablero', 'Tablero']] },
  { grupo: 'Seguridad', modulo: 'nucleo', items: [['usuarios', 'Usuarios'], ['roles', 'Roles y permisos']] },
  { grupo: 'Maestros', modulo: 'nucleo', items: [['terceros', 'Terceros'], ['items', 'Productos y servicios'], ['rubros', 'Rubros'], ['unidades', 'Unidades de medida'], ['centros', 'Centros de costo'], ['almacenes', 'Almacenes']] },
  { grupo: 'Plataforma', modulo: 'documentos', items: [['documentos', 'Documentos y trazabilidad'], ['kardex', 'Kárdex'], ['costos', 'Libro de costos'], ['conciliacion', 'Conciliación'], ['auditoria', 'Auditoría']] },
  { grupo: 'Compras', modulo: 'compras', items: [['compras', 'Comprobantes de compra'], ['compra-nueva', 'Registrar compra'], ['sire-compras', 'Conciliación SIRE']] },
  { grupo: 'Ventas', modulo: 'ventas', items: [['ventas', 'Comprobantes de venta'], ['venta-nueva', 'Registrar venta'], ['sire-ventas', 'Conciliación SIRE']] },
  { grupo: 'Contabilidad', modulo: 'contabilidad', items: [['asientos', 'Asientos'], ['documento-contable', 'Documento por plantilla'], ['diferencia-cambio', 'Diferencia de cambio'], ['plantillas', 'Plantillas de asiento'], ['diario', 'Libro diario'], ['mayor', 'Libro mayor'], ['balance', 'Balance de comprobación'], ['cuentas', 'Plan de cuentas'], ['periodos', 'Periodos']] },
]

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
    case 'roles': return <Roles />
    case 'usuarios': return <Usuarios />
    case 'items': return <Items />
    case 'rubros': return <Maestro nombre="rubros" titulo="Rubros" nota="El código, la valuación y si afecta almacén se fijan al crear. Las cuentas deben ser imputables (6 dígitos)."
      columnas={[c('codigo', 'Código'), c('nombre', 'Nombre'), c('metodo_valuacion', 'Valuación'), c('afecta_almacen', 'Afecta almacén', { ver: (r) => (r.afecta_almacen ? 'sí' : 'no') }),
        c('cuenta_compra', 'Compra'), c('cuenta_existencia', 'Existencia'), c('cuenta_consumo', 'Consumo'), c('cuenta_variacion', 'Variación'), c('cuenta_venta', 'Venta')]}
      campos={[{ campo: 'codigo', titulo: 'Código', alta: true, requerido: true, patron: '[A-Z0-9_]{1,12}', ejemplo: 'HIL' }, { campo: 'nombre', titulo: 'Nombre', requerido: true, ancho: true },
        { campo: 'afecta_almacen', titulo: 'Afecta almacén', tipo: 'casilla', alta: true },
        { campo: 'metodo_valuacion', titulo: 'Valuación', tipo: 'opciones', alta: true, requerido: true, defecto: 'promedio', opciones: [['promedio', 'Promedio'], ['identificacion_especifica', 'Identificación específica']] },
        ...[['cuenta_compra', 'Cuenta de compra', '602101'], ['cuenta_existencia', 'Cuenta de existencia', '241101'], ['cuenta_consumo', 'Cuenta de consumo', '621101'], ['cuenta_variacion', 'Cuenta de variación', '612101'], ['cuenta_venta', 'Cuenta de venta', '702111']]
          .map(([campo, titulo, ejemplo]) => ({ campo, titulo, ejemplo, patron: '[0-9]{6}' }))]} />
    case 'unidades': return <Maestro nombre="unidades" titulo="Unidades de medida" columnas={[c('codigo', 'Código'), c('nombre', 'Nombre'), c('magnitud', 'Magnitud')]} />
    case 'centros': return <Maestro nombre="centros_costo" titulo="Centros de costo" columnas={[c('codigo', 'Código'), c('nombre', 'Nombre'), c('destino', 'Destino'), c('cuenta_destino', 'Cuenta de destino')]}
      campos={[{ campo: 'codigo', titulo: 'Código', alta: true, requerido: true, patron: '[A-Z0-9_]{1,12}', ejemplo: 'AUD' }, { campo: 'nombre', titulo: 'Nombre', requerido: true, ancho: true },
        { campo: 'destino', titulo: 'Destino', tipo: 'opciones', requerido: true, opciones: [['produccion', 'Producción'], ['administracion', 'Administración'], ['ventas', 'Ventas'], ['financiero', 'Financiero']] },
        { campo: 'cuenta_destino', titulo: 'Cuenta de destino', ejemplo: '941101', patron: '[0-9]{6}' }]} />
    case 'almacenes': return <Maestro nombre="almacenes" titulo="Almacenes" columnas={[c('codigo', 'Código'), c('tipo', 'Tipo'), c('ubicaciones', 'Ubicaciones', { num: true })]} />
    case 'documentos': return <Documentos ir={ir} />
    case 'documento': return <Trazabilidad id={id} ir={ir} />
    case 'kardex': return <Consulta titulo="Kárdex" ruta="/kardex" columnas={[c('fecha', 'Fecha'), c('item', 'Ítem'), c('lote', 'Lote'), c('valoracion', 'Valora en'), c('tipo', 'Movimiento'), c('cantidad_base', 'Cantidad', { num: true }), c('unidad_base', 'Unidad'), c('costo_total', 'Costo', { num: true, ver: (k) => soles(k.costo_total) })]} />
    case 'costos': return <Consulta titulo="Libro de costos" ruta="/costos/objetos" conPeriodo nota="Saldo de cada objeto de costo: lo acumulado, recibido, transferido, vendido y dado de baja en el periodo." columnas={[c('objeto', 'Objeto'), c('tipo', 'Tipo'), ...['saldo_inicial', 'acumulado', 'recibido', 'transferido', 'vendido', 'bajas', 'saldo_final'].map((k) => c(k, k.replace('_', ' '), { num: true, ver: (x) => soles(x[k]) }))]} />
    case 'conciliacion': return <Consulta titulo="Conciliación kárdex · costos · contabilidad" ruta="/conciliacion" conPeriodo nota="Por objeto, por fuente (evento) y por cuenta de material. Toda diferencia distinta de cero es una alerta." columnas={[c('control', 'Control'), c('clave', 'Clave'), c('libro', 'Libro de costos', { num: true, ver: (x) => soles(x.libro) }), c('contabilidad', 'Contabilidad', { num: true, ver: (x) => soles(x.contabilidad) }), c('kardex', 'Kárdex', { num: true, ver: (x) => soles(x.kardex) }), c('diferencia', 'Diferencia', { num: true, ver: (x) => <b style={{ color: Number(x.diferencia) ? '#b42318' : undefined }}>{soles(x.diferencia)}</b> })]} />
    case 'auditoria': return <Consulta titulo="Auditoría" ruta="/auditoria" columnas={[c('registrado_en', 'Cuándo'), c('origen', 'Origen'), c('usuario', 'Usuario'), c('tabla', 'Tabla'), c('operacion', 'Operación'), c('registro_id', 'Registro')]} />
    case 'asientos': return <Asientos ir={ir} />
    case 'asiento-nuevo': return <AsientoNuevo ir={ir} />
    case 'asiento': return <AsientoDetalle id={id} ir={ir} />
    case 'plantillas': return <Plantillas ir={ir} />
    case 'plantilla': return <PlantillaDetalle id={id} ir={ir} />
    case 'documento-contable': return <DocumentoPlantilla ir={ir} />
    case 'compras': return <Compras ir={ir} />
    case 'compra-nueva': return <CompraNueva ir={ir} />
    case 'sire-compras': return <SireConciliacion ir={ir} libro="compras" />
    case 'ventas': return <Ventas ir={ir} />
    case 'venta-nueva': return <VentaNueva ir={ir} />
    case 'sire-ventas': return <SireConciliacion ir={ir} libro="ventas" />
    case 'sire-credenciales': return <SireCredenciales ir={ir} />
    case 'diferencia-cambio': return <DiferenciaCambio ir={ir} />
    case 'diario': return <Diario />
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
  const cargarSesion = () => api('/auth/sesion').then((s) => { setSesion(s); setEstado('dentro') }).catch((ex) => { setError(ex); salirLocal() })
  const salirLocal = () => { fijarToken(null); setSesion(null); setEstado('login') }
  const salir = async () => { try { await api('/auth/logout', { metodo: 'POST' }) } catch { /* ya vencida */ } salirLocal() }
  useEffect(() => { if (estado === 'cargando') cargarSesion() }, [estado])
  useEffect(() => { const f = () => salirLocal(); window.addEventListener('nexia:sesion-vencida', f); return () => window.removeEventListener('nexia:sesion-vencida', f) }, [])
  if (estado === 'login') return <Login alEntrar={(es) => { setEmpresas(es); setError(null); es.length > 1 ? setEstado('empresa') : setEstado('cargando') }} />
  if (estado === 'empresa') return <SelectorEmpresa empresas={empresas} alElegir={() => setEstado('cargando')} alCancelar={salir} />
  if (!sesion) return <div className="contenido"><Error error={error} />Cargando…</div>
  const habilitado = (m) => sesion.modulos.find((x) => x.codigo === m)?.habilitado
  const base = ruta.split('/')[0]
  return (
    <div className="marco">
      <nav className="lateral">
        <div className="marca">NEX<b>.</b>IA <small style={{ fontWeight: 400, fontSize: 12 }}>v2</small></div>
        {MENU.filter((g) => habilitado(g.modulo)).map((g) => (
          <div key={g.grupo}><h4>{g.grupo}</h4>{g.items.map(([r, t]) => <a key={r} href={`#/${r}`} className={base === r || (r === 'asientos' && base.startsWith('asiento')) || (r === 'documentos' && base === 'documento') ? 'activo' : ''}>{t}</a>)}</div>
        ))}
        {sesion.modulos.filter((m) => m.capa === 'modulo' && !m.habilitado && m.codigo !== 'contabilidad').length > 0 && (
          <><h4>No contratados</h4><div className="bloqueado">{sesion.modulos.filter((m) => m.capa === 'modulo' && !m.habilitado).map((m) => m.nombre).join(', ')}</div></>
        )}
      </nav>
      <main>
        <header className="cabecera">
          <div><span className="empresa">{sesion.empresa.razon_social}</span> <small style={{ color: '#66708a' }}>RUC {sesion.empresa.ruc}</small></div>
          <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
            <span>{sesion.usuario.nombre}</span>
            <button className="secundario" onClick={async () => { try { setEmpresas(await api('/auth/empresas')); setSesion(null); setEstado('empresa') } catch (ex) { setError(ex) } }}>Cambiar empresa</button>
            <button className="secundario" onClick={salir}>Salir</button>
          </div>
        </header>
        <section className="contenido"><Pagina ruta={ruta} ir={ir} sesion={sesion} /></section>
      </main>
    </div>
  )
}

createRoot(document.getElementById('raiz')).render(<StrictMode><App /></StrictMode>)
