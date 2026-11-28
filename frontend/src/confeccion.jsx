// NEXIA Confección (D-113): maestros del taller — operaciones con minutos y tarifa de destajo, modelos con su ruta y tallas,
// líneas y operarios. Los minutos y tarifas se ajustan con el levantamiento del taller piloto (P-65).
import { useState } from 'react'
import { api } from './api.js'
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
