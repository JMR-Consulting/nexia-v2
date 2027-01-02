// Compras (D-103, D-234): lista por periodo, registro de comprobantes recibidos y confirmación de borradores; con el módulo completo se registran como operación.
import { useState } from 'react'
import { activo, api, hoyLocal, periodoActual, soles } from './api.js'
import { Encabezado, Error, Tabla, useDatos } from './comunes.jsx'

const hoy = hoyLocal
const lineaVacia = { item_id: '', cantidad: '1', afectacion: '10', base: '', centro_costo: '', almacen: '', objeto_id: '', orden_linea: '' }

export function Compras({ ir }) {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error, cargar } = useDatos('/compras', { periodo }, [periodo])
  const [msg, setMsg] = useState(null)
  const confirmar = async (c) => {
    setMsg(null)
    try { await api(`/compras/${c.id}/confirmar`, { metodo: 'POST' }); cargar() } catch (ex) { setMsg(ex) }
  }
  return (
    <>
      <h2>Compras</h2>
      <p className="nota">Registro de comprobantes recibidos con su asiento automático. El IGV, la detracción y la retención de cuarta categoría se calculan con las tasas vigentes.</p>
      <div className="fila"><label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <button onClick={() => ir('compra-nueva')}>Registrar compra</button></div>
      <Error error={error || msg} />
      <Tabla filas={datos} columnas={[
        { campo: 'fecha_emision', titulo: 'Emisión' }, { campo: 'tipo_nombre', titulo: 'Tipo' },
        { campo: 'comprobante', titulo: 'Comprobante', ver: (c) => `${c.serie}-${c.numero}` },
        { campo: 'proveedor', titulo: 'Proveedor', ver: (c) => `${c.proveedor_nombre} (${c.proveedor_documento})` },
        { campo: 'total', titulo: 'Total', num: true, ver: (c) => `${c.moneda === 'USD' ? 'US$ ' : ''}${soles(c.total)}` },
        { campo: 'detraccion_importe', titulo: 'Detracción', num: true, ver: (c) => (c.detraccion_importe ? soles(c.detraccion_importe) : '') },
        { campo: 'estado', titulo: 'Estado', ver: (c) => (c.estado === 'borrador'
          ? <button className="secundario" onClick={() => confirmar(c)}>Confirmar</button> : <>{c.estado} · {c.registro}</>) }]} />
    </>
  )
}

