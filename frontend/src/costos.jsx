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
