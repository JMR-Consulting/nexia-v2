// NEXIA Manufactura M.2b (D-163): parte diario de minutos por colaborador, control de producción por OP y liquidación de la OP con ingreso
// del producto terminado a la 21.
import { useState } from 'react'
import { api, hoyLocal } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const num = (v) => Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 })
const sol = (v) => Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const ESTADO = { abierta: 'Abierta', en_proceso: 'En proceso', liquidada: 'Liquidada' }

export function MinutosColaborador() {
  const etapas = useDatos('/manufactura/etapas', null, [])
  const ops = useDatos('/manufactura/ops', null, [])
  const [f, setF] = useState({ fecha: hoyLocal(), etapa: '' })
  const [lineas, setLineas] = useState([{ trabajador: '', linea: '', tipo: '', op_id: '', minutos: '' }])
  const [rango, setRango] = useState({ desde: hoyLocal().slice(0, 8) + '01', hasta: hoyLocal() })
  const d = useDatos('/manufactura/minutos', rango, [rango.desde, rango.hasta])
  const [err, setErr] = useState(null)
  const vigentes = (ops.datos || []).filter((o) => ['abierta', 'en_proceso'].includes(o.estado))
  const cambiar = (i, k, v) => setLineas(lineas.map((x, j) => (j === i ? { ...x, [k]: v } : x)))
  const registrar = async () => {
    setErr(null)
    try {
      await api('/manufactura/minutos', { metodo: 'POST', cuerpo: { fecha: f.fecha, etapa: f.etapa || etapas.datos[0].codigo, lineas: lineas.filter((x) => x.trabajador && x.minutos)
        .map((x) => ({ trabajador: x.trabajador, linea: x.linea || null, tipo: x.tipo || null, op_id: x.op_id || null, minutos: String(x.minutos) })) } })
      setLineas([{ trabajador: '', linea: '', tipo: '', op_id: '', minutos: '' }]); d.cargar()
    } catch (ex) { setErr(ex) }
  }
  const x = d.datos
  return (
    <>
      <Encabezado titulo="Minutos por colaborador" descripcion="Parte diario de cada etapa: minutos producidos por colaborador, por su código (el nombre está en Planillas), en su línea o módulo y, si se sabe, en su OP." />
      <div className="tarjeta">
        <h3>Parte del día</h3>
        <Error error={err} />
        <div className="fila">
          <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
          <label>Etapa<select value={f.etapa} onChange={(e) => setF({ ...f, etapa: e.target.value })}>{(etapas.datos || []).map((e) => <option key={e.codigo} value={e.codigo}>{e.nombre}</option>)}</select></label>
        </div>
        {lineas.map((l, i) => (
          <div className="fila" key={i}>
            <label>Código<input maxLength="15" style={{ width: 110 }} value={l.trabajador} onChange={(e) => cambiar(i, 'trabajador', e.target.value.toUpperCase())} /></label>
            <label>Línea o módulo<input maxLength="15" style={{ width: 110 }} value={l.linea} onChange={(e) => cambiar(i, 'linea', e.target.value.toUpperCase())} /></label>
            <label>Tipo<input maxLength="20" style={{ width: 110 }} value={l.tipo} onChange={(e) => cambiar(i, 'tipo', e.target.value)} /></label>
            <label style={{ flex: 2 }}>OP<select value={l.op_id} onChange={(e) => cambiar(i, 'op_id', e.target.value)}><option value="">Sin OP</option>
              {vigentes.map((o) => <option key={o.id} value={o.id}>{o.registro} · {o.producto}</option>)}</select></label>
            <label>Minutos<input type="number" step="0.1" style={{ width: 90 }} value={l.minutos} onChange={(e) => cambiar(i, 'minutos', e.target.value)} /></label>
            <button className="secundario" onClick={() => setLineas(lineas.filter((_, j) => j !== i))}>Quitar</button>
          </div>))}
        <div className="fila">
          <button className="secundario" onClick={() => setLineas([...lineas, { ...lineas[lineas.length - 1], trabajador: '', minutos: '' }])}>Agregar colaborador</button>
          <button disabled={!(etapas.datos || []).length || !lineas.some((x) => x.trabajador && x.minutos)} onClick={registrar}>Registrar parte</button>
        </div>
      </div>
      <div className="fila">
        <label>Desde<input type="date" value={rango.desde} onChange={(e) => setRango({ ...rango, desde: e.target.value })} /></label>
        <label>Hasta<input type="date" value={rango.hasta} onChange={(e) => setRango({ ...rango, hasta: e.target.value })} /></label>
      </div>
      <Error error={d.error} />
      {x && <>
        <div className="grilla"><Indicador valor={num(x.total)} rotulo="Minutos del rango" /><Indicador valor={x.por_trabajador.length} rotulo="Colaboradores" /></div>
        <h4>Por colaborador</h4>
        <Tabla filas={x.por_trabajador} columnas={[{ campo: 'trabajador', titulo: 'Código' }, { campo: 'dias', titulo: 'Días', num: true },
          { campo: 'minutos', titulo: 'Minutos', num: true, ver: (r) => num(r.minutos) }]} />
        <h4>Por OP y etapa</h4>
        <Tabla filas={x.por_op} columnas={[{ campo: 'op', titulo: 'OP' }, { campo: 'etapa', titulo: 'Etapa' }, { campo: 'minutos', titulo: 'Minutos', num: true, ver: (r) => num(r.minutos) }]} />
        <h4>Partes</h4>
        <Tabla filas={x.partes} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'etapa', titulo: 'Etapa' }, { campo: 'linea', titulo: 'Línea', ver: (r) => r.linea || '' },
          { campo: 'trabajador', titulo: 'Código' }, { campo: 'tipo', titulo: 'Tipo', ver: (r) => r.tipo || '' }, { campo: 'op', titulo: 'OP', ver: (r) => r.op || '' },
          { campo: 'minutos', titulo: 'Minutos', num: true, ver: (r) => num(r.minutos) }]} />
      </>}
    </>
  )
}

