// Ventas con alcance registro (D-103, D-107): lista por periodo, registro de comprobantes emitidos y confirmación de borradores.
import { useState } from 'react'
import { activo, api, hoyLocal, periodoActual, soles } from './api.js'
import { Encabezado, Error, Tabla, useDatos } from './comunes.jsx'

const hoy = hoyLocal
const lineaVacia = { item_id: '', cantidad: '1', afectacion: '10', base: '', centro_costo: '', almacen: '' }

export function Ventas({ ir }) {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error, cargar } = useDatos('/ventas', { periodo }, [periodo])
  const [msg, setMsg] = useState(null)
  const confirmar = async (c) => {
    setMsg(null)
    try { await api(`/ventas/${c.id}/confirmar`, { metodo: 'POST' }); cargar() } catch (ex) { setMsg(ex) }
  }
  return (
    <>
      <h2>Ventas</h2>
      <p className="nota">Registro de comprobantes emitidos con su asiento automático (el ingreso va a la cuenta de venta del rubro). El IGV y la detracción se calculan con las tasas vigentes. La emisión electrónica llega con el proveedor de facturación.</p>
      <div className="fila"><label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <button onClick={() => ir('venta-nueva')}>Registrar venta</button></div>
      <Error error={error || msg} />
      <Tabla filas={datos} columnas={[
        { campo: 'fecha_emision', titulo: 'Emisión' }, { campo: 'tipo_nombre', titulo: 'Tipo' },
        { campo: 'comprobante', titulo: 'Comprobante', ver: (c) => `${c.serie}-${c.numero}` },
        { campo: 'cliente', titulo: 'Cliente', ver: (c) => `${c.cliente_nombre} (${c.cliente_documento})` },
        { campo: 'total', titulo: 'Total', num: true, ver: (c) => `${c.moneda === 'USD' ? 'US$ ' : ''}${soles(c.total)}` },
        { campo: 'detraccion_importe', titulo: 'Detracción', num: true, ver: (c) => (c.detraccion_importe ? soles(c.detraccion_importe) : '') },
        { campo: 'estado', titulo: 'Estado', ver: (c) => (c.estado === 'borrador'
          ? <button className="secundario" onClick={() => confirmar(c)}>Confirmar</button> : <>{c.estado} · {c.registro}</>) }]} />
    </>
  )
}

