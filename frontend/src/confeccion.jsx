// NEXIA Confección (D-113): maestros del taller — operaciones con minutos y tarifa de destajo, modelos con su ruta y tallas,
// líneas y operarios. Los minutos y tarifas se ajustan con el levantamiento del taller piloto (P-65).
import { useState } from 'react'
import { api, hoyLocal } from './api.js'
import { Encabezado, Error, Etiqueta, Indicador, Tabla, useDatos } from './comunes.jsx'

const MAQUINAS = { recta: 'Recta', remalladora: 'Remalladora', recubridora: 'Recubridora', atracadora: 'Atracadora', ojaladora: 'Ojaladora',
  botonera: 'Botonera', collaretera: 'Collaretera', manual: 'Manual', plancha: 'Plancha', otra: 'Otra' }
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

export function Operarios() {
  const operarios = useDatos('/confeccion/operarios', null, [])
  const lineas = useDatos('/confeccion/lineas', null, [])
  const [f, setF] = useState(null)
  const [l, setL] = useState(null)
  const [err, setErr] = useState(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    const { id, codigo, linea, jornal, dni, ...resto } = f
    const cuerpo = { ...resto, ...(linea ? { linea } : {}), ...(dni ? { dni } : {}), ...(f.pago === 'jornal' ? { jornal } : {}) }
    try {
      if (id) await api(`/confeccion/operarios/${id}`, { metodo: 'PUT', cuerpo })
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
      <Encabezado titulo="Operarios y líneas" descripcion="Personal del taller y su forma de pago: destajo por operación o jornal (supervisores, cortadores, ayudantes).">
        <button className="secundario" onClick={() => setL({ codigo: '', nombre: '' })}>+ Nueva línea</button>
        <button onClick={() => setF({ codigo: '', nombre: '', dni: '', pago: 'destajo', jornal: '', linea: '', activo: true })}>+ Nuevo operario</button>
      </Encabezado>
      <Error error={err || operarios.error} />
      {l && (
        <form className="tarjeta" onSubmit={guardarLinea}>
          <div className="fila"><label>Código<input required value={l.codigo} placeholder="L1" onChange={(e) => setL({ ...l, codigo: e.target.value.toUpperCase() })} /></label>
            <label style={{ flex: 2 }}>Nombre<input required value={l.nombre} placeholder="Línea de polos" onChange={(e) => setL({ ...l, nombre: e.target.value })} /></label></div>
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
            <label>Línea<select value={f.linea || ''} onChange={set('linea')}><option value="">—</option>
              {(lineas.datos || []).map((x) => <option key={x.id} value={x.codigo}>{x.codigo} · {x.nombre}</option>)}</select></label>
            {f.id && <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={f.activo} onChange={set('activo')} />Activo</label>}
          </div>
          <div className="acciones"><button>Guardar</button><button type="button" className="secundario" onClick={() => setF(null)}>Cancelar</button></div>
        </form>
      )}
      <div className="grilla">{(lineas.datos || []).map((x) => <Indicador key={x.id} valor={x.operarios} rotulo={`${x.codigo} · ${x.nombre}`} />)}</div>
      <Tabla filas={operarios.datos} alClic={(o) => setF({ ...o, dni: o.dni || '', linea: o.linea || '', jornal: o.jornal || '' })} columnas={[
        { campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Operario' }, { campo: 'dni', titulo: 'DNI' },
        { campo: 'pago', titulo: 'Pago', ver: (o) => (o.pago === 'jornal' ? `Jornal S/ ${o.jornal}` : 'Destajo') }, { campo: 'linea', titulo: 'Línea' },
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
  const actual = f || (datos && { costo_minuto: datos.costo_minuto || '', eficiencia: datos.eficiencia || '', margen: datos.margen || '' })
  if (!actual) return <Error error={error} />
  const guardar = async (e) => {
    e.preventDefault(); setErr(null); setOk(false)
    try { await api('/confeccion/parametros', { metodo: 'PUT', cuerpo: actual }); setF(null); setOk(true); cargar() } catch (ex) { setErr(ex) }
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
  const [f, setF] = useState({ cliente_id: '', modelo_id: '', referencia: '', precio: '', fecha_recepcion: hoy, fecha_entrega: '' })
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
  const { datos: o, error } = useDatos(`/confeccion/ordenes/${id}`, null, [id])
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
          <th className="n">Falladas</th><th className="n">Útiles</th><th className="n">Diferencia</th></tr></thead>
          <tbody>{c.prendas.map((x) => <tr key={x.color + x.talla}><td>{x.color}</td><td>{x.talla}</td><td className="n">{cant(x.pedido)}</td><td className="n">{cant(x.guia)}</td>
            <td className="n">{cant(x.recibidas)}</td><td className="n">{cant(x.falladas)}</td><td className="n"><b>{cant(x.utiles)}</b></td><td className="n">{dif(x.diferencia)}</td></tr>)}</tbody></table>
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
