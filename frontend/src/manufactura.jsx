// NEXIA Manufactura M.2 (D-161): núcleo por OP para todos los sectores — etapas de la empresa, órdenes de producción con su ruta, receta y
// avance por etapa (entra, sale bueno, merma y segunda).
import { useState } from 'react'
import { api, hoyLocal } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'
import { LiquidacionOP } from './produccion.jsx'
import { AcabadoOP } from './acabado.jsx'

const num = (v) => Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 })
const ESTADO = { abierta: 'Abierta', en_proceso: 'En proceso', terminada: 'Terminada', liquidada: 'Liquidada', anulada: 'Anulada' }

export function EtapasProduccion() {
  const d = useDatos('/manufactura/etapas', null, [])
  const [filas, setFilas] = useState(null)
  const [err, setErr] = useState(null)
  const lista = filas || d.datos || []
  const cambiar = (i, k, v) => setFilas(lista.map((x, j) => (j === i ? { ...x, [k]: v } : x)))
  const mover = (i, paso) => {
    const j = i + paso
    if (j < 0 || j >= lista.length) return
    const n = [...lista]; [n[i], n[j]] = [n[j], n[i]]; setFilas(n)
  }
  const guardar = async () => {
    setErr(null)
    try { await api('/manufactura/etapas', { metodo: 'PUT', cuerpo: { etapas: lista.map((x) => ({ codigo: x.codigo, nombre: x.nombre })) } }); setFilas(null); d.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Etapas de producción" descripcion="Las etapas de la empresa en su orden habitual (prendas: corte, costura, acabado, calidad; alimentos: recepción, selección, proceso, envasado). Es la ruta que toma una OP que no trae la suya. Una etapa usada en alguna OP no se puede quitar." />
      <Error error={err || d.error} />
      <div className="tabla"><table>
        <thead><tr><th>Orden</th><th>Código</th><th>Etapa</th><th /></tr></thead>
        <tbody>{lista.map((x, i) => (
          <tr key={i}>
            <td>{i + 1}</td>
            <td><input style={{ width: 130 }} maxLength="15" value={x.codigo} onChange={(e) => cambiar(i, 'codigo', e.target.value.toUpperCase())} /></td>
            <td><input maxLength="40" value={x.nombre} onChange={(e) => cambiar(i, 'nombre', e.target.value)} /></td>
            <td><button className="secundario" onClick={() => mover(i, -1)}>Subir</button> <button className="secundario" onClick={() => mover(i, 1)}>Bajar</button>{' '}
              <button className="secundario" onClick={() => setFilas(lista.filter((_, j) => j !== i))}>Quitar</button></td>
          </tr>))}</tbody>
      </table></div>
      <div className="fila">
        <button className="secundario" onClick={() => setFilas([...lista, { codigo: '', nombre: '' }])}>Agregar etapa</button>
        <button disabled={!filas} onClick={guardar}>Guardar etapas</button>
      </div>
    </>
  )
}

function NuevaOP({ alCrear }) {
  const items = useDatos('/maestros/items', null, [])
  const etapas = useDatos('/manufactura/etapas', null, [])
  const [f, setF] = useState({ fecha: hoyLocal(), entrega: hoyLocal(), item_id: '', cantidad: '', pedido: '' })
  const [ruta, setRuta] = useState(null)
  const [mats, setMats] = useState([])
  const [err, setErr] = useState(null)
  const pasos = ruta || (etapas.datos || []).map((e) => ({ etapa: e.codigo, destino: 'planta', ruc_taller: '' }))
  const productos = (items.datos || []).filter((i) => i.tipo !== 'servicio')
  const crear = async () => {
    setErr(null)
    try {
      const x = await api('/manufactura/ops', { metodo: 'POST', cuerpo: { ...f, cantidad: String(f.cantidad), pedido: f.pedido || null,
        ruta: pasos.map((p) => ({ etapa: p.etapa, destino: p.destino, ruc_taller: p.destino === 'tercero' ? p.ruc_taller : null })),
        materiales: mats.filter((m) => m.item_id && m.cantidad).map((m) => ({ item_id: m.item_id, cantidad: String(m.cantidad) })) } })
      setF({ ...f, item_id: '', cantidad: '', pedido: '' }); setRuta(null); setMats([]); alCrear(x.id)
    } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>Nueva orden de producción</h3>
      <Error error={err} />
      <div className="fila">
        <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label>Entrega<input type="date" value={f.entrega} onChange={(e) => setF({ ...f, entrega: e.target.value })} /></label>
        <label style={{ flex: 2 }}>Producto<select value={f.item_id} onChange={(e) => setF({ ...f, item_id: e.target.value })}><option value="">Elija…</option>
          {productos.map((i) => <option key={i.id} value={i.id}>{i.codigo} · {i.descripcion}</option>)}</select></label>
        <label>Cantidad<input type="number" step="0.001" value={f.cantidad} onChange={(e) => setF({ ...f, cantidad: e.target.value })} /></label>
        <label>Pedido del cliente<input maxLength="40" value={f.pedido} onChange={(e) => setF({ ...f, pedido: e.target.value })} /></label>
      </div>
      <h4>Ruta</h4>
      {pasos.map((p, i) => (
        <div className="fila" key={i}>
          <span>{i + 1}. {(etapas.datos || []).find((e) => e.codigo === p.etapa)?.nombre || p.etapa}</span>
          <label>Dónde<select value={p.destino} onChange={(e) => setRuta(pasos.map((x, j) => (j === i ? { ...x, destino: e.target.value } : x)))}>
            <option value="planta">Planta propia</option><option value="tercero">Taller tercero</option></select></label>
          {p.destino === 'tercero' && <label>RUC del taller<input maxLength="11" value={p.ruc_taller} onChange={(e) => setRuta(pasos.map((x, j) => (j === i ? { ...x, ruc_taller: e.target.value } : x)))} /></label>}
          <button className="secundario" onClick={() => setRuta(pasos.filter((_, j) => j !== i))}>Quitar de la ruta</button>
        </div>))}
      <h4>Receta (materiales que requiere la OP en total)</h4>
      {mats.map((m, i) => (
        <div className="fila" key={i}>
          <label style={{ flex: 2 }}>Material<select value={m.item_id} onChange={(e) => setMats(mats.map((x, j) => (j === i ? { ...x, item_id: e.target.value } : x)))}><option value="">Elija…</option>
            {productos.filter((x) => x.id !== f.item_id).map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion} ({x.unidad_base})</option>)}</select></label>
          <label>Cantidad<input type="number" step="0.0001" value={m.cantidad} onChange={(e) => setMats(mats.map((x, j) => (j === i ? { ...x, cantidad: e.target.value } : x)))} /></label>
          <button className="secundario" onClick={() => setMats(mats.filter((_, j) => j !== i))}>Quitar</button>
        </div>))}
      <div className="fila">
        <button className="secundario" onClick={() => setMats([...mats, { item_id: '', cantidad: '' }])}>Agregar material</button>
        <button disabled={!f.item_id || !f.cantidad || !pasos.length} onClick={crear}>Crear OP</button>
      </div>
    </div>
  )
}

