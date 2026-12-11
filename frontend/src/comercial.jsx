// NEXIA Comercial y exportación, bloque C.1 (D-145): pedido u orden de compra del cliente y su negociación hasta la aceptación.
import { useState } from 'react'
import { activo, api, descargar, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const INCOTERMS = ['EXW', 'FCA', 'FAS', 'FOB', 'CFR', 'CIF', 'CPT', 'CIP', 'DAP', 'DPU', 'DDP']
const ESTADOS = ['negociacion', 'aceptado', 'en_produccion', 'embarcado_parcial', 'embarcado', 'cerrado', 'anulado']
const NOMBRE = { negociacion: 'En negociación', aceptado: 'Aceptado', en_produccion: 'En producción', embarcado_parcial: 'Embarcado parcial', embarcado: 'Embarcado', cerrado: 'Cerrado', anulado: 'Anulado' }
const Estado = ({ valor }) => <span className={`etiqueta ${valor}`}>{NOMBRE[valor]}</span>
const LINEA = { estilo: '', descripcion: '', color: '', talla: '', cantidad: '', precio: '' }
const VACIO = { ruc_cliente: '', po_numero: '', po_fecha: hoyLocal(), incoterm: 'FOB', puerto: '', moneda: 'USD', embarque: '', condiciones: '', lineas: [{ ...LINEA }] }
const dinero = (moneda, v) => `${moneda === 'PEN' ? 'S/' : moneda === 'EUR' ? '€' : 'US$'} ${soles(v)}`

function cuerpo(f, revision) {
  const c = { po_numero: f.po_numero, po_fecha: f.po_fecha, incoterm: f.incoterm, puerto: f.puerto || null, moneda: f.moneda, embarque: f.embarque,
    condiciones: f.condiciones || null,
    lineas: f.lineas.filter((x) => x.estilo || x.cantidad).map((x) => ({ estilo: x.estilo, descripcion: x.descripcion, color: x.color, talla: x.talla,
      cantidad: Number(x.cantidad) || 0, precio: String(x.precio) })) }
  return revision ? { ...c, motivo: f.motivo } : { ruc_cliente: f.ruc_cliente, ...c }
}

function Formulario({ inicial, revision, alGuardar, alCancelar }) {
  const [f, setF] = useState(inicial)
  const [err, setErr] = useState(null)
  const campo = (k) => ({ value: f[k] ?? '', onChange: (e) => setF({ ...f, [k]: e.target.value }) })
  const linea = (i, k, v) => setF({ ...f, lineas: f.lineas.map((x, j) => (j === i ? { ...x, [k]: v } : x)) })
  const prendas = f.lineas.reduce((s, x) => s + (Number(x.cantidad) || 0), 0)
  const valor = f.lineas.reduce((s, x) => s + Math.round((Number(x.cantidad) || 0) * (Number(x.precio) || 0) * 100) / 100, 0)
  const guardar = async () => {
    setErr(null)
    try {
      const r = revision ? await api(`/comercial/pedidos/${revision}`, { metodo: 'PUT', cuerpo: cuerpo(f, true) })
        : await api('/comercial/pedidos', { metodo: 'POST', cuerpo: cuerpo(f, false) })
      alGuardar(r)
    } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>{revision ? 'Revisión negociada del pedido' : 'Nuevo pedido del cliente'}</h3>
      <Error error={err} />
      <div className="fila">
        {!revision && <label>RUC del cliente<input maxLength="11" {...campo('ruc_cliente')} /></label>}
        <label>N.° de PO<input maxLength="40" {...campo('po_numero')} /></label>
        <label>Fecha de la PO<input type="date" {...campo('po_fecha')} /></label>
        <label>Incoterm<select {...campo('incoterm')}>{INCOTERMS.map((x) => <option key={x}>{x}</option>)}</select></label>
        <label>Puerto<input maxLength="60" {...campo('puerto')} /></label>
        <label>Moneda<select {...campo('moneda')}><option>USD</option><option>PEN</option><option>EUR</option></select></label>
        <label>Embarque pactado<input type="date" {...campo('embarque')} /></label>
      </div>
      <label>Condiciones (pago, tolerancia de cantidad, penalidades)<textarea rows="2" maxLength="2000" {...campo('condiciones')} /></label>
      <div className="tabla"><table>
        <thead><tr><th>Estilo</th><th>Descripción</th><th>Color</th><th>Talla</th><th className="n">Cantidad</th><th className="n">Precio</th><th className="n">Importe</th><th /></tr></thead>
        <tbody>{f.lineas.map((x, i) => (
          <tr key={i}>
            {[['estilo', 110], ['descripcion', 260], ['color', 110], ['talla', 64]].map(([k, w]) => <td key={k}><input style={{ width: w }} value={x[k]} onChange={(e) => linea(i, k, e.target.value)} /></td>)}
            <td className="n"><input style={{ width: 100 }} type="number" min="1" value={x.cantidad} onChange={(e) => linea(i, 'cantidad', e.target.value)} /></td>
            <td className="n"><input style={{ width: 100 }} type="number" min="0" step="0.0001" value={x.precio} onChange={(e) => linea(i, 'precio', e.target.value)} /></td>
            <td className="n">{soles((Number(x.cantidad) || 0) * (Number(x.precio) || 0))}</td>
            <td>{f.lineas.length > 1 && <button className="secundario" onClick={() => setF({ ...f, lineas: f.lineas.filter((_, j) => j !== i) })}>Quitar</button>}</td>
          </tr>))}
          <tr className="total"><td colSpan="4">Total</td><td className="n">{prendas.toLocaleString('es-PE')}</td><td /><td className="n">{dinero(f.moneda, valor)}</td><td /></tr>
        </tbody>
      </table></div>
      <div className="fila">
        <button className="secundario" onClick={() => setF({ ...f, lineas: [...f.lineas, { ...LINEA, estilo: f.lineas.at(-1)?.estilo || '', descripcion: f.lineas.at(-1)?.descripcion || '' }] })}>Agregar línea</button>
        {revision && <label style={{ flex: 2 }}>Motivo del cambio<input maxLength="300" {...campo('motivo')} /></label>}
        <button onClick={guardar}>{revision ? 'Guardar revisión' : 'Registrar pedido'}</button>
        <button className="secundario" onClick={alCancelar}>Cancelar</button>
      </div>
    </div>
  )
}

const DESTINO = { planta: 'Planta propia', tercero: 'Taller tercero' }
const PROD = { solicitada: 'Solicitada', en_proceso: 'En proceso', despachada: 'Despachada' }

function EnviarProduccion({ p, alGuardar, alCancelar }) {
  const estilos = [...new Set(p.lineas.map((x) => x.estilo))]
  const [fecha, setFecha] = useState(hoyLocal())
  const [a, setA] = useState(estilos.map((estilo) => ({ estilo, destino: 'planta', ruc_taller: '', servicio: 'Confección completa', precio: '', entrega: p.embarque })))
  const [err, setErr] = useState(null)
  const cambiar = (i, k, v) => setA(a.map((x, j) => (j === i ? { ...x, [k]: v } : x)))
  const enviar = async () => {
    setErr(null)
    const asignaciones = a.map((x) => (x.destino === 'planta' ? { estilo: x.estilo, destino: 'planta', entrega: x.entrega }
      : { estilo: x.estilo, destino: 'tercero', ruc_taller: x.ruc_taller, servicio: x.servicio, precio: String(x.precio), entrega: x.entrega }))
    try { await api(`/comercial/pedidos/${p.id}/produccion`, { metodo: 'POST', cuerpo: { fecha, asignaciones } }); alGuardar() } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>Enviar a producción: cada estilo a planta propia o a un taller tercero</h3>
      <Error error={err} />
      <label style={{ maxWidth: 220 }}>Fecha de la orden<input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} /></label>
      <div className="tabla"><table>
        <thead><tr><th>Estilo</th><th className="n">Prendas</th><th>Destino</th><th>RUC del taller</th><th>Servicio</th><th className="n">S/ por prenda</th><th>Entrega</th></tr></thead>
        <tbody>{a.map((x, i) => (
          <tr key={x.estilo}>
            <td><b>{x.estilo}</b></td>
            <td className="n">{p.lineas.filter((l) => l.estilo === x.estilo).reduce((s, l) => s + l.cantidad, 0).toLocaleString('es-PE')}</td>
            <td><select value={x.destino} onChange={(e) => cambiar(i, 'destino', e.target.value)}><option value="planta">Planta propia</option><option value="tercero">Taller tercero</option></select></td>
            {x.destino === 'tercero' ? <>
              <td><input style={{ width: 120 }} maxLength="11" value={x.ruc_taller} onChange={(e) => cambiar(i, 'ruc_taller', e.target.value)} /></td>
              <td><input style={{ width: 180 }} maxLength="80" value={x.servicio} onChange={(e) => cambiar(i, 'servicio', e.target.value)} /></td>
              <td className="n"><input style={{ width: 90 }} type="number" min="0" step="0.0001" value={x.precio} onChange={(e) => cambiar(i, 'precio', e.target.value)} /></td>
            </> : <td colSpan="3" style={{ color: 'var(--texto-suave)' }}>La orden se abre en el taller propio</td>}
            <td><input type="date" value={x.entrega} max={p.embarque} onChange={(e) => cambiar(i, 'entrega', e.target.value)} /></td>
          </tr>))}</tbody>
      </table></div>
      <div className="fila"><button onClick={enviar}>Enviar a producción</button><button className="secundario" onClick={alCancelar}>Cancelar</button></div>
    </div>
  )
}

