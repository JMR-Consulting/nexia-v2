// D-208, D-214: drawback · embarques con su plazo de 180 días hábiles, solicitud numerada con su provisión, resolución y tasas por vigencia
import { useState } from 'react'
import { api, descargar, soles, subir } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const usd = (x) => (x == null ? '' : `US$ ${Number(x).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`)
const ESTADO = { por_solicitar: 'Por solicitar', solicitado: 'Solicitado', vencido: 'Vencido' }
const hoy = () => new Date().toISOString().slice(0, 10)
const INSUMO = { dam: '', numeracion: '', serie: '1', descripcion: '', ad_valorem: '', vale_id: '' }
const CLASE = { solicitud: 'Solicitud de restitución', dam_exportacion: 'DAM de exportación', factura_exportacion: 'Factura de exportación',
  dam_importacion: 'DAM de importación', vale_almacen: 'Vale de almacén', factura_taller: 'Factura del taller (producción por encargo)' }

function Insumos({ filas, vales, alCambiar }) {
  const campo = (n, k, v) => alCambiar(filas.map((x, i) => (i === n ? { ...x, [k]: v } : x)))
  return (
    <div className="tabla"><table><thead><tr><th>DAM de importación (régimen 10)</th><th>Numeración</th><th>Serie</th><th>Insumo</th><th>Ad valorem pagado (US$)</th><th>Vale de almacén</th><th></th></tr></thead>
      <tbody>{filas.map((x, n) => (
        <tr key={n}>
          <td><input required pattern="[0-9]{3}-[0-9]{4}-10-[0-9]{6}" placeholder="118-2026-10-054321" value={x.dam} onChange={(e) => campo(n, 'dam', e.target.value)} /></td>
          <td><input required type="date" value={x.numeracion} onChange={(e) => campo(n, 'numeracion', e.target.value)} /></td>
          <td><input required type="number" min="1" max="9999" style={{ width: 70 }} value={x.serie} onChange={(e) => campo(n, 'serie', e.target.value)} /></td>
          <td><input required minLength={3} maxLength={120} value={x.descripcion} onChange={(e) => campo(n, 'descripcion', e.target.value)} /></td>
          <td><input required type="number" step="0.01" min="0.01" value={x.ad_valorem} onChange={(e) => campo(n, 'ad_valorem', e.target.value)} /></td>
          <td><select required value={x.vale_id} onChange={(e) => campo(n, 'vale_id', e.target.value)}><option value="">—</option>
            {vales.map((v) => <option key={v.id} value={v.id}>{v.serie}-{v.numero} · {v.fecha}</option>)}</select></td>
          <td>{filas.length > 1 && <button type="button" className="secundario" onClick={() => alCambiar(filas.filter((_, i) => i !== n))}>Quitar</button>}</td>
        </tr>))}</tbody></table>
      <button type="button" className="secundario" onClick={() => alCambiar([...filas, { ...INSUMO }])}>Agregar insumo</button></div>
  )
}

