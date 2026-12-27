// D-264: Mi Puesto, la tercera microapp. Para el puesto de mercado: cerrar el día con tres números (y el dato del rubro), ver la semana
// o el mes con su indicador (merma, costo real del kilo o costo por plato), el fiado, lo que se debe a los proveedores y lo que se acaba.
import { useState } from 'react'
import { api, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const RUBROS = [['polleria', 'Pollería'], ['carnes', 'Carnes'], ['verduras', 'Verduras'], ['frutas', 'Frutas'], ['abarrotes', 'Abarrotes'],
  ['especeria', 'Especería'], ['menu', 'Menú y juguería'], ['bazar', 'Bazar']]
const KILOS = ['polleria', 'carnes']
const MERMA = ['verduras', 'frutas', 'especeria']
const ESTADO = { hay: 'Hay', poco: 'Queda poco', acabo: 'Se acabó' }
const SIGUIENTE = { hay: 'poco', poco: 'acabo', acabo: 'hay' }

const diaAnterior = (f, n = 1) => { const d = new Date(`${f}T12:00:00`); d.setDate(d.getDate() - n); return d.toISOString().slice(0, 10) }
const num = (v) => (v === '' || v == null ? null : String(v).trim().replace(',', '.'))
const wa = (telefono, texto) => `https://wa.me/${telefono || ''}?text=${encodeURIComponent(texto)}`

function Rubro({ rubro, f, set, ayer }) {
  const campo = (k, rotulo, extra = {}) => <label>{rotulo}<input inputMode="decimal" value={f[k] ?? ''} onChange={(e) => set({ ...f, [k]: e.target.value })} {...extra} />
    {ayer && ayer[k] != null && <small className="nota">Ayer: {ayer[k]}</small>}</label>
  if (KILOS.includes(rubro)) return <div className="fila">{campo('kg_comprados', 'Kilos comprados')}{campo('precio_kg', 'Precio por kilo (S/)')}
    {campo('kg_merma', 'Kilos de merma')}{campo('subproductos', 'Menudencia, patas, recortes (S/)')}</div>
  if (MERMA.includes(rubro)) return <div className="fila">{campo('merma_soles', 'Lo que boté o remate barato (S/)')}</div>
  if (rubro === 'menu') return <div className="fila">{campo('platos', 'Platos o jugos vendidos', { inputMode: 'numeric' })}</div>
  return null
}

function Indicadores({ ind }) {
  if (!ind) return null
  if (ind.tipo === 'kilos') return <div className="grilla">
    <Indicador valor={`${ind.merma_pct ?? '—'} %`} rotulo={`Merma (${ind.kg_merma} de ${ind.kg_comprados} kg)`} tono={Number(ind.merma_pct) > 10 ? 'alerta' : ''} />
    <Indicador valor={ind.costo_kg_real ? `S/ ${ind.costo_kg_real}` : '—'} rotulo="Costo real de cada kilo que vendes" /></div>
  if (ind.tipo === 'merma') return <div className="grilla">
    <Indicador valor={`${ind.merma_pct ?? '—'} %`} rotulo={`Se perdió S/ ${soles(ind.merma_soles)} de lo comprado`} tono={Number(ind.merma_pct) > 10 ? 'alerta' : ''} /></div>
  return <div className="grilla">
    <Indicador valor={ind.costo_plato ? `S/ ${ind.costo_plato}` : '—'} rotulo={`Costo por plato (${ind.platos} platos)`} />
    <Indicador valor={ind.precio_plato ? `S/ ${ind.precio_plato}` : '—'} rotulo="Precio promedio" />
    <Indicador valor={ind.ganancia_plato ? `S/ ${ind.ganancia_plato}` : '—'} rotulo="Ganas por plato" tono="destacado" /></div>
}

export function MiPuesto() {
  const [fecha, setFecha] = useState(hoyLocal())
  const [periodo, setPeriodo] = useState(7)
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const [aviso, setAviso] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const cfg = useDatos('/mi-puesto/configuracion', null, [])
  const resumen = useDatos('/mi-puesto/cierres', { desde: diaAnterior(hoyLocal(), periodo - 1), hasta: hoyLocal() }, [periodo])
  const dos = useDatos('/mi-puesto/cierres', { desde: diaAnterior(fecha), hasta: fecha }, [fecha])
  const productos = useDatos('/mi-puesto/productos', null, [])
  const c = cfg.datos || {}
  const hoy = (dos.datos?.dias || []).find((x) => x.fecha === fecha)
  const ayer = (dos.datos?.dias || []).find((x) => x.fecha === diaAnterior(fecha))
  const form = f ?? (hoy ? Object.fromEntries(Object.entries(hoy).map(([k, v]) => [k, v ?? ''])) : { efectivo: '', billetera: '', compras: '' })
  const ganancia = ['efectivo', 'billetera'].reduce((s, k) => s + Number(num(form[k]) || 0), 0) - Number(num(form.compras) || 0)
  const llamar = async (fn) => { setErr(null); setAviso(null); setOcupado(true); try { await fn() } catch (ex) { setErr(ex) } finally { setOcupado(false) } }
  const guardar = (ev) => {
    ev.preventDefault()
    llamar(async () => {
      const cuerpo = { efectivo: num(form.efectivo) || '0', billetera: num(form.billetera) || '0', compras: num(form.compras) || '0' }
      for (const k of KILOS.includes(c.rubro) ? ['kg_comprados', 'precio_kg', 'kg_merma', 'subproductos'] : MERMA.includes(c.rubro) ? ['merma_soles'] : c.rubro === 'menu' ? ['platos'] : []) {
        if (num(form[k]) != null) cuerpo[k] = k === 'platos' ? Number(num(form[k])) : num(form[k])
      }
      await api(`/mi-puesto/cierres/${fecha}`, { metodo: 'PUT', cuerpo })
      setF(null); setAviso(`Día ${fecha} guardado.`); dos.cargar(); resumen.cargar()
    })
  }
  const tocar = (p) => llamar(async () => { await api(`/mi-puesto/productos/${p.id}`, { metodo: 'PUT', cuerpo: { nombre: p.nombre, estado: SIGUIENTE[p.estado], activo: true } }); productos.cargar() })
  const activos = (productos.datos || []).filter((p) => p.activo)
  const faltan = activos.filter((p) => p.estado !== 'hay')
  const lista = `${c.nombre || 'Mi puesto'} · lista de compras:\n${faltan.map((p) => `- ${p.nombre}${p.estado === 'poco' ? ' (queda poco)' : ''}`).join('\n')}`
  const r = resumen.datos
  const cierreTexto = r && `${c.nombre || 'Mi puesto'} · últimos ${periodo} días: vendí S/ ${soles(r.totales.ventas)}, compré y gasté S/ ${soles(r.totales.compras)}, gané S/ ${soles(r.totales.ganancia)}.`
  return (
    <div className="caja-negocio">
      <Encabezado titulo={c.nombre || 'Mi Puesto'} descripcion="Al cerrar el puesto anote lo que vendió en efectivo, por Yape o Plin y lo que compró o gastó. Lo demás, solo cuando haga falta." />
      <Error error={cfg.error || resumen.error || dos.error || productos.error || err} />
      {aviso && <div className="aviso">{aviso}</div>}
      {cfg.datos && !c.rubro && <div className="aviso">Configure primero el nombre y el rubro en «Configurar el puesto».</div>}
      {c.rubro && <form className="tarjeta" onSubmit={guardar}>
        <h3 className="titulo-bloque">Cerrar el día</h3>
        <div className="fila"><label>Día<input type="date" value={fecha} max={hoyLocal()} onChange={(e) => { setFecha(e.target.value); setF(null) }} /></label></div>
        <div className="fila">
          {[['efectivo', 'Vendí en efectivo (S/)'], ['billetera', 'Vendí por Yape o Plin (S/)'], ['compras', 'Compré y gasté (S/)']].map(([k, t]) => <label key={k}>{t}
            <input inputMode="decimal" required value={form[k] ?? ''} onChange={(e) => setF({ ...form, [k]: e.target.value })} />
            {ayer && <small className="nota">Ayer: S/ {soles(ayer[k])}</small>}</label>)}
        </div>
        <Rubro rubro={c.rubro} f={form} set={setF} ayer={ayer} />
        <p><b>Ganancia del día: S/ {soles(ganancia)}</b>{hoy && !f && <span className="nota"> · ya guardado; si corrige un número, se reemplaza</span>}</p>
        <button disabled={ocupado}>Guardar el día</button>
      </form>}
      {r && <>
        <div className="fila" style={{ alignItems: 'center' }}><h3 className="titulo-bloque" style={{ margin: 0 }}>Resumen</h3>
          {[[7, 'Semana'], [30, 'Mes']].map(([n, t]) => <button key={n} type="button" className={periodo === n ? '' : 'secundario'} onClick={() => setPeriodo(n)}>{t}</button>)}
          <a className="boton secundario" href={wa('', cierreTexto)} target="_blank" rel="noreferrer">Enviar por WhatsApp</a></div>
        <div className="grilla">
          <Indicador valor={`S/ ${soles(r.totales.ventas)}`} rotulo="Vendí" />
          <Indicador valor={`S/ ${soles(r.totales.compras)}`} rotulo="Compré y gasté" />
          <Indicador valor={`S/ ${soles(r.totales.ganancia)}`} rotulo="Gané" tono={Number(r.totales.ganancia) < 0 ? 'alerta' : 'destacado'} />
        </div>
        <Indicadores ind={r.indicador} />
        <Tabla nombre="mi-puesto-dias" filas={r.dias} columnas={[{ campo: 'fecha', titulo: 'Día' }, { campo: 'ventas', titulo: 'Vendí', ver: (x) => soles(x.ventas) },
          { campo: 'compras', titulo: 'Compré', ver: (x) => soles(x.compras) }, { campo: 'ganancia', titulo: 'Gané', ver: (x) => <b>{soles(x.ganancia)}</b> }]} />
      </>}
      {c.rubro && <>
        <h3 className="titulo-bloque">Lo que se acaba</h3>
        <p className="nota">Toque un producto para cambiarlo: Hay, Queda poco, Se acabó.</p>
        <div className="productos">{activos.map((p) => <button key={p.id} type="button" className={`producto ${p.estado}`} disabled={ocupado} onClick={() => tocar(p)}>
          {p.nombre}<small>{ESTADO[p.estado]}</small></button>)}</div>
        {activos.length === 0 && <p className="nota">Agregue sus productos en «Configurar el puesto».</p>}
        {faltan.length > 0 && <a className="boton" href={wa('', lista)} target="_blank" rel="noreferrer">Enviar lista de compras ({faltan.length})</a>}
      </>}
    </div>
  )
}

export function DeudasPuesto() {
  const [tipo, setTipo] = useState('cliente')
  const [nuevo, setNuevo] = useState({ nombre: '', telefono: '' })
  const [sel, setSel] = useState(null)
  const [importe, setImporte] = useState('')
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const cfg = useDatos('/mi-puesto/configuracion', null, [])
  const personas = useDatos('/mi-puesto/personas', { tipo }, [tipo])
  const movs = useDatos('/mi-puesto/deudas', sel ? { persona_id: sel } : null, [sel])
  const llamar = async (fn) => { setErr(null); setOcupado(true); try { await fn() } catch (ex) { setErr(ex) } finally { setOcupado(false) } }
  const lista = (personas.datos || []).filter((p) => p.activo)
  const p = lista.find((x) => x.id === sel)
  const total = lista.reduce((s, x) => s + Number(x.saldo), 0)
  const agregar = (ev) => {
    ev.preventDefault()
    llamar(async () => {
      const r = await api('/mi-puesto/personas', { metodo: 'POST', cuerpo: { tipo, nombre: nuevo.nombre, telefono: nuevo.telefono || null } })
      setNuevo({ nombre: '', telefono: '' }); setSel(r.id); personas.cargar()
    })
  }
  const anotar = (t) => llamar(async () => {
    await api('/mi-puesto/deudas', { metodo: 'POST', cuerpo: { persona_id: sel, fecha: hoyLocal(), tipo: t, importe: num(importe) } })
    setImporte(''); personas.cargar(); movs.cargar()
  })
  const anular = (x) => {
    const motivo = window.prompt(`Anular ${x.tipo === 'deuda' ? 'la deuda' : 'el pago'} de S/ ${soles(x.importe)}. Motivo:`)
    if (motivo) llamar(async () => { await api(`/mi-puesto/deudas/${x.id}/anulacion`, { metodo: 'POST', cuerpo: { motivo } }); personas.cargar(); movs.cargar() })
  }
  const cliente = tipo === 'cliente'
  const recordar = (x) => wa(x.telefono, `Hola ${x.nombre}, de ${cfg.datos?.nombre || 'su casero'}: tiene S/ ${soles(x.saldo)} pendientes. Puede pagar en efectivo, Yape o Plin. Gracias.`)
  return (
    <div className="caja-negocio">
      <Encabezado titulo="Deudas" descripcion="Me deben: el fiado de sus clientes. Le debo: lo que compró fiado a sus proveedores. Toque un nombre, escriba el monto y anote." />
      <Error error={personas.error || movs.error || err} />
      <div className="botones-grandes">
        <button type="button" className={cliente ? '' : 'secundario'} onClick={() => { setTipo('cliente'); setSel(null) }}>Me deben</button>
        <button type="button" className={cliente ? 'secundario' : ''} onClick={() => { setTipo('proveedor'); setSel(null) }}>Le debo</button>
      </div>
      <div className="grilla"><Indicador valor={`S/ ${soles(total)}`} rotulo={cliente ? 'Me deben en total' : 'Debo en total'} tono={total ? 'alerta' : ''} /></div>
      <form onSubmit={agregar}><div className="fila">
        <label>Nombre<input required minLength={2} maxLength={60} value={nuevo.nombre} onChange={(e) => setNuevo({ ...nuevo, nombre: e.target.value })} /></label>
        <label>Celular (51 y número)<input inputMode="numeric" pattern="[1-9][0-9]{7,14}" value={nuevo.telefono} onChange={(e) => setNuevo({ ...nuevo, telefono: e.target.value })} /></label>
        <button disabled={ocupado}>Agregar</button></div></form>
      <Tabla nombre="mi-puesto-personas" filas={lista} columnas={[
        { campo: 'nombre', titulo: cliente ? 'Cliente' : 'Proveedor', ver: (x) => <button type="button" className={x.id === sel ? '' : 'secundario'} onClick={() => setSel(x.id)}>{x.nombre}</button> },
        { campo: 'saldo', titulo: cliente ? 'Me debe' : 'Le debo', ver: (x) => (Number(x.saldo) ? <b style={{ color: 'var(--rojo)' }}>S/ {soles(x.saldo)}</b> : <span style={{ color: 'var(--verde)' }}>Al día</span>) },
        { campo: 'accion', titulo: '', ver: (x) => (cliente && x.telefono && Number(x.saldo) ? <a className="boton secundario" href={recordar(x)} target="_blank" rel="noreferrer">Recordar</a> : '') }]} />
      {p && <div className="tarjeta">
        <h3 className="titulo-bloque">{p.nombre} · {cliente ? 'me debe' : 'le debo'} S/ {soles(p.saldo)}</h3>
        <div className="fila"><label>Monto (S/)<input inputMode="decimal" value={importe} onChange={(e) => setImporte(e.target.value)} /></label>
          <button type="button" disabled={ocupado || !num(importe)} onClick={() => anotar('deuda')}>{cliente ? 'Fió' : 'Compré fiado'}</button>
          <button type="button" className="secundario" disabled={ocupado || !num(importe)} onClick={() => anotar('pago')}>{cliente ? 'Pagó' : 'Le pagué'}</button></div>
        <Tabla nombre="mi-puesto-movimientos" filas={movs.datos || []} columnas={[{ campo: 'fecha', titulo: 'Día' },
          { campo: 'tipo', titulo: 'Qué', ver: (x) => <span style={x.anulado ? { textDecoration: 'line-through' } : null}>{x.tipo === 'deuda' ? (cliente ? 'Fió' : 'Compré fiado') : (cliente ? 'Pagó' : 'Le pagué')}</span> },
          { campo: 'importe', titulo: 'S/', ver: (x) => soles(x.importe) },
          { campo: 'accion', titulo: '', ver: (x) => (x.anulado ? <span className="nota">Anulado: {x.motivo_anulacion}</span> : <button type="button" className="secundario" disabled={ocupado} onClick={() => anular(x)}>Anular</button>) }]} />
      </div>}
    </div>
  )
}

export function ConfigMiPuesto() {
  const cfg = useDatos('/mi-puesto/configuracion', null, [])
  const productos = useDatos('/mi-puesto/productos', null, [])
  const [f, setF] = useState(null)
  const [nombre, setNombre] = useState('')
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const c = f ?? (cfg.datos && { nombre: cfg.datos.nombre || '', rubro: cfg.datos.rubro || 'abarrotes' })
  const llamar = async (fn) => { setErr(null); setOcupado(true); try { await fn() } catch (ex) { setErr(ex) } finally { setOcupado(false) } }
  const guardar = (ev) => { ev.preventDefault(); llamar(async () => { await api('/mi-puesto/configuracion', { metodo: 'PUT', cuerpo: c }); setF(null); cfg.cargar() }) }
  const agregar = (ev) => { ev.preventDefault(); llamar(async () => { await api('/mi-puesto/productos', { metodo: 'POST', cuerpo: { nombre } }); setNombre(''); productos.cargar() }) }
  const alternar = (p) => llamar(async () => { await api(`/mi-puesto/productos/${p.id}`, { metodo: 'PUT', cuerpo: { nombre: p.nombre, estado: p.estado, activo: !p.activo } }); productos.cargar() })
  return (
    <>
      <Encabezado titulo="Configurar el puesto" descripcion="El nombre y el rubro del puesto (decide qué dato anota al cerrar el día) y los productos que se le acaban." />
      <Error error={cfg.error || productos.error || err} />
      {c && <form onSubmit={guardar}><div className="fila">
        <label>Nombre del puesto<input required minLength={2} maxLength={80} value={c.nombre} onChange={(e) => setF({ ...c, nombre: e.target.value })} /></label>
        <label>Rubro<select value={c.rubro} onChange={(e) => setF({ ...c, rubro: e.target.value })}>{RUBROS.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select></label>
        <button disabled={ocupado}>Guardar</button></div></form>}
      <h3 className="titulo-bloque">Productos que se acaban</h3>
      <form onSubmit={agregar}><div className="fila"><label>Producto<input required minLength={2} maxLength={60} value={nombre} onChange={(e) => setNombre(e.target.value)} /></label>
        <button disabled={ocupado}>Agregar</button></div></form>
      <Tabla nombre="mi-puesto-productos" filas={productos.datos || []} columnas={[{ campo: 'nombre', titulo: 'Producto' }, { campo: 'estado', titulo: 'Estado', ver: (x) => ESTADO[x.estado] },
        { campo: 'activo', titulo: '', ver: (x) => <button type="button" className="secundario" disabled={ocupado} onClick={() => alternar(x)}>{x.activo ? 'Quitar' : 'Volver a la lista'}</button> }]} />
    </>
  )
}