const CAJA = { desde: '', hasta: '', estilo: '', color: '', talla: '', prendas_caja: '', peso_neto: '', peso_bruto: '', largo: '60', ancho: '40', alto: '30' }
const EMB = { preparado: 'Preparado', embarcado: 'Embarcado', anulado: 'Anulado' }

function NuevoEmbarque({ p, alGuardar, alCancelar }) {
  const siguiente = 1 + p.embarques.filter((e) => e.estado !== 'anulado').reduce((s, e) => s + e.cajas, 0)   // las cajas del pedido se numeran seguidas
  const [f, setF] = useState({ fecha: hoyLocal(), puerto: p.puerto || 'Callao', destino: '', nave: '', contenedor: '', flete: '0', seguro: '0' })
  const [cajas, setCajas] = useState([{ ...CAJA, desde: String(siguiente), estilo: p.lineas[0].estilo, color: p.lineas[0].color, talla: p.lineas[0].talla }])
  const [err, setErr] = useState(null)
  const caja = (i, k, v) => setCajas(cajas.map((x, j) => (j === i ? { ...x, [k]: v } : x)))
  const combos = p.lineas.map((x) => `${x.estilo}|${x.color}|${x.talla}`)
  const guardar = async () => {
    setErr(null)
    const cuerpo = { ...f, nave: f.nave || null, contenedor: f.contenedor || null,
      cajas: cajas.map((x) => ({ ...x, desde: Number(x.desde), hasta: Number(x.hasta), prendas_caja: Number(x.prendas_caja) })) }
    try { await api(`/comercial/pedidos/${p.id}/embarques`, { metodo: 'POST', cuerpo }); alGuardar() } catch (ex) { setErr(ex) }
  }
  const prendas = cajas.reduce((s, x) => s + Math.max(0, (Number(x.hasta) - Number(x.desde) + 1)) * (Number(x.prendas_caja) || 0), 0)
  const traer = async () => {                                     // D-170: las cajas que Acabado de Manufactura dejó listas
    setErr(null)
    try {
      const l = await api(`/comercial/pedidos/${p.id}/cajas-listas`)
      if (!l.cajas.length) { setErr({ message: 'Manufactura no tiene cajas empacadas pendientes de embarcar para este pedido' }); return }
      setCajas(l.cajas.map((c) => ({ desde: String(c.desde), hasta: String(c.hasta), estilo: c.estilo, color: c.color, talla: c.talla, prendas_caja: String(c.prendas_caja),
        peso_neto: String(c.peso_neto), peso_bruto: String(c.peso_bruto), largo: String(c.largo), ancho: String(c.ancho), alto: String(c.alto) })))
    } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>Nuevo embarque y su packing list</h3>
      <div className="fila"><button className="secundario" onClick={traer}>Traer cajas empacadas en Manufactura</button></div>
      <Error error={err} />
      <div className="fila">
        {[['fecha', 'Fecha', 'date'], ['puerto', 'Puerto de embarque'], ['destino', 'Destino'], ['nave', 'Nave'], ['contenedor', 'Contenedor']].map(([k, r, t]) =>
          <label key={k}>{r}<input type={t || 'text'} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} /></label>)}
        {p.incoterm !== 'FOB' && <><label>Flete ({p.moneda})<input type="number" min="0" step="0.01" value={f.flete} onChange={(e) => setF({ ...f, flete: e.target.value })} /></label>
          <label>Seguro ({p.moneda})<input type="number" min="0" step="0.01" value={f.seguro} onChange={(e) => setF({ ...f, seguro: e.target.value })} /></label></>}
      </div>
      <div className="tabla"><table>
        <thead><tr><th>Caja desde</th><th>hasta</th><th>Estilo · color · talla</th><th className="n">Prendas/caja</th><th className="n">Neto kg</th><th className="n">Bruto kg</th><th>Medidas cm</th><th /></tr></thead>
        <tbody>{cajas.map((x, i) => (
          <tr key={i}>
            <td><input style={{ width: 70 }} type="number" min="1" value={x.desde} onChange={(e) => caja(i, 'desde', e.target.value)} /></td>
            <td><input style={{ width: 70 }} type="number" min="1" value={x.hasta} onChange={(e) => caja(i, 'hasta', e.target.value)} /></td>
            <td><select value={`${x.estilo}|${x.color}|${x.talla}`} onChange={(e) => { const [estilo, color, talla] = e.target.value.split('|'); setCajas(cajas.map((y, j) => (j === i ? { ...y, estilo, color, talla } : y))) }}>
              {combos.map((c) => <option key={c} value={c}>{c.replaceAll('|', ' · ')}</option>)}</select></td>
            <td className="n"><input style={{ width: 70 }} type="number" min="1" value={x.prendas_caja} onChange={(e) => caja(i, 'prendas_caja', e.target.value)} /></td>
            <td className="n"><input style={{ width: 80 }} type="number" step="0.001" value={x.peso_neto} onChange={(e) => caja(i, 'peso_neto', e.target.value)} /></td>
            <td className="n"><input style={{ width: 80 }} type="number" step="0.001" value={x.peso_bruto} onChange={(e) => caja(i, 'peso_bruto', e.target.value)} /></td>
            <td>{['largo', 'ancho', 'alto'].map((k) => <input key={k} style={{ width: 54 }} type="number" step="0.1" value={x[k]} onChange={(e) => caja(i, k, e.target.value)} />)}</td>
            <td>{cajas.length > 1 && <button className="secundario" onClick={() => setCajas(cajas.filter((_, j) => j !== i))}>Quitar</button>}</td>
          </tr>))}</tbody>
      </table></div>
      <div className="fila">
        <button className="secundario" onClick={() => { const u = cajas.at(-1); setCajas([...cajas, { ...u, desde: String(Number(u.hasta) + 1), hasta: '' }]) }}>Agregar rango de cajas</button>
        <span>{prendas.toLocaleString('es-PE')} prendas</span>
        <button onClick={guardar}>Registrar embarque</button><button className="secundario" onClick={alCancelar}>Cancelar</button>
      </div>
    </div>
  )
}