function Solicitar({ embarques, alGuardar, alCancelar }) {
  const [c, setC] = useState({ solicitud: '', fecha: hoy(), tipo_cambio: '' })
  const [l, setL] = useState(Object.fromEntries(embarques.map((e) => [e.id, { usar: false, subpartida: '', costo_produccion: '', por_encargo: false, insumos: [{ ...INSUMO }] }])))
  const docs = useDatos('/plataforma/documentos', { limite: 500 }, [])
  const vales = (docs.datos || []).filter((d) => d.tipo === 'VS' && d.estado === 'confirmado')
  const [err, setErr] = useState(null)
  const fila = (id, k, v) => setL({ ...l, [id]: { ...l[id], [k]: v } })
  const enviar = async (ev) => {
    ev.preventDefault(); setErr(null)
    const lineas = Object.entries(l).filter(([, x]) => x.usar).map(([embarque_id, x]) => ({ embarque_id, subpartida: x.subpartida, costo_produccion: x.costo_produccion, por_encargo: x.por_encargo,
      insumos: x.insumos.map((i) => ({ ...i, serie: Number(i.serie) })) }))
    try { await api('/comercial/drawback/solicitudes', { metodo: 'POST', cuerpo: { ...c, solicitud: c.solicitud.toUpperCase(), lineas } }); alGuardar() } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={enviar}>
      <Error error={err} />
      <div className="fila">
        <label>N.° de solicitud en SUNAT<input required pattern="[0-9A-Za-z-]{6,30}" value={c.solicitud} onChange={(e) => setC({ ...c, solicitud: e.target.value })} /></label>
        <label style={{ maxWidth: 170 }}>Fecha de numeración<input required type="date" value={c.fecha} onChange={(e) => setC({ ...c, fecha: e.target.value })} /></label>
        <label style={{ maxWidth: 150 }}>Tipo de cambio<input required type="number" step="0.0001" min="0.0001" value={c.tipo_cambio} onChange={(e) => setC({ ...c, tipo_cambio: e.target.value })} /></label>
      </div>
      <div className="tabla"><table><thead><tr><th></th><th>Embarque</th><th>DAM</th><th>Límite</th><th>Subpartida</th><th>Costo de producción (US$)</th><th>Por encargo</th></tr></thead>
        <tbody>{embarques.map((e) => (
          <tr key={e.id}>
            <td><input type="checkbox" checked={l[e.id].usar} onChange={(x) => fila(e.id, 'usar', x.target.checked)} /></td>
            <td>{e.registro} · {e.cliente}</td><td>{e.dam}</td><td>{e.limite}</td>
            <td><input disabled={!l[e.id].usar} required={l[e.id].usar} pattern="[0-9]{10}" value={l[e.id].subpartida} onChange={(x) => fila(e.id, 'subpartida', x.target.value)} /></td>
            <td><input disabled={!l[e.id].usar} required={l[e.id].usar} type="number" step="0.01" min="0.01" value={l[e.id].costo_produccion} onChange={(x) => fila(e.id, 'costo_produccion', x.target.value)} /></td>
            <td><input disabled={!l[e.id].usar} type="checkbox" checked={l[e.id].por_encargo} onChange={(x) => fila(e.id, 'por_encargo', x.target.checked)} /></td>
          </tr>))}</tbody></table></div>
      {embarques.filter((e) => l[e.id].usar).map((e) => (
        <div key={e.id}><h4>Insumo importado del embarque {e.registro}</h4>
          <Insumos filas={l[e.id].insumos} vales={vales} alCambiar={(v) => fila(e.id, 'insumos', v)} /></div>))}
      <p className="nota">El insumo se importa para el consumo con la DAM propia (régimen 10), con ad valorem pagado, dentro de los 36 meses anteriores al embarque, y se consume
        con un vale de almacén. Marque «por encargo» si un taller produjo la prenda: el expediente pedirá su factura.</p>
      <p className="nota">Restitución por embarque: la tasa vigente a la fecha de numeración por el FOB, con tope del 50 % del costo de producción. Al registrar se provisiona
        (cargo 169902, abono 759903) y la cuenta por cobrar a SUNAT pasa a la cartera de Tesorería.</p>
      <div className="fila"><button>Registrar solicitud</button><button type="button" className="secundario" onClick={alCancelar}>Cancelar</button></div>
    </form>
  )
}

