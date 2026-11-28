// Costos (D-109): órdenes y proyectos de costo, su libro por componente (material, servicio, mano de obra, CIF) y su cierre.
import { useState } from 'react'
import { activo, api, periodoActual, soles } from './api.js'
import { Encabezado, Error, Etiqueta, Indicador, Tabla, useDatos } from './comunes.jsx'

const COMPONENTES = { material: 'Materiales', servicio: 'Servicios', mano_obra: 'Mano de obra', cif_variable: 'CIF variables', cif_fijo: 'CIF fijos' }

export function Ordenes({ ir }) {
  const [estado, setEstado] = useState('abierto')
  const { datos, error, cargar } = useDatos('/costos/objetos', { estado }, [estado])
  const centros = useDatos('/maestros/centros_costo', null, []).datos || []
  const [nueva, setNueva] = useState(null)
  const [err, setErr] = useState(null)
  const crear = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api('/costos/objetos', { metodo: 'POST', cuerpo: nueva }); setNueva(null); cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Órdenes y proyectos" descripcion="Cada orden o proyecto acumula su costo: materiales que salen del almacén y servicios comprados para él.">
        <button onClick={() => setNueva({ codigo: '', nombre: '', tipo: 'proyecto', centro_costo: 'ADM' })}>+ Nueva orden o proyecto</button>
      </Encabezado>
      {nueva && (
        <form className="tarjeta" onSubmit={crear}>
          <Error error={err} />
          <div className="fila">
            <label>Código<input required value={nueva.codigo} placeholder="PRY-001" onChange={(e) => setNueva({ ...nueva, codigo: e.target.value.toUpperCase() })} /></label>
            <label style={{ flex: 2 }}>Nombre<input required value={nueva.nombre} placeholder="Auditoría financiera 2026" onChange={(e) => setNueva({ ...nueva, nombre: e.target.value })} /></label>
            <label>Tipo<select value={nueva.tipo} onChange={(e) => setNueva({ ...nueva, tipo: e.target.value })}><option value="proyecto">Proyecto</option><option value="orden_servicio">Orden de servicio</option></select></label>
            <label>Centro de costo<select value={nueva.centro_costo} onChange={(e) => setNueva({ ...nueva, centro_costo: e.target.value })}>
              {centros.map((c) => <option key={c.id} value={c.codigo}>{c.codigo} · {c.nombre}</option>)}</select></label>
          </div>
          <div className="acciones"><button>Crear</button><button type="button" className="secundario" onClick={() => setNueva(null)}>Cancelar</button></div>
        </form>
      )}
      <div className="pestanas">{[['abierto', 'Abiertas'], ['cerrado', 'Cerradas'], ['', 'Todas']].map(([v, t]) =>
        <button key={t} className={estado === v ? 'activa' : ''} onClick={() => setEstado(v)}>{t}</button>)}</div>
      <Error error={error} />
      <Tabla filas={datos} alClic={(o) => ir(`orden/${o.id}`)} columnas={[
        { campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Nombre' }, { campo: 'tipo', titulo: 'Tipo', ver: (o) => (o.tipo === 'proyecto' ? 'Proyecto' : 'Orden de servicio') },
        { campo: 'centro_costo', titulo: 'Centro de costo' }, { campo: 'estado', titulo: 'Estado', ver: (o) => <Etiqueta valor={o.estado} /> },
        { campo: 'costo_total', titulo: 'Costo acumulado', num: true, ver: (o) => soles(o.costo_total) }]} />
    </>
  )
}

export function OrdenDetalle({ id, ir }) {
  const { datos: o, error, cargar } = useDatos(`/costos/objetos/${id}`, null, [id])
  const [err, setErr] = useState(null)
  const cerrar = async () => {
    if (!window.confirm(`¿Cerrar ${o.codigo}? Ya no recibirá costos.`)) return
    try { await api(`/costos/objetos/${id}/cerrar`, { metodo: 'POST', params: { periodo: periodoActual() } }); cargar() } catch (ex) { setErr(ex) }
  }
  if (!o) return <Error error={error} />
  return (
    <>
      <Encabezado titulo={`${o.codigo} · ${o.nombre}`} descripcion={`${o.tipo === 'proyecto' ? 'Proyecto' : 'Orden de servicio'} · centro de costo ${o.centro_costo || '—'}`}>
        <Etiqueta valor={o.estado} />
        {o.estado === 'abierto' && activo('almacenes') && <button className="secundario" onClick={() => ir('vale-salida')}>Vale de salida</button>}
        {o.estado === 'abierto' && <button className="peligro" onClick={cerrar}>Cerrar</button>}
      </Encabezado>
      <Error error={err} />
      <div className="grilla">
        <Indicador valor={`S/ ${soles(o.costo_total)}`} rotulo="Costo acumulado" />
        {o.componentes.map((c) => <Indicador key={c.componente} valor={`S/ ${soles(c.importe)}`} rotulo={COMPONENTES[c.componente] || c.componente} />)}
      </div>
      <h3>Libro de costos de la orden</h3>
      <Tabla filas={o.movimientos} columnas={[
        { campo: 'fecha', titulo: 'Fecha' }, { campo: 'documento', titulo: 'Documento' },
        { campo: 'fuente', titulo: 'Origen', ver: (m) => ({ consumo: 'Salida de almacén', compra: 'Compra' }[m.fuente] || m.operacion) },
        { campo: 'componente', titulo: 'Componente', ver: (m) => COMPONENTES[m.componente] || m.componente },
        { campo: 'cantidad', titulo: 'Cantidad', num: true, ver: (m) => (m.cantidad ? Number(m.cantidad).toLocaleString('es-PE') : '') },
        { campo: 'importe', titulo: 'Importe', num: true, ver: (m) => soles(m.importe) }]}
        total={{ fecha: 'Total', importe: soles(o.costo_total) }} />
    </>
  )
}