function VerEmbarque({ id, alCambiar }) {
  const d = useDatos(`/comercial/embarques/${id}`, null, [id])
  const [dam, setDam] = useState({ dam: '', numeracion: hoyLocal(), embarque: hoyLocal() })
  const [err, setErr] = useState(null)
  const e = d.datos
  if (!e) return <Error error={d.error} />
  const accion = async (ruta, metodo, cuerpo) => { setErr(null); try { await api(`/comercial/embarques/${id}/${ruta}`, { metodo, cuerpo }); d.cargar(); alCambiar() } catch (ex) { setErr(ex) } }
  const t = e.totales
  return (
    <div className="tarjeta">
      <h3>{e.registro} · {e.fecha} · {e.puerto} → {e.destino} <span className={`etiqueta ${e.estado}`}>{EMB[e.estado]}</span></h3>
      <Error error={err} />
      <div className="grilla">
        <Indicador valor={t.cajas.toLocaleString('es-PE')} rotulo="Cajas" /><Indicador valor={t.prendas.toLocaleString('es-PE')} rotulo="Prendas" />
        <Indicador valor={`${soles(t.peso_bruto)} kg`} rotulo={`Bruto · neto ${soles(t.peso_neto)} kg · ${t.volumen} m³`} />
        <Indicador valor={`${dinero(e.moneda, t.fob)}`} rotulo={t.flete !== '0.00' || t.seguro !== '0.00' ? `Valor FOB (${e.incoterm} ${soles(t.valor)} − flete − seguro)` : 'Valor FOB'} />
      </div>
      <Tabla filas={e.lineas} columnas={[{ campo: 'estilo', titulo: 'Estilo' }, { campo: 'color', titulo: 'Color' }, { campo: 'talla', titulo: 'Talla' },
        { campo: 'cajas', titulo: 'Cajas', num: true }, { campo: 'prendas', titulo: 'Prendas', num: true, ver: (x) => x.prendas.toLocaleString('es-PE') }, { campo: 'precio', titulo: 'Precio', num: true },
        { campo: 'valor', titulo: 'Valor', num: true, ver: (x) => soles(x.valor) }, { campo: 'fob', titulo: 'FOB', num: true, ver: (x) => soles(x.fob) }]} />
      <div className="fila">
        <button className="secundario" onClick={() => descargar(`/comercial/embarques/${id}/packing-list`)}>Packing list (PDF)</button>
        {e.estado !== 'anulado' && activo('ventas') && <button className="secundario" onClick={() => { window.location.hash = `/venta-nueva/${id}` }}>Factura de exportación</button>}
        {e.estado === 'preparado' && <button className="secundario" onClick={() => { const m = window.prompt('Motivo de la anulación'); if (m) accion('anulacion', 'POST', { motivo: m }) }}>Anular</button>}
      </div>
      {e.estado === 'preparado' ? <div className="fila">
        <label>DAM (118-2026-40-000000)<input maxLength="18" value={dam.dam} onChange={(x) => setDam({ ...dam, dam: x.target.value })} /></label>
        <label>Numeración<input type="date" value={dam.numeracion} onChange={(x) => setDam({ ...dam, numeracion: x.target.value })} /></label>
        <label>Embarque<input type="date" value={dam.embarque} onChange={(x) => setDam({ ...dam, embarque: x.target.value })} /></label>
        <button disabled={!dam.dam} onClick={() => accion('dam', 'PUT', dam)}>Registrar DAM</button>
      </div> : e.dam && <p>DAM {e.dam} · numerada el {e.dam_numeracion} · embarcada el {e.dam_embarque}</p>}
    </div>
  )
}

