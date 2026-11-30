// NEXIA Comercial y exportación, bloque C.1 (D-145): pedido u orden de compra del cliente y su negociación hasta la aceptación.
import { useState } from 'react'
import { api, hoyLocal, soles } from './api.js'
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

function Detalle({ id, alCambiar }) {
  const d = useDatos(`/comercial/pedidos/${id}`, null, [id])
  const [modo, setModo] = useState(null)
  const [err, setErr] = useState(null)
  const p = d.datos
  if (!p) return <Error error={d.error} />
  const accion = async (ruta, c) => {
    setErr(null)
    try { await api(`/comercial/pedidos/${id}/${ruta}`, { metodo: 'POST', cuerpo: c }); d.cargar(); alCambiar() } catch (ex) { setErr(ex) }
  }
  const aceptar = () => { const f = window.prompt('Fecha de aceptación del pedido (AAAA-MM-DD)', hoyLocal()); if (f) accion('aceptacion', { fecha: f }) }
  const anular = () => { const m = window.prompt('Motivo de la anulación'); if (m) accion('anulacion', { motivo: m }) }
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
        {['negociacion', 'aceptado'].includes(p.estado) && <button className="secundario" onClick={anular}>Anular</button>}
      </div>
      <Tabla filas={p.lineas} columnas={[{ campo: 'linea', titulo: '#' }, { campo: 'estilo', titulo: 'Estilo' }, { campo: 'descripcion', titulo: 'Descripción' },
        { campo: 'color', titulo: 'Color' }, { campo: 'talla', titulo: 'Talla' }, { campo: 'cantidad', titulo: 'Cantidad', num: true, ver: (x) => x.cantidad.toLocaleString('es-PE') },
        { campo: 'precio', titulo: 'Precio', num: true }, { campo: 'importe', titulo: 'Importe', num: true, ver: (x) => soles(x.importe) }]} />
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