export function ControlProduccion() {
  const [liquidadas, setLiquidadas] = useState(false)
  const d = useDatos('/manufactura/control-produccion', liquidadas ? { liquidadas: true } : null, [liquidadas])
  return (
    <>
      <Encabezado titulo="Control de producción" descripcion="Por OP: lo que se pidió producir, lo que está en proceso en las etapas, lo terminado bueno, segundas y merma, lo que ya entró al almacén de producto terminado y lo que falta ingresar." />
      <div className="fila"><label className="casilla"><input type="checkbox" checked={liquidadas} onChange={(e) => setLiquidadas(e.target.checked)} /> Incluir OP liquidadas</label></div>
      <Error error={d.error} />
      <Tabla filas={d.datos} columnas={[{ campo: 'registro', titulo: 'OP' }, { campo: 'producto', titulo: 'Producto' }, { campo: 'pedido', titulo: 'Pedido', ver: (x) => x.pedido || '' },
        { campo: 'entrega', titulo: 'Entrega' }, { campo: 'estado', titulo: 'Estado', ver: (x) => ESTADO[x.estado] },
        ...['a_producir', 'en_proceso', 'terminadas', 'segundas', 'merma', 'ingresadas', 'por_ingresar', 'faltan'].map((k) => ({ campo: k, num: true, ver: (x) => num(x[k]),
          titulo: { a_producir: 'A producir', en_proceso: 'En proceso', terminadas: 'Terminadas', segundas: 'Segundas', merma: 'Merma', ingresadas: 'Ingresadas',
            por_ingresar: 'Por ingresar', faltan: 'Faltan' }[k] }))]} />
    </>
  )
}

