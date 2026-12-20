// Compras operativo (D-235): orden de compra, recepción de los bienes contra la orden y control de tres vías (pedido, recibido y facturado).
import { useState } from 'react'
import { api, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Etiqueta, Tabla, useDatos } from './comunes.jsx'

const cant = (v) => (v === null || v === undefined ? '—' : Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 }))
const lineaVacia = { item_id: '', cantidad: '', precio: '', afectacion: '10', centro_costo: '' }

export function OrdenesCompra({ ir }) {
  const [estado, setEstado] = useState('pendientes')
  const { datos, error, cargar } = useDatos('/compras/ordenes', { estado }, [estado])
  const [abierta, setAbierta] = useState(null)
  const [nueva, setNueva] = useState(false)
  return (
    <>
      <Encabezado titulo="Órdenes de compra" descripcion="Con el módulo completo de Compras: la orden fija proveedor, cantidades y precio; el almacén recibe contra la orden y la factura se registra contra lo recibido (control de tres vías).">
        <button onClick={() => { setNueva(!nueva); setAbierta(null) }}>{nueva ? 'Cerrar formulario' : 'Nueva orden'}</button>
      </Encabezado>
      {nueva && <OrdenNueva alEmitir={(o) => { setNueva(false); cargar(); setAbierta(o.id) }} />}
      <div className="fila"><label>Mostrar<select value={estado} onChange={(e) => setEstado(e.target.value)}>
        <option value="pendientes">Pendientes</option><option value="todas">Todas</option></select></label></div>
      <Error error={error} />
      <Tabla filas={datos} nombre="ordenes_compra" alClic={(o) => { setAbierta(o.id); setNueva(false) }} columnas={[
        { campo: 'numero', titulo: 'Orden' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'proveedor', titulo: 'Proveedor' },
        { campo: 'entrega', titulo: 'Entrega' }, { campo: 'almacen', titulo: 'Almacén' },
        { campo: 'valor', titulo: 'Valor', num: true, ver: (o) => `${o.moneda === 'USD' ? 'US$ ' : ''}${soles(o.valor)}` },
        { campo: 'recibido', titulo: 'Recibido', num: true, ver: (o) => soles(o.recibido) },
        { campo: 'estado', titulo: 'Estado', ver: (o) => <Etiqueta valor={o.estado} /> }]} />
      {abierta && <OrdenDetalle key={abierta} id={abierta} ir={ir} alCambiar={cargar} />}
    </>
  )
}