function DetalleOP({ id, alCambiar }) {
  const d = useDatos(`/manufactura/ops/${id}`, null, [id])
  const [a, setA] = useState({ fecha: hoyLocal(), etapa: '', entra: '', sale: '', merma: '', segunda: '', guia: '', observacion: '' })
  const [motivo, setMotivo] = useState('')
  const [err, setErr] = useState(null)
  const x = d.datos
  if (!x) return <Error error={d.error} />
  const vigente = ['abierta', 'en_proceso'].includes(x.estado)
  const recargar = () => { d.cargar(); alCambiar() }
  const avanzar = async () => {
    setErr(null)
    const n = (v) => String(v || 0)
    try {
      await api(`/manufactura/ops/${id}/avances`, { metodo: 'POST', cuerpo: { fecha: a.fecha, etapa: a.etapa || x.ruta[0].etapa, entra: n(a.entra), sale: n(a.sale), merma: n(a.merma),
        segunda: n(a.segunda), guia: a.guia || null, observacion: a.observacion || null } })
      setA({ ...a, entra: '', sale: '', merma: '', segunda: '', guia: '', observacion: '' }); recargar()
    } catch (ex) { setErr(ex) }
  }
  const anular = async () => {
    setErr(null)
    try { await api(`/manufactura/ops/${id}/anulacion`, { metodo: 'POST', cuerpo: { motivo } }); recargar() } catch (ex) { setErr(ex) }
  }
  const ultima = x.ruta[x.ruta.length - 1]
  return (
    <div className="tarjeta">
      <h3>{x.registro} · {x.producto} {x.descripcion} · {ESTADO[x.estado]}</h3>
      <div className="grilla">
        <Indicador valor={`${num(x.cantidad)} ${x.unidad}`} rotulo={`OP del ${x.fecha}, entrega ${x.entrega}${x.pedido ? ` · pedido ${x.pedido}` : ''}`} />
        <Indicador valor={num(ultima.sale)} rotulo={`Buenas al final de ${ultima.nombre}`} />
        <Indicador valor={num(x.ruta.reduce((s, r) => s + Number(r.merma), 0))} rotulo="Merma de todas las etapas" />
        <Indicador valor={num(x.ruta.reduce((s, r) => s + Number(r.segunda), 0))} rotulo="Segundas" />
      </div>
      <Error error={err} />
      <Tabla filas={x.ruta} columnas={[{ campo: 'orden', titulo: 'N.°', num: true }, { campo: 'nombre', titulo: 'Etapa' }, { campo: 'taller', titulo: 'Dónde', ver: (r) => r.taller || 'Planta propia' },
        { campo: 'entra', titulo: 'Entra', num: true, ver: (r) => num(r.entra) }, { campo: 'sale', titulo: 'Sale bueno', num: true, ver: (r) => num(r.sale) },
        { campo: 'merma', titulo: 'Merma', num: true, ver: (r) => num(r.merma) }, { campo: 'segunda', titulo: 'Segunda', num: true, ver: (r) => num(r.segunda) },
        { campo: 'en_proceso', titulo: 'En proceso', num: true, ver: (r) => num(r.en_proceso) }]} />
      {x.materiales.length > 0 && <><h4>Receta</h4>
        <Tabla filas={x.materiales} columnas={[{ campo: 'codigo', titulo: 'Material' }, { campo: 'descripcion', titulo: 'Descripción' },
          { campo: 'cantidad', titulo: 'Cantidad', num: true, ver: (m) => `${num(m.cantidad)} ${m.unidad}` }]} />
        <p>Los materiales se cargan a la OP con el vale de salida de Almacén, eligiendo la OP {x.registro} como objeto de costo.</p></>}
      {vigente && <>
        <h4>Parte de avance</h4>
        <div className="fila">
          <label>Fecha<input type="date" value={a.fecha} onChange={(e) => setA({ ...a, fecha: e.target.value })} /></label>
          <label>Etapa<select value={a.etapa || x.ruta[0].etapa} onChange={(e) => setA({ ...a, etapa: e.target.value })}>{x.ruta.map((r) => <option key={r.etapa} value={r.etapa}>{r.nombre}</option>)}</select></label>
          {['entra', 'sale', 'merma', 'segunda'].map((k) => <label key={k}>{{ entra: 'Entra', sale: 'Sale bueno', merma: 'Merma', segunda: 'Segunda' }[k]}
            <input type="number" step="0.001" style={{ width: 100 }} value={a[k]} onChange={(e) => setA({ ...a, [k]: e.target.value })} /></label>)}
          <label>Guía<input maxLength="13" style={{ width: 110 }} value={a.guia} onChange={(e) => setA({ ...a, guia: e.target.value })} /></label>
          <button onClick={avanzar}>Registrar avance</button>
        </div>
      </>}
      {x.avances.length > 0 && <><h4>Partes registrados</h4>
        <Tabla filas={x.avances} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'etapa', titulo: 'Etapa' }, { campo: 'entra', titulo: 'Entra', num: true, ver: (r) => num(r.entra) },
          { campo: 'sale', titulo: 'Sale', num: true, ver: (r) => num(r.sale) }, { campo: 'merma', titulo: 'Merma', num: true, ver: (r) => num(r.merma) },
          { campo: 'segunda', titulo: 'Segunda', num: true, ver: (r) => num(r.segunda) }, { campo: 'guia', titulo: 'Guía', ver: (r) => r.guia || '' },
          { campo: 'observacion', titulo: 'Observación', ver: (r) => r.observacion || '' }]} /></>}
      {x.estado === 'abierta' && <div className="fila">
        <label style={{ flex: 2 }}>Motivo de anulación<input maxLength="300" value={motivo} onChange={(e) => setMotivo(e.target.value)} /></label>
        <button className="secundario" disabled={motivo.length < 3} onClick={anular}>Anular OP</button></div>}
      {x.motivo_anulacion && <p>Anulada: {x.motivo_anulacion}</p>}
      <AcabadoOP op={x} />
      <LiquidacionOP op={x} alCambiar={recargar} />
    </div>
  )
}