export function LiquidacionOP({ op, alCambiar }) {
  const [f, setF] = useState({ fecha: hoyLocal(), almacen: 'PRINCIPAL', observacion: '', segunda: '', almacen_segundas: 'PRINCIPAL' })
  const [p, setP] = useState({ fecha: hoyLocal(), almacen: 'PRINCIPAL', cantidad: '' })
  const [parcial, setParcial] = useState(null)
  const [err, setErr] = useState(null)
  const items = useDatos(op.estado === 'en_proceso' ? '/maestros/items' : null, null, [op.estado])
  const d = useDatos(op.estado === 'liquidada' ? `/manufactura/ops/${op.id}/liquidacion` : null, null, [op.id, op.estado])
  const liquidar = async () => {
    setErr(null)
    try {
      await api(`/manufactura/ops/${op.id}/liquidacion`, { metodo: 'POST', cuerpo: { fecha: f.fecha, almacen: f.almacen || null, observacion: f.observacion || null,
        segundas: f.segunda ? { item_id: f.segunda, almacen: f.almacen_segundas } : null } })
      alCambiar()
    } catch (ex) { setErr(ex) }
  }
  const ingresar = async () => {
    setErr(null)
    try {
      setParcial(await api(`/manufactura/ops/${op.id}/ingresos`, { metodo: 'POST', cuerpo: { fecha: p.fecha, almacen: p.almacen, cantidad: p.cantidad } }))
      setP({ ...p, cantidad: '' })
    } catch (ex) { setErr(ex) }
  }
  if (op.estado === 'liquidada') {
    const x = d.datos
    if (!x) return <Error error={d.error} />
    return (
      <>
        <h4>Liquidación {x.registro} del {x.fecha}</h4>
        <div className="grilla">
          <Indicador valor={`${num(x.buenas)} ${x.unidad}`} rotulo={`Buenas (${num(x.segundas)} segundas, ${num(x.merma)} merma)`} />
          <Indicador valor={`S/ ${sol(x.costo.total)}`} rotulo="Costo real de la OP" />
          <Indicador valor={`S/ ${Number(x.costo_unitario).toLocaleString('es-PE', { minimumFractionDigits: 4 })}`} rotulo="Costo por unidad buena" />
          <Indicador valor={x.ingreso ? x.ingreso.almacen : 'Sin ingreso'} rotulo="Almacén de producto terminado" />
        </div>
        <Tabla filas={Object.entries(x.costo).map(([k, v]) => ({ k, v }))} columnas={[{ campo: 'k', titulo: 'Componente', ver: (r) => ({ material: 'Material', mano_obra: 'Mano de obra',
          servicio: 'Servicios', cif_variable: 'CIF variable', cif_fijo: 'CIF fijo', total: 'Total' }[r.k]) }, { campo: 'v', titulo: 'S/', num: true, ver: (r) => sol(r.v) }]} />
        <Tabla filas={[{ k: 'Entró por partes antes de liquidar', c: x.por_partes.cantidad, v: x.por_partes.costo },
          ...(x.ingreso ? [{ k: `Entró al liquidar (${x.ingreso.almacen}), con la diferencia de costo`, c: x.ingreso.cantidad, v: x.ingreso.costo }] : []),
          ...(x.ingreso_segundas ? [{ k: `Segundas ${x.ingreso_segundas.producto} (${x.ingreso_segundas.almacen}), a costo cero`, c: x.ingreso_segundas.cantidad, v: '0' }] : [])]}
          columnas={[{ campo: 'k', titulo: 'Ingreso a la 21' }, { campo: 'c', titulo: 'Cantidad', num: true, ver: (r) => num(r.c) }, { campo: 'v', titulo: 'S/', num: true, ver: (r) => sol(r.v) }]} />
      </>
    )
  }
  if (op.estado !== 'en_proceso') return null
  const segundas = (items.datos || []).filter((i) => i.tipo === 'prenda' || i.tipo === 'otro')
  return (
    <>
      <h4>Ingresar una parte a la 21</h4>
      <p>Para exportar una parte antes de terminar la OP. Entra al costo acumulado de la OP en proporción a las prendas programadas; lo último entra al liquidar con la diferencia de costo.</p>
      <div className="fila">
        <label>Fecha<input type="date" value={p.fecha} onChange={(e) => setP({ ...p, fecha: e.target.value })} /></label>
        <label>Almacén<input maxLength="20" style={{ width: 120 }} value={p.almacen} onChange={(e) => setP({ ...p, almacen: e.target.value.toUpperCase() })} /></label>
        <label>Cantidad<input inputMode="decimal" style={{ width: 110 }} value={p.cantidad} onChange={(e) => setP({ ...p, cantidad: e.target.value })} /></label>
        <button className="secundario" onClick={ingresar} disabled={!p.cantidad}>Ingresar parte</button>
      </div>
      {parcial && <p>{parcial.registro}: {num(parcial.cantidad)} a S/ {sol(parcial.costo)} (S/ {parcial.costo_unitario} c/u). Ingresado por partes: {num(parcial.ingresado.cantidad)} por S/ {sol(parcial.ingresado.costo)}.</p>}
      <h4>Liquidar la OP</h4>
      <p>Se liquida sin nada en proceso, sin órdenes de corte abiertas y con la mano de obra de sus meses valorizada al costo minuto. Costos cierra la OP con su costo real y la prenda buena que falta entra al almacén de producto terminado (21). Las segundas entran a su producto a costo cero.</p>
      <Error error={err} />
      <div className="fila">
        <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label>Almacén<input maxLength="20" style={{ width: 120 }} value={f.almacen} onChange={(e) => setF({ ...f, almacen: e.target.value.toUpperCase() })} /></label>
        <label>Segundas como<select value={f.segunda} onChange={(e) => setF({ ...f, segunda: e.target.value })}>
          <option value="">No ingresan</option>
          {segundas.map((i) => <option key={i.id} value={i.id}>{i.codigo} · {i.descripcion}</option>)}
        </select></label>
        {f.segunda && <label>Almacén de segundas<input maxLength="20" style={{ width: 120 }} value={f.almacen_segundas} onChange={(e) => setF({ ...f, almacen_segundas: e.target.value.toUpperCase() })} /></label>}
        <label style={{ flex: 2 }}>Observación<input maxLength="300" value={f.observacion} onChange={(e) => setF({ ...f, observacion: e.target.value })} /></label>
        <button onClick={liquidar}>Liquidar OP</button>
      </div>
    </>
  )
}