function OrdenNueva({ alEmitir }) {
  const terceros = (useDatos('/terceros', { limite: 200 }, []).datos || []).filter((t) => t.es_proveedor)
  const items = useDatos('/maestros/items', null, []).datos || []
  const centros = useDatos('/maestros/centros_costo', null, []).datos || []
  const almacenes = useDatos('/maestros/almacenes', null, []).datos || []
  const [f, setF] = useState({ proveedor_id: '', fecha: hoyLocal(), entrega: '', moneda: 'PEN', tipo_cambio: '', condicion_pago: '', almacen: '', observacion: '' })
  const [lineas, setLineas] = useState([{ ...lineaVacia }])
  const [err, setErr] = useState(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const setLinea = (i, k) => (e) => setLineas(lineas.map((l, j) => (j === i ? { ...l, [k]: e.target.value } : l)))
  const valor = lineas.reduce((s, l) => s + (Number(l.cantidad) || 0) * (Number(l.precio) || 0), 0)
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const limpio = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== '' && v !== null))
    const cuerpo = limpio({ ...f, tipo_cambio: f.moneda === 'USD' ? f.tipo_cambio : '' })
    cuerpo.lineas = lineas.map(limpio)
    try { alEmitir(await api('/compras/ordenes', { metodo: 'POST', cuerpo })) } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={enviar}>
      <h3 className="titulo-bloque">Nueva orden de compra</h3>
      <Error error={err} />
      <div className="fila">
        <label style={{ flex: 2 }}>Proveedor<select required value={f.proveedor_id} onChange={set('proveedor_id')}><option value="" disabled>— elegir —</option>
          {terceros.map((t) => <option key={t.id} value={t.id}>{t.nombre} ({t.numero_documento})</option>)}</select></label>
        <label>Fecha<input type="date" required value={f.fecha} onChange={set('fecha')} /></label>
        <label>Entrega<input type="date" value={f.entrega} onChange={set('entrega')} /></label>
        <label>Moneda<select value={f.moneda} onChange={set('moneda')}><option value="PEN">Soles</option><option value="USD">Dólares</option></select></label>
        {f.moneda === 'USD' && <label>Tipo de cambio<input required value={f.tipo_cambio} placeholder="3.750" onChange={set('tipo_cambio')} /></label>}
      </div>
      <div className="fila">
        <label>Almacén de recepción<select value={f.almacen} onChange={set('almacen')}><option value="">— solo servicios —</option>
          {almacenes.map((a) => <option key={a.id} value={a.codigo}>{a.codigo} · {a.nombre}</option>)}</select></label>
        <label style={{ flex: 1 }}>Condición de pago<input value={f.condicion_pago} placeholder="Crédito 30 días" maxLength={120} onChange={set('condicion_pago')} /></label>
        <label style={{ flex: 2 }}>Observación<input value={f.observacion} maxLength={500} onChange={set('observacion')} /></label>
      </div>
      {lineas.map((l, i) => (
        <div className="fila" key={i}>
          <label style={{ flex: 2 }}>Producto o servicio<select required value={l.item_id} onChange={setLinea(i, 'item_id')}><option value="" disabled>— elegir —</option>
            {items.map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
          <label>Cantidad<input required value={l.cantidad} onChange={setLinea(i, 'cantidad')} /></label>
          <label>Precio sin IGV<input required value={l.precio} placeholder="0.00" onChange={setLinea(i, 'precio')} /></label>
          <label>Afectación<select value={l.afectacion} onChange={setLinea(i, 'afectacion')}><option value="10">Gravado</option><option value="20">Exonerado</option><option value="30">Inafecto</option></select></label>
          <label>Centro de costo<select value={l.centro_costo} onChange={setLinea(i, 'centro_costo')}><option value="">—</option>
            {centros.map((c) => <option key={c.id} value={c.codigo}>{c.codigo} · {c.nombre}</option>)}</select></label>
          {lineas.length > 1 && <button type="button" className="secundario" onClick={() => setLineas(lineas.filter((_, j) => j !== i))}>Quitar</button>}
        </div>
      ))}
      <div className="fila"><button type="button" className="secundario" onClick={() => setLineas([...lineas, { ...lineaVacia }])}>+ Agregar línea</button>
        <span className="nota">Valor de la orden sin IGV: <b>{soles(valor.toFixed(2))}</b></span></div>
      <div className="fila"><button>Emitir orden de compra</button></div>
    </form>
  )
}