function Detalle({ id, alCambiar }) {
  const d = useDatos(`/comercial/pedidos/${id}`, null, [id])
  const [modo, setModo] = useState(null)
  const [embarque, setEmbarque] = useState(null)
  const [err, setErr] = useState(null)
  const p = d.datos
  if (!p) return <Error error={d.error} />
  const accion = async (ruta, c) => {
    setErr(null)
    try { await api(`/comercial/pedidos/${id}/${ruta}`, { metodo: 'POST', cuerpo: c }); d.cargar(); alCambiar() } catch (ex) { setErr(ex) }
  }
  const aceptar = () => { const f = window.prompt('Fecha de aceptación del pedido (AAAA-MM-DD)', hoyLocal()); if (f) accion('aceptacion', { fecha: f }) }
  const anular = () => { const m = window.prompt('Motivo de la anulación'); if (m) accion('anulacion', { motivo: m }) }
  if (modo === 'embarcar') return <NuevoEmbarque p={p} alCancelar={() => setModo(null)} alGuardar={() => { setModo(null); d.cargar(); alCambiar() }} />
  if (modo === 'producir') return <EnviarProduccion p={p} alCancelar={() => setModo(null)} alGuardar={() => { setModo(null); d.cargar(); alCambiar() }} />
  if (modo === 'revisar') {
    const inicial = { ...p, puerto: p.puerto || '', condiciones: p.condiciones || '', motivo: '',
      lineas: p.lineas.map(({ estilo, descripcion, color, talla, cantidad, precio }) => ({ estilo, descripcion, color, talla, cantidad, precio })) }
    return <Formulario inicial={inicial} revision={id} alCancelar={() => setModo(null)} alGuardar={() => { setModo(null); d.cargar(); alCambiar() }} />
  }
  return (
    <div className="tarjeta">
      <h3>{p.registro} · PO {p.po_numero} · {p.cliente} <Estado valor={p.estado} /></h3>
      <Error error={err} />
      <div className="grilla">
        <Indicador valor={dinero(p.moneda, p.valor)} rotulo={`Valor ${p.incoterm}${p.puerto ? ` ${p.puerto}` : ''}`} />
        <Indicador valor={p.prendas.toLocaleString('es-PE')} rotulo="Prendas" />
        <Indicador valor={p.embarque} rotulo="Embarque pactado" />
        <Indicador valor={p.revision} rotulo={p.aceptado ? `Revisiones · aceptado ${p.aceptado}` : 'Revisiones'} />
      </div>
      {p.condiciones && <p><b>Condiciones:</b> {p.condiciones}</p>}
      {p.motivo_anulacion && <div className="error">Anulado: {p.motivo_anulacion}</div>}
      <div className="fila">
        {p.estado === 'negociacion' && <><button onClick={() => setModo('revisar')}>Revisar (negociación)</button><button onClick={aceptar}>Aceptar pedido</button></>}
        {p.estado === 'aceptado' && <button onClick={() => setModo('producir')}>Enviar a producción</button>}
        {['aceptado', 'en_produccion', 'embarcado_parcial'].includes(p.estado) && <button className="secundario" onClick={() => setModo('embarcar')}>Nuevo embarque</button>}
        {['negociacion', 'aceptado'].includes(p.estado) && <button className="secundario" onClick={anular}>Anular</button>}
      </div>
      <Tabla filas={p.lineas} columnas={[{ campo: 'linea', titulo: '#' }, { campo: 'estilo', titulo: 'Estilo' }, { campo: 'descripcion', titulo: 'Descripción' },
        { campo: 'color', titulo: 'Color' }, { campo: 'talla', titulo: 'Talla' }, { campo: 'cantidad', titulo: 'Cantidad', num: true, ver: (x) => x.cantidad.toLocaleString('es-PE') },
        { campo: 'precio', titulo: 'Precio', num: true }, { campo: 'importe', titulo: 'Importe', num: true, ver: (x) => soles(x.importe) }]} />
      {p.produccion.length > 0 && <>
        <h3>Producción del pedido</h3>
        <Tabla filas={p.produccion} columnas={[{ campo: 'estilo', titulo: 'Estilo', ver: (x) => <b>{x.estilo}</b> }, { campo: 'destino', titulo: 'Destino', ver: (x) => DESTINO[x.destino] },
          { campo: 'taller', titulo: 'Taller', ver: (x) => (x.taller ? `${x.taller} · ${x.servicio} · S/ ${x.precio}` : '') }, { campo: 'solicitado', titulo: 'Solicitado' },
          { campo: 'entrega', titulo: 'Entrega' }, { campo: 'orden', titulo: 'Orden del taller' },
          { campo: 'prendas', titulo: 'Avance', num: true, ver: (x) => `${x.despachadas.toLocaleString('es-PE')} de ${x.prendas.toLocaleString('es-PE')}` },
          { campo: 'estado', titulo: 'Estado', ver: (x) => <span className={`etiqueta ${x.estado}`}>{PROD[x.estado]}</span> }]} />
      </>}
      {p.embarques.length > 0 && <>
        <h3>Embarques</h3>
        <Tabla filas={p.embarques} alClic={(x) => setEmbarque(x.id)} columnas={[{ campo: 'registro', titulo: 'Embarque' }, { campo: 'fecha', titulo: 'Fecha' },
          { campo: 'dam', titulo: 'DAM', ver: (x) => x.dam || 'Por numerar' }, { campo: 'cajas', titulo: 'Cajas', num: true },
          { campo: 'prendas', titulo: 'Prendas', num: true, ver: (x) => x.prendas.toLocaleString('es-PE') },
          { campo: 'estado', titulo: 'Estado', ver: (x) => <span className={`etiqueta ${x.estado}`}>{EMB[x.estado]}</span> }]} />
        {embarque && <VerEmbarque id={embarque} alCambiar={() => { d.cargar(); alCambiar() }} />}
      </>}
      {p.revisiones.length > 0 && <>
        <h3>Historial de la negociación</h3>
        <Tabla filas={p.revisiones} columnas={[{ campo: 'revision', titulo: 'Revisión' }, { campo: 'registrado', titulo: 'Fecha', ver: (x) => x.registrado.slice(0, 16) },
          { campo: 'usuario', titulo: 'Usuario' }, { campo: 'motivo', titulo: 'Motivo' },
          { campo: 'anterior', titulo: 'Antes del cambio', ver: (x) => `${x.anterior.incoterm} · embarque ${x.anterior.embarque} · ${x.anterior.lineas.reduce((s, l) => s + l.cantidad, 0).toLocaleString('es-PE')} prendas · ${dinero(x.anterior.moneda, x.anterior.lineas.reduce((s, l) => s + Math.round(l.cantidad * Number(l.precio) * 100) / 100, 0))}` }]} />
      </>}
    </div>
  )
}