export function OrdenesProduccion() {
  const [estado, setEstado] = useState('')
  const d = useDatos('/manufactura/ops', estado ? { estado } : null, [estado])
  const [sel, setSel] = useState(null)
  return (
    <>
      <Encabezado titulo="Órdenes de producción" descripcion="La OP lleva el producto, la cantidad y su ruta de etapas, cada una en planta o con un taller tercero. Cada parte de avance registra lo que entra a la etapa, lo que sale bueno hacia la siguiente, la merma y las segundas." />
      <NuevaOP alCrear={(i) => { d.cargar(); setSel(i) }} />
      <div className="fila">
        <label>Estado<select value={estado} onChange={(e) => setEstado(e.target.value)}><option value="">Todas</option>
          {Object.entries(ESTADO).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
      </div>
      <Error error={d.error} />
      <Tabla filas={d.datos} alClic={(x) => setSel(x.id)} columnas={[{ campo: 'registro', titulo: 'OP' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'producto', titulo: 'Producto' },
        { campo: 'descripcion', titulo: 'Descripción' }, { campo: 'cantidad', titulo: 'Cantidad', num: true, ver: (x) => `${num(x.cantidad)} ${x.unidad}` },
        { campo: 'pedido', titulo: 'Pedido', ver: (x) => x.pedido || '' }, { campo: 'entrega', titulo: 'Entrega' }, { campo: 'estado', titulo: 'Estado', ver: (x) => ESTADO[x.estado] }]} />
      {sel && <DetalleOP key={sel} id={sel} alCambiar={() => d.cargar()} />}
    </>
  )
}
