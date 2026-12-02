// NEXIA Manufactura M.3 (D-162): la orden de corte de la OP — tela por componente con su partida, atención del almacén, tendidos (kilos, paños,
// largo, ancho, piezas por paño) y mermas por tipo. Lo atendido que no queda explicado por tendidos y mermas es la merma invisible del corte.
import { useState } from 'react'
import { api, hoyLocal } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const num = (v) => Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 })
const sol = (v) => Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const MERMA = { retazo: 'Retazo', punta: 'Punta', entrecorte: 'Entrecorte', fallada: 'Tela fallada', devolucion_primera: 'Devolución de primera', devolucion_segunda: 'Devolución de segunda' }

function NuevoCorte({ alCrear }) {
  const ops = useDatos('/manufactura/ops', null, [])
  const items = useDatos('/maestros/items', null, [])
  const [f, setF] = useState({ op_id: '', fecha: hoyLocal(), prendas: '', observacion: '' })
  const [telas, setTelas] = useState([{ componente: 'CUERPO', item_id: '', partida: '', programado: '' }])
  const [err, setErr] = useState(null)
  const vigentes = (ops.datos || []).filter((o) => ['abierta', 'en_proceso'].includes(o.estado))
  const lista = (items.datos || []).filter((i) => i.tipo === 'tela')
  const cambiar = (i, k, v) => setTelas(telas.map((x, j) => (j === i ? { ...x, [k]: v } : x)))
  const crear = async () => {
    setErr(null)
    try {
      const x = await api(`/manufactura/ops/${f.op_id}/cortes`, { metodo: 'POST', cuerpo: { fecha: f.fecha, prendas: f.prendas ? Number(f.prendas) : null,
        observacion: f.observacion || null, telas: telas.map((t) => ({ componente: t.componente, item_id: t.item_id, partida: t.partida || null, programado: String(t.programado) })) } })
      setF({ ...f, prendas: '', observacion: '' }); alCrear(x.id)
    } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>Nueva orden de corte</h3>
      <Error error={err} />
      <div className="fila">
        <label style={{ flex: 2 }}>OP<select value={f.op_id} onChange={(e) => setF({ ...f, op_id: e.target.value })}><option value="">Elija…</option>
          {vigentes.map((o) => <option key={o.id} value={o.id}>{o.registro} · {o.producto} · {num(o.cantidad)} {o.unidad}{o.pedido ? ` · ${o.pedido}` : ''}</option>)}</select></label>
        <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label>Prendas programadas<input type="number" value={f.prendas} onChange={(e) => setF({ ...f, prendas: e.target.value })} /></label>
        <label style={{ flex: 2 }}>Observación<input maxLength="200" value={f.observacion} onChange={(e) => setF({ ...f, observacion: e.target.value })} /></label>
      </div>
      <h4>Tela requerida por componente</h4>
      {telas.map((t, i) => (
        <div className="fila" key={i}>
          <label>Componente<input maxLength="20" value={t.componente} onChange={(e) => cambiar(i, 'componente', e.target.value.toUpperCase())} /></label>
          <label style={{ flex: 2 }}>Tela<select value={t.item_id} onChange={(e) => cambiar(i, 'item_id', e.target.value)}><option value="">Elija…</option>
            {lista.map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
          <label>Partida<input maxLength="20" value={t.partida} onChange={(e) => cambiar(i, 'partida', e.target.value.toUpperCase())} /></label>
          <label>Kilos programados<input type="number" step="0.001" value={t.programado} onChange={(e) => cambiar(i, 'programado', e.target.value)} /></label>
          <button className="secundario" onClick={() => setTelas(telas.filter((_, j) => j !== i))}>Quitar</button>
        </div>))}
      <div className="fila">
        <button className="secundario" onClick={() => setTelas([...telas, { componente: '', item_id: '', partida: '', programado: '' }])}>Agregar componente</button>
        <button disabled={!f.op_id || !telas.length || telas.some((t) => !t.componente || !t.item_id || !t.programado)} onClick={crear}>Crear orden de corte</button>
      </div>
    </div>
  )
}

function DetalleCorte({ id, alCambiar }) {
  const d = useDatos(`/manufactura/cortes/${id}`, null, [id])
  const [at, setAt] = useState({ fecha: hoyLocal(), linea: 1, almacen: 'PRINCIPAL', kilos: '', bultos: '' })
  const [te, setTe] = useState({ fecha: hoyLocal(), linea: 1, kilos: '', panos: '', largo: '', ancho: '', piezas_pano: '' })
  const [me, setMe] = useState({ fecha: hoyLocal(), linea: 1, tipo: 'retazo', kilos: '', almacen: 'PRINCIPAL', item_id: '', valor_kilo: '' })
  const items = useDatos('/maestros/items', null, [])
  const [cierre, setCierre] = useState(hoyLocal())
  const [err, setErr] = useState(null)
  const x = d.datos
  if (!x) return <Error error={d.error} />
  const enviar = async (ruta, cuerpo, limpiar) => {
    setErr(null)
    try { await api(`/manufactura/cortes/${id}/${ruta}`, { metodo: 'POST', cuerpo }); limpiar && limpiar(); d.cargar(); alCambiar() } catch (ex) { setErr(ex) }
  }
  const total = (k) => x.telas.reduce((s, t) => s + Number(t[k]), 0)
  const mermas = ['retazo', 'punta', 'entrecorte', 'fallada', 'devolucion_primera', 'devolucion_segunda'].reduce((s, k) => s + total(k), 0)
  const componente = (k, _, set) => <label>Componente<select value={k.linea} onChange={(e) => set({ ...k, linea: Number(e.target.value) })}>
    {x.telas.map((t) => <option key={t.linea} value={t.linea}>{t.componente}</option>)}</select></label>
  const abierta = x.estado === 'abierta'
  return (
    <div className="tarjeta">
      <h3>{x.registro} · tizado {x.tizado} de la {x.op} · {abierta ? 'Abierta' : `Cerrada el ${x.cierre}`}</h3>
      <div className="grilla">
        <Indicador valor={`${num(total('atendido'))} kg`} rotulo={`Atendidos de ${num(total('programado'))} programados`} />
        <Indicador valor={`${num(total('tendido'))} kg`} rotulo={`Tendidos en ${num(total('panos'))} paños`} />
        <Indicador valor={`${num(mermas)} kg`} rotulo="Mermas y devoluciones registradas" />
        <Indicador valor={`${num(total('sin_explicar'))} kg`} rotulo="Sin explicar (merma invisible)" />
        <Indicador valor={`S/ ${sol(total('costo'))}`} rotulo="Tela cargada a la OP" />
        <Indicador valor={`S/ ${sol(total('rebajado'))}`} rotulo="Vuelve al almacén (devolución de primera y desperdicio)" />
      </div>
      <Error error={err} />
      <Tabla filas={x.telas} columnas={[{ campo: 'componente', titulo: 'Componente' }, { campo: 'tela', titulo: 'Tela' }, { campo: 'partida', titulo: 'Partida', ver: (t) => t.partida || '' },
        { campo: 'programado', titulo: 'Programado', num: true, ver: (t) => num(t.programado) }, { campo: 'atendido', titulo: 'Atendido', num: true, ver: (t) => num(t.atendido) },
        { campo: 'bultos', titulo: 'Bultos', num: true }, { campo: 'tendido', titulo: 'Tendido', num: true, ver: (t) => num(t.tendido) },
        { campo: 'piezas', titulo: 'Piezas', num: true, ver: (t) => num(t.piezas) }, { campo: 'retazo', titulo: 'Retazos', num: true, ver: (t) => num(t.retazo) },
        { campo: 'punta', titulo: 'Puntas', num: true, ver: (t) => num(t.punta) }, { campo: 'entrecorte', titulo: 'Entrecortes', num: true, ver: (t) => num(t.entrecorte) },
        { campo: 'fallada', titulo: 'Fallada', num: true, ver: (t) => num(t.fallada) }, { campo: 'devolucion_primera', titulo: 'Dev. 1.ª', num: true, ver: (t) => num(t.devolucion_primera) },
        { campo: 'devolucion_segunda', titulo: 'Dev. 2.ª', num: true, ver: (t) => num(t.devolucion_segunda) },
        { campo: 'sin_explicar', titulo: 'Sin explicar', num: true, ver: (t) => num(t.sin_explicar) }]} />
      {abierta && <>
        <h4>Atención de tela del almacén</h4>
        <div className="fila">
          <label>Fecha<input type="date" value={at.fecha} onChange={(e) => setAt({ ...at, fecha: e.target.value })} /></label>
          {componente(at, null, setAt)}
          <label>Almacén<input maxLength="20" style={{ width: 120 }} value={at.almacen} onChange={(e) => setAt({ ...at, almacen: e.target.value.toUpperCase() })} /></label>
          <label>Kilos<input type="number" step="0.001" style={{ width: 100 }} value={at.kilos} onChange={(e) => setAt({ ...at, kilos: e.target.value })} /></label>
          <label>Bultos<input type="number" style={{ width: 80 }} value={at.bultos} onChange={(e) => setAt({ ...at, bultos: e.target.value })} /></label>
          <button disabled={!at.kilos} onClick={() => enviar('atenciones', { ...at, kilos: String(at.kilos), bultos: at.bultos ? Number(at.bultos) : null }, () => setAt({ ...at, kilos: '', bultos: '' }))}>Atender tela</button>
        </div>
        <h4>Tendido</h4>
        <div className="fila">
          <label>Fecha<input type="date" value={te.fecha} onChange={(e) => setTe({ ...te, fecha: e.target.value })} /></label>
          {componente(te, null, setTe)}
          {[['kilos', 'Kilos', '0.001'], ['panos', 'Paños', '1'], ['largo', 'Largo (m)', '0.01'], ['ancho', 'Ancho (m)', '0.01'], ['piezas_pano', 'Piezas por paño', '1']].map(([k, n, s]) =>
            <label key={k}>{n}<input type="number" step={s} style={{ width: 90 }} value={te[k]} onChange={(e) => setTe({ ...te, [k]: e.target.value })} /></label>)}
          <button disabled={!te.kilos || !te.panos || !te.largo || !te.ancho || !te.piezas_pano} onClick={() => enviar('tendidos', { ...te, kilos: String(te.kilos), panos: Number(te.panos),
            largo: String(te.largo), ancho: String(te.ancho), piezas_pano: Number(te.piezas_pano) }, () => setTe({ ...te, kilos: '', panos: '' }))}>Registrar tendido</button>
        </div>
        <h4>Merma o devolución</h4>
        <div className="fila">
          <label>Fecha<input type="date" value={me.fecha} onChange={(e) => setMe({ ...me, fecha: e.target.value })} /></label>
          {componente(me, null, setMe)}
          <label>Tipo<select value={me.tipo} onChange={(e) => setMe({ ...me, tipo: e.target.value })}>{Object.entries(MERMA).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
          <label>Kilos<input type="number" step="0.001" style={{ width: 100 }} value={me.kilos} onChange={(e) => setMe({ ...me, kilos: e.target.value })} /></label>
          {['retazo', 'punta', 'devolucion_primera'].includes(me.tipo) &&
            <label>Almacén<input maxLength="20" style={{ width: 120 }} value={me.almacen} onChange={(e) => setMe({ ...me, almacen: e.target.value.toUpperCase() })} /></label>}
          {['retazo', 'punta'].includes(me.tipo) && <>
            <label style={{ flex: 2 }}>Ítem de desperdicio<select value={me.item_id} onChange={(e) => setMe({ ...me, item_id: e.target.value })}><option value="">Elija…</option>
              {(items.datos || []).map((i) => <option key={i.id} value={i.id}>{i.codigo} · {i.descripcion}</option>)}</select></label>
            <label>Valor por kilo S/<input type="number" step="0.0001" style={{ width: 100 }} value={me.valor_kilo} onChange={(e) => setMe({ ...me, valor_kilo: e.target.value })} /></label></>}
          <button disabled={!me.kilos || (['retazo', 'punta'].includes(me.tipo) && (!me.item_id || !me.valor_kilo))} onClick={() => {
            const vende = ['retazo', 'punta'].includes(me.tipo)
            const cuerpo = { fecha: me.fecha, linea: me.linea, tipo: me.tipo, kilos: String(me.kilos) }
            if (vende || me.tipo === 'devolucion_primera') cuerpo.almacen = me.almacen
            if (vende) { cuerpo.item_id = me.item_id; cuerpo.valor_kilo = String(me.valor_kilo) }
            enviar('mermas', cuerpo, () => setMe({ ...me, kilos: '' }))
          }}>Registrar</button>
        </div>
        <div className="fila">
          <label>Fecha de cierre<input type="date" value={cierre} onChange={(e) => setCierre(e.target.value)} /></label>
          <button className="secundario" onClick={() => enviar('cierre', { fecha: cierre })}>Cerrar orden de corte</button>
        </div>
      </>}
      {x.tendidos.length > 0 && <><h4>Tendidos</h4>
        <Tabla filas={x.tendidos} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'linea', titulo: 'Componente', ver: (r) => x.telas.find((t) => t.linea === r.linea)?.componente },
          { campo: 'kilos', titulo: 'Kilos', num: true, ver: (r) => num(r.kilos) }, { campo: 'panos', titulo: 'Paños', num: true }, { campo: 'kilos_pano', titulo: 'Kg por paño', num: true },
          { campo: 'largo', titulo: 'Largo', num: true }, { campo: 'ancho', titulo: 'Ancho', num: true }, { campo: 'piezas_pano', titulo: 'Piezas por paño', num: true },
          { campo: 'piezas', titulo: 'Piezas', num: true, ver: (r) => num(r.piezas) }]} /></>}
      {x.mermas.length > 0 && <><h4>Mermas y devoluciones</h4>
        <Tabla filas={x.mermas} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'linea', titulo: 'Componente', ver: (r) => x.telas.find((t) => t.linea === r.linea)?.componente },
          { campo: 'tipo', titulo: 'Tipo', ver: (r) => MERMA[r.tipo] }, { campo: 'kilos', titulo: 'Kilos', num: true, ver: (r) => num(r.kilos) },
          { campo: 'registro', titulo: 'Documento', ver: (r) => r.registro || '' }, { campo: 'item', titulo: 'Ítem', ver: (r) => r.item || '' },
          { campo: 'importe', titulo: 'Valor S/', num: true, ver: (r) => (r.importe ? sol(r.importe) : 'Sin valor') }]} /></>}
      {x.atenciones.length > 0 && <><h4>Vales de tela</h4>
        <Tabla filas={x.atenciones} columnas={[{ campo: 'registro', titulo: 'Vale' }, { campo: 'fecha', titulo: 'Fecha' },
          { campo: 'linea', titulo: 'Componente', ver: (r) => x.telas.find((t) => t.linea === r.linea)?.componente }, { campo: 'almacen', titulo: 'Almacén' },
          { campo: 'kilos', titulo: 'Kilos', num: true, ver: (r) => num(r.kilos) }, { campo: 'bultos', titulo: 'Bultos', num: true, ver: (r) => r.bultos || '' },
          { campo: 'costo', titulo: 'Costo S/', num: true, ver: (r) => sol(r.costo) }]} /></>}
    </div>
  )
}