export function Pedidos() {
  const [estado, setEstado] = useState('')
  const lista = useDatos('/comercial/pedidos', estado ? { estado } : null, [estado])
  const [sel, setSel] = useState(null)
  const [nuevo, setNuevo] = useState(false)
  const filas = lista.datos || []
  const vivos = filas.filter((x) => !['anulado', 'cerrado'].includes(x.estado))
  return (
    <>
      <Encabezado titulo="Pedidos de clientes" descripcion="La orden de compra (PO) del cliente con su Incoterm, puerto, moneda y fecha de embarque pactada. Mientras está en negociación cada cambio de precio, cantidad, fecha o condición queda como revisión con lo que había antes y su motivo; al aceptarse queda fijo y pasa a producción en planta o en un taller tercero." >
        <button onClick={() => { setNuevo(true); setSel(null) }}>Nuevo pedido</button>
      </Encabezado>
      <Error error={lista.error} />
      <div className="grilla">
        <Indicador valor={vivos.filter((x) => x.estado === 'negociacion').length} rotulo="En negociación" />
        <Indicador valor={vivos.filter((x) => x.estado !== 'negociacion').length} rotulo="Aceptados en curso" />
        <Indicador valor={vivos.reduce((s, x) => s + x.prendas, 0).toLocaleString('es-PE')} rotulo="Prendas por atender" />
      </div>
      {nuevo && <Formulario inicial={VACIO} alCancelar={() => setNuevo(false)} alGuardar={(r) => { setNuevo(false); lista.cargar(); setSel(r.id) }} />}
      {sel && <Detalle id={sel} alCambiar={lista.cargar} />}
      <div className="fila"><label style={{ maxWidth: 260 }}>Estado<select value={estado} onChange={(e) => setEstado(e.target.value)}>
        <option value="">Todos</option>{ESTADOS.map((x) => <option key={x} value={x}>{NOMBRE[x]}</option>)}</select></label></div>
      <Tabla filas={lista.datos} alClic={(x) => { setSel(x.id); setNuevo(false) }} columnas={[{ campo: 'registro', titulo: 'Registro' }, { campo: 'cliente', titulo: 'Cliente' },
        { campo: 'po_numero', titulo: 'PO' }, { campo: 'po_fecha', titulo: 'Fecha PO' }, { campo: 'incoterm', titulo: 'Incoterm' }, { campo: 'embarque', titulo: 'Embarque' },
        { campo: 'prendas', titulo: 'Prendas', num: true, ver: (x) => x.prendas.toLocaleString('es-PE') }, { campo: 'valor', titulo: 'Valor', num: true, ver: (x) => dinero(x.moneda, x.valor) },
        { campo: 'revision', titulo: 'Rev.', num: true }, { campo: 'estado', titulo: 'Estado', ver: (x) => <Estado valor={x.estado} /> }]} />
    </>
  )
}

