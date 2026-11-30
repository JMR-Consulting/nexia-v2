// NEXIA Confección (D-113): maestros del taller — operaciones con minutos y tarifa de destajo, modelos con su ruta y tallas,
// líneas y operarios. Los minutos y tarifas se ajustan con el levantamiento del taller piloto (P-65).
import { useState } from 'react'
import { api, descargar, hoyLocal, soles as importe, subir } from './api.js'
import { Encabezado, Error, Etiqueta, Indicador, Tabla, useDatos } from './comunes.jsx'

const MAQUINAS = { recta: 'Recta', remalladora: 'Remalladora', recubridora: 'Recubridora', atracadora: 'Atracadora', ojaladora: 'Ojaladora',
  botonera: 'Botonera', collaretera: 'Collaretera', manual: 'Manual', plancha: 'Plancha', otra: 'Otra' }
const SISTEMAS = { linea: 'Línea (una operación por costurero)', prenda_completa: 'Prenda completa (un costurero arma todo)', modular: 'Modular (cobra el módulo)' }
const soles4 = (v) => (v === null || v === undefined ? '' : `S/ ${Number(v).toLocaleString('es-PE', { minimumFractionDigits: 4, maximumFractionDigits: 4 })}`)
const min = (v) => Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 })

export function Operaciones() {
  const { datos, error, cargar } = useDatos('/confeccion/operaciones', null, [])
  const vacia = { codigo: '', nombre: '', maquina: 'recta', minutos: '', tarifa: '', activa: true }
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    const { id, codigo, ...cuerpo } = f
    try {
      if (id) await api(`/confeccion/operaciones/${id}`, { metodo: 'PUT', cuerpo })
      else { const { activa, ...nuevo } = cuerpo; await api('/confeccion/operaciones', { metodo: 'POST', cuerpo: { codigo, ...nuevo } }) }
      setF(null); cargar()
    } catch (ex) { setErr(ex) }
  }
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  return (
    <>
      <Encabezado titulo="Operaciones de costura" descripcion="Catálogo del taller: cada operación con su máquina, minutos estándar por prenda y tarifa de destajo. El modelo toma estos valores o fija los suyos.">
        <button onClick={() => setF(vacia)}>+ Nueva operación</button>
      </Encabezado>
      {f && (
        <form className="tarjeta" onSubmit={guardar}>
          <Error error={err} />
          <div className="fila">
            <label>Código<input required disabled={!!f.id} value={f.codigo} placeholder="PEG-CUE" onChange={(e) => setF({ ...f, codigo: e.target.value.toUpperCase() })} /></label>
            <label style={{ flex: 2 }}>Operación<input required value={f.nombre} placeholder="Pegar cuello" onChange={set('nombre')} /></label>
            <label>Máquina<select value={f.maquina} onChange={set('maquina')}>{Object.entries(MAQUINAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
            <label>Minutos por prenda<input required value={f.minutos} placeholder="0.600" onChange={set('minutos')} /></label>
            <label>Tarifa destajo S/<input required value={f.tarifa} placeholder="0.0900" onChange={set('tarifa')} /></label>
            {f.id && <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={f.activa} onChange={set('activa')} />Activa</label>}
          </div>
          <div className="acciones"><button>Guardar</button><button type="button" className="secundario" onClick={() => setF(null)}>Cancelar</button></div>
        </form>
      )}
      <Error error={error} />
      <Tabla filas={datos} alClic={(o) => setF({ ...o })} columnas={[
        { campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Operación' }, { campo: 'maquina', titulo: 'Máquina', ver: (o) => MAQUINAS[o.maquina] },
        { campo: 'minutos', titulo: 'Minutos', num: true, ver: (o) => min(o.minutos) }, { campo: 'tarifa', titulo: 'Tarifa destajo', num: true, ver: (o) => soles4(o.tarifa) },
        { campo: 'activa', titulo: 'Estado', ver: (o) => <Etiqueta valor={o.activa ? 'activa' : 'inactiva'} /> }]} />
    </>
  )
}

export function Modelos({ ir }) {
  const { datos, error } = useDatos('/confeccion/modelos', null, [])
  return (
    <>
      <Encabezado titulo="Modelos" descripcion="Cada modelo con sus tallas y su ruta de operaciones: los minutos por prenda y el destajo por prenda salen de la ruta.">
        <button onClick={() => ir('modelo/nuevo')}>+ Nuevo modelo</button>
      </Encabezado>
      <Error error={error} />
      <Tabla filas={datos} alClic={(m) => ir(`modelo/${m.id}`)} columnas={[
        { campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Modelo' }, { campo: 'cliente', titulo: 'Cliente', ver: (m) => m.cliente || 'Propio' },
        { campo: 'tallas', titulo: 'Tallas', ver: (m) => m.tallas.join(' · ') }, { campo: 'operaciones', titulo: 'Operaciones', num: true },
        { campo: 'minutos', titulo: 'Minutos por prenda', num: true, ver: (m) => min(m.minutos) },
        { campo: 'tarifa', titulo: 'Destajo por prenda', num: true, ver: (m) => soles4(m.tarifa) }]} />
    </>
  )
}

export function ModeloFicha({ id, ir }) {
  const nuevo = id === 'nuevo'
  const ops = useDatos('/confeccion/operaciones', null, []).datos || []
  const clientes = (useDatos('/terceros', { limite: 200 }, []).datos || []).filter((t) => t.es_cliente)
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const { datos: cargado, error } = useDatos(nuevo ? null : `/confeccion/modelos/${id}`, null, [id])
  const actual = f || (nuevo ? { codigo: '', nombre: '', cliente_id: '', tallas: 'S, M, L, XL', ruta: [], activo: true }
    : cargado && { ...cargado, cliente_id: cargado.cliente_id || '', tallas: cargado.tallas.join(', '), ruta: cargado.ruta.map((r) => ({ operacion_id: r.operacion_id, minutos: r.minutos, tarifa: r.tarifa })) })
  if (!actual) return <Error error={error} />
  const set = (k, v) => setF({ ...actual, [k]: v })
  const setPaso = (i, k, v) => set('ruta', actual.ruta.map((p, j) => (j === i ? { ...p, [k]: v } : p)))
  const mover = (i, d) => { const r = [...actual.ruta]; [r[i], r[i + d]] = [r[i + d], r[i]]; set('ruta', r) }
  const agregar = (opId) => { const o = ops.find((x) => x.id === opId); if (o) set('ruta', [...actual.ruta, { operacion_id: o.id, minutos: o.minutos, tarifa: o.tarifa }]) }
  const minutos = actual.ruta.reduce((s, p) => s + Number(p.minutos || 0), 0)
  const destajo = actual.ruta.reduce((s, p) => s + Number(p.tarifa || 0), 0)
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    const cuerpo = { nombre: actual.nombre, tallas: actual.tallas.split(',').map((t) => t.trim()).filter(Boolean), ruta: actual.ruta,
      ...(actual.cliente_id ? { cliente_id: actual.cliente_id } : {}) }
    try {
      if (nuevo) { const m = await api('/confeccion/modelos', { metodo: 'POST', cuerpo: { codigo: actual.codigo, ...cuerpo } }); ir(`modelo/${m.id}`) }
      else { await api(`/confeccion/modelos/${id}`, { metodo: 'PUT', cuerpo: { ...cuerpo, activo: actual.activo } }); setF(null); ir('modelos') }
    } catch (ex) { setErr(ex) }
  }
  return (
    <>
    <form onSubmit={guardar}>
      <Encabezado titulo={nuevo ? 'Nuevo modelo' : `${actual.codigo} · ${actual.nombre}`} descripcion="Ruta de operaciones en el orden en que se cose. Si no cambia los minutos o la tarifa, se toman los del catálogo." />
      <Error error={err} />
      <div className="tarjeta">
        <h3 className="titulo-bloque">Modelo</h3>
        <div className="fila">
          <label>Código<input required disabled={!nuevo} value={actual.codigo} placeholder="POLO-B01" onChange={(e) => set('codigo', e.target.value.toUpperCase())} /></label>
          <label style={{ flex: 2 }}>Nombre<input required value={actual.nombre} placeholder="Polo básico cuello redondo" onChange={(e) => set('nombre', e.target.value)} /></label>
          <label style={{ flex: 2 }}>Cliente<select value={actual.cliente_id} onChange={(e) => set('cliente_id', e.target.value)}><option value="">Propio del taller</option>
            {clientes.map((c) => <option key={c.id} value={c.id}>{c.nombre}</option>)}</select></label>
          <label>Tallas<input required value={actual.tallas} placeholder="S, M, L, XL" onChange={(e) => set('tallas', e.target.value)} /></label>
        </div>
      </div>
      <div className="tarjeta">
        <h3 className="titulo-bloque">Ruta de operaciones</h3>
        {actual.ruta.map((p, i) => {
          const o = ops.find((x) => x.id === p.operacion_id) || {}
          return (
            <div className="fila" key={p.operacion_id}>
              <span className="etiqueta" style={{ minWidth: 32, textAlign: 'center' }}>{i + 1}</span>
              <label style={{ flex: 3 }}>Operación<input disabled value={`${o.codigo || ''} · ${o.nombre || ''} (${MAQUINAS[o.maquina] || ''})`} /></label>
              <label>Minutos<input required value={p.minutos} onChange={(e) => setPaso(i, 'minutos', e.target.value)} /></label>
              <label>Tarifa S/<input required value={p.tarifa} onChange={(e) => setPaso(i, 'tarifa', e.target.value)} /></label>
              <button type="button" className="secundario" disabled={i === 0} onClick={() => mover(i, -1)}>↑</button>
              <button type="button" className="secundario" disabled={i === actual.ruta.length - 1} onClick={() => mover(i, 1)}>↓</button>
              <button type="button" className="peligro" onClick={() => set('ruta', actual.ruta.filter((_, j) => j !== i))}>Quitar</button>
            </div>
          )
        })}
        <div className="fila"><label style={{ maxWidth: 420 }}>Agregar operación<select value="" onChange={(e) => agregar(e.target.value)}><option value="">— elegir —</option>
          {ops.filter((o) => o.activa && !actual.ruta.some((p) => p.operacion_id === o.id)).map((o) => <option key={o.id} value={o.id}>{o.codigo} · {o.nombre}</option>)}</select></label></div>
      </div>
      <div className="grilla"><Indicador valor={actual.ruta.length} rotulo="Operaciones" /><Indicador valor={min(minutos)} rotulo="Minutos estándar por prenda" />
        <Indicador valor={soles4(destajo)} rotulo="Destajo por prenda" /></div>
      <div className="acciones pie"><button>Guardar modelo</button><button type="button" className="secundario" onClick={() => ir('modelos')}>Volver</button></div>
    </form>
    {!nuevo && <AviosModelo id={id} />}
    </>
  )
}

const MODALIDADES = { planilla: 'Planilla (5.ª)', domicilio: 'Trabajo a domicilio', honorarios: 'Recibo por honorarios (4.ª)', recibo_simple: 'Recibo simple' }

export function Operarios() {
  const operarios = useDatos('/confeccion/operarios', null, [])
  const lineas = useDatos('/confeccion/lineas', null, [])
  const [f, setF] = useState(null)
  const [l, setL] = useState(null)
  const [err, setErr] = useState(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    const { id, ficha, codigo, linea, jornal, dni, ruc, suspensiones, constancia, ...resto } = f
    const cuerpo = { ...resto, ...(linea ? { linea } : {}), ...(dni ? { dni } : {}), ...(f.pago === 'jornal' ? { jornal, modalidad: 'planilla' } : {}),
                     ...(f.modalidad === 'honorarios' && f.pago !== 'jornal' ? { ruc } : {}) }
    try {
      if (id) await api(`/confeccion/operarios/${id}`, { metodo: 'PUT', cuerpo })
      if (id && f.modalidad === 'honorarios' && constancia) await api(`/confeccion/operarios/${id}/suspension`, { metodo: 'PUT', cuerpo: { anio: new Date().getFullYear(), constancia } })
      else { const { activo, ...nuevo } = cuerpo; await api('/confeccion/operarios', { metodo: 'POST', cuerpo: { codigo, ...nuevo } }) }
      setF(null); operarios.cargar(); lineas.cargar()
    } catch (ex) { setErr(ex) }
  }
  const guardarLinea = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api('/confeccion/lineas', { metodo: 'POST', cuerpo: l }); setL(null); lineas.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Operarios y líneas" descripcion="Personal del taller, su forma de pago (destajo por operación o jornal) y cómo se le paga el destajo: en planilla, a domicilio, con recibo por honorarios o con recibo simple. Tesorería le paga a su nombre: el que cobra a destajo lleva DNI.">
        <button className="secundario" onClick={() => setL({ codigo: '', nombre: '' })}>+ Nueva línea</button>
        <button onClick={() => setF({ codigo: '', nombre: '', dni: '', pago: 'destajo', jornal: '', linea: '', activo: true, modalidad: 'planilla', ruc: '' })}>+ Nuevo operario</button>
      </Encabezado>
      <Error error={err || operarios.error} />
      {l && (
        <form className="tarjeta" onSubmit={guardarLinea}>
          <div className="fila"><label>Código<input required value={l.codigo} placeholder="L1" onChange={(e) => setL({ ...l, codigo: e.target.value.toUpperCase() })} /></label>
            <label style={{ flex: 2 }}>Nombre<input required value={l.nombre} placeholder="Línea de polos" onChange={(e) => setL({ ...l, nombre: e.target.value })} /></label>
            <label>Sistema de costura<select value={l.sistema || 'linea'} onChange={(e) => setL({ ...l, sistema: e.target.value })}>{Object.entries(SISTEMAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label></div>
          <div className="acciones"><button>Crear línea</button><button type="button" className="secundario" onClick={() => setL(null)}>Cancelar</button></div>
        </form>
      )}
      {f && (
        <form className="tarjeta" onSubmit={guardar}>
          <div className="fila">
            <label>Código<input required disabled={!!f.id} value={f.codigo} placeholder="O-001" onChange={(e) => setF({ ...f, codigo: e.target.value.toUpperCase() })} /></label>
            <label style={{ flex: 2 }}>Nombre<input required value={f.nombre} onChange={set('nombre')} /></label>
            <label>DNI<input value={f.dni || ''} pattern="[0-9]{8}" onChange={set('dni')} /></label>
            <label>Pago<select value={f.pago} onChange={set('pago')}><option value="destajo">Destajo</option><option value="jornal">Jornal</option></select></label>
            {f.pago === 'jornal' && <label>Jornal diario S/<input required value={f.jornal || ''} placeholder="70.00" onChange={set('jornal')} /></label>}
            {f.pago === 'destajo' && <label>Modalidad<select value={f.modalidad} onChange={set('modalidad')}>{Object.entries(MODALIDADES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>}
            {f.pago === 'destajo' && f.modalidad === 'honorarios' && <label>RUC<input required value={f.ruc || ''} pattern="10[0-9]{9}" onChange={set('ruc')} /></label>}
            {f.id && f.pago === 'destajo' && f.modalidad === 'honorarios' && <label>Constancia de suspensión {new Date().getFullYear()}<input value={f.constancia || ''} pattern="[0-9]{1,20}" placeholder={(f.suspensiones || []).find((x) => x.anio === new Date().getFullYear())?.constancia || 'sin constancia'} onChange={set('constancia')} /></label>}
            <label>Línea<select value={f.linea || ''} onChange={set('linea')}><option value="">—</option>
              {(lineas.datos || []).map((x) => <option key={x.id} value={x.codigo}>{x.codigo} · {x.nombre}</option>)}</select></label>
            {f.id && <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={f.activo} onChange={set('activo')} />Activo</label>}
          </div>
          <div className="acciones"><button>Guardar</button><button type="button" className="secundario" onClick={() => setF(null)}>Cancelar</button></div>
        </form>
      )}
      <div className="grilla">{(lineas.datos || []).map((x) => <Indicador key={x.id} valor={x.operarios} rotulo={`${x.codigo} · ${x.nombre} · ${SISTEMAS[x.sistema]}${x.sistema === 'modular' ? ` · ficha ${x.ficha}` : ''}`} />)}</div>
      <Tabla filas={operarios.datos} alClic={(o) => setF({ ...o, dni: o.dni || '', linea: o.linea || '', jornal: o.jornal || '', ruc: o.ruc || '', constancia: '' })} columnas={[
        { campo: 'ficha', titulo: 'Ficha', num: true }, { campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Operario' }, { campo: 'dni', titulo: 'DNI' },
        { campo: 'pago', titulo: 'Pago', ver: (o) => (o.pago === 'jornal' ? `Jornal S/ ${o.jornal}` : 'Destajo') },
        { campo: 'modalidad', titulo: 'Modalidad', ver: (o) => (o.pago === 'jornal' ? 'Planilla general' : MODALIDADES[o.modalidad] + (o.ruc ? ` · RUC ${o.ruc}` : '')) }, { campo: 'linea', titulo: 'Línea' },
        { campo: 'activo', titulo: 'Estado', ver: (o) => <Etiqueta valor={o.activo ? 'activo' : 'inactivo'} /> }]} />
    </>
  )
}

// ---- Bloque 4.2: parámetros del taller, orden de servicio con matriz talla × color y cotizador (D-114) ----
const soles2 = (v) => (v === null || v === undefined ? '—' : `S/ ${Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`)

export function ParametrosTaller() {
  const { datos, error, cargar } = useDatos('/confeccion/parametros', null, [])
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  const actual = f || (datos && { costo_minuto: datos.costo_minuto || '', eficiencia: datos.eficiencia || '', margen: datos.margen || '', cargas: datos.cargas || '0', centro_costo: datos.centro_costo || '' })
  if (!actual) return <Error error={error} />
  const guardar = async (e) => {
    e.preventDefault(); setErr(null); setOk(false)
    const { centro_costo, ...resto } = actual
    try { await api('/confeccion/parametros', { metodo: 'PUT', cuerpo: { ...resto, ...(centro_costo ? { centro_costo } : {}) } }); setF(null); setOk(true); cargar() } catch (ex) { setErr(ex) }
  }
  const set = (k) => (e) => setF({ ...actual, [k]: e.target.value })
  return (
    <form onSubmit={guardar}>
      <Encabezado titulo="Parámetros del taller" descripcion="Base del cotizador. Costo minuto: lo que cuesta al taller cada minuto de planta (planilla y gastos del mes ÷ minutos disponibles). Eficiencia: qué parte de esos minutos se convierte en prendas. Margen: lo que quiere ganar sobre el precio." />
      <Error error={err} />{ok && <div className="ok">Parámetros guardados.</div>}
      <div className="tarjeta"><div className="fila">
        <label>Costo minuto S/<input required value={actual.costo_minuto} placeholder="0.2500" onChange={set('costo_minuto')} /></label>
        <label>Eficiencia esperada %<input required value={actual.eficiencia} placeholder="70" onChange={set('eficiencia')} /></label>
        <label>Margen objetivo %<input required value={actual.margen} placeholder="20" onChange={set('margen')} /></label>
        <label>Cargas sociales sobre el destajo %<input required value={actual.cargas} placeholder="45" onChange={set('cargas')} /></label>
        <label>Centro de costo de honorarios y recibos simples<input value={actual.centro_costo} placeholder="PRO" onChange={(e) => setF({ ...actual, centro_costo: e.target.value.toUpperCase() })} /></label>
      </div>
      {datos?.actualizado_en && <p className="nota" style={{ margin: 0 }}>Última actualización: {datos.actualizado_en.slice(0, 16).replace('T', ' ')}</p>}</div>
      <div className="acciones pie"><button>Guardar</button></div>
    </form>
  )
}

const ESTADOS_OS = { registrada: 'Registrada', recibida: 'Recibida', en_proceso: 'En proceso', en_auditoria: 'En auditoría', observada: 'Observada', aprobada: 'Aprobada', despachada: 'Despachada', facturada: 'Facturada', cerrada: 'Cerrada', anulada: 'Anulada' }

export function OrdenesServicio({ ir }) {
  const [estado, setEstado] = useState('')
  const { datos, error } = useDatos('/confeccion/ordenes', { estado }, [estado])
  const prendas = (datos || []).reduce((s, o) => s + o.prendas, 0)
  const riesgo = (datos || []).filter((o) => ['registrada', 'recibida', 'en_proceso', 'en_auditoria', 'observada'].includes(o.estado) && o.dias_para_entrega <= 3).length
  return (
    <>
      <Encabezado titulo="Órdenes de servicio" descripcion="Pedidos de los clientes por fecha de entrega: modelo, prendas por talla y color, precio y lo que falta para entregar.">
        <button onClick={() => ir('orden-servicio/nueva')}>+ Nueva orden</button>
      </Encabezado>
      <div className="grilla"><Indicador valor={(datos || []).length} rotulo="Órdenes" /><Indicador valor={prendas.toLocaleString('es-PE')} rotulo="Prendas" />
        <Indicador valor={riesgo} rotulo="Entregan en 3 días o menos" tono={riesgo ? 'alerta' : ''} /></div>
      <div className="pestanas">{[['', 'Todas'], ['registrada', 'Registradas'], ['recibida', 'Recibidas'], ['en_proceso', 'En proceso'], ['en_auditoria', 'En auditoría'], ['despachada', 'Despachadas'], ['cerrada', 'Cerradas']].map(([v, t]) =>
        <button key={t} className={estado === v ? 'activa' : ''} onClick={() => setEstado(v)}>{t}</button>)}</div>
      <Error error={error} />
      <Tabla filas={datos} alClic={(o) => ir(`orden-servicio/${o.id}`)} columnas={[
        { campo: 'registro', titulo: 'Orden' }, { campo: 'cliente', titulo: 'Cliente' }, { campo: 'referencia', titulo: 'Pedido del cliente' },
        { campo: 'modelo', titulo: 'Modelo' }, { campo: 'prendas', titulo: 'Prendas', num: true, ver: (o) => o.prendas.toLocaleString('es-PE') },
        { campo: 'precio', titulo: 'Precio', num: true, ver: (o) => soles4(o.precio) }, { campo: 'fecha_entrega', titulo: 'Entrega' },
        { campo: 'dias_para_entrega', titulo: 'Días', num: true, ver: (o) => <span style={{ color: o.dias_para_entrega <= 3 ? 'var(--rojo)' : undefined, fontWeight: 600 }}>{o.dias_para_entrega}</span> },
        { campo: 'estado', titulo: 'Estado', ver: (o) => <Etiqueta valor={o.estado} /> }]} />
    </>
  )
}

function Cotizacion({ c }) {
  if (!c) return null
  return (
    <div className="grilla">
      <Indicador valor={`${min(c.minutos_prenda)} min`} rotulo={`Por prenda · ${Number(c.minutos_orden).toLocaleString('es-PE')} min la orden`} />
      <Indicador valor={soles4(c.costo_prenda)} rotulo={`Costo por prenda · destajo ${soles4(c.destajo_prenda)}`} />
      <Indicador valor={soles4(c.precio_minimo)} rotulo="Precio mínimo para el margen objetivo" />
      {c.precio && <Indicador valor={`${c.margen_pct} %`} rotulo={`Margen · ${soles4(c.margen_prenda)} por prenda`} tono={c.cubre_margen ? '' : 'alerta'} />}
      {c.precio && <Indicador valor={soles2(c.total)} rotulo={`Total con IGV · detracción 10 % ${soles2(c.detraccion)}`} />}
    </div>
  )
}

export function OrdenServicioNueva({ ir }) {
  const modelos = (useDatos('/confeccion/modelos', null, []).datos || []).filter((m) => m.activo)
  const clientes = (useDatos('/terceros', { limite: 200 }, []).datos || []).filter((t) => t.es_cliente)
  const hoy = hoyLocal()
  const [f, setF] = useState({ cliente_id: '', modelo_id: '', referencia: '', precio: '', fecha_recepcion: hoy, fecha_entrega: '', sistema: 'linea' })
  const [colores, setColores] = useState([{ color: '', cant: {} }])
  const [cot, setCot] = useState(null)
  const [err, setErr] = useState(null)
  const modelo = modelos.find((m) => m.id === f.modelo_id)
  const tallas = modelo?.tallas || []
  const total = colores.reduce((s, c) => s + tallas.reduce((t, x) => t + (Number(c.cant[x]) || 0), 0), 0)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const cotizar = async () => {
    setErr(null)
    try { setCot(await api('/confeccion/cotizar', { metodo: 'POST', cuerpo: { modelo_id: f.modelo_id, cantidad: total, ...(f.precio ? { precio: f.precio } : {}) } })) } catch (ex) { setErr(ex) }
  }
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const lineas = colores.flatMap((c) => tallas.filter((t) => Number(c.cant[t]) > 0).map((t) => ({ color: c.color, talla: t, cantidad: Number(c.cant[t]) })))
    try {
      const o = await api('/confeccion/ordenes', { metodo: 'POST', cuerpo: { ...f, ...(f.referencia ? {} : { referencia: undefined }), lineas } })
      ir(`orden-servicio/${o.id}`)
    } catch (ex) { setErr(ex) }
  }
  return (
    <form onSubmit={enviar}>
      <Encabezado titulo="Nueva orden de servicio" descripcion="Pedido del cliente: el modelo trae sus tallas y su ruta; anote las prendas por color y talla, el precio por prenda (sin IGV) y la entrega. Calcule la cotización antes de aceptar el precio." />
      <Error error={err} />
      <div className="tarjeta">
        <h3 className="titulo-bloque">Pedido</h3>
        <div className="fila">
          <label style={{ flex: 2 }}>Cliente<select required value={f.cliente_id} onChange={set('cliente_id')}><option value="" disabled>— elegir —</option>
            {clientes.map((c) => <option key={c.id} value={c.id}>{c.nombre} ({c.numero_documento})</option>)}</select></label>
          <label style={{ flex: 2 }}>Modelo<select required value={f.modelo_id} onChange={(e) => { setF({ ...f, modelo_id: e.target.value }); setCot(null) }}><option value="" disabled>— elegir —</option>
            {modelos.map((m) => <option key={m.id} value={m.id}>{m.codigo} · {m.nombre}</option>)}</select></label>
          <label>Pedido del cliente<input value={f.referencia} placeholder="PO-4512" onChange={set('referencia')} /></label>
        </div>
        <div className="fila">
          <label>Precio por prenda S/<input required value={f.precio} placeholder="1.3000" onChange={set('precio')} /></label>
          <label>Recepción<input type="date" required value={f.fecha_recepcion} onChange={set('fecha_recepcion')} /></label>
          <label>Entrega<input type="date" required value={f.fecha_entrega} onChange={set('fecha_entrega')} /></label>
          <label style={{ flex: 2 }}>Sistema de costura<select value={f.sistema} onChange={set('sistema')}>{Object.entries(SISTEMAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        </div>
      </div>
      {modelo && (
        <div className="tarjeta">
          <h3 className="titulo-bloque">Prendas por color y talla</h3>
          <table className="matriz"><thead><tr><th>Color</th>{tallas.map((t) => <th key={t} className="n">{t}</th>)}<th className="n">Total</th><th /></tr></thead>
            <tbody>{colores.map((c, i) => (
              <tr key={i}>
                <td><input required value={c.color} placeholder="Negro" onChange={(e) => setColores(colores.map((x, j) => (j === i ? { ...x, color: e.target.value } : x)))} /></td>
                {tallas.map((t) => <td key={t} className="n"><input style={{ width: 80, textAlign: 'right' }} value={c.cant[t] || ''} placeholder="0"
                  onChange={(e) => setColores(colores.map((x, j) => (j === i ? { ...x, cant: { ...x.cant, [t]: e.target.value } } : x)))} /></td>)}
                <td className="n"><b>{tallas.reduce((s, t) => s + (Number(c.cant[t]) || 0), 0).toLocaleString('es-PE')}</b></td>
                <td>{colores.length > 1 && <button type="button" className="peligro" onClick={() => setColores(colores.filter((_, j) => j !== i))}>Quitar</button>}</td>
              </tr>))}
              <tr className="total"><td>Total</td>{tallas.map((t) => <td key={t} className="n">{colores.reduce((s, c) => s + (Number(c.cant[t]) || 0), 0).toLocaleString('es-PE')}</td>)}
                <td className="n">{total.toLocaleString('es-PE')}</td><td /></tr></tbody></table>
          <div className="acciones" style={{ marginTop: 12 }}><button type="button" className="secundario" onClick={() => setColores([...colores, { color: '', cant: {} }])}>+ Agregar color</button>
            <button type="button" className="secundario" disabled={!total} onClick={cotizar}>Calcular cotización</button></div>
        </div>
      )}
      <Cotizacion c={cot} />
      <div className="acciones pie"><button disabled={!total}>Registrar orden</button><button type="button" className="secundario" onClick={() => ir('ordenes-servicio')}>Cancelar</button></div>
    </form>
  )
}

export function OrdenServicioDetalle({ id, ir }) {
  const { datos: o, error, cargar } = useDatos(`/confeccion/ordenes/${id}`, null, [id])
  const orden = useDatos(o ? `/confeccion/modelos/${o.modelo_id}` : null, null, [o?.modelo_id]).datos?.tallas || []
  if (!o) return <Error error={error} />
  const tallas = [...new Set(o.lineas.map((l) => l.talla))].sort((a, b) => orden.indexOf(a) - orden.indexOf(b))
  const colores = [...new Set(o.lineas.map((l) => l.color))]
  const q = (c, t) => o.lineas.find((l) => l.color === c && l.talla === t)?.cantidad || 0
  return (
    <>
      <Encabezado titulo={`${o.registro} · ${o.cliente}`} descripcion={`${o.modelo} ${o.modelo_nombre}${o.referencia ? ` · pedido ${o.referencia}` : ''} · recibida ${o.fecha_recepcion} · entrega ${o.fecha_entrega} (${o.dias_para_entrega} días)`}>
        <Etiqueta valor={o.estado} /><button className="secundario" onClick={() => ir('ordenes-servicio')}>Volver</button>
      </Encabezado>
      <div className="tarjeta">
        <h3 className="titulo-bloque">Prendas por color y talla</h3>
        <table className="matriz"><thead><tr><th>Color</th>{tallas.map((t) => <th key={t} className="n">{t}</th>)}<th className="n">Total</th></tr></thead>
          <tbody>{colores.map((c) => <tr key={c}><td>{c}</td>{tallas.map((t) => <td key={t} className="n">{q(c, t).toLocaleString('es-PE')}</td>)}
            <td className="n"><b>{tallas.reduce((s, t) => s + q(c, t), 0).toLocaleString('es-PE')}</b></td></tr>)}
            <tr className="total"><td>Total</td>{tallas.map((t) => <td key={t} className="n">{colores.reduce((s, c) => s + q(c, t), 0).toLocaleString('es-PE')}</td>)}<td className="n">{o.prendas.toLocaleString('es-PE')}</td></tr></tbody></table>
      </div>
      <RecepcionesOrden o={o} ir={ir} />
      <ReposicionesOrden o={o} />
      <EspecificacionOrden o={o} />
      <TramosOrden o={o} />
      <AviosOrden o={o} />
      <TalleresExternos o={o} />
      <EntregaOrden o={o} recargar={cargar} />
      <h3>Cotización al registrar</h3>
      <p className="nota">Con el costo minuto de {soles4(o.costo_minuto)} y eficiencia de {o.eficiencia} % vigentes al registrar la orden. El costo real se comparará al cerrarla.</p>
      <Cotizacion c={o.cotizacion} />
    </>
  )
}

// ---- Bloque 4.3: avíos por prenda del modelo y recepción de cortes y avíos con la guía del cliente (D-115) ----
const cant = (v) => (v === null || v === undefined ? '—' : Number(v).toLocaleString('es-PE', { maximumFractionDigits: 4 }))
const dif = (v) => <span style={{ color: Number(v) < 0 ? 'var(--rojo)' : Number(v) > 0 ? 'var(--verde)' : undefined, fontWeight: 600 }}>{Number(v) > 0 ? '+' : ''}{cant(v)}</span>

function AviosModelo({ id }) {
  const items = (useDatos('/maestros/items', null, []).datos || []).filter((i) => ['hilo', 'avio'].includes(i.tipo))
  const { datos, cargar } = useDatos(`/confeccion/modelos/${id}/avios`, null, [id])
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  const actual = f || (datos || []).map((a) => ({ item_id: a.item_id, consumo: a.consumo, merma: a.merma }))
  const set = (i, k, v) => setF(actual.map((a, j) => (j === i ? { ...a, [k]: v } : a)))
  const guardar = async () => {
    setErr(null); setOk(false)
    try { await api(`/confeccion/modelos/${id}/avios`, { metodo: 'PUT', cuerpo: { avios: actual } }); setF(null); setOk(true); cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3 className="titulo-bloque">Avíos por prenda</h3>
      <p className="nota" style={{ marginTop: 0 }}>Lo que el cliente debe enviar por cada prenda: con esto se controla lo recibido y se liquida la devolución de saldos. Los avíos se crean en Maestros › Ítems con tipo hilo o avío.</p>
      <Error error={err} />{ok && <div className="ok">Avíos guardados.</div>}
      {actual.map((a, i) => {
        const it = items.find((x) => x.id === a.item_id) || {}
        return (
          <div className="fila" key={a.item_id}>
            <label style={{ flex: 3 }}>Avío<input disabled value={`${it.codigo || ''} · ${it.descripcion || ''} (${it.unidad_base || ''})`} /></label>
            <label>Consumo por prenda<input required value={a.consumo} onChange={(e) => set(i, 'consumo', e.target.value)} /></label>
            <label>Merma permitida %<input value={a.merma} onChange={(e) => set(i, 'merma', e.target.value)} /></label>
            <button type="button" className="peligro" onClick={() => setF(actual.filter((_, j) => j !== i))}>Quitar</button>
          </div>
        )
      })}
      <div className="fila"><label style={{ maxWidth: 420 }}>Agregar avío<select value="" onChange={(e) => e.target.value && setF([...actual, { item_id: e.target.value, consumo: '', merma: '0' }])}><option value="">— elegir —</option>
        {items.filter((x) => !actual.some((a) => a.item_id === x.id)).map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label></div>
      <div className="acciones"><button type="button" disabled={!f} onClick={guardar}>Guardar avíos</button></div>
    </div>
  )
}

function RecepcionesOrden({ o, ir }) {
  const { datos, error } = useDatos(`/confeccion/ordenes/${o.id}/recepciones`, null, [o.id])
  if (!datos) return <Error error={error} />
  const c = datos.control
  const falta = c.prendas.reduce((s, x) => s + Math.min(x.diferencia, 0), 0)
  const fallas = c.prendas.reduce((s, x) => s + x.falladas, 0)
  const aviosFalta = c.avios.filter((a) => Number(a.diferencia) < 0).length
  return (
    <>
      <Encabezado titulo="Cortes y avíos recibidos del cliente" descripcion="Cada guía de remisión del cliente con sus paquetes de cortes y sus avíos. Reclame lo faltante o fallado antes de coser.">
        {['registrada', 'recibida', 'en_proceso'].includes(o.estado) && <button onClick={() => ir(`recepcion-orden/${o.id}`)}>+ Registrar guía del cliente</button>}
      </Encabezado>
      <div className="grilla"><Indicador valor={datos.recepciones.length} rotulo="Guías recibidas" />
        <Indicador valor={c.prendas.reduce((s, x) => s + x.utiles, 0).toLocaleString('es-PE')} rotulo={`Prendas útiles de ${o.prendas.toLocaleString('es-PE')} pedidas`} />
        <Indicador valor={(-falta).toLocaleString('es-PE')} rotulo="Prendas por recibir" tono={falta ? 'alerta' : ''} />
        <Indicador valor={fallas.toLocaleString('es-PE')} rotulo="Piezas falladas" tono={fallas ? 'alerta' : ''} />
        <Indicador valor={aviosFalta} rotulo="Avíos incompletos" tono={aviosFalta ? 'alerta' : ''} /></div>
      <div className="tarjeta">
        <h3 className="titulo-bloque">Prendas: pedido contra recibido</h3>
        <table className="matriz"><thead><tr><th>Color</th><th>Talla</th><th className="n">Pedido</th><th className="n">Según guía</th><th className="n">Recibidas</th>
          <th className="n">Falladas</th><th className="n">Faltantes</th><th className="n">Repuestas</th><th className="n">Útiles</th><th className="n">Diferencia</th></tr></thead>
          <tbody>{c.prendas.map((x) => <tr key={x.color + x.talla}><td>{x.color}</td><td>{x.talla}</td><td className="n">{cant(x.pedido)}</td><td className="n">{cant(x.guia)}</td>
            <td className="n">{cant(x.recibidas)}</td><td className="n">{cant(x.falladas)}</td><td className="n">{cant(x.faltantes)}</td><td className="n">{cant(x.repuestas)}</td><td className="n"><b>{cant(x.utiles)}</b></td><td className="n">{dif(x.diferencia)}</td></tr>)}</tbody></table>
      </div>
      {c.avios.length > 0 && (
        <div className="tarjeta">
          <h3 className="titulo-bloque">Avíos: esperado contra recibido</h3>
          <table className="matriz"><thead><tr><th>Avío</th><th>Unidad</th><th className="n">Consumo por prenda</th><th className="n">Merma %</th><th className="n">Esperado</th>
            <th className="n">Según guía</th><th className="n">Recibido</th><th className="n">Diferencia</th></tr></thead>
            <tbody>{c.avios.map((a) => <tr key={a.item_id}><td>{a.codigo} · {a.descripcion}</td><td>{a.unidad}</td><td className="n">{cant(a.consumo)}</td><td className="n">{cant(a.merma)}</td>
              <td className="n">{cant(a.esperado)}</td><td className="n">{cant(a.guia)}</td><td className="n"><b>{cant(a.recibido)}</b></td><td className="n">{dif(a.diferencia)}</td></tr>)}</tbody></table>
        </div>
      )}
      {datos.recepciones.map((r) => (
        <div className="tarjeta" key={r.id}>
          <h3 className="titulo-bloque">{r.registro} · guía {r.guia} · {r.fecha}</h3>
          {r.observacion && <p className="nota" style={{ marginTop: 0 }}>{r.observacion}</p>}
          {r.paquetes.length > 0 && <p style={{ margin: '4px 0' }}>Paquetes {r.paquetes[0].numero} al {r.paquetes[r.paquetes.length - 1].numero}: {r.paquetes.map((p) =>
            `N.° ${p.numero} ${p.color} ${p.talla} ${p.recibidas}${p.falladas ? ` (${p.falladas} falladas)` : ''}`).join(' · ')}</p>}
          {r.avios.length > 0 && <p style={{ margin: '4px 0' }}>Avíos: {r.avios.map((a) => `${a.codigo} ${cant(a.recibida)} ${a.unidad}`).join(' · ')}</p>}
        </div>
      ))}
    </>
  )
}

export function RecepcionNueva({ id, ir }) {
  const { datos: o, error } = useDatos(`/confeccion/ordenes/${id}`, null, [id])
  const control = useDatos(`/confeccion/ordenes/${id}/recepciones`, null, [id]).datos
  const items = (useDatos('/maestros/items', null, []).datos || []).filter((i) => ['hilo', 'avio'].includes(i.tipo))
  const [f, setF] = useState({ guia: '', fecha: hoyLocal(), observacion: '' })
  const [paquetes, setPaquetes] = useState([])
  const [avios, setAvios] = useState(null)
  const [tam, setTam] = useState('25')
  const [err, setErr] = useState(null)
  if (!o || !control) return <Error error={error} />
  const aviosActual = avios || control.control.avios.map((a) => ({ item_id: a.item_id, cantidad_guia: '', recibida: '' }))
  const generar = () => {
    const n = Number(tam)
    if (!n) return
    setPaquetes(control.control.prendas.filter((x) => x.diferencia < 0).flatMap((x) => {
      const r = []
      for (let q = -x.diferencia; q > 0; q -= n) r.push({ color: x.color, talla: x.talla, cantidad_guia: String(Math.min(n, q)), recibidas: String(Math.min(n, q)), falladas: '0' })
      return r
    }))
  }
  const setP = (i, k, v) => setPaquetes(paquetes.map((p, j) => (j === i ? { ...p, [k]: v } : p)))
  const setA = (i, k, v) => setAvios(aviosActual.map((a, j) => (j === i ? { ...a, [k]: v } : a)))
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    try {
      await api(`/confeccion/ordenes/${id}/recepciones`, { metodo: 'POST', cuerpo: { guia: f.guia, fecha: f.fecha, ...(f.observacion ? { observacion: f.observacion } : {}),
        paquetes: paquetes.map((p) => ({ color: p.color, talla: p.talla, cantidad_guia: Number(p.cantidad_guia), recibidas: Number(p.recibidas), falladas: Number(p.falladas || 0) })),
        avios: aviosActual.filter((a) => a.cantidad_guia !== '' || a.recibida !== '').map((a) => ({ item_id: a.item_id, cantidad_guia: a.cantidad_guia || '0', recibida: a.recibida || '0' })) } })
      ir(`orden-servicio/${id}`)
    } catch (ex) { setErr(ex) }
  }
  const tot = (k) => paquetes.reduce((s, p) => s + (Number(p[k]) || 0), 0)
  const esperado = (itemId) => control.control.avios.find((a) => a.item_id === itemId)
  return (
    <form onSubmit={enviar}>
      <Encabezado titulo={`Guía del cliente · ${o.registro} · ${o.cliente}`} descripcion={`${o.modelo} ${o.modelo_nombre}. Anote lo que dice la guía y lo que realmente llegó, paquete por paquete; las piezas falladas se reclaman al cliente.`} />
      <Error error={err} />
      <div className="tarjeta"><div className="fila">
        <label>Guía de remisión del cliente<input required value={f.guia} placeholder="EG01-345" onChange={(e) => setF({ ...f, guia: e.target.value.toUpperCase() })} /></label>
        <label>Fecha de recepción<input type="date" required value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label style={{ flex: 2 }}>Observación<input value={f.observacion} placeholder="Faltó un paquete de talla M" onChange={(e) => setF({ ...f, observacion: e.target.value })} /></label>
      </div></div>
      <div className="tarjeta">
        <h3 className="titulo-bloque">Paquetes de cortes</h3>
        <div className="fila"><label style={{ maxWidth: 220 }}>Prendas por paquete<input value={tam} onChange={(e) => setTam(e.target.value)} /></label>
          <button type="button" className="secundario" onClick={generar}>Armar paquetes con lo que falta recibir</button>
          <button type="button" className="secundario" onClick={() => setPaquetes([...paquetes, { color: o.lineas[0].color, talla: o.lineas[0].talla, cantidad_guia: '', recibidas: '', falladas: '0' }])}>+ Agregar paquete</button></div>
        {paquetes.length > 0 && <table className="matriz"><thead><tr><th>#</th><th>Color y talla</th><th className="n">Según guía</th><th className="n">Recibidas</th><th className="n">Falladas</th><th /></tr></thead>
          <tbody>{paquetes.map((p, i) => (
            <tr key={i}><td>{i + 1}</td>
              <td><select value={`${p.color}|${p.talla}`} onChange={(e) => { const [c, t] = e.target.value.split('|'); setPaquetes(paquetes.map((x, j) => (j === i ? { ...x, color: c, talla: t } : x))) }}>
                {o.lineas.map((l) => <option key={l.color + l.talla} value={`${l.color}|${l.talla}`}>{l.color} · {l.talla}</option>)}</select></td>
              {['cantidad_guia', 'recibidas', 'falladas'].map((k) => <td key={k} className="n"><input style={{ width: 90, textAlign: 'right' }} required={k !== 'falladas'} value={p[k]} onChange={(e) => setP(i, k, e.target.value)} /></td>)}
              <td><button type="button" className="peligro" onClick={() => setPaquetes(paquetes.filter((_, j) => j !== i))}>Quitar</button></td></tr>))}
            <tr className="total"><td /><td>Total</td><td className="n">{tot('cantidad_guia').toLocaleString('es-PE')}</td><td className="n">{tot('recibidas').toLocaleString('es-PE')}</td><td className="n">{tot('falladas').toLocaleString('es-PE')}</td><td /></tr></tbody></table>}
      </div>
      <div className="tarjeta">
        <h3 className="titulo-bloque">Avíos</h3>
        {aviosActual.length === 0 && <p className="nota" style={{ marginTop: 0 }}>El modelo no tiene avíos por prenda: regístrelos en la ficha del modelo o agregue uno aquí.</p>}
        {aviosActual.length > 0 && <table className="matriz"><thead><tr><th>Avío</th><th className="n">Esperado</th><th className="n">Ya recibido</th><th className="n">Según guía</th><th className="n">Recibido</th><th /></tr></thead>
          <tbody>{aviosActual.map((a, i) => {
            const it = items.find((x) => x.id === a.item_id) || {}
            const x = esperado(a.item_id)
            return (<tr key={a.item_id}><td>{it.codigo} · {it.descripcion} ({it.unidad_base})</td><td className="n">{x ? cant(x.esperado) : '—'}</td><td className="n">{x ? cant(x.recibido) : '—'}</td>
              <td className="n"><input style={{ width: 100, textAlign: 'right' }} value={a.cantidad_guia} onChange={(e) => setA(i, 'cantidad_guia', e.target.value)} /></td>
              <td className="n"><input style={{ width: 100, textAlign: 'right' }} value={a.recibida} onChange={(e) => setA(i, 'recibida', e.target.value)} /></td>
              <td><button type="button" className="peligro" onClick={() => setAvios(aviosActual.filter((_, j) => j !== i))}>Quitar</button></td></tr>)
          })}</tbody></table>}
        <div className="fila"><label style={{ maxWidth: 420 }}>Agregar avío<select value="" onChange={(e) => e.target.value && setAvios([...aviosActual, { item_id: e.target.value, cantidad_guia: '', recibida: '' }])}><option value="">— elegir —</option>
          {items.filter((x) => !aviosActual.some((a) => a.item_id === x.id)).map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label></div>
      </div>
      <div className="acciones pie"><button>Registrar recepción</button><button type="button" className="secundario" onClick={() => ir(`orden-servicio/${id}`)}>Cancelar</button></div>
    </form>
  )
}

// ---- Bloque 4.4: tramos, ticket con cupones, registro por escaneo o tecleo, horas y destajo (D-116) ----
function TramosOrden({ o }) {
  const { datos, error, cargar } = useDatos(`/confeccion/ordenes/${o.id}/tramos`, null, [o.id])
  const [ed, setEd] = useState(null)
  const [err, setErr] = useState(null)
  if (!datos) return <Error error={error} />
  const guardar = async (sistema, tramos) => {
    setErr(null)
    try { await api(`/confeccion/ordenes/${o.id}/tramos`, { metodo: 'PUT', cuerpo: { sistema, ...(tramos ? { tramos } : {}) } }); setEd(null); cargar() } catch (ex) { setErr(ex) }
  }
  const aTramos = () => {
    const g = {}
    datos.operaciones.forEach((op) => { const n = Number(ed.asignado[op.secuencia]) || 1; (g[n] = g[n] || []).push(op) })
    return Object.keys(g).sort((a, b) => a - b).map((n) => ({ nombre: (ed.nombres[n] || (g[n].length === 1 ? g[n][0].nombre : `Tramo ${n}`)).slice(0, 60), secuencias: g[n].map((x) => x.secuencia) }))
  }
  const editar = () => {
    const asignado = {}; const nombres = {}
    datos.tramos.forEach((t) => { nombres[t.numero] = t.nombre; t.secuencias.forEach((s) => { asignado[s] = t.numero }) })
    setEd({ asignado, nombres })
  }
  return (
    <>
      <Encabezado titulo="Costura: sistema y cupones" descripcion="Cada tramo es un cupón del ticket. El costurero lo corta al terminar y lo cobra con su ficha; la tarifa del tramo es la suma de sus operaciones.">
        <button className="secundario" onClick={() => descargar(`/confeccion/ordenes/${o.id}/tickets`).catch(setErr)}>Imprimir tickets</button>
      </Encabezado>
      <Error error={err} />
      <div className="tarjeta">
        <div className="fila"><label style={{ maxWidth: 460 }}>Sistema de costura<select disabled={datos.bloqueado} value={datos.sistema} onChange={(e) => guardar(e.target.value)}>
          {Object.entries(SISTEMAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          {!datos.bloqueado && !ed && <button type="button" className="secundario" onClick={editar}>Agrupar operaciones en tramos</button>}
          {datos.bloqueado && <span className="nota">Ya hay cupones registrados: el sistema y los tramos quedan fijos.</span>}</div>
        {ed ? (
          <>
            <table className="matriz"><thead><tr><th>#</th><th>Operación</th><th className="n">Minutos</th><th className="n">Tarifa</th><th className="n">Tramo</th></tr></thead>
              <tbody>{datos.operaciones.map((op) => <tr key={op.secuencia}><td>{op.secuencia}</td><td>{op.codigo} · {op.nombre}</td><td className="n">{min(op.minutos)}</td><td className="n">{soles4(op.tarifa)}</td>
                <td className="n"><input style={{ width: 60, textAlign: 'right' }} value={ed.asignado[op.secuencia] || ''} onChange={(e) => setEd({ ...ed, asignado: { ...ed.asignado, [op.secuencia]: e.target.value } })} /></td></tr>)}</tbody></table>
            <div className="acciones" style={{ marginTop: 10 }}><button type="button" onClick={() => guardar(datos.sistema, aTramos())}>Guardar tramos</button>
              <button type="button" className="secundario" onClick={() => setEd(null)}>Cancelar</button></div>
          </>
        ) : (
          <table className="matriz"><thead><tr><th>Cupón</th><th>Tramo</th><th>Operaciones</th><th className="n">Minutos</th><th className="n">Pago por prenda</th></tr></thead>
            <tbody>{datos.tramos.map((t) => <tr key={t.numero}><td>{String(t.numero).padStart(2, '0')}</td><td>{t.nombre}</td>
              <td>{t.secuencias.map((s) => datos.operaciones.find((x) => x.secuencia === s)?.codigo).join(', ')}</td><td className="n">{min(t.minutos)}</td><td className="n">{soles4(t.tarifa)}</td></tr>)}</tbody></table>
        )}
      </div>
    </>
  )
}

let audio = null
const pitido = (ok) => {
  try {
    audio = audio || new (window.AudioContext || window.webkitAudioContext)()
    const o = audio.createOscillator(); const g = audio.createGain()
    o.frequency.value = ok ? 1200 : 220; o.connect(g); g.connect(audio.destination); g.gain.value = 0.15
    o.start(); o.stop(audio.currentTime + (ok ? 0.08 : 0.35))
  } catch { /* sin sonido en este navegador */ }
}

export function RegistroCupones() {
  const [fecha, setFecha] = useState(hoyLocal())
  const [ficha, setFicha] = useState(null)
  const [texto, setTexto] = useState('')
  const [hechos, setHechos] = useState([])
  const [aviso, setAviso] = useState(null)
  const [parcial, setParcial] = useState('')
  const leer = async (e) => {
    e.preventDefault()
    const v = texto.replace(/\D/g, '')
    setTexto('')
    if (v.length >= 1 && v.length <= 4) { setFicha(Number(v)); setAviso({ ok: true, msg: `Ficha ${Number(v)}: escanee o teclee sus cupones` }); pitido(true); return }
    if (v.length !== 10) { setAviso({ ok: false, msg: 'Lea una ficha (hasta 4 dígitos) o un cupón (10 dígitos)' }); pitido(false); return }
    if (!ficha) { setAviso({ ok: false, msg: 'Primero lea la ficha del operario o del módulo' }); pitido(false); return }
    try {
      const r = await api('/confeccion/cupones', { metodo: 'POST', cuerpo: { ficha, codigo: v, fecha, ...(Number(parcial) > 0 ? { cantidad: Number(parcial) } : {}) } })
      setParcial(''); setHechos([r, ...hechos]); setAviso({ ok: true, msg: `${r.cupon} · ${r.cobrador} · ${r.cantidad} prendas · ${soles2(r.importe)}` }); pitido(true)
    } catch (ex) { setAviso({ ok: false, msg: ex.message }); pitido(false) }
  }
  const mios = hechos.filter((h) => h.ficha === ficha)
  return (
    <>
      <Encabezado titulo="Registro de cupones" descripcion="Lea primero la ficha del costurero (o del módulo) y luego sus cupones, uno tras otro. Con lector de código de barras o tecleando los números: es la misma casilla." />
      <div className="tarjeta"><form className="fila" onSubmit={leer}>
        <label style={{ maxWidth: 200 }}>Fecha de producción<input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} /></label>
        <label style={{ flex: 3 }}>Ficha o cupón<input autoFocus inputMode="numeric" value={texto} placeholder="0007  ·  0012-007-02-7" onChange={(e) => setTexto(e.target.value)}
          style={{ fontSize: 22, letterSpacing: 2 }} /></label>
        <label style={{ maxWidth: 190 }}>Prendas (solo paquete dividido)<input inputMode="numeric" value={parcial} placeholder="todas" onChange={(e) => setParcial(e.target.value.replace(/\D/g, ''))} /></label>
        <button>Registrar</button></form>
        {aviso && <div className={aviso.ok ? 'ok' : 'error'} style={{ fontSize: 16 }}>{aviso.msg}</div>}
      </div>
      <div className="grilla"><Indicador valor={ficha || '—'} rotulo="Ficha en curso" /><Indicador valor={mios.length} rotulo="Cupones de esta ficha en la sesión" />
        <Indicador valor={mios.reduce((s, h) => s + h.cantidad, 0).toLocaleString('es-PE')} rotulo="Prendas" />
        <Indicador valor={soles2(mios.reduce((s, h) => s + Number(h.importe), 0))} rotulo="Destajo" /></div>
      <Tabla filas={hechos} columnas={[{ campo: 'cupon', titulo: 'Cupón' }, { campo: 'cobrador', titulo: 'Cobra' }, { campo: 'orden', titulo: 'Orden' },
        { campo: 'paquete', titulo: 'Paquete', num: true }, { campo: 'color', titulo: 'Color' }, { campo: 'talla', titulo: 'Talla' }, { campo: 'tramo_nombre', titulo: 'Tramo' },
        { campo: 'cantidad', titulo: 'Prendas', num: true }, { campo: 'importe', titulo: 'Importe', num: true, ver: (h) => soles2(h.importe) }]} />
    </>
  )
}

export function HorasDia() {
  const [fecha, setFecha] = useState(hoyLocal())
  const ops = (useDatos('/confeccion/operarios', null, []).datos || []).filter((o) => o.activo)
  const { datos } = useDatos('/confeccion/asistencia', { fecha }, [fecha])
  const [h, setH] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  const actual = h || Object.fromEntries((datos || []).map((x) => [x.ficha, x.horas]))
  const guardar = async () => {
    setErr(null); setOk(false)
    const horas = Object.entries(actual).filter(([, v]) => Number(v) > 0).map(([f, v]) => ({ ficha: Number(f), horas: v }))
    try { await api('/confeccion/asistencia', { metodo: 'PUT', cuerpo: { fecha, horas } }); setH(null); setOk(true) } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Horas del día" descripcion="Horas trabajadas por cada costurero: con ellas se reparte el destajo de los módulos y se mide la eficiencia." />
      <Error error={err} />{ok && <div className="ok">Horas guardadas.</div>}
      <div className="tarjeta">
        <div className="fila"><label style={{ maxWidth: 220 }}>Fecha<input type="date" value={fecha} onChange={(e) => { setFecha(e.target.value); setH(null) }} /></label>
          <button type="button" className="secundario" onClick={() => setH(Object.fromEntries(ops.map((o) => [o.ficha, actual[o.ficha] || '8'])))}>Todos con 8 horas</button></div>
        <table className="matriz"><thead><tr><th className="n">Ficha</th><th>Operario</th><th>Línea</th><th>Pago</th><th className="n">Horas</th></tr></thead>
          <tbody>{ops.map((o) => <tr key={o.id}><td className="n">{o.ficha}</td><td>{o.nombre}</td><td>{o.linea || '—'}</td><td>{o.pago}</td>
            <td className="n"><input style={{ width: 80, textAlign: 'right' }} value={actual[o.ficha] || ''} placeholder="0" onChange={(e) => setH({ ...actual, [o.ficha]: e.target.value })} /></td></tr>)}</tbody></table>
        <div className="acciones" style={{ marginTop: 12 }}><button type="button" onClick={guardar}>Guardar horas</button></div>
      </div>
    </>
  )
}

const lunes = () => { const d = new Date(hoyLocal() + 'T00:00:00'); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return d.toISOString().slice(0, 10) }
const mas = (f, n) => { const d = new Date(f + 'T00:00:00'); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10) }

export function Destajo() {
  const [desde, setDesde] = useState(lunes())
  const [hasta, setHasta] = useState(mas(lunes(), 5))
  const { datos, error } = useDatos('/confeccion/destajo', { desde, hasta }, [desde, hasta])
  return (
    <>
      <Encabezado titulo="Destajo de la semana" descripcion="Lo que gana cada costurero por sus cupones, más su parte del módulo repartida por horas. La eficiencia compara los minutos producidos con los minutos trabajados." />
      <div className="tarjeta"><div className="fila">
        <label style={{ maxWidth: 200 }}>Desde<input type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></label>
        <label style={{ maxWidth: 200 }}>Hasta<input type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} /></label>
        <button type="button" className="secundario" onClick={() => { setDesde(mas(desde, -7)); setHasta(mas(hasta, -7)) }}>← Semana anterior</button>
        <button type="button" className="secundario" onClick={() => { setDesde(mas(desde, 7)); setHasta(mas(hasta, 7)) }}>Semana siguiente →</button></div></div>
      <Error error={error} />
      {datos && <>
        <div className="grilla"><Indicador valor={soles2(datos.total)} rotulo="Total del destajo" /><Indicador valor={datos.operarios.length} rotulo="Costureros" />
          <Indicador valor={datos.operarios.reduce((s, o) => s + o.prendas, 0).toLocaleString('es-PE')} rotulo="Prendas por cupón propio" />
          <Indicador valor={datos.modulos.reduce((s, m) => s + m.prendas, 0).toLocaleString('es-PE')} rotulo="Prendas de módulos" /></div>
        <Tabla filas={datos.operarios} columnas={[{ campo: 'ficha', titulo: 'Ficha', num: true }, { campo: 'nombre', titulo: 'Costurero' }, { campo: 'linea', titulo: 'Línea' },
          { campo: 'horas', titulo: 'Horas', num: true }, { campo: 'cupones', titulo: 'Cupones', num: true }, { campo: 'prendas', titulo: 'Prendas', num: true },
          { campo: 'importe', titulo: 'Por cupones', num: true, ver: (o) => soles2(o.importe) }, { campo: 'importe_modulo', titulo: 'Parte del módulo', num: true, ver: (o) => soles2(o.importe_modulo) },
          { campo: 'total', titulo: 'Total', num: true, ver: (o) => <b>{soles2(o.total)}</b> },
          { campo: 'eficiencia', titulo: 'Eficiencia', num: true, ver: (o) => (o.eficiencia === null ? '—' : `${o.eficiencia} %`) }]} />
        {datos.modulos.length > 0 && <><h3>Módulos</h3>
          <Tabla filas={datos.modulos} columnas={[{ campo: 'ficha', titulo: 'Ficha', num: true }, { campo: 'nombre', titulo: 'Módulo' }, { campo: 'cupones', titulo: 'Cupones', num: true },
            { campo: 'prendas', titulo: 'Prendas', num: true }, { campo: 'horas', titulo: 'Horas del equipo', num: true }, { campo: 'importe', titulo: 'Destajo', num: true, ver: (m) => soles2(m.importe) },
            { campo: 'por_repartir', titulo: 'Sin repartir (faltan horas)', num: true, ver: (m) => soles2(m.por_repartir) }]} /></>}
      </>}
    </>
  )
}

// ---- Bloque 4.5: liquidación y devolución de avíos, calidad interna (D-117) ----
const DEFECTOS = { costura_salida: 'Costura salida', puntada_saltada: 'Puntada saltada', fruncido: 'Fruncido', medida: 'Medida fuera de tolerancia',
  mancha: 'Mancha', rotura: 'Rotura', pieza_cambiada: 'Pieza cambiada', otro: 'Otro' }

function AviosOrden({ o }) {
  const { datos, error, cargar } = useDatos(`/confeccion/ordenes/${o.id}/avios`, null, [o.id])
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  if (!datos) return <Error error={error} />
  const abrir = () => setF({ guia: '', fecha: hoyLocal(), observacion: '', cant: Object.fromEntries(datos.liquidacion.filter((a) => Number(a.saldo) - Number(a.devuelto) > 0)
    .map((a) => [a.item_id, String(Number((Number(a.saldo) - Number(a.devuelto)).toFixed(4)))])) })
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const avios = Object.entries(f.cant).filter(([, v]) => Number(v) > 0).map(([item_id, cantidad]) => ({ item_id, cantidad }))
    try { await api(`/confeccion/ordenes/${o.id}/devoluciones`, { metodo: 'POST', cuerpo: { guia: f.guia, fecha: f.fecha, ...(f.observacion ? { observacion: f.observacion } : {}), avios } }); setF(null); cargar() }
    catch (ex) { setErr(ex) }
  }
  if (!datos.liquidacion.length) return null
  return (
    <>
      <Encabezado titulo="Liquidación de avíos" descripcion="Lo recibido menos el consumo estándar de las prendas útiles y la merma permitida es el saldo que se devuelve al cliente con la guía del taller. La diferencia negativa es lo que falta devolver o se consumió de más.">
        {!f && !['cerrada', 'anulada'].includes(o.estado) && <button onClick={abrir}>+ Devolver saldos al cliente</button>}
      </Encabezado>
      <Error error={err} />
      {f && (
        <form className="tarjeta" onSubmit={enviar}>
          <div className="fila">
            <label>Guía de remisión del taller<input required value={f.guia} placeholder="T001-88" onChange={(e) => setF({ ...f, guia: e.target.value.toUpperCase() })} /></label>
            <label>Fecha<input type="date" required value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
            <label style={{ flex: 2 }}>Observación<input value={f.observacion} onChange={(e) => setF({ ...f, observacion: e.target.value })} /></label></div>
          <table className="matriz"><thead><tr><th>Avío</th><th className="n">Saldo por devolver</th><th className="n">Se devuelve ahora</th></tr></thead>
            <tbody>{datos.liquidacion.filter((a) => Number(a.recibido) > 0).map((a) => <tr key={a.item_id}><td>{a.codigo} · {a.descripcion} ({a.unidad})</td>
              <td className="n">{cant(Number(a.saldo) - Number(a.devuelto))}</td>
              <td className="n"><input style={{ width: 110, textAlign: 'right' }} value={f.cant[a.item_id] || ''} placeholder="0" onChange={(e) => setF({ ...f, cant: { ...f.cant, [a.item_id]: e.target.value } })} /></td></tr>)}</tbody></table>
          <div className="acciones" style={{ marginTop: 10 }}><button>Registrar devolución</button><button type="button" className="secundario" onClick={() => setF(null)}>Cancelar</button></div>
        </form>
      )}
      <div className="tarjeta">
        <table className="matriz"><thead><tr><th>Avío</th><th>Unidad</th><th className="n">Recibido</th><th className="n">Consumo estándar</th><th className="n">Merma permitida</th>
          <th className="n">Saldo a devolver</th><th className="n">Devuelto</th><th className="n">Diferencia</th></tr></thead>
          <tbody>{datos.liquidacion.map((a) => <tr key={a.item_id}><td>{a.codigo} · {a.descripcion}</td><td>{a.unidad}</td><td className="n">{cant(a.recibido)}</td>
            <td className="n">{cant(a.consumo)}</td><td className="n">{cant(a.merma)}</td><td className="n">{Number(a.saldo) < 0 ? <span style={{ color: 'var(--rojo)', fontWeight: 600 }} title="El cliente envió menos de lo que se consume">falta {cant(-a.saldo)}</span> : <b>{cant(a.saldo)}</b>}</td><td className="n">{cant(a.devuelto)}</td>
            <td className="n">{dif(a.diferencia)}</td></tr>)}</tbody></table>
        <p className="nota" style={{ marginBottom: 0 }}>Base: {datos.liquidacion[0].prendas.toLocaleString('es-PE')} prendas útiles recibidas.
          {datos.devoluciones.length > 0 && ` Devoluciones: ${datos.devoluciones.map((d) => `${d.registro} guía ${d.guia} (${d.fecha})`).join(' · ')}.`}</p>
      </div>
    </>
  )
}

export function Calidad() {
  const [desde, setDesde] = useState(lunes())
  const [hasta, setHasta] = useState(mas(lunes(), 5))
  const { datos, error, cargar } = useDatos('/confeccion/calidad', { desde, hasta }, [desde, hasta])
  const [f, setF] = useState({ codigo: '', cantidad: '1', defecto: 'costura_salida', accion: 'reproceso', ficha: '', fecha: hoyLocal() })
  const [aviso, setAviso] = useState(null)
  const enviar = async (e) => {
    e.preventDefault()
    try {
      const r = await api('/confeccion/defectos', { metodo: 'POST', cuerpo: { codigo: f.codigo.replace(/\D/g, ''), cantidad: Number(f.cantidad), defecto: f.defecto, accion: f.accion,
        fecha: f.fecha, ...(f.ficha ? { ficha: Number(f.ficha) } : {}) } })
      setAviso({ ok: true, msg: `${r.cupon} · ${r.cobrador} · ${r.cantidad} ${DEFECTOS[r.defecto].toLowerCase()} · ${r.accion}` }); pitido(true)
      setF({ ...f, codigo: '', cantidad: '1', ficha: '' }); cargar()
    } catch (ex) { setAviso({ ok: false, msg: ex.message }); pitido(false) }
  }
  return (
    <>
      <Encabezado titulo="Calidad interna" descripcion="Lea el cupón de la operación con defecto: el sistema sabe quién la cosió. Así cada costurero ve sus reprocesos y segundas. Los defectos que observa el auditor del cliente se registran en la auditoría de la orden y se ven aparte." />
      <form className="tarjeta" onSubmit={enviar}>
        <div className="fila">
          <label style={{ flex: 3, minWidth: 260 }}>Cupón de la operación<input required autoFocus inputMode="numeric" value={f.codigo} placeholder="0012-007-02-7" onChange={(e) => setF({ ...f, codigo: e.target.value })} style={{ fontSize: 18 }} /></label>
          <label style={{ minWidth: 110 }}>Prendas<input required value={f.cantidad} onChange={(e) => setF({ ...f, cantidad: e.target.value })} /></label>
          <label style={{ minWidth: 190 }}>Ficha (si lo cosieron dos)<input value={f.ficha} onChange={(e) => setF({ ...f, ficha: e.target.value })} /></label></div>
        <div className="fila">
          <label style={{ flex: 2, minWidth: 220 }}>Defecto<select value={f.defecto} onChange={(e) => setF({ ...f, defecto: e.target.value })}>{Object.entries(DEFECTOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          <label style={{ minWidth: 160 }}>Acción<select value={f.accion} onChange={(e) => setF({ ...f, accion: e.target.value })}><option value="reproceso">Reproceso</option><option value="segunda">Segunda</option></select></label>
          <label style={{ minWidth: 170 }}>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
          <button>Registrar</button></div>
        {aviso && <div className={aviso.ok ? 'ok' : 'error'}>{aviso.msg}</div>}
      </form>
      <div className="tarjeta"><div className="fila">
        <label style={{ maxWidth: 200 }}>Desde<input type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></label>
        <label style={{ maxWidth: 200 }}>Hasta<input type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} /></label></div></div>
      <Error error={error} />
      {datos && <>
        <h3>Calidad interna del taller</h3>
        <div className="grilla">{datos.defectos.filter((d) => d.interno).map((d) => <Indicador key={d.defecto} valor={d.interno} rotulo={DEFECTOS[d.defecto]} tono="alerta" />)}
          {!datos.defectos.some((d) => d.interno) && <Indicador valor="0" rotulo="Defectos internos en el periodo" />}</div>
        <Tabla filas={datos.cobradores} columnas={[{ campo: 'ficha', titulo: 'Ficha', num: true }, { campo: 'nombre', titulo: 'Costurero o módulo' },
          { campo: 'prendas', titulo: 'Prendas', num: true }, { campo: 'defectos', titulo: 'Defectos', num: true }, { campo: 'reprocesos', titulo: 'Reprocesos', num: true },
          { campo: 'segundas', titulo: 'Segundas', num: true }, { campo: 'porcentaje', titulo: '% defectos', num: true, ver: (c) => (c.porcentaje === null ? '—' : `${c.porcentaje} %`) }]} />
        <h3>Observados por el auditor del cliente</h3>
        {datos.cobradores.some((c) => c.cliente) ? <>
          <div className="grilla">{datos.defectos.filter((d) => d.cliente).map((d) => <Indicador key={d.defecto} valor={d.cliente} rotulo={DEFECTOS[d.defecto]} tono="alerta" />)}</div>
          <Tabla filas={datos.cobradores.filter((c) => c.cliente)} columnas={[{ campo: 'ficha', titulo: 'Ficha', num: true }, { campo: 'nombre', titulo: 'Costurero o módulo' },
            { campo: 'prendas', titulo: 'Prendas', num: true }, { campo: 'cliente', titulo: 'Defectos', num: true },
            { campo: 'porcentaje_cliente', titulo: '% defectos', num: true, ver: (c) => (c.porcentaje_cliente === null ? '—' : `${c.porcentaje_cliente} %`) },
            { campo: 'descuento_cliente', titulo: 'Descuento del cliente', num: true, ver: (c) => soles2(c.descuento_cliente) }]} /></>
          : <p className="nota">El auditor del cliente no observó defectos en el periodo.</p>}
      </>}
    </>
  )
}

// ---- Bloque 4.6: planilla semanal del destajo (D-120) ----
const menos = (v) => (Number(v) ? `- ${soles2(v)}` : '—')
const COLS_PLANILLA = [{ campo: 'ficha', titulo: 'Ficha', num: true }, { campo: 'nombre', titulo: 'Costurero' }, { campo: 'horas', titulo: 'Horas', num: true },
  { campo: 'cupones', titulo: 'Cupones', num: true }, { campo: 'destajo', titulo: 'Destajo', num: true, ver: (x) => soles2(x.destajo) },
  { campo: 'parte_modulo', titulo: 'Parte del módulo', num: true, ver: (x) => (Number(x.parte_modulo) ? soles2(x.parte_modulo) : '—') },
  { campo: 'descuento_defectos', titulo: 'Defectos', num: true, ver: (x) => menos(x.descuento_defectos) },
  { campo: 'descuentos', titulo: 'Otros descuentos', num: true, ver: (x) => menos(x.descuentos) }, { campo: 'adelantos', titulo: 'Adelantos', num: true, ver: (x) => menos(x.adelantos) },
  { campo: 'neto', titulo: 'Neto', num: true, ver: (x) => <b style={{ color: Number(x.neto) < 0 ? 'var(--rojo)' : undefined }}>{soles2(x.neto)}</b> },
  { campo: 'eficiencia', titulo: 'Eficiencia', num: true, ver: (x) => (x.eficiencia === null ? '—' : `${x.eficiencia} %`) }]

export function PlanillaDestajo({ ir }) {
  const [desde, setDesde] = useState(lunes())
  const [hasta, setHasta] = useState(mas(lunes(), 5))
  const previa = useDatos('/confeccion/planillas/previa', { desde, hasta }, [desde, hasta])
  const lista = useDatos('/confeccion/planillas', null, [])
  const ajustes = useDatos('/confeccion/ajustes', null, [])
  const [a, setA] = useState({ ficha: '', tipo: 'adelanto', motivo: 'cliente', fecha: hoyLocal(), importe: '', detalle: '' })
  const [err, setErr] = useState(null)
  const recargar = () => { previa.cargar(); lista.cargar(); ajustes.cargar() }
  const cerrar = async () => {
    if (!window.confirm(`¿Cerrar la planilla del ${desde} al ${hasta}? Lo liquidado ya no se vuelve a pagar.`)) return
    setErr(null)
    try { const p = await api('/confeccion/planillas', { metodo: 'POST', cuerpo: { desde, hasta } }); recargar(); ir(`planilla/${p.id}`) } catch (ex) { setErr(ex) }
  }
  const ajustar = async (e) => {
    e.preventDefault(); setErr(null)
    const cuerpo = { ficha: Number(a.ficha), tipo: a.tipo, fecha: a.fecha, importe: a.importe, ...(a.tipo === 'descuento' ? { motivo: a.motivo } : {}), ...(a.detalle ? { detalle: a.detalle } : {}) }
    try { await api('/confeccion/ajustes', { metodo: 'POST', cuerpo }); setA({ ...a, ficha: '', importe: '', detalle: '' }); recargar() } catch (ex) { setErr(ex) }
  }
  const p = previa.datos
  return (
    <>
      <Encabezado titulo="Planilla del destajo" descripcion="Liquidación semanal de cada costurero: sus cupones, su parte del módulo, los defectos que originó (a la tarifa del tramo), otros descuentos y adelantos. Es el pago de la producción; la planilla legal va en el módulo Planillas." />
      <Error error={err || previa.error} />
      <div className="tarjeta"><div className="fila">
        <label style={{ maxWidth: 200 }}>Desde<input type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></label>
        <label style={{ maxWidth: 200 }}>Hasta<input type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} /></label>
        <button type="button" className="secundario" onClick={() => { setDesde(mas(desde, -7)); setHasta(mas(hasta, -7)) }}>← Semana anterior</button>
        <button type="button" className="secundario" onClick={() => { setDesde(mas(desde, 7)); setHasta(mas(hasta, 7)) }}>Semana siguiente →</button>
        <button type="button" disabled={!p?.lineas.length} onClick={cerrar}>Cerrar planilla</button></div>
        <p className="nota" style={{ marginBottom: 0 }}>Vista previa: incluye todo lo pendiente de pago hasta la fecha final, también cupones atrasados de semanas anteriores.</p></div>
      {p && <>
        <div className="grilla"><Indicador valor={soles2(p.total)} rotulo="Total a pagar" /><Indicador valor={p.lineas.length} rotulo="Costureros" />
          <Indicador valor={soles2(p.lineas.reduce((s, x) => s + Number(x.descuento_defectos), 0))} rotulo="Descuentos por defectos" />
          <Indicador valor={soles2(p.lineas.reduce((s, x) => s + Number(x.adelantos), 0))} rotulo="Adelantos" /></div>
        {p.modulos.some((m) => m.sin_horas) && <div className="error">Hay módulos sin horas registradas: regístrelas en «Horas del día» para repartir su destajo.</div>}
        <Tabla filas={p.lineas} columnas={COLS_PLANILLA} />
      </>}
      <form className="tarjeta" onSubmit={ajustar}>
        <h3 className="titulo-bloque">Adelantos y descuentos</h3>
        <div className="fila">
          <label style={{ maxWidth: 110 }}>Ficha<input required value={a.ficha} onChange={(e) => setA({ ...a, ficha: e.target.value })} /></label>
          <label>Tipo<select value={a.tipo} onChange={(e) => setA({ ...a, tipo: e.target.value })}><option value="adelanto">Adelanto</option><option value="descuento">Descuento</option></select></label>
          {a.tipo === 'descuento' && <label>Motivo<select value={a.motivo} onChange={(e) => setA({ ...a, motivo: e.target.value })}><option value="cliente">Defectos que descontó el cliente</option><option value="otro">Otro</option></select></label>}
          <label>Fecha<input type="date" value={a.fecha} onChange={(e) => setA({ ...a, fecha: e.target.value })} /></label>
          <label style={{ maxWidth: 140 }}>Importe S/<input required value={a.importe} onChange={(e) => setA({ ...a, importe: e.target.value })} /></label>
          <label style={{ flex: 2 }}>Detalle<input value={a.detalle} onChange={(e) => setA({ ...a, detalle: e.target.value })} /></label>
          <button>Registrar</button></div>
        <Tabla filas={ajustes.datos} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'ficha', titulo: 'Ficha', num: true }, { campo: 'nombre', titulo: 'Costurero' },
          { campo: 'tipo', titulo: 'Tipo' }, { campo: 'motivo', titulo: 'Motivo' }, { campo: 'detalle', titulo: 'Detalle' }, { campo: 'importe', titulo: 'Importe', num: true, ver: (x) => soles2(x.importe) }]} />
      </form>
      <h3>Planillas cerradas</h3>
      <Tabla filas={lista.datos} alClic={(x) => ir(`planilla/${x.id}`)} columnas={[{ campo: 'registro', titulo: 'Planilla' }, { campo: 'desde', titulo: 'Desde' }, { campo: 'hasta', titulo: 'Hasta' },
        { campo: 'costureros', titulo: 'Costureros', num: true }, { campo: 'total', titulo: 'Total pagado', num: true, ver: (x) => soles2(x.total) }]} />
    </>
  )
}

export function PlanillaDetalle({ id, ir }) {
  const { datos: p, error } = useDatos(`/confeccion/planillas/${id}`, null, [id])
  const [err, setErr] = useState(null)
  if (!p) return <Error error={error} />
  return (
    <>
      <Encabezado titulo={`Planilla ${p.registro}`} descripcion={`Del ${p.desde} al ${p.hasta} · ${p.costureros} costureros · total pagado ${soles2(p.total)}`}>
        <button onClick={() => descargar(`/confeccion/planillas/${id}/boletas`).catch(setErr)}>Boletas en PDF</button>
        <button className="secundario" onClick={() => ir('planilla-destajo')}>Volver</button>
      </Encabezado>
      <Error error={err} />
      <Tabla filas={p.lineas} columnas={COLS_PLANILLA} />
      <RecibosHonorarios id={id} />
    </>
  )
}

// D-130: el operario con recibo por honorarios lo emite después del cierre; Tesorería le paga cuando se registra
function RecibosHonorarios({ id }) {
  const pendientes = useDatos(`/confeccion/planillas/${id}/recibos`, null, [id])
  const [r, setR] = useState(null)
  const [hecho, setHecho] = useState(null)
  const [err, setErr] = useState(null)
  const registrar = async (e) => {
    e.preventDefault(); setErr(null)
    try {
      const x = await api(`/confeccion/planillas/${id}/recibos`, { metodo: 'POST', cuerpo: { ficha: r.ficha, serie: r.serie, numero: Number(r.numero), fecha: r.fecha } })
      setHecho(x); setR(null); pendientes.cargar()
    } catch (ex) { setErr(ex) }
  }
  if (!pendientes.datos?.length && !hecho) return null
  return (
    <div className="tarjeta">
      <h3 className="titulo-bloque">Recibos por honorarios pendientes</h3>
      <p className="nota">Se retiene el 8 % de 4.ª si el recibo supera S/ 1,500 y el operario no tiene constancia de suspensión del año. Sin recibo, Tesorería no puede pagarle.</p>
      <Error error={err} />
      {hecho && <div className="ok">{`RH ${hecho.serie}-${hecho.numero} de ${hecho.nombre}: ${soles2(hecho.importe)}, retención ${soles2(hecho.retencion)}, por pagar ${soles2(hecho.por_pagar)}.`}</div>}
      <Tabla filas={pendientes.datos} alClic={(x) => setR({ ficha: x.ficha, nombre: x.nombre, serie: 'E001', numero: '', fecha: hoyLocal() })} columnas={[
        { campo: 'ficha', titulo: 'Ficha', num: true }, { campo: 'nombre', titulo: 'Operario' }, { campo: 'servicio', titulo: 'Servicio', num: true, ver: (x) => soles2(x.servicio) }]} />
      {r && <form onSubmit={registrar}><div className="fila">
        <label style={{ flex: 2 }}>Operario<input disabled value={`${r.ficha} · ${r.nombre}`} /></label>
        <label style={{ maxWidth: 110 }}>Serie<input required pattern="E[0-9]{3}" value={r.serie} onChange={(e) => setR({ ...r, serie: e.target.value.toUpperCase() })} /></label>
        <label style={{ maxWidth: 140 }}>Número<input required value={r.numero} onChange={(e) => setR({ ...r, numero: e.target.value })} /></label>
        <label>Fecha<input type="date" value={r.fecha} onChange={(e) => setR({ ...r, fecha: e.target.value })} /></label>
        <button>Registrar recibo</button></div></form>}
    </div>
  )
}

export function RiesgoLaboral() {
  const [hasta, setHasta] = useState(hoyLocal())
  const { datos, error } = useDatos('/confeccion/riesgo-laboral', { hasta }, [hasta])
  return (
    <>
      <Encabezado titulo="Riesgo laboral del destajo" descripcion="Operarios con recibo por honorarios o recibo simple que trabajan con asistencia o destajo 3 o más meses seguidos: SUNAFIL o SUNAT pueden considerarlos dependientes. Costo estimado de pasarlos a planilla: EsSalud y beneficios del régimen general sobre su servicio del tramo." />
      <Error error={error} />
      <div className="tarjeta"><div className="fila"><label style={{ maxWidth: 200 }}>Hasta<input type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} /></label></div></div>
      <div className="grilla"><Indicador valor={(datos || []).length} rotulo="Operarios en riesgo" tono={(datos || []).length ? 'alerta' : ''} />
        <Indicador valor={soles2((datos || []).reduce((s, x) => s + Number(x.costo_estimado), 0))} rotulo="Costo estimado de formalizarlos" /></div>
      <Tabla filas={datos} columnas={[{ campo: 'ficha', titulo: 'Ficha', num: true }, { campo: 'nombre', titulo: 'Operario' },
        { campo: 'modalidad', titulo: 'Modalidad', ver: (x) => MODALIDADES[x.modalidad] }, { campo: 'meses', titulo: 'Meses seguidos', num: true }, { campo: 'desde', titulo: 'Desde' },
        { campo: 'servicio', titulo: 'Servicio del tramo', num: true, ver: (x) => soles2(x.servicio) }, { campo: 'costo_estimado', titulo: 'Costo estimado', num: true, ver: (x) => soles2(x.costo_estimado) }]} />
    </>
  )
}

// ---- Bloque 4.3c: reposición de piezas (D-121) ----
const PIEZAS = ['DELANTERO', 'ESPALDA', 'MANGA', 'CUELLO', 'PUÑO', 'BOLSILLO', 'PRETINA', 'CAPUCHA', 'TAPETA', 'BOTAPIE']

function ReposicionesOrden({ o }) {
  const { datos, error, cargar } = useDatos(`/confeccion/ordenes/${o.id}/reposiciones`, null, [o.id])
  const recep = useDatos(`/confeccion/ordenes/${o.id}/recepciones`, null, [o.id]).datos
  const [nueva, setNueva] = useState(null)
  const [llegada, setLlegada] = useState(null)
  const [err, setErr] = useState(null)
  const paquetes = (recep?.recepciones || []).flatMap((r) => r.paquetes)
  if (!datos) return <Error error={error} />
  const abierta = ['recibida', 'en_proceso', 'en_auditoria', 'observada'].includes(o.estado)
  const fila = () => ({ paquete: paquetes[0]?.numero || '', pieza: '', motivo: 'faltante', cantidad: '' })
  const pedir = async (e) => {
    e.preventDefault(); setErr(null)
    try {
      await api(`/confeccion/ordenes/${o.id}/reposiciones`, { metodo: 'POST', cuerpo: { fecha: nueva.fecha, ...(nueva.observacion ? { observacion: nueva.observacion } : {}),
        lineas: nueva.lineas.map((l) => ({ paquete: Number(l.paquete), pieza: l.pieza, motivo: l.motivo, cantidad: Number(l.cantidad) })) } })
      setNueva(null); cargar()
    } catch (ex) { setErr(ex) }
  }
  const recibir = async (e) => {
    e.preventDefault(); setErr(null)
    try {
      await api(`/confeccion/reposiciones/${llegada.id}/entregas`, { metodo: 'POST', cuerpo: { guia: llegada.guia, fecha: llegada.fecha,
        lineas: Object.entries(llegada.cant).filter(([, v]) => Number(v) > 0).map(([linea, v]) => ({ linea: Number(linea), cantidad: Number(v) })) } })
      setLlegada(null); cargar()
    } catch (ex) { setErr(ex) }
  }
  const setL = (i, k, v) => setNueva({ ...nueva, lineas: nueva.lineas.map((x, j) => (j === i ? { ...x, [k]: v } : x)) })
  return (
    <>
      <Encabezado titulo="Reposición de piezas" descripcion="Piezas falladas en la recepción o faltantes detectadas al coser que se piden al cliente. La faltante resta del paquete en el acto; la pieza repuesta vuelve a sumar.">
        {abierta && !nueva && paquetes.length > 0 && <button onClick={() => setNueva({ fecha: hoyLocal(), observacion: '', lineas: [fila()] })}>+ Pedir reposición</button>}
      </Encabezado>
      <Error error={err} />
      <datalist id="piezas">{PIEZAS.map((p) => <option key={p} value={p} />)}</datalist>
      {nueva && (
        <form className="tarjeta" onSubmit={pedir}>
          <div className="fila"><label>Fecha<input type="date" value={nueva.fecha} onChange={(e) => setNueva({ ...nueva, fecha: e.target.value })} /></label>
            <label style={{ flex: 3 }}>Observación<input value={nueva.observacion} onChange={(e) => setNueva({ ...nueva, observacion: e.target.value })} /></label></div>
          {nueva.lineas.map((l, i) => (
            <div className="fila" key={i}>
              <label>Paquete<select value={l.paquete} onChange={(e) => setL(i, 'paquete', e.target.value)}>{paquetes.map((p) => <option key={p.numero} value={p.numero}>N.° {p.numero} · {p.color} {p.talla}</option>)}</select></label>
              <label>Pieza<input required list="piezas" value={l.pieza} placeholder="MANGA" onChange={(e) => setL(i, 'pieza', e.target.value.toUpperCase())} /></label>
              <label>Motivo<select value={l.motivo} onChange={(e) => setL(i, 'motivo', e.target.value)}><option value="faltante">Faltante</option><option value="fallada">Fallada en la recepción</option></select></label>
              <label style={{ maxWidth: 120 }}>Cantidad<input required value={l.cantidad} onChange={(e) => setL(i, 'cantidad', e.target.value)} /></label>
              {nueva.lineas.length > 1 && <button type="button" className="peligro" onClick={() => setNueva({ ...nueva, lineas: nueva.lineas.filter((_, j) => j !== i) })}>Quitar</button>}
            </div>))}
          <div className="acciones"><button type="button" className="secundario" onClick={() => setNueva({ ...nueva, lineas: [...nueva.lineas, fila()] })}>+ Agregar pieza</button>
            <button>Registrar solicitud</button><button type="button" className="secundario" onClick={() => setNueva(null)}>Cancelar</button></div>
        </form>
      )}
      {datos.map((r) => (
        <div className="tarjeta" key={r.id}>
          <div className="fila" style={{ justifyContent: 'space-between' }}>
            <h3 className="titulo-bloque" style={{ margin: 0 }}>{r.registro} · {r.fecha} <Etiqueta valor={r.estado} /></h3>
            <div className="acciones"><button type="button" className="secundario" onClick={() => descargar(`/confeccion/reposiciones/${r.id}/pdf`).catch(setErr)}>PDF para el cliente</button>
              {r.estado !== 'atendida' && <button type="button" onClick={() => setLlegada({ id: r.id, guia: '', fecha: hoyLocal(), cant: {} })}>Registrar llegada</button>}</div></div>
          <table className="matriz"><thead><tr><th>Paquete</th><th>Color y talla</th><th>Pieza</th><th>Motivo</th><th className="n">Solicitada</th><th className="n">Recibida</th><th className="n">Pendiente</th>
            {llegada?.id === r.id && <th className="n">Llega ahora</th>}</tr></thead>
            <tbody>{r.lineas.map((l) => <tr key={l.linea}><td>{l.paquete}</td><td>{l.color} · {l.talla}</td><td>{l.pieza}</td><td>{l.motivo}</td>
              <td className="n">{l.solicitada}</td><td className="n">{l.recibida}</td><td className="n"><b>{l.pendiente}</b></td>
              {llegada?.id === r.id && <td className="n">{l.pendiente > 0 && <input style={{ width: 80, textAlign: 'right' }} value={llegada.cant[l.linea] || ''} placeholder="0"
                onChange={(e) => setLlegada({ ...llegada, cant: { ...llegada.cant, [l.linea]: e.target.value } })} />}</td>}</tr>)}</tbody></table>
          {r.entregas.length > 0 && <p className="nota">Llegadas: {r.entregas.map((x) => `guía ${x.guia} (${x.fecha})`).join(' · ')}</p>}
          {llegada?.id === r.id && <form className="fila" onSubmit={recibir} style={{ marginTop: 10 }}>
            <label>Guía del cliente<input required value={llegada.guia} placeholder="EG01-77" onChange={(e) => setLlegada({ ...llegada, guia: e.target.value.toUpperCase() })} /></label>
            <label>Fecha<input type="date" value={llegada.fecha} onChange={(e) => setLlegada({ ...llegada, fecha: e.target.value })} /></label>
            <button>Registrar llegada</button><button type="button" className="secundario" onClick={() => setLlegada(null)}>Cancelar</button></form>}
        </div>
      ))}
    </>
  )
}


// ---- Bloque 4.7: auditoría del cliente, salida de prendas y factura (D-122) ----
const sol = (v) => `S/ ${importe(v)}`

function EntregaOrden({ o, recargar }) {
  const { datos, error, cargar } = useDatos(`/confeccion/ordenes/${o.id}/entrega`, null, [o.id, o.estado])
  const [aud, setAud] = useState(null)
  const [sal, setSal] = useState(null)
  const [fac, setFac] = useState(null)
  const [err, setErr] = useState(null)
  const periodo = (fac?.fecha || hoyLocal()).slice(0, 7)
  const vent = useDatos(fac ? `/ventas?periodo=${periodo}` : null, null, [fac && periodo])
  const ventas = vent.datos
  if (!datos) return <Error error={error} />
  const listo = async (fn) => {
    setErr(null)
    try { await fn(); setAud(null); setSal(null); setFac(null); cargar(); recargar() } catch (ex) { setErr(ex) }
  }
  const auditar = (e) => { e.preventDefault(); listo(() => api(`/confeccion/ordenes/${o.id}/auditorias`, { metodo: 'POST', cuerpo: {
    fecha: aud.fecha, auditor: aud.auditor, muestra: Number(aud.muestra), resultado: aud.resultado, ...(aud.observacion ? { observacion: aud.observacion } : {}),
    defectos: aud.defectos.filter((d) => d.codigo).map((d) => ({ codigo: d.codigo.replace(/\D/g, ''), cantidad: Number(d.cantidad), defecto: d.defecto, accion: d.accion,
      ...(d.ficha ? { ficha: Number(d.ficha) } : {}), ...(d.importe_cliente ? { importe_cliente: d.importe_cliente } : {}) })) } })) }
  const despachar = (e) => { e.preventDefault(); listo(() => api(`/confeccion/ordenes/${o.id}/salidas`, { metodo: 'POST', cuerpo: {
    guia: sal.guia, emisor: sal.emisor, fecha: sal.fecha, ...(sal.recibe ? { recibe: sal.recibe } : {}),
    lineas: Object.entries(sal.cant).filter(([, v]) => Number(v) > 0).map(([k, v]) => { const [color, talla] = k.split('|'); return { color, talla, cantidad: Number(v) } }) } })) }
  const facturar = (e) => { e.preventDefault(); listo(() => api(`/confeccion/ordenes/${o.id}/facturas`, { metodo: 'POST', cuerpo: { documento_id: fac.documento_id, prendas: Number(fac.prendas) } })) }
  const defecto = () => ({ codigo: '', ficha: '', cantidad: '1', defecto: 'costura_salida', accion: 'reproceso', importe_cliente: '' })
  const setD = (i, k, v) => setAud({ ...aud, defectos: aud.defectos.map((x, j) => (j === i ? { ...x, [k]: v } : x)) })
  const p = datos.prendas
  const libres = p.despachadas - p.facturadas
  const comprobantes = (ventas || []).filter((v) => v.cliente_id === o.cliente_id && ['FV', 'BV'].includes(v.tipo_interno) && v.estado === 'confirmado'
    && !datos.facturas.some((f) => f.documento_id === v.id))
  return (
    <>
      <Encabezado titulo="Auditoría del cliente, salida y factura" descripcion="El auditor del cliente revisa una muestra. Con la auditoría aprobada las prendas útiles salen con la guía; los defectos que observa quedan a cargo de quien cosió el cupón y, si el cliente los descuenta, ese importe es el que se descuenta en la planilla.">
        {['en_proceso', 'en_auditoria', 'observada'].includes(o.estado) && !aud && <button onClick={() => setAud({ fecha: hoyLocal(), auditor: '', muestra: '', resultado: 'aprobada', observacion: '', defectos: [] })}>+ Registrar auditoría</button>}
        {o.estado === 'aprobada' && !sal && <button onClick={() => setSal({ guia: '', emisor: 'taller', fecha: hoyLocal(), recibe: '', cant: {} })}>+ Salida de prendas</button>}
        {['aprobada', 'despachada'].includes(o.estado) && libres > 0 && !fac && <button className="secundario" onClick={() => setFac({ fecha: hoyLocal(), documento_id: '', prendas: String(libres) })}>Vincular factura</button>}
      </Encabezado>
      <Error error={err} />
      <div className="tarjeta"><div className="fila">
        <div><span className="nota">Prendas útiles</span><h3 style={{ margin: 0 }}>{p.utiles.toLocaleString('es-PE')}</h3></div>
        <div><span className="nota">Despachadas</span><h3 style={{ margin: 0 }}>{p.despachadas.toLocaleString('es-PE')}</h3></div>
        <div><span className="nota">Por despachar</span><h3 style={{ margin: 0 }}>{(p.utiles - p.despachadas).toLocaleString('es-PE')}</h3></div>
        <div><span className="nota">Facturadas</span><h3 style={{ margin: 0 }}>{p.facturadas.toLocaleString('es-PE')}</h3></div></div></div>
      {aud && (
        <form className="tarjeta" onSubmit={auditar}>
          <div className="fila"><label>Fecha<input type="date" value={aud.fecha} onChange={(e) => setAud({ ...aud, fecha: e.target.value })} /></label>
            <label style={{ flex: 2 }}>Auditor del cliente<input required value={aud.auditor} onChange={(e) => setAud({ ...aud, auditor: e.target.value })} /></label>
            <label style={{ maxWidth: 120 }}>Muestra<input required value={aud.muestra} placeholder="prendas" onChange={(e) => setAud({ ...aud, muestra: e.target.value })} /></label>
            <label>Resultado<select value={aud.resultado} onChange={(e) => setAud({ ...aud, resultado: e.target.value })}><option value="aprobada">Aprobada</option><option value="observada">Observada (a reproceso)</option></select></label></div>
          <label>Observación<input value={aud.observacion} onChange={(e) => setAud({ ...aud, observacion: e.target.value })} /></label>
          {aud.defectos.map((d, i) => (
            <div className="fila" key={i}>
              <label style={{ flex: 2 }}>Cupón<input required value={d.codigo} placeholder="0001-002-01-3" onChange={(e) => setD(i, 'codigo', e.target.value)} /></label>
              <label style={{ maxWidth: 90 }}>Ficha<input value={d.ficha} placeholder="si cobraron dos" onChange={(e) => setD(i, 'ficha', e.target.value)} /></label>
              <label style={{ maxWidth: 90 }}>Prendas<input required value={d.cantidad} onChange={(e) => setD(i, 'cantidad', e.target.value)} /></label>
              <label>Defecto<select value={d.defecto} onChange={(e) => setD(i, 'defecto', e.target.value)}>{Object.entries(DEFECTOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
              <label>Acción<select value={d.accion} onChange={(e) => setD(i, 'accion', e.target.value)}><option value="reproceso">Reproceso</option><option value="segunda">Segunda</option></select></label>
              <label style={{ maxWidth: 130 }}>Descuento del cliente S/<input value={d.importe_cliente} placeholder="opcional" onChange={(e) => setD(i, 'importe_cliente', e.target.value)} /></label>
              <button type="button" className="peligro" onClick={() => setAud({ ...aud, defectos: aud.defectos.filter((_, j) => j !== i) })}>Quitar</button>
            </div>))}
          <div className="acciones"><button type="button" className="secundario" onClick={() => setAud({ ...aud, defectos: [...aud.defectos, defecto()] })}>+ Defecto observado</button>
            <button>Registrar auditoría</button><button type="button" className="secundario" onClick={() => setAud(null)}>Cancelar</button></div>
        </form>
      )}
      {datos.auditorias.map((a) => (
        <div className="tarjeta" key={a.numero}>
          <h3 className="titulo-bloque" style={{ margin: 0 }}>Auditoría {a.numero} · {a.fecha} · {a.auditor} · muestra {a.muestra} <Etiqueta valor={a.resultado} /></h3>
          {a.observacion && <p className="nota">{a.observacion}</p>}
          {a.defectos.length > 0 && <table className="matriz"><thead><tr><th>Paquete</th><th>Tramo</th><th>Cosió</th><th className="n">Prendas</th><th>Defecto</th><th>Acción</th><th className="n">Descuento del cliente</th></tr></thead>
            <tbody>{a.defectos.map((d, i) => <tr key={i}><td>{d.paquete}</td><td>{d.tramo}</td><td>{d.cobrador}</td><td className="n">{d.cantidad}</td><td>{DEFECTOS[d.defecto]}</td><td>{d.accion}</td>
              <td className="n">{d.importe_cliente ? sol(d.importe_cliente) : 'tarifa'}</td></tr>)}</tbody></table>}
        </div>))}
      <div className="tarjeta">
        <h3 className="titulo-bloque">Saldo por despachar</h3>
        <table className="matriz"><thead><tr><th>Color</th><th>Talla</th><th className="n">Útiles</th><th className="n">Despachadas</th><th className="n">Por despachar</th>{sal && <th className="n">Sale ahora</th>}</tr></thead>
          <tbody>{datos.saldo.map((x) => { const k = `${x.color}|${x.talla}`; return <tr key={k}><td>{x.color}</td><td>{x.talla}</td><td className="n">{x.utiles}</td><td className="n">{x.despachadas}</td><td className="n"><b>{x.por_despachar}</b></td>
            {sal && <td className="n">{x.por_despachar > 0 && <input style={{ width: 80, textAlign: 'right' }} value={sal.cant[k] || ''} placeholder="0" onChange={(e) => setSal({ ...sal, cant: { ...sal.cant, [k]: e.target.value } })} />}</td>}</tr> })}</tbody></table>
        {sal && <form className="fila" onSubmit={despachar} style={{ marginTop: 10 }}>
          <label>Guía<input required value={sal.guia} placeholder="T001-125" onChange={(e) => setSal({ ...sal, guia: e.target.value.toUpperCase() })} /></label>
          <label>La emite<select value={sal.emisor} onChange={(e) => setSal({ ...sal, emisor: e.target.value })}><option value="taller">El taller</option><option value="cliente">El cliente</option></select></label>
          <label>Fecha<input type="date" value={sal.fecha} onChange={(e) => setSal({ ...sal, fecha: e.target.value })} /></label>
          <label>Recibe<input value={sal.recibe} onChange={(e) => setSal({ ...sal, recibe: e.target.value })} /></label>
          <button type="button" className="secundario" onClick={() => setSal({ ...sal, cant: Object.fromEntries(datos.saldo.filter((x) => x.por_despachar > 0).map((x) => [`${x.color}|${x.talla}`, String(x.por_despachar)])) })}>Todo el saldo</button>
          <button>Registrar salida</button><button type="button" className="secundario" onClick={() => setSal(null)}>Cancelar</button></form>}
        {datos.salidas.length > 0 && <p className="nota">Salidas: {datos.salidas.map((s) => `${s.registro} guía ${s.guia} (${s.fecha}, ${s.lineas.reduce((t, l) => t + l.cantidad, 0)} prendas)`).join(' · ')}</p>}
      </div>
      {fac && (
        <form className="tarjeta fila" onSubmit={facturar}>
          <label>Mes de la factura<input type="date" value={fac.fecha} onChange={(e) => setFac({ ...fac, fecha: e.target.value, documento_id: '' })} /></label>
          <label style={{ flex: 3 }}>Factura registrada en Ventas<select required value={fac.documento_id} onChange={(e) => setFac({ ...fac, documento_id: e.target.value })}>
            <option value="">{vent.error ? 'Sin acceso a Ventas: la factura se registra en el módulo Ventas' : ventas ? (comprobantes.length ? 'Elija el comprobante' : 'No hay comprobantes confirmados del cliente en ese mes') : 'Cargando…'}</option>
            {comprobantes.map((v) => <option key={v.id} value={v.id}>{v.serie}-{v.numero} · {v.fecha_emision} · {sol(v.total)}{v.detraccion_importe ? ` · detracción ${sol(v.detraccion_importe)}` : ''}</option>)}</select></label>
          <label style={{ maxWidth: 120 }}>Prendas<input required value={fac.prendas} onChange={(e) => setFac({ ...fac, prendas: e.target.value })} /></label>
          <button>Vincular</button><button type="button" className="secundario" onClick={() => setFac(null)}>Cancelar</button>
        </form>
      )}
      {datos.facturas.length > 0 && <p className="nota">Facturas: {datos.facturas.map((f) => `${f.registro} (${f.fecha}, ${f.prendas} prendas)`).join(' · ')}</p>}
      <CierreOrden o={o} recargar={() => { cargar(); recargar() }} />
    </>
  )
}

// ---- Bloque 4.8: cierre de la orden con su costeo final y tablero del taller (D-125) ----
const COMPONENTES = [['mano_obra', 'Mano de obra directa'], ['cif_variable', 'CIF variable'], ['cif_fijo', 'CIF fijo absorbido'], ['material', 'Materiales'], ['servicio', 'Servicios de terceros']]

function CierreOrden({ o, recargar }) {
  const { datos } = useDatos(o.estado === 'cerrada' ? `/confeccion/ordenes/${o.id}/cierre` : null, null, [o.id, o.estado])
  const [c, setC] = useState(null)
  const [err, setErr] = useState(null)
  const cerrar = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api(`/confeccion/ordenes/${o.id}/cierre`, { metodo: 'POST', cuerpo: { fecha: c.fecha, ...(c.observacion ? { observacion: c.observacion } : {}) } }); setC(null); recargar() } catch (ex) { setErr(ex) }
  }
  if (o.estado === 'facturada') {
    return (
      <>
        <Encabezado titulo="Cierre de la orden" descripcion="Con la mano de obra del mes imputada y el CIF repartido, Costos cierra la orden y queda su costo real contra el precio y el presupuesto. Si quedan avíos sin devolver, indique por qué.">
          {!c && <button onClick={() => setC({ fecha: hoyLocal(), observacion: '' })}>Cerrar la orden</button>}
        </Encabezado>
        <Error error={err} />
        {c && <form className="tarjeta fila" onSubmit={cerrar}>
          <label>Fecha<input type="date" value={c.fecha} onChange={(e) => setC({ ...c, fecha: e.target.value })} /></label>
          <label style={{ flex: 3 }}>Observación<input value={c.observacion} placeholder="p. ej. el cliente deja los saldos de hilo" onChange={(e) => setC({ ...c, observacion: e.target.value })} /></label>
          <button>Cerrar</button><button type="button" className="secundario" onClick={() => setC(null)}>Cancelar</button></form>}
      </>
    )
  }
  if (!datos) return null
  return (
    <>
      <Encabezado titulo={`Costeo final · ${datos.registro} · ${datos.fecha}`} descripcion={datos.observacion || 'Costo real de la orden por componente contra el ingreso (prendas facturadas × precio de la orden) y contra el costo presupuestado de la cotización.'} />
      <div className="tarjeta"><div className="fila">
        <div><span className="nota">Ingreso</span><h3 style={{ margin: 0 }}>{sol(datos.ingreso)}</h3></div>
        <div><span className="nota">Costo real</span><h3 style={{ margin: 0 }}>{sol(datos.costo.total)}</h3></div>
        <div><span className="nota">Margen</span><h3 style={{ margin: 0 }}>{sol(datos.margen)}{datos.margen_porcentaje !== null && ` (${datos.margen_porcentaje} %)`}</h3></div>
        <div><span className="nota">Costo por prenda útil</span><h3 style={{ margin: 0 }}>{datos.costo_prenda === null ? '—' : `S/ ${datos.costo_prenda}`}</h3></div></div>
        <table className="matriz" style={{ marginTop: 10 }}><tbody>
          {COMPONENTES.map(([k, t]) => <tr key={k}><td>{t}</td><td className="n">{sol(datos.costo[k])}</td></tr>)}
          <tr><td><b>Costo real</b></td><td className="n"><b>{sol(datos.costo.total)}</b></td></tr>
          <tr><td>Costo presupuestado ({datos.prendas.utiles} prendas útiles)</td><td className="n">{sol(datos.costo_presupuesto)}</td></tr>
          <tr><td>{Number(datos.variacion) >= 0 ? 'Ahorro contra el presupuesto' : 'Exceso contra el presupuesto'}</td><td className="n">{sol(Math.abs(Number(datos.variacion)).toFixed(2))}</td></tr>
        </tbody></table>
        <p className="nota">Prendas: {datos.prendas.pedidas} pedidas · {datos.prendas.utiles} útiles · {datos.prendas.despachadas} despachadas · {datos.prendas.facturadas} facturadas a S/ {datos.precio}</p>
      </div>
    </>
  )
}

const SITUACION = { a_tiempo: 'A tiempo', en_riesgo: 'En riesgo', atrasada: 'Atrasada', entregada: 'Entregada' }

export function TableroTaller({ ir }) {
  const { datos, error } = useDatos('/confeccion/tablero', null, [])
  if (!datos) return <Error error={error} />
  const dias = [...new Set(datos.produccion.map((p) => p.fecha))]
  const lineas = [...new Set(datos.produccion.map((p) => p.linea))]
  const prod = (f, l) => datos.produccion.find((p) => p.fecha === f && p.linea === l)
  const cuenta = (s) => datos.ordenes.filter((o) => o.situacion === s).length
  return (
    <>
      <Encabezado titulo="Tablero del taller" descripcion={`Al ${datos.fecha}. Una orden está en riesgo si su avance de costura (minutos estándar cosidos sobre los de sus prendas útiles) va detrás del plazo transcurrido.`} />
      <div className="grilla">
        <Indicador valor={datos.ordenes.length} rotulo="Órdenes en curso" /><Indicador valor={cuenta('en_riesgo')} rotulo="En riesgo" />
        <Indicador valor={cuenta('atrasada')} rotulo="Atrasadas" /><Indicador valor={sol(datos.destajo_por_pagar)} rotulo="Destajo sin planilla" /></div>
      <h3>Órdenes en curso</h3>
      <Tabla filas={datos.ordenes} columnas={[{ campo: 'registro', titulo: 'Orden', ver: (o) => <b>{o.registro}</b> }, { campo: 'cliente', titulo: 'Cliente' }, { campo: 'modelo', titulo: 'Modelo' },
        { campo: 'estado', titulo: 'Estado', ver: (o) => <Etiqueta valor={o.estado} /> }, { campo: 'fecha_entrega', titulo: 'Entrega' },
        { campo: 'utiles', titulo: 'Útiles', num: true }, { campo: 'despachadas', titulo: 'Despachadas', num: true },
        { campo: 'avance', titulo: 'Avance', num: true, ver: (o) => `${o.avance} %` }, { campo: 'plazo_transcurrido', titulo: 'Plazo', num: true, ver: (o) => `${o.plazo_transcurrido} %` },
        { campo: 'situacion', titulo: 'Situación', ver: (o) => <b className={o.situacion === 'a_tiempo' || o.situacion === 'entregada' ? '' : 'texto-alerta'}>{SITUACION[o.situacion]}</b> }]} />
      <h3>Producción de los últimos 7 días (prendas equivalentes)</h3>
      {dias.length === 0 ? <p className="nota">Sin cupones registrados en la semana.</p> :
        <table className="matriz"><thead><tr><th>Línea</th>{dias.map((f) => <th key={f} className="n">{f.slice(5)}</th>)}</tr></thead>
          <tbody>{lineas.map((l) => <tr key={l}><td>{l}</td>{dias.map((f) => <td key={f} className="n">{prod(f, l)?.prendas ?? ''}</td>)}</tr>)}</tbody></table>}
      {datos.avios_por_devolver.length > 0 && <><h3>Avíos por devolver al cliente</h3>
        <Tabla filas={datos.avios_por_devolver} columnas={[{ campo: 'registro', titulo: 'Orden' }, { campo: 'cliente', titulo: 'Cliente' }, { campo: 'avios', titulo: 'Avíos', ver: (x) => x.avios.join(', ') }]} /></>}
      <h3>Órdenes cerradas del mes</h3>
      {datos.cerradas_mes.length === 0 ? <p className="nota">Aún no hay órdenes cerradas este mes.</p> :
        <Tabla filas={datos.cerradas_mes} columnas={[{ campo: 'orden', titulo: 'Orden' }, { campo: 'fecha', titulo: 'Cierre' }, { campo: 'prendas_utiles', titulo: 'Prendas', num: true },
          { campo: 'ingreso', titulo: 'Ingreso', num: true, ver: (c) => sol(c.ingreso) }, { campo: 'costo', titulo: 'Costo real', num: true, ver: (c) => sol(c.costo) },
          { campo: 'margen', titulo: 'Margen', num: true, ver: (c) => <b>{sol(c.margen)}</b> }]} />}
    </>
  )
}

// D-135: taller externo con RUC ligado a la orden; su factura se registra en Compras con la orden como objeto de costo
function TalleresExternos({ o }) {
  const { datos, error, cargar } = useDatos(`/confeccion/ordenes/${o.id}/subcontratos`, null, [o.id])
  const [n, setN] = useState(null)
  const [mov, setMov] = useState(null)
  const [err, setErr] = useState(null)
  const abierta = !['cerrada', 'anulada'].includes(o.estado)
  const crear = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api(`/confeccion/ordenes/${o.id}/subcontratos`, { metodo: 'POST', cuerpo: n }); setN(null); cargar() } catch (ex) { setErr(ex) }
  }
  const mover = async (e) => {
    e.preventDefault(); setErr(null)
    const { id, tipo, guia, cantidad, buenas, defectuosas, fecha } = mov
    const cuerpo = tipo === 'envios' ? { fecha, cantidad: Number(cantidad) } : { fecha, buenas: Number(buenas), defectuosas: Number(defectuosas || 0) }
    try { await api(`/confeccion/subcontratos/${id}/${tipo}`, { metodo: 'POST', cuerpo: { ...cuerpo, ...(guia ? { guia } : {}) } }); setMov(null); cargar() } catch (ex) { setErr(ex) }
  }
  if (!datos) return <Error error={error} />
  return (
    <div className="tarjeta">
      <h3 className="titulo-bloque">Talleres externos</h3>
      <p className="nota">Servicios que la orden deriva a un taller con RUC (confección, bordado, estampado, lavado). Su factura se registra en Compras con la orden como objeto de costo y aquí se controla contra las prendas devueltas al precio pactado.</p>
      <Error error={err} />
      {datos.talleres.map((x) => <div key={x.ruc} className={x.alertas.length ? 'error' : 'ok'}>
        {`${x.taller} (RUC ${x.ruc}): recibió ${x.recibidas} buenas por S/ ${soles2(x.valor_recibido)}; facturó S/ ${soles2(x.facturado)}; por facturar S/ ${soles2(x.por_facturar)}.`}
        {x.alertas.length ? ` ${x.alertas.join('; ')}.` : ''}</div>)}
      <Tabla filas={datos.subcontratos} columnas={[{ campo: 'taller', titulo: 'Taller' }, { campo: 'servicio', titulo: 'Servicio' },
        { campo: 'precio', titulo: 'Precio', num: true }, { campo: 'enviadas', titulo: 'Enviadas', num: true }, { campo: 'recibidas', titulo: 'Buenas', num: true },
        { campo: 'defectuosas', titulo: 'Defectuosas', num: true }, { campo: 'en_taller', titulo: 'En el taller', num: true },
        { campo: 'valor_recibido', titulo: 'Valor recibido', num: true, ver: (x) => soles2(x.valor_recibido) },
        ...(abierta ? [{ campo: 'id', titulo: '', ver: (x) => <span className="acciones">
          <button className="secundario" onClick={() => setMov({ id: x.id, tipo: 'envios', fecha: hoyLocal(), cantidad: '', guia: '' })}>Enviar</button>
          <button className="secundario" onClick={() => setMov({ id: x.id, tipo: 'recepciones', fecha: hoyLocal(), buenas: '', defectuosas: '0', guia: '' })}>Recibir</button></span> }] : [])]} />
      {mov && <form onSubmit={mover}><div className="fila">
        <label style={{ maxWidth: 180 }}>Fecha<input type="date" value={mov.fecha} onChange={(e) => setMov({ ...mov, fecha: e.target.value })} /></label>
        {mov.tipo === 'envios' ? <label style={{ maxWidth: 140 }}>Prendas<input required value={mov.cantidad} onChange={(e) => setMov({ ...mov, cantidad: e.target.value })} /></label>
          : <><label style={{ maxWidth: 140 }}>Buenas<input required value={mov.buenas} onChange={(e) => setMov({ ...mov, buenas: e.target.value })} /></label>
            <label style={{ maxWidth: 140 }}>Defectuosas<input value={mov.defectuosas} onChange={(e) => setMov({ ...mov, defectuosas: e.target.value })} /></label></>}
        <label style={{ maxWidth: 160 }}>Guía<input value={mov.guia} placeholder="T001-15" onChange={(e) => setMov({ ...mov, guia: e.target.value.toUpperCase() })} /></label>
        <button>{mov.tipo === 'envios' ? 'Registrar envío' : 'Registrar recepción'}</button><button type="button" className="secundario" onClick={() => setMov(null)}>Cancelar</button></div></form>}
      {abierta && !n && <button className="secundario" onClick={() => setN({ ruc: '', servicio: '', precio: '' })}>+ Servicio de taller externo</button>}
      {n && <form onSubmit={crear}><div className="fila">
        <label style={{ maxWidth: 170 }}>RUC del taller<input required value={n.ruc} onChange={(e) => setN({ ...n, ruc: e.target.value })} /></label>
        <label style={{ flex: 2 }}>Servicio<input required value={n.servicio} placeholder="Bordado de logo" onChange={(e) => setN({ ...n, servicio: e.target.value })} /></label>
        <label style={{ maxWidth: 160 }}>Precio por prenda S/<input required value={n.precio} onChange={(e) => setN({ ...n, precio: e.target.value })} /></label>
        <button>Guardar</button><button type="button" className="secundario" onClick={() => setN(null)}>Cancelar</button></div></form>}
      {datos.facturas.length > 0 && <Tabla filas={datos.facturas} columnas={[{ campo: 'comprobante', titulo: 'Factura' }, { campo: 'taller', titulo: 'Taller' },
        { campo: 'fecha', titulo: 'Fecha' }, { campo: 'cantidad', titulo: 'Prendas', num: true, ver: (x) => Number(x.cantidad) }, { campo: 'importe', titulo: 'Importe', num: true, ver: (x) => soles2(x.importe) }]} />}
    </div>
  )
}


// ---- Bloque 4.3b: OC del cliente y hoja de especificaciones (D-143) ----
function EspecificacionOrden({ o }) {
  const { datos, error, cargar } = useDatos(`/confeccion/ordenes/${o.id}/especificacion`, null, [o.id])
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const abierta = ['registrada', 'recibida', 'en_proceso', 'en_auditoria', 'observada'].includes(o.estado)
  const editar = () => setF({ oc_numero: datos.oc_numero || o.referencia || '', oc_fecha: datos.oc_fecha || '', costura: datos.costura || '', empaque: datos.empaque || '',
    medidas: datos.medidas.length ? datos.medidas.map((m) => ({ ...m, valores: { ...m.valores } })) : [{ punto: '', tolerancia: '1', valores: {} }] })
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    const medidas = f.medidas.filter((m) => m.punto.trim()).map((m) => ({ punto: m.punto, tolerancia: m.tolerancia || '0',
      valores: Object.fromEntries(Object.entries(m.valores).filter(([, v]) => v !== '' && v != null)) })).filter((m) => Object.keys(m.valores).length)
    try {
      await api(`/confeccion/ordenes/${o.id}/especificacion`, { metodo: 'PUT', cuerpo: { ...(f.oc_numero ? { oc_numero: f.oc_numero } : {}), ...(f.oc_fecha ? { oc_fecha: f.oc_fecha } : {}),
        ...(f.costura ? { costura: f.costura } : {}), ...(f.empaque ? { empaque: f.empaque } : {}), medidas } })
      setF(null); cargar()
    } catch (ex) { setErr(ex) }
  }
  const adjuntar = async (e) => {
    const a = e.target.files?.[0]; e.target.value = ''
    if (!a) return
    setErr(null)
    try { await subir(`/confeccion/ordenes/${o.id}/archivos`, {}, a); cargar() } catch (ex) { setErr(ex) }
  }
  const quitar = async (a) => { setErr(null); try { await api(`/confeccion/ordenes/${o.id}/archivos/${a.id}`, { metodo: 'DELETE' }); cargar() } catch (ex) { setErr(ex) } }
  if (!datos) return <Error error={error} />
  const m = (i, campo, v) => setF({ ...f, medidas: f.medidas.map((x, j) => (j === i ? (campo === 'valores' ? { ...x, valores: { ...x.valores, ...v } } : { ...x, [campo]: v }) : x)) })
  return (
    <div className="tarjeta">
      <div className="fila" style={{ justifyContent: 'space-between' }}><h3 style={{ margin: 0 }}>OC del cliente y hoja de especificaciones</h3>
        <div className="acciones">{datos.oc_numero || datos.medidas.length ? <button type="button" className="secundario" onClick={() => descargar(`/confeccion/ordenes/${o.id}/especificacion/pdf`).catch(setErr)}>Hoja en PDF</button> : null}
          {abierta && !f && <button type="button" onClick={editar}>Editar</button>}</div></div>
      <Error error={err} />
      {!f && <>
        <p className="nota">{datos.oc_numero ? `OC ${datos.oc_numero}${datos.oc_fecha ? ` del ${datos.oc_fecha}` : ''}` : 'OC sin registrar'}</p>
        {datos.medidas.length > 0 && <Tabla filas={datos.medidas} columnas={[{ campo: 'punto', titulo: 'Punto de medida (cm)' },
          ...datos.tallas.map((t) => ({ campo: t, titulo: t, num: true, ver: (x) => x.valores[t] ?? '—' })), { campo: 'tolerancia', titulo: '± Tolerancia', num: true }]} />}
        {datos.costura && <p><b>Costura:</b> {datos.costura}</p>}{datos.empaque && <p><b>Empaque:</b> {datos.empaque}</p>}</>}
      {f && <form onSubmit={guardar}>
        <div className="fila"><label style={{ maxWidth: 220 }}>N.° de OC del cliente<input value={f.oc_numero} maxLength={40} onChange={(e) => setF({ ...f, oc_numero: e.target.value })} /></label>
          <label style={{ maxWidth: 180 }}>Fecha de la OC<input type="date" value={f.oc_fecha} onChange={(e) => setF({ ...f, oc_fecha: e.target.value })} /></label></div>
        <table className="matriz"><thead><tr><th>Punto de medida (cm)</th>{datos.tallas.map((t) => <th key={t} className="n">{t}</th>)}<th className="n">± Tol.</th><th /></tr></thead>
          <tbody>{f.medidas.map((x, i) => <tr key={i}>
            <td><input value={x.punto} maxLength={60} placeholder="Largo total" onChange={(e) => m(i, 'punto', e.target.value)} /></td>
            {datos.tallas.map((t) => <td key={t} className="n"><input style={{ width: 70, textAlign: 'right' }} value={x.valores[t] ?? ''} onChange={(e) => m(i, 'valores', { [t]: e.target.value })} /></td>)}
            <td className="n"><input style={{ width: 60, textAlign: 'right' }} value={x.tolerancia} onChange={(e) => m(i, 'tolerancia', e.target.value)} /></td>
            <td><button type="button" className="secundario" onClick={() => setF({ ...f, medidas: f.medidas.filter((_, j) => j !== i) })}>Quitar</button></td></tr>)}</tbody></table>
        <button type="button" className="secundario" onClick={() => setF({ ...f, medidas: [...f.medidas, { punto: '', tolerancia: '1', valores: {} }] })}>+ Punto de medida</button>
        <label>Indicaciones de costura<textarea maxLength={2000} value={f.costura} onChange={(e) => setF({ ...f, costura: e.target.value })} /></label>
        <label>Indicaciones de empaque<textarea maxLength={2000} value={f.empaque} onChange={(e) => setF({ ...f, empaque: e.target.value })} /></label>
        <div className="acciones"><button>Guardar</button><button type="button" className="secundario" onClick={() => setF(null)}>Cancelar</button></div></form>}
      <h4>Archivos del cliente</h4>
      {datos.archivos.length === 0 && <p className="nota">Sin archivos. Adjunte la OC, la ficha técnica o fotos (PDF, JPEG o PNG, hasta 5 MB).</p>}
      {datos.archivos.length > 0 && <Tabla filas={datos.archivos} columnas={[{ campo: 'nombre', titulo: 'Archivo' }, { campo: 'bytes', titulo: 'Tamaño', num: true, ver: (x) => `${(x.bytes / 1024).toFixed(0)} KB` },
        { campo: 'id', titulo: '', ver: (x) => <div className="acciones"><button type="button" className="secundario" onClick={() => descargar(`/confeccion/ordenes/${o.id}/archivos/${x.id}`).catch(setErr)}>Descargar</button>
          {abierta && <button type="button" className="secundario" onClick={() => quitar(x)}>Quitar</button>}</div> }]} />}
      {abierta && <label style={{ maxWidth: 320 }}>Adjuntar archivo<input type="file" accept="application/pdf,image/jpeg,image/png" onChange={adjuntar} /></label>}
    </div>
  )
}