export function CompraNueva({ ir, orden }) {
  const cat = useDatos('/compras/catalogos', null, []).datos
  const terceros = (useDatos('/terceros', { limite: 200 }, []).datos || []).filter((t) => t.es_proveedor)
  const items = useDatos('/maestros/items', null, []).datos || []
  const centros = useDatos('/maestros/centros_costo', null, []).datos || []
  const almacenes = useDatos('/maestros/almacenes', null, []).datos || []
  const ordenes = useDatos('/costos/objetos', { estado: 'abierto' }, []).datos || []
  const compras = useDatos('/compras', { periodo: periodoActual() }, []).datos || []
  const [f, setF] = useState({ tipo: '01', proveedor_id: '', serie: '', numero: '', fecha_emision: hoy(), fecha_vencimiento: '', moneda: 'PEN', tipo_cambio: '',
    detraccion_codigo: '', percepcion: '', suspension_cuarta: false, igv_tasa_especial: false, referencia_id: '', motivo: '', borrador: false })
  const [lineas, setLineas] = useState([{ ...lineaVacia }])
  const [err, setErr] = useState(null)
  const [hecha, setHecha] = useState(null)
  // D-235: factura contra la orden de compra: trae el proveedor, la moneda y lo que falta facturar de cada línea
  const oc = useDatos(orden ? `/compras/ordenes/${orden}` : null, null, [orden]).datos
  const [ocCargada, setOcCargada] = useState(false)
  if (oc && !ocCargada) {
    setOcCargada(true)
    setF((x) => ({ ...x, proveedor_id: oc.proveedor_id, moneda: oc.moneda }))
    setLineas(oc.lineas.filter((l) => Number(l.por_facturar) > 0).map((l) => ({ ...lineaVacia, item_id: l.item_id, cantidad: String(Number(l.por_facturar)), afectacion: l.afectacion,
      base: (Number(l.por_facturar) * Number(l.precio)).toFixed(2), centro_costo: l.centro_costo || '', orden_linea: String(l.linea) })))
  }
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const setLinea = (i, k) => (e) => setLineas(lineas.map((l, j) => (j === i ? { ...l, [k]: e.target.value } : l)))
  const nota = f.tipo === '07' || f.tipo === '08'
  const aviso = terceros.find((t) => t.id === f.proveedor_id)?.aviso_sunat
  const base = lineas.reduce((s, l) => s + (Number(l.base) || 0), 0)
  const tasas = useDatos(f.fecha_emision ? '/tasas-igv' : null, { fecha: f.fecha_emision }, [f.fecha_emision])
  const especial = ['01', '03'].includes(f.tipo) && f.igv_tasa_especial
  const pct = Number(especial ? tasas.datos?.especial?.total ?? 18 : 18)
  const igv = f.tipo === '02' ? 0 : lineas.reduce((s, l) => s + (l.afectacion === '10' ? Math.round((Number(l.base) || 0) * pct) / 100 : 0), 0)
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const limpio = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== '' && v !== null))
    const cuerpo = limpio({ ...f, percepcion: f.tipo === '01' ? f.percepcion : '', suspension_cuarta: f.tipo === '02' ? f.suspension_cuarta : '', igv_tasa_especial: especial ? true : '',
      referencia_id: nota ? f.referencia_id : '', motivo: nota ? f.motivo : '', tipo_cambio: f.moneda === 'USD' ? f.tipo_cambio : '' })
    cuerpo.lineas = lineas.map((l) => ({ ...limpio(l), ...(l.orden_linea ? { orden_linea: Number(l.orden_linea) } : {}) }))
    if (orden && lineas.some((l) => l.orden_linea)) cuerpo.orden_id = orden
    try { setHecha(await api('/compras', { metodo: 'POST', cuerpo })) } catch (ex) { setErr(ex) }
  }
  if (hecha) {
    return (
      <div className="tarjeta exito">
        <h2>Compra registrada: {hecha.serie}-{hecha.numero}</h2>
        {hecha.avisos.map((a) => <div key={a} className="aviso grave">{a}</div>)}
        <p>{hecha.tipo_nombre} de {hecha.proveedor_nombre} · total {soles(hecha.total)} · {hecha.estado}{hecha.registro ? ` · ${hecha.registro}` : ''}
          {hecha.detraccion_importe && <> · detracción {soles(hecha.detraccion_importe)}</>}{hecha.retencion_cuarta && <> · retención de cuarta {soles(hecha.retencion_cuarta)}</>}</p>
        <div className="fila">{hecha.asiento_id && <button onClick={() => ir(`asiento/${hecha.asiento_id}`)}>Ver asiento</button>}
          <button className="secundario" onClick={() => ir('compras')}>Volver a compras</button></div>
      </div>
    )
  }
  return (
    <form onSubmit={enviar}>
      <Encabezado titulo="Registrar compra" descripcion="Comprobante recibido del proveedor: el IGV, la detracción y las retenciones se calculan con las tasas vigentes y el asiento se genera al registrar." />
      <Error error={err} />
      {oc && <div className="aviso">Factura de la orden {oc.numero} de {oc.proveedor}: cada línea factura lo recibido (bienes) o lo pedido (servicios) que falta facturar. Los bienes ya entraron al almacén con la recepción.</div>}
      <div className="tarjeta">
      <h3 className="titulo-bloque">Comprobante</h3>
      <div className="fila">
        <label>Tipo<select value={f.tipo} onChange={set('tipo')}>{(cat?.tipos || []).map((t) => <option key={t.codigo} value={t.codigo}>{t.codigo} · {t.descripcion}</option>)}</select></label>
        <label style={{ flex: 1 }}>Proveedor<select required value={f.proveedor_id} onChange={set('proveedor_id')}><option value="" disabled>— elegir —</option>
          {terceros.map((t) => <option key={t.id} value={t.id}>{t.aviso_sunat ? '⚠ ' : ''}{t.nombre} ({t.numero_documento})</option>)}</select></label>
        <label>Serie<input required value={f.serie} placeholder="F001" pattern="[A-Z0-9]{1,4}" onChange={(e) => setF({ ...f, serie: e.target.value.toUpperCase() })} /></label>
        <label>Número<input required value={f.numero} pattern="[0-9]{1,10}" onChange={set('numero')} /></label>
      </div>
      {aviso && <div className="aviso grave">{aviso}</div>}
      <div className="fila">
        <label>Emisión<input type="date" required value={f.fecha_emision} onChange={set('fecha_emision')} /></label>
        <label>Vencimiento<input type="date" value={f.fecha_vencimiento} onChange={set('fecha_vencimiento')} /></label>
        <label>Moneda<select value={f.moneda} onChange={set('moneda')}><option value="PEN">Soles</option><option value="USD">Dólares</option></select></label>
        {f.moneda === 'USD' && <label>Tipo de cambio<input required value={f.tipo_cambio} placeholder="3.750" onChange={set('tipo_cambio')} /></label>}
        <label>Detracción<select value={f.detraccion_codigo} onChange={set('detraccion_codigo')}><option value="">—</option>
          {(cat?.detracciones || []).map((d) => <option key={d.codigo} value={d.codigo}>{d.codigo} · {d.descripcion} ({Number(d.tasa) * 100} %)</option>)}</select></label>
        {f.tipo === '01' && <label>Percepción<input value={f.percepcion} placeholder="0.00" onChange={set('percepcion')} /></label>}
        {f.tipo === '02' && <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={f.suspension_cuarta} onChange={set('suspension_cuarta')} />Constancia de suspensión de cuarta</label>}
        {['01', '03'].includes(f.tipo) && <label style={{ display: 'flex', gap: 6, alignItems: 'center' }} title="Ley 31556 y Ley 32219: el proveedor es MYPE de restaurante, hotel o alojamiento"><input type="checkbox" checked={f.igv_tasa_especial} onChange={set('igv_tasa_especial')} />Restaurante u hotel MYPE con tasa especial del IGV{especial && tasas.datos?.especial ? ` (${tasas.datos.especial.total} %)` : ''}</label>}
      </div>
      {nota && (
        <div className="fila">
          <label style={{ flex: 1 }}>Comprobante que modifica<select required value={f.referencia_id} onChange={set('referencia_id')}><option value="" disabled>— elegir —</option>
            {compras.filter((c) => c.proveedor_id === f.proveedor_id && ['01', '03'].includes(c.tipo) && c.estado === 'confirmado')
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
          <label style={{ flex: 3, minWidth: 240 }}>{l.orden_linea ? `Línea ${l.orden_linea} de ${oc?.numero}` : 'Producto o servicio'}<select required value={l.item_id} onChange={setLinea(i, 'item_id')}><option value="" disabled>— elegir —</option>
            {items.map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
          <label>Cantidad<input required value={l.cantidad} onChange={setLinea(i, 'cantidad')} /></label>
          <label>Afectación<select value={l.afectacion} onChange={setLinea(i, 'afectacion')}>{(cat?.afectaciones || []).map((a) => <option key={a.codigo} value={a.codigo}>{a.codigo} · {a.descripcion}</option>)}</select></label>
          <label>Valor de venta<input required value={l.base} placeholder="0.00" onChange={setLinea(i, 'base')} /></label>
          <label>Centro de costo<select value={l.centro_costo} onChange={setLinea(i, 'centro_costo')}><option value="">—</option>
            {centros.map((c) => <option key={c.id} value={c.codigo}>{c.codigo} · {c.nombre}</option>)}</select></label>
          {activo('almacenes') && !l.orden_linea && <label>Almacén<select value={l.almacen} onChange={setLinea(i, 'almacen')}><option value="">—</option>
            {almacenes.map((a) => <option key={a.id} value={a.codigo}>{a.codigo} · {a.nombre}</option>)}</select></label>}
          {ordenes.length > 0 && <label>Orden o proyecto<select value={l.objeto_id} onChange={setLinea(i, 'objeto_id')}><option value="">—</option>
            {ordenes.map((o) => <option key={o.id} value={o.id}>{o.codigo} · {o.nombre}</option>)}</select></label>}
          {lineas.length > 1 && <button type="button" className="secundario" onClick={() => setLineas(lineas.filter((_, j) => j !== i))}>Quitar</button>}
        </div>
      ))}
      <div className="fila"><button type="button" className="secundario" onClick={() => setLineas([...lineas, { ...lineaVacia }])}>+ Agregar línea</button></div>
      </div>
      <div className="totales"><span>Valor de venta <b>{soles(base.toFixed(2))}</b></span><span>IGV <b>{soles(igv.toFixed(2))}</b></span>
        <span className="total">Total <b>{soles((base + igv).toFixed(2))}</b></span></div>
      <div className="fila">
        <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={f.borrador} onChange={set('borrador')} />Guardar como borrador (sin asiento)</label>
        <button>Registrar</button><button type="button" className="secundario" onClick={() => ir('compras')}>Cancelar</button>
      </div>
    </form>
  )
}