// D-156 (P-85): lo que cada cliente acepta recibir de más sobre lo pedido por estilo, color y talla (hasta 5 %)
export function ToleranciasEmbarque() {
  const d = useDatos('/comercial/tolerancias', null, [])
  const [filas, setFilas] = useState(null)
  const [err, setErr] = useState(null)
  const lista = filas || d.datos || []
  const cambiar = (i, k, v) => setFilas(lista.map((x, j) => (j === i ? { ...x, [k]: v } : x)))
  const guardar = async () => {
    setErr(null)
    try { await api('/comercial/tolerancias', { metodo: 'PUT', cuerpo: { clientes: lista.map((x) => ({ ruc: x.ruc, porcentaje: String(x.porcentaje) })) } }); setFilas(null); d.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Tolerancia de embarque por cliente" descripcion="Lo que cada cliente acepta recibir de más sobre lo pedido por estilo, color y talla, según su acuerdo (por ejemplo 3 % o 5 %; como máximo 5 %). Sin acuerdo, no se embarca más de lo pedido." />
      <Error error={err || d.error} />
      <div className="tabla"><table>
        <thead><tr><th>RUC del cliente</th><th>Cliente</th><th className="n">Tolerancia %</th><th /></tr></thead>
        <tbody>{lista.map((x, i) => (
          <tr key={i}>
            <td><input maxLength="11" value={x.ruc} onChange={(e) => cambiar(i, 'ruc', e.target.value)} /></td>
            <td>{x.cliente || ''}</td>
            <td className="n"><input style={{ width: 80 }} type="number" step="0.01" min="0.01" max="5" value={x.porcentaje} onChange={(e) => cambiar(i, 'porcentaje', e.target.value)} /></td>
            <td><button className="secundario" onClick={() => setFilas(lista.filter((_, j) => j !== i))}>Quitar</button></td>
          </tr>))}</tbody>
      </table></div>
      <div className="fila">
        <button className="secundario" onClick={() => setFilas([...lista, { ruc: '', porcentaje: '3' }])}>Agregar cliente</button>
        <button disabled={!filas} onClick={guardar}>Guardar tolerancias</button>
      </div>
    </>
  )
}

// D-160: tablero comercial
export function TableroComercial() {
  const hoy = hoyLocal()
  const [rango, setRango] = useState({ desde: `${hoy.slice(0, 7)}-01`, hasta: hoy })
  const d = useDatos('/comercial/tablero', rango, [rango.desde, rango.hasta])
  const x = d.datos
  const monto = (m, v) => `${m} ${Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2 })}`
  const ESTADO_PED = { aceptado: 'Aceptado', en_produccion: 'En producción', embarcado_parcial: 'Embarcado en parte', embarcado: 'Embarcado', preparado: 'Preparado' }
  return (
    <>
      <Encabezado titulo="Tablero comercial" descripcion="Pedidos vigentes con su avance de embarque y atraso contra la fecha pactada, y embarques del rango con su valor FOB y su DAM." />
      <div className="fila">
        <label>Desde<input type="date" value={rango.desde} onChange={(e) => setRango({ ...rango, desde: e.target.value })} /></label>
        <label>Hasta<input type="date" value={rango.hasta} onChange={(e) => setRango({ ...rango, hasta: e.target.value })} /></label>
      </div>
      <Error error={d.error} />
      {x && <>
        <div className="grilla">
          <Indicador valor={x.resumen.pedidos_vigentes} rotulo="Pedidos vigentes" />
          <Indicador valor={x.resumen.atrasados} rotulo="Con la fecha de embarque vencida" />
          <Indicador valor={x.resumen.prendas_por_embarcar.toLocaleString('es-PE')} rotulo="Prendas por embarcar" />
          <Indicador valor={Object.entries(x.resumen.fob_embarcado).map(([m, v]) => monto(m, v)).join(' · ') || '—'} rotulo={`FOB embarcado (${x.resumen.embarques} embarques)`} />
          <Indicador valor={x.resumen.dam.por_rectificar} rotulo={x.resumen.dam.vencidas ? `DAM por rectificar (${x.resumen.dam.vencidas} vencidas)` : 'DAM por rectificar'} />
        </div>
        <h3>Pedidos vigentes</h3>
        <Tabla filas={x.pedidos} columnas={[{ campo: 'registro', titulo: 'Pedido' }, { campo: 'cliente', titulo: 'Cliente' }, { campo: 'po_numero', titulo: 'PO' },
          { campo: 'embarque', titulo: 'Embarque pactado' }, { campo: 'estado', titulo: 'Estado', ver: (p) => ESTADO_PED[p.estado] },
          { campo: 'prendas', titulo: 'Prendas', num: true, ver: (p) => p.prendas.toLocaleString('es-PE') }, { campo: 'embarcadas', titulo: 'Embarcadas', num: true, ver: (p) => p.embarcadas.toLocaleString('es-PE') },
          { campo: 'avance_pct', titulo: 'Avance', num: true, ver: (p) => `${p.avance_pct ?? 0} %` }, { campo: 'valor', titulo: 'Valor', num: true, ver: (p) => monto(p.moneda, p.valor) },
          { campo: 'dias_atraso', titulo: 'Atraso', num: true, ver: (p) => (p.dias_atraso ? <b className="alerta">{p.dias_atraso} días</b> : '—') }]} />
        <h3>Embarques del rango</h3>
        <Tabla filas={x.embarques} columnas={[{ campo: 'registro', titulo: 'Embarque' }, { campo: 'pedido', titulo: 'Pedido' }, { campo: 'cliente', titulo: 'Cliente' },
          { campo: 'fecha', titulo: 'Fecha' }, { campo: 'dam', titulo: 'DAM', ver: (e) => e.dam || 'Sin DAM' }, { campo: 'estado', titulo: 'Estado', ver: (e) => ESTADO_PED[e.estado] },
          { campo: 'prendas', titulo: 'Prendas', num: true, ver: (e) => e.prendas.toLocaleString('es-PE') }, { campo: 'fob', titulo: 'FOB', num: true, ver: (e) => monto(e.moneda, e.fob) }]} />
      </>}
    </>
  )
}

// D-201: notas de crédito y débito de exportación que cambian el valor de la DAM; Exportaciones registra la solicitud y la rectificación
const ESTADO_RECT = { pendiente: 'Pendiente', solicitada: 'Solicitada al agente', rectificada: 'Rectificada' }
export function RectificacionesDam() {
  const [estado, setEstado] = useState('abiertas')
  const d = useDatos('/comercial/rectificaciones-dam', { estado }, [estado])
  const [abierta, setAbierta] = useState(null)
  const [f, setF] = useState({ fecha: hoyLocal(), expediente: '' })
  const [err, setErr] = useState(null)
  const x = d.datos
  const avanzar = async (n, siguiente) => {
    setErr(null)
    try {
      await api(`/comercial/rectificaciones-dam/${n.nota_id}`, { metodo: 'PUT', cuerpo: { estado: siguiente, fecha: f.fecha, ...(f.expediente ? { expediente: f.expediente } : {}) } })
      setAbierta(null); setF({ fecha: hoyLocal(), expediente: '' }); d.cargar()
    } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Rectificación de la DAM" descripcion="Cada nota de crédito o débito sobre una factura de exportación cambia el valor declarado en la DAM del embarque. Exportaciones pide la rectificación al agente de aduana dentro del plazo interno y registra cuándo la pidió y cuándo Aduanas la aceptó." />
      <div className="fila">
        <label>Mostrar<select value={estado} onChange={(e) => setEstado(e.target.value)}>
          <option value="abiertas">Por rectificar</option><option value="pendiente">Pendientes</option><option value="solicitada">Solicitadas</option>
          <option value="rectificada">Rectificadas</option><option value="todas">Todas</option></select></label>
      </div>
      <Error error={err || d.error} />
      {x && <>
        <div className="grilla">
          <Indicador valor={x.resumen.pendientes} rotulo="Pendientes de pedir" />
          <Indicador valor={x.resumen.solicitadas} rotulo="Pedidas al agente" />
          <Indicador valor={x.resumen.vencidas} rotulo="Fuera del plazo interno" />
        </div>
        <Tabla filas={x.notas} columnas={[{ campo: 'comprobante', titulo: 'Nota', ver: (n) => `${n.tipo === '07' ? 'NC' : 'ND'} ${n.comprobante}` }, { campo: 'factura', titulo: 'Factura' },
          { campo: 'fecha', titulo: 'Emisión' }, { campo: 'importe', titulo: 'Importe', num: true, ver: (n) => dinero(n.moneda, n.importe) },
          { campo: 'embarque', titulo: 'Embarque' }, { campo: 'dam', titulo: 'DAM', ver: (n) => n.dam || 'Sin DAM: declarar el valor neto' },
          { campo: 'limite', titulo: 'Plazo', ver: (n) => (n.vencida ? <b className="alerta">{n.limite}</b> : n.limite) },
          { campo: 'estado', titulo: 'Estado', ver: (n) => ESTADO_RECT[n.estado] + (n.expediente ? ` · ${n.expediente}` : '') },
          { campo: 'nota_id', titulo: '', ver: (n) => (n.estado === 'rectificada' ? n.rectificada
            : abierta === n.nota_id ? <span className="fila">
              <input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} />
              <input placeholder="Expediente" maxLength="40" value={f.expediente} onChange={(e) => setF({ ...f, expediente: e.target.value })} />
              {n.estado === 'pendiente' && <button className="secundario" onClick={() => avanzar(n, 'solicitada')}>Solicitada</button>}
              <button onClick={() => avanzar(n, 'rectificada')}>Rectificada</button></span>
              : <button className="secundario" onClick={() => setAbierta(n.nota_id)}>Registrar avance</button>) }]} />
      </>}
    </>
  )
}