export function OrdenesCorte() {
  const [estado, setEstado] = useState('')
  const d = useDatos('/manufactura/cortes', estado ? { estado } : null, [estado])
  const [sel, setSel] = useState(null)
  return (
    <>
      <Encabezado titulo="Órdenes de corte" descripcion="Cada orden de corte nace de una OP con su tizado. Por componente lleva la tela y su partida; el almacén atiende los kilos y los carga a la OP. Los tendidos y las mermas por tipo explican la tela atendida; lo que no se explica es la merma invisible del corte." />
      <NuevoCorte alCrear={(i) => { d.cargar(); setSel(i) }} />
      <div className="fila">
        <label>Estado<select value={estado} onChange={(e) => setEstado(e.target.value)}><option value="">Todas</option><option value="abierta">Abiertas</option><option value="cerrada">Cerradas</option></select></label>
      </div>
      <Error error={d.error} />
      <Tabla filas={d.datos} alClic={(x) => setSel(x.id)} columnas={[{ campo: 'registro', titulo: 'Orden de corte' }, { campo: 'op', titulo: 'OP' }, { campo: 'tizado', titulo: 'Tizado' },
        { campo: 'fecha', titulo: 'Fecha' }, { campo: 'prendas', titulo: 'Prendas', num: true, ver: (x) => (x.prendas ? num(x.prendas) : '') },
        { campo: 'estado', titulo: 'Estado', ver: (x) => (x.estado === 'abierta' ? 'Abierta' : `Cerrada el ${x.cierre}`) }]} />
      {sel && <DetalleCorte key={sel} id={sel} alCambiar={() => d.cargar()} />}
    </>
  )
}