export function PedidosPorProducir() {
  const [pendientes, setPendientes] = useState(true)
  const d = useDatos('/manufactura/requerimientos', pendientes ? { pendientes: true } : null, [pendientes])
  const items = useDatos('/maestros/items', null, [])
  const [sel, setSel] = useState(null)
  const [f, setF] = useState({ fecha: hoyLocal(), item_id: '' })
  const [err, setErr] = useState(null)
  const productos = (items.datos || []).filter((i) => !['servicio', 'tela', 'hilo', 'avio'].includes(i.tipo))
  const abrir = async () => {
    setErr(null)
    try { await api(`/manufactura/requerimientos/${sel.id}/op`, { metodo: 'POST', cuerpo: f }); setSel(null); d.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Pedidos por producir" descripcion="Lo que Comercial mandó a producir, por estilo del pedido. Al abrir la OP, su cantidad, entrega y distribución por color y talla salen del pedido; Comercial ve la OP y las prendas empacadas listas para el embarque." />
      <div className="fila"><label className="casilla"><input type="checkbox" checked={pendientes} onChange={(e) => setPendientes(e.target.checked)} /> Solo sin OP</label></div>
      <Error error={d.error} />
      <Tabla filas={d.datos} alClic={(x) => !x.op && setSel(x)} columnas={[{ campo: 'pedido', titulo: 'Pedido' }, { campo: 'po', titulo: 'PO', ver: (x) => x.po || '' },
        { campo: 'cliente', titulo: 'Cliente' }, { campo: 'estilo', titulo: 'Estilo' }, { campo: 'descripcion', titulo: 'Descripción' },
        { campo: 'destino', titulo: 'Destino', ver: (x) => (x.destino === 'planta' ? 'Planta' : 'Taller') }, { campo: 'entrega', titulo: 'Entrega' },
        { campo: 'prendas', titulo: 'Prendas', num: true, ver: (x) => num(x.prendas) }, { campo: 'op', titulo: 'OP', ver: (x) => x.op || 'Abrir OP…' }]} />
      {sel && <div className="tarjeta">
        <h3>OP para {sel.estilo} del pedido {sel.pedido}</h3>
        <p>{num(sel.prendas)} prendas con entrega el {sel.entrega}: {sel.lineas.map((l) => `${l.color} ${l.talla} ${num(l.cantidad)}`).join(', ')}. Sin ruta, va por las etapas de la empresa en planta.</p>
        <Error error={err} />
        <div className="fila">
          <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
          <label style={{ flex: 2 }}>Producto<select value={f.item_id} onChange={(e) => setF({ ...f, item_id: e.target.value })}><option value="">Elija…</option>
            {productos.map((i) => <option key={i.id} value={i.id}>{i.codigo} · {i.descripcion}</option>)}</select></label>
          <button disabled={!f.item_id} onClick={abrir}>Abrir OP</button>
          <button className="secundario" onClick={() => setSel(null)}>Cancelar</button>
        </div>
      </div>}
    </>
  )
}

export function TableroManufactura() {
  const hoy = hoyLocal()
  const [rango, setRango] = useState({ desde: hoy.slice(0, 8) + '01', hasta: hoy })
  const d = useDatos('/manufactura/tablero', rango, [rango.desde, rango.hasta])
  const x = d.datos
  const sol = (v) => Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 4 })
  return (
    <>
      <Encabezado titulo="Tablero de manufactura" descripcion="OP vigentes con su avance y atraso, prendas en proceso por etapa en planta y en talleres, y OP liquidadas del rango con su costo por prenda." />
      <div className="fila">
        <label>Liquidadas desde<input type="date" value={rango.desde} onChange={(e) => setRango({ ...rango, desde: e.target.value })} /></label>
        <label>Hasta<input type="date" value={rango.hasta} onChange={(e) => setRango({ ...rango, hasta: e.target.value })} /></label>
      </div>
      <Error error={d.error} />
      {x && <>
        <div className="grilla">
          <Indicador valor={x.resumen.vigentes} rotulo={`OP vigentes (${x.resumen.atrasadas} atrasadas)`} />
          <Indicador valor={num(x.resumen.en_proceso)} rotulo="Prendas en proceso" />
          <Indicador valor={x.resumen.liquidadas} rotulo={`Liquidadas: ${num(x.resumen.buenas)} buenas`} />
          <Indicador valor={x.resumen.segundas_pct === null ? '—' : `${x.resumen.segundas_pct} %`} rotulo={`Segundas (merma ${x.resumen.merma_pct ?? '—'} %)`} />
          <Indicador valor={x.resumen.costo_unitario === null ? '—' : `S/ ${sol(x.resumen.costo_unitario)}`} rotulo="Costo promedio por prenda buena" />
        </div>
        <h4>En proceso por etapa</h4>
        <Tabla filas={x.por_etapa} columnas={[{ campo: 'nombre', titulo: 'Etapa' }, { campo: 'planta', titulo: 'En planta', num: true, ver: (r) => num(r.planta) },
          { campo: 'talleres', titulo: 'En talleres', num: true, ver: (r) => num(r.talleres) }, { campo: 'ops', titulo: 'OP', num: true }]} />
        <h4>OP vigentes</h4>
        <Tabla filas={x.vigentes} columnas={[{ campo: 'registro', titulo: 'OP' }, { campo: 'producto', titulo: 'Producto' }, { campo: 'pedido', titulo: 'Pedido', ver: (r) => r.pedido || '' },
          { campo: 'entrega', titulo: 'Entrega' }, { campo: 'a_producir', titulo: 'A producir', num: true, ver: (r) => num(r.a_producir) },
          { campo: 'en_proceso', titulo: 'En proceso', num: true, ver: (r) => num(r.en_proceso) }, { campo: 'terminadas', titulo: 'Terminadas', num: true, ver: (r) => num(r.terminadas) },
          { campo: 'dias_atraso', titulo: 'Atraso', num: true, ver: (r) => (r.dias_atraso ? <b className="alerta">{r.dias_atraso} días</b> : '') }]} />
        <h4>Liquidadas en el rango</h4>
        <Tabla filas={x.liquidadas} columnas={[{ campo: 'registro', titulo: 'Liquidación' }, { campo: 'op', titulo: 'OP' }, { campo: 'producto', titulo: 'Producto' },
          { campo: 'fecha', titulo: 'Fecha' }, { campo: 'buenas', titulo: 'Buenas', num: true, ver: (r) => num(r.buenas) }, { campo: 'segundas', titulo: 'Segundas', num: true, ver: (r) => num(r.segundas) },
          { campo: 'merma', titulo: 'Merma', num: true, ver: (r) => num(r.merma) }, { campo: 'costo', titulo: 'Costo S/', num: true, ver: (r) => sol(r.costo) },
          { campo: 'costo_unitario', titulo: 'Por prenda S/', num: true, ver: (r) => sol(r.costo_unitario) }]} />
      </>}
    </>
  )
}