function OrdenDetalle({ id, ir, alCambiar }) {
  const { datos: o, error, cargar } = useDatos(`/compras/ordenes/${id}`, null, [id])
  const [rc, setRc] = useState(null)
  const [motivo, setMotivo] = useState('')
  const [err, setErr] = useState(null)
  const [hecho, setHecho] = useState(null)
  if (!o) return <Error error={error} />
  const bienes = o.lineas.filter((l) => l.afecta_almacen && Number(l.por_recibir) > 0)
  const recepcion = rc || { fecha: hoyLocal(), guia: '', tipo_cambio: '', cantidades: Object.fromEntries(bienes.map((l) => [l.linea, cant(l.por_recibir).replace(/,/g, '')])) }
  const abierta = ['emitida', 'en_curso'].includes(o.estado)
  const recibir = async (e) => {
    e.preventDefault(); setErr(null); setHecho(null)
    const lineas = Object.entries(recepcion.cantidades).filter(([, v]) => Number(v) > 0).map(([linea, cantidad]) => ({ linea: Number(linea), cantidad }))
    const cuerpo = { fecha: recepcion.fecha, guia: recepcion.guia, lineas, ...(o.moneda === 'USD' ? { tipo_cambio: recepcion.tipo_cambio } : {}) }
    try { const r = await api(`/compras/ordenes/${id}/recepciones`, { metodo: 'POST', cuerpo }); setHecho(r); setRc(null); cargar(); alCambiar() } catch (ex) { setErr(ex) }
  }
  const accion = async (ruta, cuerpo) => {
    setErr(null)
    try { await api(`/compras/ordenes/${id}/${ruta}`, { metodo: 'POST', cuerpo }); setMotivo(''); cargar(); alCambiar() } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3 className="titulo-bloque">{o.numero} · {o.proveedor} <Etiqueta valor={o.estado} /></h3>
      <p className="nota">Fecha {o.fecha}{o.entrega ? ` · entrega ${o.entrega}` : ''}{o.condicion_pago ? ` · ${o.condicion_pago}` : ''}{o.almacen ? ` · recibe ${o.almacen}` : ''}
        {o.observacion ? ` · ${o.observacion}` : ''}{o.cierre ? ` · cerrada el ${o.cierre}: ${o.motivo_cierre}` : ''}</p>
      <Error error={err} />
      <Tabla filas={o.lineas} nombre={`orden_${o.numero}`} columnas={[
        { campo: 'linea', titulo: '#' }, { campo: 'descripcion', titulo: 'Producto o servicio' },
        { campo: 'precio', titulo: 'Precio', num: true, ver: (l) => soles(l.precio) },
        { campo: 'cantidad', titulo: 'Pedido', num: true, ver: (l) => cant(l.cantidad) },
        { campo: 'recibido', titulo: 'Recibido', num: true, ver: (l) => (l.afecta_almacen ? cant(l.recibido) : 'servicio') },
        { campo: 'facturado', titulo: 'Facturado', num: true, ver: (l) => cant(l.facturado) },
        { campo: 'por_recibir', titulo: 'Por recibir', num: true, ver: (l) => cant(l.por_recibir) },
        { campo: 'por_facturar', titulo: 'Por facturar', num: true, ver: (l) => cant(l.por_facturar) }]} />
      {abierta && bienes.length > 0 && (
        <form onSubmit={recibir}>
          <h3 className="titulo-bloque">Recepción en el almacén</h3>
          <p className="nota">Entra al kárdex al precio de la orden y la deuda queda en la 421101 (facturas no emitidas) hasta que llegue la factura.</p>
          <div className="fila">
            <label>Fecha<input type="date" required value={recepcion.fecha} onChange={(e) => setRc({ ...recepcion, fecha: e.target.value })} /></label>
            <label>Guía del proveedor<input required value={recepcion.guia} placeholder="T001-501" pattern="[A-Z0-9]{1,4}-[0-9]{1,8}" onChange={(e) => setRc({ ...recepcion, guia: e.target.value.toUpperCase() })} /></label>
            {o.moneda === 'USD' && <label>Tipo de cambio<input required value={recepcion.tipo_cambio} placeholder="3.750" onChange={(e) => setRc({ ...recepcion, tipo_cambio: e.target.value })} /></label>}
          </div>
          {bienes.map((l) => (
            <div className="fila" key={l.linea}><span style={{ flex: 2 }}>{l.linea} · {l.descripcion} (por recibir {cant(l.por_recibir)})</span>
              <label>Cantidad recibida<input value={recepcion.cantidades[l.linea] ?? ''} onChange={(e) => setRc({ ...recepcion, cantidades: { ...recepcion.cantidades, [l.linea]: e.target.value } })} /></label></div>
          ))}
          <div className="fila"><button>Registrar recepción</button></div>
        </form>
      )}
      {hecho && <div className="aviso">Recepción {hecho.numero} registrada con la guía {hecho.guia}.{hecho.asiento_id && <> <button type="button" className="secundario" onClick={() => ir(`asiento/${hecho.asiento_id}`)}>Ver asiento</button></>}</div>}
      <h3 className="titulo-bloque">Recepciones</h3>
      <Tabla filas={o.recepciones} nombre="recepciones" columnas={[{ campo: 'numero', titulo: 'Recepción' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'guia', titulo: 'Guía' },
        { campo: 'valor', titulo: 'Valor', num: true, ver: (r) => soles(r.valor) }]} />
      <h3 className="titulo-bloque">Facturas</h3>
      <Tabla filas={o.facturas} nombre="facturas" columnas={[{ campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'fecha', titulo: 'Emisión' }, { campo: 'estado', titulo: 'Estado' },
        { campo: 'total', titulo: 'Total', num: true, ver: (f) => soles(f.total) }]} />
      <div className="fila">
        {o.lineas.some((l) => Number(l.por_facturar) > 0) && o.estado !== 'anulada' && <button type="button" onClick={() => ir(`compra-nueva/${id}`)}>Registrar factura de esta orden</button>}
        {abierta && <>
          <label style={{ flex: 1 }}>Motivo<input value={motivo} minLength={3} maxLength={250} placeholder="El proveedor no tiene más stock" onChange={(e) => setMotivo(e.target.value)} /></label>
          <button type="button" className="secundario" disabled={motivo.length < 3} onClick={() => accion('cierre', { fecha: hoyLocal(), motivo })}>Cerrar lo pendiente</button>
          {o.recepciones.length === 0 && o.facturas.length === 0 && <button type="button" className="secundario" disabled={motivo.length < 3} onClick={() => accion('anulacion', { motivo })}>Anular orden</button>}
        </>}
      </div>
    </div>
  )
}
