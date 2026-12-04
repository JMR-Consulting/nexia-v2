// NEXIA Manufactura (D-181): orden de servicio al taller con su PDF, tabla de descuentos y cláusulas, liquidación con descuentos (la factura
// del taller viene rebajada) y control de la factura que llega de Compras.
import { useState } from 'react'
import { api, descargar, hoyLocal } from './api.js'
import { Encabezado, Error, Etiqueta, Tabla, useDatos } from './comunes.jsx'

const SIMBOLO = { PEN: 'S/', USD: 'US$' }
const dinero = (m, v) => `${SIMBOLO[m]} ${Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
const num = (v) => Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 })
const NUEVA = { op_id: '', etapa: '', fecha: hoyLocal(), servicio: 'Servicio de confección', moneda: 'USD', precio: '', precio_fob: '', tolerancia: '1',
  condicion_pago: 'Factura a 7 días', lugar_entrega: '', entrega_desde: hoyLocal(), entrega_hasta: hoyLocal(), observacion: '' }

function NuevaOrden({ alCrear }) {
  const ops = useDatos('/manufactura/ops', null, [])
  const [f, setF] = useState(NUEVA)
  const [err, setErr] = useState(null)
  const op = useDatos(f.op_id ? `/manufactura/ops/${f.op_id}` : null, null, [f.op_id])
  const etapas = (op.datos?.ruta || []).filter((r) => r.destino === 'tercero')
  const vigentes = (ops.datos || []).filter((o) => ['abierta', 'en_proceso'].includes(o.estado))
  const emitir = async () => {
    setErr(null)
    try {
      const { op_id, ...cuerpo } = f
      const x = await api(`/manufactura/ops/${op_id}/ordenes-servicio`, { metodo: 'POST', cuerpo: { ...cuerpo, precio: String(f.precio), precio_fob: f.precio_fob ? String(f.precio_fob) : null,
        tolerancia: String(f.tolerancia), observacion: f.observacion || null } })
      setF(NUEVA); alCrear(x.id)
    } catch (ex) { setErr(ex) }
  }
  const c = (k) => (e) => setF({ ...f, [k]: e.target.value })
  return (
    <div className="tarjeta">
      <h3>Nueva orden de servicio</h3>
      <Error error={err} />
      <div className="fila">
        <label style={{ flex: 2 }}>OP<select value={f.op_id} onChange={(e) => setF({ ...f, op_id: e.target.value, etapa: '' })}><option value="">Elija…</option>
          {vigentes.map((o) => <option key={o.id} value={o.id}>{o.registro} · {o.producto} · {num(o.cantidad)}{o.pedido ? ` · ${o.pedido}` : ''}</option>)}</select></label>
        <label style={{ flex: 2 }}>Etapa con taller<select value={f.etapa} onChange={c('etapa')}><option value="">Elija…</option>
          {etapas.map((r) => <option key={r.etapa} value={r.etapa}>{r.nombre} · {r.taller}</option>)}</select></label>
        <label>Fecha<input type="date" value={f.fecha} onChange={c('fecha')} /></label>
      </div>
      <div className="fila">
        <label style={{ flex: 2 }}>Servicio<input maxLength="80" value={f.servicio} onChange={c('servicio')} /></label>
        <label>Moneda<select value={f.moneda} onChange={c('moneda')}><option value="USD">Dólares</option><option value="PEN">Soles</option></select></label>
        <label>Precio por prenda<input type="number" step="0.0001" value={f.precio} onChange={c('precio')} /></label>
        <label>Precio FOB<input type="number" step="0.0001" value={f.precio_fob} onChange={c('precio_fob')} /></label>
        <label>Tolerancia de fallas %<input type="number" step="0.01" value={f.tolerancia} onChange={c('tolerancia')} /></label>
      </div>
      <div className="fila">
        <label>Condición de pago<input maxLength="60" value={f.condicion_pago} onChange={c('condicion_pago')} /></label>
        <label style={{ flex: 2 }}>Lugar de entrega<input maxLength="120" value={f.lugar_entrega} onChange={c('lugar_entrega')} /></label>
        <label>Entrega desde<input type="date" value={f.entrega_desde} onChange={c('entrega_desde')} /></label>
        <label>Entrega hasta<input type="date" value={f.entrega_hasta} onChange={c('entrega_hasta')} /></label>
      </div>
      <div className="fila">
        <label style={{ flex: 3 }}>Observación<input maxLength="200" value={f.observacion} onChange={c('observacion')} /></label>
        <button disabled={!f.op_id || !f.etapa || !f.precio} onClick={emitir}>Emitir orden de servicio</button>
      </div>
    </div>
  )
}

function PaquetesTaller({ o, alCambiar }) {
  const lista = useDatos(`/manufactura/ops/${o.op_id}/paquetes`, null, [o.op_id, o.paquetes.length])
  const [hab, setHab] = useState({ fecha: hoyLocal(), tamano: 30, partida: '' })
  const [sel, setSel] = useState([])
  const [envio, setEnvio] = useState({ fecha: hoyLocal(), guia: '' })
  const [vuelta, setVuelta] = useState({ fecha: hoyLocal(), guia: '', paquetes: {} })
  const [err, setErr] = useState(null)
  const hacer = async (ruta, cuerpo) => {
    setErr(null)
    try { await api(ruta, { metodo: 'POST', cuerpo }); setSel([]); setVuelta({ ...vuelta, paquetes: {} }); lista.cargar(); alCambiar() } catch (ex) { setErr(ex) }
  }
  const todos = lista.datos || []
  const porEnviar = todos.filter((p) => !p.talleres.some((t) => t.etapa === o.etapa))
  const enTaller = o.paquetes.filter((p) => p.estado === 'en_taller')
  const envios = [...new Map(o.paquetes.map((p) => [p.envio_id, p])).values()]
  const dev = (n, k, v) => setVuelta({ ...vuelta, paquetes: { ...vuelta.paquetes, [n]: { ...(vuelta.paquetes[n] || {}), [k]: v } } })
  return (
    <>
      <h4>Paquetes</h4>
      <Error error={err} />
      {o.estado === 'emitida' && !o.paquetes.length && (
        <div className="fila">
          <label>Habilitado<input type="date" value={hab.fecha} onChange={(e) => setHab({ ...hab, fecha: e.target.value })} /></label>
          <label>Prendas por paquete<input type="number" min="1" max="500" value={hab.tamano} onChange={(e) => setHab({ ...hab, tamano: e.target.value })} /></label>
          <label>Partida de tela<input maxLength="20" value={hab.partida} onChange={(e) => setHab({ ...hab, partida: e.target.value })} /></label>
          <button className="secundario" onClick={() => hacer(`/manufactura/ops/${o.op_id}/paquetes`, { fecha: hab.fecha, tamano: Number(hab.tamano), partida: hab.partida || null })}>
            {todos.length ? 'Volver a habilitar paquetes de la OP' : 'Habilitar paquetes de la OP'}</button>
        </div>)}
      {o.estado === 'emitida' && porEnviar.length > 0 && (
        <>
          <Tabla filas={porEnviar} columnas={[{ campo: 'sel', titulo: '', ver: (p) => <input type="checkbox" checked={sel.includes(p.numero)}
            onChange={(e) => setSel(e.target.checked ? [...sel, p.numero] : sel.filter((n) => n !== p.numero))} /> },
            { campo: 'numero', titulo: 'Paquete' }, { campo: 'color', titulo: 'Color' }, { campo: 'talla', titulo: 'Talla' },
            { campo: 'desde', titulo: 'Prendas', ver: (p) => `${p.desde} al ${p.hasta}` }, { campo: 'cantidad', titulo: 'Cantidad', num: true }, { campo: 'partida', titulo: 'Partida' }]} />
          <div className="fila">
            <label>Fecha de envío<input type="date" value={envio.fecha} onChange={(e) => setEnvio({ ...envio, fecha: e.target.value })} /></label>
            <label>Guía<input placeholder="T001-15" value={envio.guia} onChange={(e) => setEnvio({ ...envio, guia: e.target.value })} /></label>
            <button disabled={!sel.length || !envio.guia} onClick={() => hacer(`/manufactura/ordenes-servicio/${o.id}/envios`, { ...envio, paquetes: sel })}>
              Enviar {sel.length} paquetes al taller</button>
          </div>
        </>)}
      {enTaller.length > 0 && o.estado === 'emitida' && (
        <>
          <Tabla filas={enTaller} columnas={[{ campo: 'numero', titulo: 'Paquete en el taller' }, { campo: 'talla', titulo: 'Talla' }, { campo: 'cantidad', titulo: 'Prendas', num: true },
            ...['buenas', 'segunda', 'merma'].map((k) => ({ campo: k, titulo: k[0].toUpperCase() + k.slice(1), ver: (p) => (
              <input type="number" min="0" style={{ width: 80 }} value={vuelta.paquetes[p.numero]?.[k] ?? ''} onChange={(e) => dev(p.numero, k, e.target.value)} />) }))]} />
          <div className="fila">
            <label>Fecha de vuelta<input type="date" value={vuelta.fecha} onChange={(e) => setVuelta({ ...vuelta, fecha: e.target.value })} /></label>
            <label>Guía del taller<input value={vuelta.guia} onChange={(e) => setVuelta({ ...vuelta, guia: e.target.value })} /></label>
            <button disabled={!Object.keys(vuelta.paquetes).length} onClick={() => hacer(`/manufactura/ordenes-servicio/${o.id}/devoluciones`, { fecha: vuelta.fecha, guia: vuelta.guia || null,
              paquetes: Object.entries(vuelta.paquetes).map(([n, v]) => ({ numero: Number(n), buenas: Number(v.buenas || 0), segunda: Number(v.segunda || 0), merma: Number(v.merma || 0) })) })}>
              Registrar vuelta del taller</button>
          </div>
        </>)}
      {envios.length > 0 && (
        <div className="acciones">{envios.map((p) => (
          <button key={p.envio_id} type="button" className="secundario" onClick={() => descargar(`/manufactura/ordenes-servicio/${o.id}/envios/${p.envio_id}/pdf`).catch(setErr)}>
            Vale de envío {p.guia_envio} ({p.enviado})</button>))}</div>)}
    </>
  )
}

function DetalleOrden({ id, alCambiar }) {
  const d = useDatos(`/manufactura/ordenes-servicio/${id}`, null, [id])
  const tabla = useDatos('/manufactura/descuentos-taller', null, [])
  const [aplicados, setAplicados] = useState({})
  const [fecha, setFecha] = useState(hoyLocal())
  const [motivo, setMotivo] = useState('')
  const [err, setErr] = useState(null)
  const o = d.datos
  if (!o) return <Error error={d.error} />
  const actuar = async (ruta, cuerpo) => {
    setErr(null)
    try { await api(ruta, { metodo: 'POST', cuerpo }); setAplicados({}); d.cargar(); alCambiar() } catch (ex) { setErr(ex) }
  }
  const liquidar = () => actuar(`/manufactura/ordenes-servicio/${id}/liquidacion`, { fecha,
    descuentos: Object.entries(aplicados).filter(([, v]) => Number(v) > 0).map(([codigo, v]) => ({ codigo, cantidad: Number(v) })) })
  const mov = o.movimiento
  const liq = o.liquidacion
  return (
    <div className="tarjeta">
      <h3>Orden de servicio {o.registro} <Etiqueta valor={o.estado} /></h3>
      <Error error={err} />
      <p>{o.taller} (RUC {o.ruc}) · {o.etapa_nombre} de la OP {o.op}{o.pedido ? ` · pedido ${o.pedido}` : ''} · {o.servicio} a {SIMBOLO[o.moneda]} {Number(o.precio)} por prenda
        {o.precio_fob ? ` · FOB ${SIMBOLO[o.moneda]} ${Number(o.precio_fob)}` : ''} · tolerancia {Number(o.tolerancia)} %</p>
      <div className="acciones"><button type="button" className="secundario" onClick={() => descargar(`/manufactura/ordenes-servicio/${id}/pdf`).catch(setErr)}>Orden en PDF para el taller</button></div>
      <h4>Prendas del taller (partes de avance de {o.etapa_nombre})</h4>
      <Tabla columnas={[{ campo: 'enviadas', titulo: 'Enviadas', num: true, ver: (x) => num(x.enviadas) }, { campo: 'buenas', titulo: 'Buenas', num: true, ver: (x) => num(x.buenas) },
        { campo: 'segunda', titulo: 'Segunda', num: true, ver: (x) => num(x.segunda) }, { campo: 'merma', titulo: 'Merma', num: true, ver: (x) => num(x.merma) },
        { campo: 'en_taller', titulo: 'En el taller', num: true, ver: (x) => num(x.en_taller) }]} filas={[mov]} />
      <PaquetesTaller o={o} alCambiar={() => { d.cargar(); alCambiar() }} />
      {o.estado === 'emitida' && (
        <>
          <h4>Liquidar</h4>
          <div className="fila">
            <label>Fecha<input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} /></label>
            {(tabla.datos || []).map((t) => (
              <label key={t.codigo}>{t.nombre}<input type="number" min="0" step="1" value={aplicados[t.codigo] || ''} onChange={(e) => setAplicados({ ...aplicados, [t.codigo]: e.target.value })} /></label>))}
            <button onClick={liquidar}>Liquidar al taller</button>
          </div>
          <div className="fila">
            <label style={{ flex: 3 }}>Motivo de anulación<input maxLength="300" value={motivo} onChange={(e) => setMotivo(e.target.value)} /></label>
            <button className="secundario" disabled={motivo.length < 3} onClick={() => actuar(`/manufactura/ordenes-servicio/${id}/anulacion`, { motivo })}>Anular orden</button>
          </div>
        </>)}
      {liq && (
        <>
          <h4>Liquidación del {liq.fecha}</h4>
          <Tabla columnas={[{ campo: 'nombre', titulo: 'Descuento' }, { campo: 'cantidad', titulo: 'Prendas', num: true }, { campo: 'cobradas', titulo: 'Cobradas', num: true },
            { campo: 'valor', titulo: 'Valor', num: true, ver: (x) => Number(x.valor) }, { campo: 'importe', titulo: 'Importe', num: true, ver: (x) => dinero(o.moneda, x.importe) }]} filas={liq.detalle} />
          <p>Servicio: {num(liq.recibidas)} prendas devueltas = {dinero(o.moneda, liq.bruto)} · descuentos {dinero(o.moneda, liq.descuentos)} · <b>el taller factura {dinero(o.moneda, liq.neto)}</b></p>
        </>)}
      <h4>Facturas del taller</h4>
      <Tabla columnas={[{ campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'importe', titulo: 'Importe sin IGV', num: true, ver: (x) => dinero(x.moneda, x.importe) }]}
        filas={o.facturas} />
      {o.control.alertas.map((a) => <div key={a} className="error">{a}</div>)}
    </div>
  )
}

export function OrdenesServicioTaller() {
  const [estado, setEstado] = useState('')
  const lista = useDatos('/manufactura/ordenes-servicio', estado ? { estado } : null, [estado])
  const [sel, setSel] = useState(null)
  return (
    <>
      <Encabezado titulo="Órdenes de servicio a talleres" descripcion="La orden que se imprime para el taller de una etapa de la OP: servicio, precio por prenda, tallas, condiciones y descuentos. Al liquidar se aplican los descuentos y queda el neto que el taller factura; la factura que llega de Compras se controla contra ese neto." />
      <NuevaOrden alCrear={(id) => { lista.cargar(); setSel(id) }} />
      <div className="fila"><label>Estado<select value={estado} onChange={(e) => setEstado(e.target.value)}><option value="">Todas</option>
        <option value="emitida">Emitidas</option><option value="liquidada">Liquidadas</option><option value="anulada">Anuladas</option></select></label></div>
      <Error error={lista.error} />
      <Tabla alClic={(x) => setSel(x.id)} filas={lista.datos} columnas={[{ campo: 'registro', titulo: 'Orden' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'op', titulo: 'OP' },
        { campo: 'etapa_nombre', titulo: 'Etapa' }, { campo: 'taller', titulo: 'Taller' }, { campo: 'precio', titulo: 'Precio', num: true, ver: (x) => `${SIMBOLO[x.moneda]} ${Number(x.precio)}` },
        { campo: 'estado', titulo: 'Estado', ver: (x) => <Etiqueta valor={x.estado} /> }]} />
      {sel && <DetalleOrden id={sel} alCambiar={() => lista.cargar()} />}
    </>
  )
}

export function DescuentosTaller() {
  const d = useDatos('/manufactura/descuentos-taller', null, [])
  const c = useDatos('/manufactura/clausulas-taller', null, [])
  const [filas, setFilas] = useState(null)
  const [textos, setTextos] = useState(null)
  const [err, setErr] = useState(null)
  const lista = filas || d.datos || []
  const clausulas = textos || (c.datos || []).map((x) => x.texto)
  const cambiar = (i, k, v) => setFilas(lista.map((x, j) => (j === i ? { ...x, [k]: v } : x)))
  const guardar = async () => {
    setErr(null)
    try {
      await api('/manufactura/descuentos-taller', { metodo: 'PUT', cuerpo: { descuentos: lista.map((x) => ({ codigo: x.codigo, nombre: x.nombre, base: x.base, con_tolerancia: !!x.con_tolerancia,
        valor: x.base === 'prenda' ? String(x.valor) : null, moneda: x.base === 'prenda' ? x.moneda : null })) } })
      setFilas(null); d.cargar()
    } catch (ex) { setErr(ex) }
  }
  const guardarClausulas = async () => {
    setErr(null)
    try { await api('/manufactura/clausulas-taller', { metodo: 'PUT', cuerpo: { clausulas: clausulas.filter((x) => x.trim()) } }); setTextos(null); c.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Descuentos y cláusulas para talleres" descripcion="La tabla de descuentos de la empresa (por prenda o al precio FOB de la orden; con tolerancia solo se cobra lo que pase el % de fallas de la orden) y las cláusulas que se imprimen en cada orden de servicio. Un descuento ya aplicado no se puede quitar." />
      <Error error={err || d.error || c.error} />
      <div className="tabla"><table>
        <thead><tr><th>Código</th><th>Descuento</th><th>Base</th><th>Valor por prenda</th><th>Moneda</th><th>Con tolerancia</th><th /></tr></thead>
        <tbody>{lista.map((x, i) => (
          <tr key={i}>
            <td><input style={{ width: 130 }} maxLength="15" value={x.codigo} onChange={(e) => cambiar(i, 'codigo', e.target.value.toUpperCase())} /></td>
            <td><input maxLength="80" value={x.nombre} onChange={(e) => cambiar(i, 'nombre', e.target.value)} /></td>
            <td><select value={x.base} onChange={(e) => cambiar(i, 'base', e.target.value)}><option value="prenda">Monto por prenda</option><option value="fob">Precio FOB</option></select></td>
            <td>{x.base === 'prenda' && <input type="number" step="0.0001" style={{ width: 100 }} value={x.valor || ''} onChange={(e) => cambiar(i, 'valor', e.target.value)} />}</td>
            <td>{x.base === 'prenda' && <select value={x.moneda || 'USD'} onChange={(e) => cambiar(i, 'moneda', e.target.value)}><option value="USD">US$</option><option value="PEN">S/</option></select>}</td>
            <td><input type="checkbox" checked={!!x.con_tolerancia} onChange={(e) => cambiar(i, 'con_tolerancia', e.target.checked)} /></td>
            <td><button className="secundario" onClick={() => setFilas(lista.filter((_, j) => j !== i))}>Quitar</button></td>
          </tr>))}</tbody>
      </table></div>
      <div className="fila">
        <button className="secundario" onClick={() => setFilas([...lista, { codigo: '', nombre: '', base: 'prenda', valor: '', moneda: 'USD', con_tolerancia: false }])}>Agregar descuento</button>
        <button disabled={!filas} onClick={guardar}>Guardar descuentos</button>
      </div>
      <h3>Cláusulas de la orden de servicio</h3>
      {clausulas.map((t, i) => (
        <div className="fila" key={i}>
          <label style={{ flex: 4 }}>{i + 1}.<input maxLength="300" value={t} onChange={(e) => setTextos(clausulas.map((x, j) => (j === i ? e.target.value : x)))} /></label>
          <button className="secundario" onClick={() => setTextos(clausulas.filter((_, j) => j !== i))}>Quitar</button>
        </div>))}
      <div className="fila">
        <button className="secundario" onClick={() => setTextos([...clausulas, ''])}>Agregar cláusula</button>
        <button disabled={!textos} onClick={guardarClausulas}>Guardar cláusulas</button>
      </div>
    </>
  )
}
