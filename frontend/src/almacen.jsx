// Almacén (D-108): existencias valorizadas, kárdex valorizado (formato 13.1), inventario inicial, vale de salida a una orden o proyecto y
// transferencia entre almacenes (D-236).
import { useState } from 'react'
import { api, descargar, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const cant = (v) => (v === null || v === undefined ? '' : Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 }))
const alm = () => useDatos('/maestros/almacenes', null, []).datos || []

export function Existencias({ ir }) {
  const [almacen, setAlmacen] = useState('')
  const almacenes = alm()
  const { datos, error } = useDatos('/almacenes/existencias', { almacen }, [almacen])
  const total = (datos || []).reduce((s, x) => s + Number(x.costo_total), 0)
  return (
    <>
      <Encabezado titulo="Existencias" descripcion="Lo que hay en cada almacén, valorizado al costo promedio. Haga clic en un producto para ver su kárdex.">
        <button className="secundario" onClick={() => ir('inventario-inicial')}>Inventario inicial</button>
        <button onClick={() => ir('vale-salida')}>Vale de salida</button>
      </Encabezado>
      <div className="grilla"><Indicador valor={(datos || []).length} rotulo="Productos con saldo" /><Indicador valor={`S/ ${soles(total)}`} rotulo="Valor del inventario" /></div>
      <div className="filtros"><label>Almacén<select value={almacen} onChange={(e) => setAlmacen(e.target.value)}><option value="">Todos</option>
        {almacenes.map((a) => <option key={a.id} value={a.codigo}>{a.codigo} · {a.nombre}</option>)}</select></label></div>
      <Error error={error} />
      <Tabla filas={datos} alClic={(x) => ir(`kardex-valorizado/${x.item_id}~${x.almacen}`)} columnas={[
        { campo: 'almacen', titulo: 'Almacén' }, { campo: 'item', titulo: 'Código' }, { campo: 'descripcion', titulo: 'Producto' }, { campo: 'unidad', titulo: 'Unidad' },
        { campo: 'cantidad', titulo: 'Cantidad', num: true, ver: (x) => cant(x.cantidad) },
        { campo: 'costo_unitario', titulo: 'Costo promedio', num: true, ver: (x) => soles(x.costo_unitario) },
        { campo: 'costo_total', titulo: 'Valor', num: true, ver: (x) => soles(x.costo_total) }]}
        total={{ almacen: 'Total', costo_total: soles(total) }} />
    </>
  )
}

