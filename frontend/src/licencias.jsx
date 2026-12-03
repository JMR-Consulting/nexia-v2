// Módulos contratados por la empresa (D-179): estado de cada módulo del catálogo; el supervisor (permiso plataforma.licencia.administrar)
// activa un módulo no contratado desde una fecha y una edición que lo ofrezca, o suspende uno activo.
import { useState } from 'react'
import { api, hoyLocal } from './api.js'
import { Encabezado, Error, Tabla, useDatos } from './comunes.jsx'

const ESTADO = { activo: 'Activo', en_cierre: 'En cierre', suspendido: 'Suspendido', no_contratado: 'No contratado' }

export function Licencias() {
  const lista = useDatos('/licencias', null, [])
  const [sel, setSel] = useState(null)
  const [err, setErr] = useState(null)
  const [aviso, setAviso] = useState(null)
  const accion = async (ruta, cuerpo, texto) => {
    setErr(null); setAviso(null)
    try { await api(ruta, { metodo: 'POST', cuerpo }); setSel(null); setAviso(texto); lista.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Módulos contratados" descripcion="Estado de cada módulo en la empresa. Activar o suspender un módulo lo hace el supervisor; un módulo que requiere otro se activa después de ese otro. Al activar, vuelva a ingresar para ver el menú nuevo." />
      <Error error={err || lista.error} />
      {aviso && <div className="ok">{aviso}</div>}
      {sel && <div className="tarjeta">
        <h3>Activar {sel.nombre}</h3>
        <div className="fila">
          <label>Desde<input type="date" value={sel.desde} onChange={(e) => setSel({ ...sel, desde: e.target.value })} /></label>
          <label>Edición<select value={sel.edicion} onChange={(e) => setSel({ ...sel, edicion: e.target.value })}>{sel.ediciones.map((x) => <option key={x} value={x}>{x}</option>)}</select></label>
          <button onClick={() => accion(`/licencias/${sel.codigo}/activar`, { desde: sel.desde, edicion: sel.edicion }, `${sel.nombre} activado desde ${sel.desde}`)}>Activar</button>
          <button className="secundario" onClick={() => setSel(null)}>Cancelar</button>
        </div>
      </div>}
      <Tabla filas={lista.datos} columnas={[{ campo: 'nombre', titulo: 'Módulo', ver: (m) => <b>{m.nombre}</b> }, { campo: 'estado', titulo: 'Estado', ver: (m) => ESTADO[m.estado] },
        { campo: 'edicion', titulo: 'Edición' }, { campo: 'desde', titulo: 'Desde' }, { campo: 'requiere', titulo: 'Requiere', ver: (m) => m.requiere.join(', ') },
        { campo: 'acciones', titulo: '', ver: (m) => (m.estado === 'no_contratado'
          ? <button className="secundario" onClick={() => setSel({ ...m, desde: hoyLocal(), edicion: m.ediciones.includes('enterprise') ? 'enterprise' : m.ediciones[0] })}>Activar</button>
          : m.estado === 'activo' ? <button className="secundario" onClick={() => accion(`/licencias/${m.codigo}/suspender`, {}, `${m.nombre} suspendido`)}>Suspender</button> : '') }]} />
    </>
  )
}