export function VentaNueva({ ir }) {
  const cat = useDatos('/ventas/catalogos', null, []).datos
  const terceros = (useDatos('/terceros', { limite: 200 }, []).datos || []).filter((t) => t.es_cliente)
  const items = useDatos('/maestros/items', null, []).datos || []
  const centros = useDatos('/maestros/centros_costo', null, []).datos || []
  const almacenes = useDatos('/maestros/almacenes', null, []).datos || []
  const ventas = useDatos('/ventas', { periodo: periodoActual() }, []).datos || []
  const [f, setF] = useState({ tipo: '01', cliente_id: '', serie: '', numero: '', fecha_emision: hoy(), fecha_vencimiento: '', moneda: 'PEN', tipo_cambio: '',
    detraccion_codigo: '', referencia_id: '', motivo: '', borrador: false })
  const [lineas, setLineas] = useState([{ ...lineaVacia }])
  const [err, setErr] = useState(null)
  const [hecha, setHecha] = useState(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const setLinea = (i, k) => (e) => setLineas(lineas.map((l, j) => (j === i ? { ...l, [k]: e.target.value } : l)))
  const nota = f.tipo === '07' || f.tipo === '08'
  const aviso = terceros.find((t) => t.id === f.cliente_id)?.aviso_sunat
  const base = lineas.reduce((s, l) => s + (Number(l.base) || 0), 0)
  const igv = lineas.reduce((s, l) => s + (l.afectacion === '10' ? Math.round((Number(l.base) || 0) * 18) / 100 : 0), 0)
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const limpio = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== '' && v !== null))
    const cuerpo = limpio({ ...f, detraccion_codigo: f.tipo === '01' ? f.detraccion_codigo : '', referencia_id: nota ? f.referencia_id : '', motivo: nota ? f.motivo : '', tipo_cambio: f.moneda === 'USD' ? f.tipo_cambio : '' })
    cuerpo.lineas = lineas.map(limpio)
    try { setHecha(await api('/ventas', { metodo: 'POST', cuerpo })) } catch (ex) { setErr(ex) }
  }
  if (hecha) {
    return (
      <div className="tarjeta exito">
        <h2>Venta registrada: {hecha.serie}-{hecha.numero}</h2>
        {hecha.avisos.map((a) => <div key={a} className="aviso grave">{a}</div>)}
        <p>{hecha.tipo_nombre} a {hecha.cliente_nombre} · total {soles(hecha.total)} · {hecha.estado}{hecha.registro ? ` · ${hecha.registro}` : ''}
          {hecha.detraccion_importe && <> · detracción {soles(hecha.detraccion_importe)}</>}</p>
        <div className="fila">{hecha.asiento_id && <button onClick={() => ir(`asiento/${hecha.asiento_id}`)}>Ver asiento</button>}
          <button className="secundario" onClick={() => ir('ventas')}>Volver a ventas</button></div>
      </div>
    )
  }
  return (
    <form onSubmit={enviar}>
      <Encabezado titulo="Registrar venta" descripcion="Comprobante emitido al cliente: el ingreso va a la cuenta de venta del rubro y, si el bien sale del almacén, se registra también su costo de ventas." />
      <Error error={err} />
      <div className="tarjeta">
      <h3 className="titulo-bloque">Comprobante</h3>
      <div className="fila">
        <label>Tipo<select value={f.tipo} onChange={set('tipo')}>{(cat?.tipos || []).map((t) => <option key={t.codigo} value={t.codigo}>{t.codigo} · {t.descripcion}</option>)}</select></label>
        <label style={{ flex: 1 }}>Cliente<select required value={f.cliente_id} onChange={set('cliente_id')}><option value="" disabled>— elegir —</option>
          {terceros.map((t) => <option key={t.id} value={t.id}>{t.aviso_sunat ? '⚠ ' : ''}{t.nombre} ({t.numero_documento})</option>)}</select></label>
        <label>Serie<input required value={f.serie} placeholder="F001" pattern="[A-Z0-9]{4}" onChange={(e) => setF({ ...f, serie: e.target.value.toUpperCase() })} /></label>
        <label>Número<input required value={f.numero} pattern="[0-9]{1,8}" onChange={set('numero')} /></label>
      </div>
      {aviso && <div className="aviso grave">{aviso}</div>}
      <div className="fila">
        <label>Emisión<input type="date" required value={f.fecha_emision} onChange={set('fecha_emision')} /></label>
        <label>Vencimiento<input type="date" value={f.fecha_vencimiento} onChange={set('fecha_vencimiento')} /></label>
        <label>Moneda<select value={f.moneda} onChange={set('moneda')}><option value="PEN">Soles</option><option value="USD">Dólares</option></select></label>
        {f.moneda === 'USD' && <label>Tipo de cambio<input required value={f.tipo_cambio} placeholder="3.750" onChange={set('tipo_cambio')} /></label>}
        {f.tipo === '01' && <label>Detracción<select value={f.detraccion_codigo} onChange={set('detraccion_codigo')}><option value="">—</option>
          {(cat?.detracciones || []).map((d) => <option key={d.codigo} value={d.codigo}>{d.codigo} · {d.descripcion} ({Number(d.tasa) * 100} %)</option>)}</select></label>}
      </div>
      {nota && (
        <div className="fila">
          <label style={{ flex: 1 }}>Comprobante que modifica<select required value={f.referencia_id} onChange={set('referencia_id')}><option value="" disabled>— elegir —</option>
            {ventas.filter((c) => c.cliente_id === f.cliente_id && ['01', '03'].includes(c.tipo) && c.estado === 'confirmado')
              .map((c) => <option key={c.id} value={c.id}>{c.serie}-{c.numero} · {soles(c.total)}</option>)}</select></label>
          <label style={{ flex: 1 }}>Motivo<select required value={f.motivo} onChange={set('motivo')}><option value="" disabled>— elegir —</option>
            {((f.tipo === '07' ? cat?.motivos_nota_credito : cat?.motivos_nota_debito) || []).map((m) => <option key={m.codigo} value={m.codigo}>{m.codigo} · {m.descripcion}</option>)}</select></label>
        </div>
      )}
      </div>
      <div className="tarjeta">
      <h3 className="titulo-bloque">Detalle</h3>
      {lineas.map((l, i) => (
        <div className="fila" key={i}>
          <label style={{ flex: 2 }}>Producto o servicio<select required value={l.item_id} onChange={setLinea(i, 'item_id')}><option value="" disabled>— elegir —</option>
            {items.map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
          <label>Cantidad<input required value={l.cantidad} onChange={setLinea(i, 'cantidad')} /></label>
          <label>Afectación<select value={l.afectacion} onChange={setLinea(i, 'afectacion')}>{(cat?.afectaciones || []).map((a) => <option key={a.codigo} value={a.codigo}>{a.codigo} · {a.descripcion}</option>)}</select></label>
          <label>Valor de venta<input required value={l.base} placeholder="0.00" onChange={setLinea(i, 'base')} /></label>
          <label>Centro de costo<select value={l.centro_costo} onChange={setLinea(i, 'centro_costo')}><option value="">—</option>
            {centros.map((c) => <option key={c.id} value={c.codigo}>{c.codigo} · {c.nombre}</option>)}</select></label>
          {activo('almacenes') && <label>Almacén<select value={l.almacen} onChange={setLinea(i, 'almacen')}><option value="">—</option>
            {almacenes.map((a) => <option key={a.id} value={a.codigo}>{a.codigo} · {a.nombre}</option>)}</select></label>}
          {lineas.length > 1 && <button type="button" className="secundario" onClick={() => setLineas(lineas.filter((_, j) => j !== i))}>Quitar</button>}
        </div>
      ))}
      <div className="fila"><button type="button" className="secundario" onClick={() => setLineas([...lineas, { ...lineaVacia }])}>+ Agregar línea</button></div>
      </div>
      <div className="totales"><span>Valor de venta <b>{soles(base.toFixed(2))}</b></span><span>IGV <b>{soles(igv.toFixed(2))}</b></span>
        <span className="total">Total <b>{soles((base + igv).toFixed(2))}</b></span></div>
      <div className="fila">
        <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={f.borrador} onChange={set('borrador')} />Guardar como borrador (sin asiento)</label>
        <button>Registrar</button><button type="button" className="secundario" onClick={() => ir('ventas')}>Cancelar</button>
      </div>
    </form>
  )
}
