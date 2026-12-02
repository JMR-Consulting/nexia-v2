// NEXIA Manufactura M.6 (D-166): calidad en todas las etapas — tabla de defectos de la empresa, inspección por etapa de la OP con destino de
// cada defecto (reproceso, segunda o merma) y resumen por etapa y por defecto.
import { useState } from 'react'
import { api, hoyLocal } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const DESTINO = { reproceso: 'Reproceso', segunda: 'Segunda', merma: 'Merma' }
const RESULTADO = { aprobado: 'Aprobado', observado: 'Observado', rechazado: 'Rechazado' }

function TablaDefectos({ lista, alCambiar }) {
  const [f, setF] = useState({ codigo: '', nombre: '' })
  const [err, setErr] = useState(null)
  const guardar = async (defectos) => {
    setErr(null)
    try { await api('/manufactura/defectos', { metodo: 'PUT', cuerpo: { defectos } }); setF({ codigo: '', nombre: '' }); alCambiar() } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>Tabla de defectos</h3>
      <Error error={err} />
      <Tabla filas={lista} columnas={[{ campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Defecto' },
        { campo: 'activo', titulo: 'Estado', ver: (d) => <button className="secundario" onClick={() => guardar([{ ...d, activo: !d.activo }])}>{d.activo ? 'Activo · desactivar' : 'Inactivo · activar'}</button> }]} />
      <div className="fila">
        <label>Código<input maxLength="10" style={{ width: 100 }} value={f.codigo} onChange={(e) => setF({ ...f, codigo: e.target.value.toUpperCase() })} /></label>
        <label style={{ flex: 2 }}>Defecto<input maxLength="80" value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} /></label>
        <button disabled={!f.codigo || f.nombre.length < 2} onClick={() => guardar([{ ...f, activo: true }])}>Agregar</button>
      </div>
    </div>
  )
}