export function ProductosEnProceso() {
  const d = useDatos('/manufactura/proceso', null, [])
  const [fecha, setFecha] = useState(hoyLocal())
  const [err, setErr] = useState(null)
  const sol = (v) => Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  const cerrar = async () => {
    setErr(null)
    try { await api('/manufactura/proceso', { metodo: 'POST', cuerpo: { fecha } }); d.cargar() } catch (ex) { setErr(ex) }
  }
  const x = d.datos
  return (
    <>
      <Encabezado titulo="Productos en proceso" descripcion="Al cierre del mes, el costo acumulado de cada OP en proceso queda en la 23 con la OP como anexo, contra la 713101: 231201 mientras está en corte y 231202 cuando ya pasó a las etapas siguientes. Al liquidar la OP, sale de la 23." />
      <Error error={err || d.error} />
      <div className="fila">
        <label>Fecha de cierre<input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} /></label>
        <button disabled={!x || !x.pendiente.length} onClick={cerrar}>Llevar a la 23</button>
      </div>
      {x && <>
        <div className="grilla">
          <Indicador valor={`S/ ${sol(x.en_23.reduce((s, r) => s + Number(r.importe), 0))}`} rotulo="Hoy en la 23" />
          <Indicador valor={`S/ ${sol(x.pendiente.reduce((s, r) => s + Number(r.importe), 0))}`} rotulo="Por ajustar al costo de hoy" />
        </div>
        <h4>Por ajustar</h4>
        <Tabla filas={x.pendiente} columnas={[{ campo: 'op', titulo: 'OP' }, { campo: 'cuenta', titulo: 'Cuenta' }, { campo: 'antes', titulo: 'En la 23', num: true, ver: (r) => sol(r.antes) },
          { campo: 'ahora', titulo: 'Costo acumulado', num: true, ver: (r) => sol(r.ahora) }, { campo: 'importe', titulo: 'Ajuste', num: true, ver: (r) => sol(r.importe) }]} />
        <h4>En la 23</h4>
        <Tabla filas={x.en_23} columnas={[{ campo: 'op', titulo: 'OP' }, { campo: 'cuenta', titulo: 'Cuenta' }, { campo: 'importe', titulo: 'S/', num: true, ver: (r) => sol(r.importe) }]} />
        <h4>Cierres</h4>
        <Tabla filas={x.cierres} columnas={[{ campo: 'registro', titulo: 'Documento' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'lineas', titulo: 'Líneas', num: true },
          { campo: 'ajuste', titulo: 'Ajuste neto S/', num: true, ver: (r) => sol(r.ajuste) }]} />
      </>}
    </>
  )
}