// ---- D-119: mano de obra directa y CIF del periodo ----
const n3 = (v) => Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 })

export function ManoObraCif() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error, cargar } = useDatos('/costos/cif', { periodo }, [periodo])
  const [capacidad, setCapacidad] = useState('')
  const [msg, setMsg] = useState(null)
  const [err, setErr] = useState(null)
  const paso = async (ruta, cuerpo, texto) => {
    setErr(null); setMsg(null)
    try { const r = await api(ruta, { metodo: 'POST', cuerpo }); setMsg(texto(r)); cargar() } catch (ex) { setErr(ex) }
  }
  const pool = datos?.pool || []
  const tot = (k) => pool.reduce((s, x) => s + Number(x[k]), 0)
  return (
    <>
      <Encabezado titulo="Mano de obra y CIF" descripcion="Cierre de costos del mes en tres pasos: la mano de obra directa de los cupones, el CIF contabilizado en los centros CIF y su reparto entre las órdenes por minutos estándar." />
      <div className="tarjeta"><div className="fila"><label style={{ maxWidth: 220 }}>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label></div></div>
      <Error error={err || error} />{msg && <div className="ok">{msg}</div>}
      <div className="grilla">
        <div className="tarjeta"><h3 className="titulo-bloque">1. Mano de obra directa</h3>
          <p className="nota" style={{ marginTop: 0 }}>Cupones de destajo del mes: cantidad × tarifa más el % de cargas sociales del taller, con sus minutos estándar. Cada cupón se imputa una sola vez.</p>
          <button disabled={!activo('confeccion')} onClick={() => paso('/confeccion/mano-obra', { periodo }, (r) => `${r.registro}: mano de obra ${soles(r.total)} a ${r.ordenes.length} órdenes`)}>Imputar mano de obra</button></div>
        <div className="tarjeta"><h3 className="titulo-bloque">2. CIF del mes</h3>
          <p className="nota" style={{ marginTop: 0 }}>Gastos contabilizados con los centros de costo marcados como CIF; fijo si la cuenta está marcada como fija en el plan de cuentas.</p>
          <button disabled={!activo('contabilidad')} onClick={() => paso('/contabilidad/cif', { periodo }, (r) => `${r.registro}: CIF llevado a costos ${soles(r.llevado)}`)}>Traer CIF de contabilidad</button></div>
        <div className="tarjeta"><h3 className="titulo-bloque">3. Reparto</h3>
          <p className="nota" style={{ marginTop: 0 }}>Capacidad normal en minutos estándar del mes (operarios × horas × 60 × eficiencia normal). El CIF fijo no absorbido es gasto del periodo (NIC 2).</p>
          <div className="fila"><label style={{ maxWidth: 200 }}>Capacidad normal (min)<input value={capacidad} placeholder="48000" onChange={(e) => setCapacidad(e.target.value)} /></label>
            <button disabled={!Number(capacidad)} onClick={() => paso('/costos/cif/distribuir', { periodo, capacidad_minutos: capacidad }, (r) => `CIF repartido sobre ${n3(r.minutos_reales)} minutos`)}>Repartir CIF</button></div></div>
      </div>
      {pool.length > 0 && <>
        <div className="grilla"><Indicador valor={soles(tot('acumulado'))} rotulo="CIF del mes" /><Indicador valor={soles(tot('asignado'))} rotulo="Asignado a órdenes" />
          <Indicador valor={soles(tot('no_absorbido'))} rotulo="No absorbido (gasto del periodo)" tono={tot('no_absorbido') > 0 ? 'alerta' : ''} />
          <Indicador valor={soles(tot('saldo'))} rotulo="Por repartir" tono={tot('saldo') > 0 ? 'alerta' : ''} /></div>
        <Tabla filas={pool} columnas={[{ campo: 'centro', titulo: 'Centro' }, { campo: 'componente', titulo: 'Componente', ver: (x) => COMPONENTES[x.componente] },
          { campo: 'acumulado', titulo: 'CIF del mes', num: true, ver: (x) => soles(x.acumulado) }, { campo: 'asignado', titulo: 'Asignado', num: true, ver: (x) => soles(x.asignado) },
          { campo: 'no_absorbido', titulo: 'No absorbido', num: true, ver: (x) => soles(x.no_absorbido) }, { campo: 'saldo', titulo: 'Por repartir', num: true, ver: (x) => soles(x.saldo) }]} />
      </>}
      <h3>Órdenes del periodo</h3>
      <Tabla filas={datos?.ordenes} columnas={[{ campo: 'codigo', titulo: 'Orden' }, { campo: 'nombre', titulo: 'Nombre' }, { campo: 'minutos', titulo: 'Minutos estándar', num: true, ver: (x) => n3(x.minutos) },
        { campo: 'mano_obra', titulo: 'Mano de obra', num: true, ver: (x) => soles(x.mano_obra) }, { campo: 'cif_variable', titulo: 'CIF variable', num: true, ver: (x) => soles(x.cif_variable) },
        { campo: 'cif_fijo', titulo: 'CIF fijo', num: true, ver: (x) => soles(x.cif_fijo) },
        { campo: 't', titulo: 'Conversión', num: true, ver: (x) => <b>{soles(Number(x.mano_obra) + Number(x.cif_variable) + Number(x.cif_fijo))}</b> }]} />
    </>
  )
}