function Solicitud({ s, alCambiar, alVolver }) {
  const [r, setR] = useState({ estado: 'aprobada', fecha: hoy(), resolucion: '', aprobado: s.restitucion })
  const [err, setErr] = useState(null)
  const enviar = async (ev) => {
    ev.preventDefault(); setErr(null)
    const cuerpo = r.estado === 'aprobada' ? r : { estado: r.estado, fecha: r.fecha, resolucion: r.resolucion }
    try { await api(`/comercial/drawback/solicitudes/${s.id}/resolucion`, { metodo: 'POST', cuerpo }); alCambiar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo={`Drawback ${s.solicitud}`} descripcion={`${s.registro} · numerada el ${s.fecha} · tasa ${s.tasa} % · tipo de cambio ${s.tipo_cambio}`}>
        <button className="secundario" onClick={alVolver}>Volver</button>
      </Encabezado>
      <Error error={err} />
      <div className="grilla">
        <Indicador valor={usd(s.fob)} rotulo="FOB" />
        <Indicador valor={usd(s.restitucion)} rotulo="Restitución solicitada" />
        <Indicador valor={soles(s.soles)} rotulo="Provisión" />
        <Indicador valor={s.estado === 'numerada' ? 'Numerada' : `${s.estado === 'aprobada' ? 'Aprobada' : 'Rechazada'} · ${s.resolucion}`} rotulo="Estado" />
        {s.aprobado != null && <Indicador valor={usd(s.aprobado)} rotulo="Aprobado" />}
      </div>
      <Tabla filas={s.lineas} columnas={[{ campo: 'embarque', titulo: 'Embarque' }, { campo: 'dam', titulo: 'DAM' }, { campo: 'dam_embarque', titulo: 'Embarque' },
        { campo: 'subpartida', titulo: 'Subpartida' }, { campo: 'fob', titulo: 'FOB', num: true, ver: (x) => usd(x.fob) },
        { campo: 'costo_produccion', titulo: 'Costo de producción', num: true, ver: (x) => usd(x.costo_produccion) },
        { campo: 'insumos', titulo: 'Insumo importado', ver: (x) => x.insumos.map((i) => `${i.dam} s.${i.serie} ${i.descripcion} (${i.vale})`).join(' · ') },
        { campo: 'restitucion', titulo: 'Restitución', num: true, ver: (x) => usd(x.restitucion) }]} />
      <Expediente s={s} />
      {s.estado === 'numerada' && <form className="tarjeta" onSubmit={enviar}>
        <div className="fila">
          <label style={{ maxWidth: 160 }}>Resolución<select value={r.estado} onChange={(e) => setR({ ...r, estado: e.target.value })}><option value="aprobada">Aprobada</option><option value="rechazada">Rechazada</option></select></label>
          <label style={{ maxWidth: 170 }}>Fecha<input required type="date" min={s.fecha} value={r.fecha} onChange={(e) => setR({ ...r, fecha: e.target.value })} /></label>
          <label>N.° de resolución<input required minLength={3} maxLength={60} value={r.resolucion} onChange={(e) => setR({ ...r, resolucion: e.target.value })} /></label>
          {r.estado === 'aprobada' && <label style={{ maxWidth: 170 }}>Aprobado (US$)<input required type="number" step="0.01" min="0" max={s.restitucion} value={r.aprobado} onChange={(e) => setR({ ...r, aprobado: e.target.value })} /></label>}
          <button>Registrar</button>
        </div>
        <p className="nota">Si SUNAT aprueba menos o rechaza, se extorna la diferencia de la provisión (cargo 759903, abono 169902) y se descuenta de la cartera. El abono en cuenta se registra en Tesorería › Cobros.</p>
      </form>}
    </>
  )
}

function Expediente({ s }) {
  const x = useDatos(`/comercial/drawback/solicitudes/${s.id}/expediente`, {}, [s.id, s.estado])
  const [err, setErr] = useState(null)
  const ruta = `/comercial/drawback/solicitudes/${s.id}/sustentos`
  const adjuntar = async (d, archivo) => {
    setErr(null)
    const campos = { clase: d.clase, ...(d.embarque_id ? { embarque_id: d.embarque_id } : {}), ...(d.referencia ? { referencia: d.referencia } : {}) }
    try { await subir(ruta, campos, archivo); x.cargar() } catch (ex) { setErr(ex) }
  }
  const quitar = async (a) => { setErr(null); try { await api(`${ruta}/${a.id}`, { metodo: 'DELETE' }); x.cargar() } catch (ex) { setErr(ex) } }
  if (!x.datos) return <Error error={x.error} />
  return (
    <div className="tarjeta">
      <h3>Expediente {x.datos.completo ? '· completo' : `· falta${x.datos.faltan === 1 ? '' : 'n'} ${x.datos.faltan}`}</h3>
      <Error error={err} />
      <Tabla filas={x.datos.documentos.map((d, n) => ({ ...d, n }))} columnas={[{ campo: 'clase', titulo: 'Documento', ver: (d) => CLASE[d.clase] },
        { campo: 'embarque', titulo: 'Embarque' }, { campo: 'referencia', titulo: 'Referencia' },
        { campo: 'archivos', titulo: 'Archivos', ver: (d) => d.archivos.map((a) => <span key={a.id}><button className="secundario" onClick={() => descargar(`${ruta}/${a.id}`)}>{a.nombre}</button>
          {s.estado === 'numerada' && <button className="secundario" onClick={() => quitar(a)}>Quitar</button>} </span>) },
        { campo: 'n', titulo: '', ver: (d) => <input type="file" accept=".pdf,.jpg,.jpeg,.png,.xml,.eml,.msg" onChange={(e) => e.target.files[0] && adjuntar(d, e.target.files[0])} /> }]} />
      <p className="nota">La revisión documentaria pide la solicitud y, por embarque, la DAM y la factura de exportación, la DAM de importación del insumo, el vale de almacén
        y, si se produjo por encargo, la factura del taller. Sin el expediente completo no se registra la resolución.</p>
    </div>
  )
}

export function Drawback() {
  const [filtro, setFiltro] = useState('por_solicitar')
  const e = useDatos('/comercial/drawback/embarques', filtro ? { estado: filtro } : {}, [filtro])
  const s = useDatos('/comercial/drawback/solicitudes', {}, [])
  const tasas = useDatos('/comercial/drawback/tasas', {}, [])
  const [nueva, setNueva] = useState(false)
  const [sel, setSel] = useState(null)
  const recargar = () => { e.cargar(); s.cargar() }
  if (sel) return <Solicitud s={sel} alVolver={() => setSel(null)} alCambiar={async () => { setSel(await api(`/comercial/drawback/solicitudes/${sel.id}`)); recargar() }} />
  const porSolicitar = (e.datos || []).filter((x) => x.estado_drawback === 'por_solicitar')
  const vigente = (tasas.datos || []).filter((t) => t.desde <= hoy()).slice(-1)[0]
  return (
    <>
      <Encabezado titulo="Drawback" descripcion="Restitución de derechos arancelarios: embarques con su plazo de 180 días hábiles, solicitudes numeradas, provisión y resolución.">
        {filtro === 'por_solicitar' && porSolicitar.length > 0 && <button onClick={() => setNueva(true)}>Nueva solicitud</button>}
      </Encabezado>
      <Error error={e.error || s.error} />
      {vigente && <p className="nota">Tasa vigente: {vigente.tasa} % del FOB desde el {vigente.desde} ({vigente.norma}); tope del 50 % del costo de producción y US$ 20 millones de FOB por subpartida al año.</p>}
      {nueva && <Solicitar embarques={porSolicitar} alGuardar={() => { setNueva(false); recargar() }} alCancelar={() => setNueva(false)} />}
      <div className="fila"><label style={{ maxWidth: 200 }}>Embarques<select value={filtro} onChange={(x) => setFiltro(x.target.value)}><option value="">Todos</option>
        {Object.entries(ESTADO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label></div>
      <Tabla filas={e.datos} columnas={[{ campo: 'registro', titulo: 'Embarque' }, { campo: 'cliente', titulo: 'Cliente' }, { campo: 'dam', titulo: 'DAM' },
        { campo: 'dam_embarque', titulo: 'Embarcado' }, { campo: 'limite', titulo: 'Límite' }, { campo: 'dias_habiles', titulo: 'Días hábiles', num: true },
        { campo: 'estado_drawback', titulo: 'Estado', ver: (x) => ESTADO[x.estado_drawback] + (x.solicitud ? ` · ${x.solicitud}` : '') }]} />
      <h3>Solicitudes</h3>
      <Tabla filas={s.datos} alClic={async (x) => setSel(await api(`/comercial/drawback/solicitudes/${x.id}`))} columnas={[{ campo: 'solicitud', titulo: 'Solicitud' },
        { campo: 'fecha', titulo: 'Numeración' }, { campo: 'fob', titulo: 'FOB', num: true, ver: (x) => usd(x.fob) }, { campo: 'restitucion', titulo: 'Restitución', num: true, ver: (x) => usd(x.restitucion) },
        { campo: 'soles', titulo: 'Provisión', num: true, ver: (x) => soles(x.soles) }, { campo: 'estado', titulo: 'Estado' }, { campo: 'aprobado', titulo: 'Aprobado', num: true, ver: (x) => usd(x.aprobado) }]} />
    </>
  )
}