export function CostoMinuto() {
  const mes = hoyLocal().slice(0, 7)
  const [f, setF] = useState({ periodo: mes, importe: '', observacion: '' })
  const [ver, setVer] = useState(mes)
  const [n, setN] = useState(0)
  const [err, setErr] = useState(null)
  const d = useDatos(`/manufactura/mano-obra?periodo=${ver}`, null, [ver, n])
  const valorizar = async () => {
    setErr(null)
    try {
      await api('/manufactura/mano-obra', { metodo: 'POST', cuerpo: { periodo: f.periodo, importe: f.importe, observacion: f.observacion || null } })
      setVer(f.periodo); setN(n + 1)
    } catch (ex) { setErr(ex) }
  }
  const x = d.datos
  return (
    <>
      <Encabezado titulo="Costo minuto del mes" texto="La mano de obra directa del mes (remuneración básica más beneficios sociales) entre los minutos producidos. Cada OP carga sus minutos a ese costo; la mano de obra indirecta va al CIF, que Costos reparte por minutos. Después de valorizar, el mes no admite más minutos." />
      <Error error={err} />
      <div className="fila">
        <label>Mes<input type="month" value={f.periodo} onChange={(e) => setF({ ...f, periodo: e.target.value })} /></label>
        <label>Mano de obra directa S/<input inputMode="decimal" style={{ width: 140 }} value={f.importe} onChange={(e) => setF({ ...f, importe: e.target.value })} /></label>
        <label style={{ flex: 2 }}>Observación<input maxLength="300" value={f.observacion} onChange={(e) => setF({ ...f, observacion: e.target.value })} /></label>
        <button onClick={valorizar} disabled={!f.importe}>Valorizar minutos</button>
      </div>
      <div className="fila"><label>Ver el mes<input type="month" value={ver} onChange={(e) => setVer(e.target.value)} /></label></div>
      {!x ? <p>{d.error ? d.error.mensaje : 'Cargando…'}</p> : (
        <>
          <div className="grilla">
            <Indicador valor={`S/ ${sol(x.importe)}`} rotulo={`Mano de obra directa ${x.periodo} (${x.registro})`} />
            <Indicador valor={num(x.minutos)} rotulo="Minutos producidos" />
            <Indicador valor={`S/ ${Number(x.costo_minuto).toLocaleString('es-PE', { minimumFractionDigits: 6 })}`} rotulo="Costo minuto" />
            <Indicador valor={`S/ ${sol(x.sin_op.importe)}`} rotulo={`Sin OP (${num(x.sin_op.minutos)} minutos)`} />
          </div>
          <Tabla filas={x.ops} columnas={[{ campo: 'op', titulo: 'OP' }, { campo: 'minutos', titulo: 'Minutos', num: true, ver: (r) => num(r.minutos) },
            { campo: 'importe', titulo: 'Mano de obra S/', num: true, ver: (r) => sol(r.importe) }]} />
        </>
      )}
    </>
  )
}