// D-147: lo que Comercial pide producir de un pedido aceptado; aquí se abre su orden (con el servicio del taller si va a tercero)
export function RequerimientosComercial({ ir }) {
  const [estado, setEstado] = useState('pendiente')
  const lista = useDatos('/confeccion/requerimientos', estado ? { estado } : null, [estado])
  const modelos = useDatos('/confeccion/modelos', null, [])
  const [sel, setSel] = useState(null)
  const [f, setF] = useState({ modelo_id: '', precio: '', fecha_recepcion: hoyLocal(), sistema: 'linea' })
  const [err, setErr] = useState(null)
  const abrir = async () => {
    setErr(null)
    try {
      const r = await api(`/confeccion/requerimientos/${sel.id}/orden`, { metodo: 'POST', cuerpo: { ...f, precio: String(f.precio) } })
      setSel(null); lista.cargar(); ir(`orden-servicio/${r.orden_id}`)
    } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Pedidos por producir" descripcion="Lo que el área comercial pide producir de cada pedido aceptado, por estilo, con su matriz de colores y tallas y la fecha comprometida. Al abrir la orden se elige el modelo del taller; si el estilo va a un taller tercero, la orden nace con su servicio al precio pactado." />
      <div className="fila"><label style={{ maxWidth: 220 }}>Estado<select value={estado} onChange={(e) => setEstado(e.target.value)}>
        <option value="pendiente">Por atender</option><option value="atendido">Con orden</option><option value="">Todos</option></select></label></div>
      <Error error={lista.error} />
      {sel && <div className="tarjeta">
        <h3>Abrir la orden de {sel.estilo} · {sel.pedido} (PO {sel.po}) · {sel.prendas.toLocaleString('es-PE')} prendas · entrega {sel.entrega}</h3>
        {sel.destino === 'tercero' && <p>Va al taller {sel.taller} (RUC {sel.ruc_taller}): {sel.servicio} a S/ {sel.precio_servicio} por prenda.</p>}
        <Error error={err} />
        <div className="fila">
          <label>Modelo del taller<select value={f.modelo_id} onChange={(e) => setF({ ...f, modelo_id: e.target.value })}><option value="">Elija…</option>
            {(modelos.datos || []).filter((m) => m.activo).map((m) => <option key={m.id} value={m.id}>{m.codigo} · {m.nombre}</option>)}</select></label>
          <label>Precio por prenda (S/, sin IGV)<input type="number" min="0" step="0.0001" value={f.precio} onChange={(e) => setF({ ...f, precio: e.target.value })} /></label>
          <label>Inicio<input type="date" value={f.fecha_recepcion} max={sel.entrega} onChange={(e) => setF({ ...f, fecha_recepcion: e.target.value })} /></label>
          <label>Sistema<select value={f.sistema} onChange={(e) => setF({ ...f, sistema: e.target.value })}><option value="linea">Línea</option>
            <option value="modular">Modular</option><option value="prenda_completa">Prenda completa</option></select></label>
        </div>
        <div className="fila"><button disabled={!f.modelo_id || !f.precio} onClick={abrir}>Abrir orden</button><button className="secundario" onClick={() => setSel(null)}>Cancelar</button></div>
      </div>}
      <Tabla filas={lista.datos} alClic={(x) => (x.estado === 'pendiente' ? setSel(x) : ir(`orden-servicio/${x.orden_id}`))} columnas={[
        { campo: 'entrega', titulo: 'Entrega' }, { campo: 'pedido', titulo: 'Pedido' }, { campo: 'po', titulo: 'PO' }, { campo: 'cliente', titulo: 'Cliente' },
        { campo: 'estilo', titulo: 'Estilo', ver: (x) => <b>{x.estilo}</b> }, { campo: 'descripcion', titulo: 'Descripción' },
        { campo: 'prendas', titulo: 'Prendas', num: true, ver: (x) => x.prendas.toLocaleString('es-PE') },
        { campo: 'destino', titulo: 'Destino', ver: (x) => (x.destino === 'planta' ? 'Planta propia' : `Tercero: ${x.taller}`) },
        { campo: 'orden', titulo: 'Orden', ver: (x) => x.orden || 'Por abrir' }]} />
    </>
  )
}