export function CalidadProduccion() {
  const defectos = useDatos('/manufactura/defectos', null, [])
  const ops = useDatos('/manufactura/ops', null, [])
  const [rango, setRango] = useState({ desde: hoyLocal().slice(0, 8) + '01', hasta: hoyLocal() })
  const d = useDatos('/manufactura/calidad', rango, [rango.desde, rango.hasta])
  const [f, setF] = useState({ op_id: '', fecha: hoyLocal(), etapa: '', inspector: '', revisadas: '', resultado: 'aprobado', observacion: '' })
  const [hallazgos, setHallazgos] = useState([])
  const [err, setErr] = useState(null)
  const vigentes = (ops.datos || []).filter((o) => ['abierta', 'en_proceso'].includes(o.estado))
  const op = useDatos(f.op_id ? `/manufactura/ops/${f.op_id}` : null, null, [f.op_id])
  const activos = (defectos.datos || []).filter((x) => x.activo)
  const cambiar = (i, k, v) => setHallazgos(hallazgos.map((h, j) => (j === i ? { ...h, [k]: v } : h)))
  const registrar = async () => {
    setErr(null)
    try {
      await api(`/manufactura/ops/${f.op_id}/inspecciones`, { metodo: 'POST', cuerpo: { fecha: f.fecha, etapa: f.etapa, inspector: f.inspector, revisadas: Number(f.revisadas),
        resultado: f.resultado, observacion: f.observacion || null, defectos: hallazgos.map((h) => ({ ...h, cantidad: Number(h.cantidad) })) } })
      setHallazgos([]); setF({ ...f, revisadas: '', observacion: '' }); d.cargar(); op.cargar()
    } catch (ex) { setErr(ex) }
  }
  const x = d.datos
  const tot = (k) => (x ? x.por_etapa.reduce((s, r) => s + Number(r[k]), 0) : 0)
  return (
    <>
      <Encabezado titulo="Calidad de producción" descripcion="Inspección en cualquier etapa de la OP. Cada defecto va con su destino: el reproceso sigue en la etapa; la segunda y la merma salen de su proceso y se cuentan en el avance y la liquidación." />
      <TablaDefectos lista={defectos.datos || []} alCambiar={() => defectos.cargar()} />
      <div className="tarjeta">
        <h3>Nueva inspección</h3>
        <Error error={err} />
        <div className="fila">
          <label style={{ flex: 2 }}>OP<select value={f.op_id} onChange={(e) => setF({ ...f, op_id: e.target.value, etapa: '' })}><option value="">Elija…</option>
            {vigentes.map((o) => <option key={o.id} value={o.id}>{o.registro} · {o.producto}</option>)}</select></label>
          <label>Etapa<select value={f.etapa} onChange={(e) => setF({ ...f, etapa: e.target.value })}><option value="">Elija…</option>
            {(op.datos?.ruta || []).map((r) => <option key={r.etapa} value={r.etapa}>{r.nombre} (en proceso {Number(r.en_proceso)})</option>)}</select></label>
          <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
          <label>Inspector (código)<input maxLength="15" style={{ width: 110 }} value={f.inspector} onChange={(e) => setF({ ...f, inspector: e.target.value.toUpperCase() })} /></label>
          <label>Revisadas<input type="number" style={{ width: 90 }} value={f.revisadas} onChange={(e) => setF({ ...f, revisadas: e.target.value })} /></label>
          <label>Resultado<select value={f.resultado} onChange={(e) => setF({ ...f, resultado: e.target.value })}>{Object.entries(RESULTADO).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
        </div>
        {hallazgos.map((h, i) => (
          <div className="fila" key={i}>
            <label>Defecto<select value={h.defecto} onChange={(e) => cambiar(i, 'defecto', e.target.value)}><option value="">Elija…</option>
              {activos.map((a) => <option key={a.codigo} value={a.codigo}>{a.codigo} · {a.nombre}</option>)}</select></label>
            <label>Cantidad<input type="number" style={{ width: 90 }} value={h.cantidad} onChange={(e) => cambiar(i, 'cantidad', e.target.value)} /></label>
            <label>Destino<select value={h.destino} onChange={(e) => cambiar(i, 'destino', e.target.value)}>{Object.entries(DESTINO).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
            <button className="secundario" onClick={() => setHallazgos(hallazgos.filter((_, j) => j !== i))}>Quitar</button>
          </div>))}
        <div className="fila">
          <label style={{ flex: 2 }}>Observación<input maxLength="200" value={f.observacion} onChange={(e) => setF({ ...f, observacion: e.target.value })} /></label>
          <button className="secundario" onClick={() => setHallazgos([...hallazgos, { defecto: '', cantidad: '', destino: 'reproceso' }])}>Agregar defecto</button>
          <button disabled={!f.op_id || !f.etapa || !f.inspector || !f.revisadas || hallazgos.some((h) => !h.defecto || !h.cantidad)} onClick={registrar}>Registrar inspección</button>
        </div>
      </div>
      <div className="fila">
        <label>Desde<input type="date" value={rango.desde} onChange={(e) => setRango({ ...rango, desde: e.target.value })} /></label>
        <label>Hasta<input type="date" value={rango.hasta} onChange={(e) => setRango({ ...rango, hasta: e.target.value })} /></label>
      </div>
      <Error error={d.error} />
      {x && <>
        <div className="grilla">
          <Indicador valor={tot('revisadas')} rotulo="Prendas revisadas" />
          <Indicador valor={tot('revisadas') ? `${(100 * tot('defectuosas') / tot('revisadas')).toFixed(2)} %` : '—'} rotulo="Con defecto" />
          <Indicador valor={tot('segundas')} rotulo="Segundas" />
          <Indicador valor={tot('reprocesos')} rotulo="Reprocesos" />
        </div>
        <h4>Por etapa</h4>
        <Tabla filas={x.por_etapa} columnas={[{ campo: 'etapa', titulo: 'Etapa' }, { campo: 'inspecciones', titulo: 'Inspecciones', num: true }, { campo: 'revisadas', titulo: 'Revisadas', num: true },
          { campo: 'defectuosas', titulo: 'Con defecto', num: true }, { campo: 'defecto_pct', titulo: '% defecto', num: true }, { campo: 'reprocesos', titulo: 'Reproceso', num: true },
          { campo: 'segundas', titulo: 'Segundas', num: true }, { campo: 'mermas', titulo: 'Merma', num: true }, { campo: 'rechazadas', titulo: 'Rechazadas', num: true }]} />
        <h4>Por defecto</h4>
        <Tabla filas={x.por_defecto} columnas={[{ campo: 'defecto', titulo: 'Código' }, { campo: 'nombre', titulo: 'Defecto' }, { campo: 'cantidad', titulo: 'Prendas', num: true }]} />
        <h4>Inspecciones</h4>
        <Tabla filas={x.inspecciones} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'op', titulo: 'OP' }, { campo: 'etapa', titulo: 'Etapa' }, { campo: 'inspector', titulo: 'Inspector' },
          { campo: 'revisadas', titulo: 'Revisadas', num: true }, { campo: 'defectuosas', titulo: 'Con defecto', num: true }, { campo: 'resultado', titulo: 'Resultado', ver: (i) => RESULTADO[i.resultado] },
          { campo: 'defectos', titulo: 'Detalle', ver: (i) => i.defectos.map((h) => `${h.defecto} ${h.cantidad} ${DESTINO[h.destino].toLowerCase()}`).join(', ') }]} />
      </>}
    </>
  )
}