export function KardexValorizado({ id }) {
  const [item0, alm0] = (id || '').split('~')
  const items = (useDatos('/maestros/items', null, []).datos || [])
  const almacenes = alm()
  const hoy = hoyLocal()
  const [f, setF] = useState({ item_id: item0 || '', almacen: alm0 || '', desde: hoy.slice(0, 8) + '01', hasta: hoy })
  const listo = f.item_id && f.almacen
  const { datos, error } = useDatos(listo ? '/almacenes/kardex' : null, f, [f.item_id, f.almacen, f.desde, f.hasta])
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  return (
    <>
      <Encabezado titulo="Kárdex valorizado" descripcion="Entradas, salidas y saldo del producto en el almacén, al costo promedio (Registro de Inventario Permanente Valorizado, formato 13.1).">
        {listo && <><button className="secundario" onClick={() => descargar('/almacenes/kardex', { ...f, formato: 'xlsx' })}>Excel</button>
          <button className="secundario" onClick={() => descargar('/almacenes/kardex', { ...f, formato: 'pdf' })}>PDF</button></>}
      </Encabezado>
      <div className="filtros">
        <label style={{ flex: 2 }}>Producto<select value={f.item_id} onChange={set('item_id')}><option value="">— elegir —</option>
          {items.map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
        <label>Almacén<select value={f.almacen} onChange={set('almacen')}><option value="">— elegir —</option>
          {almacenes.map((a) => <option key={a.id} value={a.codigo}>{a.codigo}</option>)}</select></label>
        <label>Desde<input type="date" value={f.desde} onChange={set('desde')} /></label>
        <label>Hasta<input type="date" value={f.hasta} onChange={set('hasta')} /></label>
      </div>
      {!listo && <div className="vacio">Elija el producto y el almacén.</div>}
      <Error error={error} />
      {datos && (
        <>
          <div className="grilla">
            <Indicador valor={`${cant(datos.saldo_anterior.cantidad)} ${datos.unidad}`} rotulo={`Saldo al ${datos.desde} · S/ ${soles(datos.saldo_anterior.costo)}`} />
            <Indicador valor={`${cant(datos.saldo_final.cantidad)} ${datos.unidad}`} rotulo={`Saldo al ${datos.hasta} · S/ ${soles(datos.saldo_final.costo)}`} />
          </div>
          <Tabla filas={datos.movimientos} columnas={[
            { campo: 'fecha', titulo: 'Fecha' }, { campo: 'documento', titulo: 'Documento' }, { campo: 'operacion', titulo: 'Operación' },
            { campo: 'entrada_cantidad', titulo: 'Entra', num: true, ver: (x) => (Number(x.entrada_cantidad) ? cant(x.entrada_cantidad) : '') },
            { campo: 'entrada_costo', titulo: 'Costo entrada', num: true, ver: (x) => (Number(x.entrada_costo) ? soles(x.entrada_costo) : '') },
            { campo: 'salida_cantidad', titulo: 'Sale', num: true, ver: (x) => (Number(x.salida_cantidad) ? cant(x.salida_cantidad) : '') },
            { campo: 'salida_costo', titulo: 'Costo salida', num: true, ver: (x) => (Number(x.salida_costo) ? soles(x.salida_costo) : '') },
            { campo: 'saldo_cantidad', titulo: 'Saldo', num: true, ver: (x) => cant(x.saldo_cantidad) },
            { campo: 'costo_unitario', titulo: 'C. unitario', num: true, ver: (x) => soles(x.costo_unitario) },
            { campo: 'saldo_costo', titulo: 'Valor saldo', num: true, ver: (x) => soles(x.saldo_costo) }]} />
        </>
      )}
    </>
  )
}

function Movimiento({ titulo, descripcion, ruta, conObjeto, conCosto, conDestino, ir }) {
  const items = (useDatos('/maestros/items', null, []).datos || [])
  const almacenes = alm()
  const ordenes = useDatos(conObjeto ? '/costos/objetos' : null, { estado: 'abierto' }, []).datos || []
  const [f, setF] = useState({ fecha: hoyLocal(), almacen: '', destino: '', guia: '', objeto_id: '' })
  const [lineas, setLineas] = useState([{ item_id: '', cantidad: '', costo_total: '' }])
  const [err, setErr] = useState(null)
  const [hecho, setHecho] = useState(null)
  const setL = (i, k) => (e) => setLineas(lineas.map((l, j) => (j === i ? { ...l, [k]: e.target.value } : l)))
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const cuerpo = { fecha: f.fecha, ...(conDestino ? { origen: f.almacen, destino: f.destino, ...(f.guia ? { guia: f.guia.toUpperCase() } : {}) } : { almacen: f.almacen }),
      ...(conObjeto ? { objeto_id: f.objeto_id } : {}),
      lineas: lineas.map((l) => ({ item_id: l.item_id, cantidad: l.cantidad, ...(conCosto ? { costo_total: l.costo_total } : {}) })) }
    try { setHecho(await api(ruta, { metodo: 'POST', cuerpo })) } catch (ex) { setErr(ex) }
  }
  if (hecho) return (
    <div className="tarjeta exito">
      <h2>{titulo} registrado: {hecho.registro}</h2>
      {conDestino && <p>{hecho.origen} → {hecho.destino}{hecho.guia && ` · guía ${hecho.guia}`}: valor trasladado <b>S/ {soles(hecho.costo_total)}</b>, sin asiento (el inventario no cambia de valor).</p>}
      {!conDestino && hecho.costo_total !== undefined && <p>Costo cargado a {hecho.objeto}: <b>S/ {soles(hecho.costo_total)}</b>{hecho.asiento_id && ' · asiento generado'}</p>}
      {hecho.movimientos !== undefined && <p>{hecho.movimientos} productos ingresaron al kárdex.</p>}
      <div className="acciones"><button onClick={() => ir('existencias')}>Ver existencias</button>
        {hecho.asiento_id && <button className="secundario" onClick={() => ir(`asiento/${hecho.asiento_id}`)}>Ver asiento</button>}
        <button className="secundario" onClick={() => { setHecho(null); setLineas([{ item_id: '', cantidad: '', costo_total: '' }]) }}>Registrar otro</button></div>
    </div>
  )
  return (
    <form onSubmit={enviar}>
      <Encabezado titulo={titulo} descripcion={descripcion} />
      <Error error={err} />
      <div className="tarjeta">
        <div className="fila">
          <label>Fecha<input type="date" required value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
          <label>{conDestino ? 'Almacén de origen' : 'Almacén'}<select required value={f.almacen} onChange={(e) => setF({ ...f, almacen: e.target.value })}><option value="" disabled>— elegir —</option>
            {almacenes.map((a) => <option key={a.id} value={a.codigo}>{a.codigo} · {a.nombre}</option>)}</select></label>
          {conDestino && <label>Almacén de destino<select required value={f.destino} onChange={(e) => setF({ ...f, destino: e.target.value })}><option value="" disabled>— elegir —</option>
            {almacenes.filter((a) => a.codigo !== f.almacen).map((a) => <option key={a.id} value={a.codigo}>{a.codigo} · {a.nombre}</option>)}</select></label>}
          {conDestino && <label>Guía de remisión (si sale del local)<input value={f.guia} placeholder="T001-123" onChange={(e) => setF({ ...f, guia: e.target.value })} /></label>}
          {conObjeto && <label style={{ flex: 1 }}>Orden o proyecto<select required value={f.objeto_id} onChange={(e) => setF({ ...f, objeto_id: e.target.value })}>
            <option value="" disabled>— elegir —</option>{ordenes.map((o) => <option key={o.id} value={o.id}>{o.codigo} · {o.nombre}</option>)}</select></label>}
        </div>
        <h3>Productos</h3>
        {lineas.map((l, i) => (
          <div className="fila" key={i}>
            <label style={{ flex: 2 }}>Producto<select required value={l.item_id} onChange={setL(i, 'item_id')}><option value="" disabled>— elegir —</option>
              {items.map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
            <label>Cantidad<input required value={l.cantidad} placeholder="0" onChange={setL(i, 'cantidad')} /></label>
            {conCosto && <label>Valor total S/<input required value={l.costo_total} placeholder="0.00" onChange={setL(i, 'costo_total')} /></label>}
            {lineas.length > 1 && <button type="button" className="peligro" onClick={() => setLineas(lineas.filter((_, j) => j !== i))}>Quitar</button>}
          </div>
        ))}
        <button type="button" className="secundario" onClick={() => setLineas([...lineas, { item_id: '', cantidad: '', costo_total: '' }])}>+ Agregar producto</button>
      </div>
      <div className="acciones pie"><button>Registrar</button><button type="button" className="secundario" onClick={() => ir('existencias')}>Cancelar</button></div>
    </form>
  )
}

export const InventarioInicial = ({ ir }) => <Movimiento ir={ir} titulo="Inventario inicial" ruta="/almacenes/saldo-inicial" conCosto
  descripcion="Cantidades y valores con que empieza el kárdex de cada almacén. No genera asiento: el saldo contable viene del asiento de apertura." />
export const TransferenciaAlmacen = ({ ir }) => <Movimiento ir={ir} titulo="Transferencia entre almacenes" ruta="/almacenes/transferencias" conDestino
  descripcion="Traslado de bienes de un almacén a otro: sale del origen al costo con que está valorizado y entra al destino al mismo costo. No genera asiento." />
export const ValeSalida = ({ ir }) => <Movimiento ir={ir} titulo="Vale de salida" ruta="/almacenes/salidas" conObjeto
  descripcion="Entrega de materiales a una orden o proyecto: descarga el almacén al costo promedio, carga el costo a la orden y genera el asiento de consumo." />

// D-197: toma de inventario físico. Se abre con el saldo del kárdex a la fecha, se registra lo contado y al cerrarlo la diferencia
// entra al kárdex como ajuste con su asiento (faltante a 659901, sobrante a 759902).
export function InventarioFisico() {
  const almacenes = alm()
  const items = useDatos('/maestros/items', null, []).datos || []
  const lista = useDatos('/almacenes/inventarios', null, [])
  const [nuevo, setNuevo] = useState({ almacen: '', fecha: hoyLocal() })
  const [v, setV] = useState(null)
  const [conteo, setConteo] = useState({})
  const [extra, setExtra] = useState({ item_id: '', contado: '', costo_unitario: '' })
  const [err, setErr] = useState(null)
  const abrir = async (id) => { setErr(null); try { const x = await api(`/almacenes/inventarios/${id}`); setV(x); setConteo({}) } catch (ex) { setErr(ex) } }
  const crear = async (e) => {
    e.preventDefault(); setErr(null)
    try { setV(await api('/almacenes/inventarios', { metodo: 'POST', cuerpo: nuevo })); setConteo({}); lista.cargar() } catch (ex) { setErr(ex) }
  }
  const guardar = async (lineas) => {
    setErr(null)
    try { setV(await api(`/almacenes/inventarios/${v.id}/conteo`, { metodo: 'PUT', cuerpo: { lineas } })); setConteo({}) } catch (ex) { setErr(ex) }
  }
  const cerrar = async () => {
    if (!window.confirm('¿Cerrar el inventario? Las diferencias entran al kárdex y se genera su asiento.')) return
    setErr(null)
    try { setV(await api(`/almacenes/inventarios/${v.id}/cierre`, { metodo: 'POST' })); lista.cargar() } catch (ex) { setErr(ex) }
  }
  const pendientes = Object.entries(conteo).filter(([, c]) => c !== '').map(([item_id, contado]) => ({ item_id, contado }))
  return (
    <>
      <Encabezado titulo="Inventario físico" descripcion="Toma de inventario por almacén: el sistema trae el saldo del kárdex a la fecha; se registra lo contado y al cerrar la diferencia se ajusta en el kárdex con su asiento." />
      <Error error={err} />
      <form className="fila" onSubmit={crear}>
        <label>Almacén<select required value={nuevo.almacen} onChange={(e) => setNuevo({ ...nuevo, almacen: e.target.value })}><option value="">— elegir —</option>
          {almacenes.map((a) => <option key={a.id} value={a.codigo}>{a.codigo} · {a.nombre}</option>)}</select></label>
        <label>Fecha del conteo<input type="date" required value={nuevo.fecha} onChange={(e) => setNuevo({ ...nuevo, fecha: e.target.value })} /></label>
        <button>Abrir inventario</button>
      </form>
      <Tabla filas={lista.datos} columnas={[{ campo: 'registro', titulo: 'Inventario' }, { campo: 'almacen', titulo: 'Almacén' }, { campo: 'fecha', titulo: 'Fecha' },
        { campo: 'estado', titulo: 'Estado' }, { campo: 'id', titulo: '', ver: (x) => <button className="secundario" onClick={() => abrir(x.id)}>Abrir</button> }]} />
      {v && <div className="tarjeta">
        <h3>{v.registro} · almacén {v.almacen} al {v.fecha} · {v.estado === 'conteo' ? 'en conteo' : 'cerrado'}</h3>
        <div className="grilla">
          <Indicador valor={`${v.resumen.items - v.resumen.por_contar} de ${v.resumen.items}`} rotulo="Ítems contados" />
          <Indicador valor={`S/ ${soles(v.resumen.faltante)}`} rotulo="Faltante" /><Indicador valor={`S/ ${soles(v.resumen.sobrante)}`} rotulo="Sobrante" />
          {v.asiento_id && <Indicador valor="Asiento generado" rotulo={v.asiento_id.slice(0, 8)} />}
        </div>
        <Tabla filas={v.lineas} columnas={[{ campo: 'item', titulo: 'Ítem' }, { campo: 'descripcion', titulo: 'Descripción' }, { campo: 'unidad', titulo: 'Unidad' },
          { campo: 'teorico', titulo: 'Kárdex', num: true, ver: (x) => Number(x.teorico).toLocaleString('es-PE') },
          { campo: 'contado', titulo: 'Contado', num: true, ver: (x) => (v.estado === 'conteo'
            ? <input style={{ width: 90 }} value={conteo[x.item_id] ?? (x.contado === null ? '' : Number(x.contado))} onChange={(e) => setConteo({ ...conteo, [x.item_id]: e.target.value })} />
            : Number(x.contado).toLocaleString('es-PE')) },
          { campo: 'diferencia', titulo: 'Diferencia', num: true, ver: (x) => (x.diferencia === null ? '' : Number(x.diferencia).toLocaleString('es-PE')) },
          { campo: 'valor_diferencia', titulo: 'Valor', num: true, ver: (x) => (x.valor_diferencia === null ? '' : soles(x.valor_diferencia)) }]} />
        {v.estado === 'conteo' && <>
          <div className="fila"><button disabled={!pendientes.length} onClick={() => guardar(pendientes)}>Guardar conteo</button>
            <button className="secundario" disabled={v.resumen.por_contar > 0} onClick={cerrar}>Cerrar inventario</button></div>
          <div className="fila">
            <label style={{ flex: 2 }}>Ítem encontrado sin saldo en el kárdex<select value={extra.item_id} onChange={(e) => setExtra({ ...extra, item_id: e.target.value })}><option value="">—</option>
              {items.filter((i) => !v.lineas.some((x) => x.item_id === i.id)).map((i) => <option key={i.id} value={i.id}>{i.codigo} · {i.descripcion}</option>)}</select></label>
            <label>Contado<input value={extra.contado} onChange={(e) => setExtra({ ...extra, contado: e.target.value })} /></label>
            <label>Costo unitario<input value={extra.costo_unitario} onChange={(e) => setExtra({ ...extra, costo_unitario: e.target.value })} /></label>
            <button className="secundario" disabled={!extra.item_id || !extra.contado} onClick={() => { guardar([extra]); setExtra({ item_id: '', contado: '', costo_unitario: '' }) }}>Agregar</button>
          </div></>}
      </div>}
    </>
  )
}
