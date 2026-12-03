// NEXIA Agroexportación A.1 y A.2 (D-178): fundos, lotes de campo y campañas; ficha del producto (calibres, categorías y parámetros) y defectos;
// ticket de recepción en balanza y calidad de recepción con el reparto de los kilos netos por calibre y categoría.
import { useState } from 'react'
import { api, hoyLocal } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const kg = (v) => (v === null || v === undefined ? '—' : `${Number(v).toLocaleString('es-PE', { minimumFractionDigits: 3, maximumFractionDigits: 3 })} kg`)
const TENENCIA = { propio: 'Propio', alquilado: 'Alquilado', productor: 'Del productor' }
const ESTADO = { por_evaluar: 'Por evaluar', aceptado: 'Aceptado', aceptado_descuento: 'Aceptado con descuento', rechazado: 'Rechazado', anulada: 'Anulada' }
const nulo = (v) => (v === '' || v === undefined ? null : v)
const agricolas = (items) => (items.datos || []).filter((x) => x.tipo === 'agricola')

export function Fundos() {
  const lista = useDatos('/agro/fundos', null, [])
  const items = useDatos('/maestros/items', null, [])
  const [f, setF] = useState({ codigo: '', nombre: '', tenencia: 'propio', tercero_documento: '', ubicacion: '', hectareas: '' })
  const [lote, setLote] = useState(null)
  const [campana, setCampana] = useState(null)
  const [err, setErr] = useState(null)
  const campo = (k, t = 'text') => ({ type: t, value: f[k], onChange: (e) => setF({ ...f, [k]: e.target.value }) })
  const enviar = async (ruta, cuerpo, limpiar) => {
    setErr(null)
    try { await api(ruta, { metodo: 'POST', cuerpo }); limpiar(); lista.cargar() } catch (ex) { setErr(ex) }
  }
  const filas = (lista.datos || []).flatMap((x) => (x.lotes.length ? x.lotes : [null]).map((l) => ({ fundo: x, lote: l, id: `${x.id}-${l ? l.id : ''}` })))
  return (
    <>
      <Encabezado titulo="Fundos, lotes y campañas" descripcion="Fundos propios, alquilados (con su arrendador) o de los productores que acopia. Cada lote de campo lleva su cultivo y hectáreas; los lotes propios o alquilados tienen una campaña abierta desde la siembra." />
      <Error error={err || lista.error} />
      <div className="tarjeta">
        <h3>Nuevo fundo</h3>
        <div className="fila">
          <label style={{ maxWidth: 140 }}>Código<input maxLength="12" {...campo('codigo')} /></label>
          <label style={{ flex: 2 }}>Nombre<input maxLength="80" {...campo('nombre')} /></label>
          <label>Tenencia<select {...campo('tenencia')}>{Object.entries(TENENCIA).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          {f.tenencia !== 'propio' && <label>{f.tenencia === 'alquilado' ? 'RUC o DNI del arrendador' : 'DNI o RUC del productor'}<input maxLength="11" {...campo('tercero_documento')} /></label>}
          <label style={{ flex: 2 }}>Ubicación<input maxLength="120" {...campo('ubicacion')} /></label>
          <label style={{ maxWidth: 120 }}>Hectáreas<input step="0.01" {...campo('hectareas', 'number')} /></label>
        </div>
        <button disabled={!f.codigo || !f.nombre} onClick={() => enviar('/agro/fundos', { ...f, tercero_documento: f.tenencia === 'propio' ? null : f.tercero_documento,
          ubicacion: nulo(f.ubicacion), hectareas: nulo(f.hectareas) }, () => setF({ ...f, codigo: '', nombre: '', tercero_documento: '', ubicacion: '', hectareas: '' }))}>Registrar fundo</button>
      </div>
      {lote && <div className="tarjeta">
        <h3>Nuevo lote en el fundo {lote.fundo.codigo}</h3>
        <div className="fila">
          <label style={{ maxWidth: 140 }}>Código<input maxLength="12" value={lote.codigo} onChange={(e) => setLote({ ...lote, codigo: e.target.value })} /></label>
          <label style={{ flex: 2 }}>Cultivo<select value={lote.item_id} onChange={(e) => setLote({ ...lote, item_id: e.target.value })}><option value="">Elija…</option>
            {agricolas(items).map((p) => <option key={p.id} value={p.id}>{p.codigo} · {p.descripcion}</option>)}</select></label>
          <label>Variedad<input maxLength="40" value={lote.variedad} onChange={(e) => setLote({ ...lote, variedad: e.target.value })} /></label>
          <label style={{ maxWidth: 120 }}>Hectáreas<input type="number" step="0.01" value={lote.hectareas} onChange={(e) => setLote({ ...lote, hectareas: e.target.value })} /></label>
          <button disabled={!lote.codigo || !lote.item_id || !lote.hectareas} onClick={() => enviar(`/agro/fundos/${lote.fundo.id}/lotes`,
            { codigo: lote.codigo, item_id: lote.item_id, variedad: nulo(lote.variedad), hectareas: lote.hectareas }, () => setLote(null))}>Guardar lote</button>
          <button className="secundario" onClick={() => setLote(null)}>Cancelar</button>
        </div>
      </div>}
      {campana && <div className="tarjeta">
        <h3>Nueva campaña del lote {campana.lote.codigo}</h3>
        <div className="fila">
          <label style={{ maxWidth: 140 }}>Campaña<input maxLength="9" placeholder="2026" value={campana.codigo} onChange={(e) => setCampana({ ...campana, codigo: e.target.value })} /></label>
          <label>Siembra<input type="date" value={campana.siembra} onChange={(e) => setCampana({ ...campana, siembra: e.target.value })} /></label>
          <label>Cosecha desde<input type="date" value={campana.cosecha_desde} onChange={(e) => setCampana({ ...campana, cosecha_desde: e.target.value })} /></label>
          <button disabled={!campana.codigo || !campana.siembra} onClick={() => enviar(`/agro/lotes/${campana.lote.id}/campanas`,
            { codigo: campana.codigo, siembra: campana.siembra, cosecha_desde: nulo(campana.cosecha_desde) }, () => setCampana(null))}>Abrir campaña</button>
          <button className="secundario" onClick={() => setCampana(null)}>Cancelar</button>
        </div>
      </div>}
      <Tabla filas={filas} columnas={[{ campo: 'fundo', titulo: 'Fundo', ver: (x) => <b>{x.fundo.codigo} · {x.fundo.nombre}</b> },
        { campo: 'tenencia', titulo: 'Tenencia', ver: (x) => TENENCIA[x.fundo.tenencia] }, { campo: 'tercero', titulo: 'Arrendador o productor', ver: (x) => x.fundo.tercero || '' },
        { campo: 'lote', titulo: 'Lote', ver: (x) => (x.lote ? `${x.lote.codigo} · ${x.lote.producto}${x.lote.variedad ? ` (${x.lote.variedad})` : ''}` : '—') },
        { campo: 'ha', titulo: 'Hectáreas', num: true, ver: (x) => (x.lote ? x.lote.hectareas : x.fundo.hectareas || '') },
        { campo: 'campana', titulo: 'Campaña abierta', ver: (x) => { const c = x.lote && x.lote.campanas.find((y) => y.estado === 'abierta'); return c ? `${c.codigo} · siembra ${c.siembra}` : '' } },
        { campo: 'acciones', titulo: '', ver: (x) => <>
          <button className="secundario" onClick={() => setLote({ fundo: x.fundo, codigo: '', item_id: '', variedad: '', hectareas: '' })}>+ Lote</button>
          {x.lote && x.fundo.tenencia !== 'productor' && !x.lote.campanas.some((y) => y.estado === 'abierta') &&
            <button className="secundario" onClick={() => setCampana({ lote: x.lote, codigo: '', siembra: hoyLocal(), cosecha_desde: '' })}>+ Campaña</button>}</> }]} />
    </>
  )
}

export function FichaProducto() {
  const items = useDatos('/maestros/items', null, [])
  const [item, setItem] = useState('')
  const ficha = useDatos(item ? `/agro/productos/${item}/ficha` : null, null, [item])
  const defectos = useDatos('/agro/defectos', null, [])
  const [texto, setTexto] = useState(null)
  const [err, setErr] = useState(null)
  // edición en texto: una línea por código; los parámetros, código;nombre;unidad;mínimo;máximo
  const aTexto = (f) => ({ calibres: f.calibres.map((x) => `${x.codigo};${x.nombre}`).join('\n'), categorias: f.categorias.map((x) => `${x.codigo};${x.nombre}`).join('\n'),
    parametros: f.parametros.map((x) => [x.codigo, x.nombre, x.unidad, x.minimo || '', x.maximo || ''].join(';')).join('\n'),
    defectos: (defectos.datos || []).map((x) => `${x.codigo};${x.nombre}`).join('\n') })
  const lineas = (t) => t.split('\n').map((l) => l.split(';').map((c) => c.trim())).filter((x) => x[0])
  const guardar = async () => {
    setErr(null)
    try {
      await api(`/agro/productos/${item}/ficha`, { metodo: 'PUT', cuerpo: {
        calibres: lineas(texto.calibres).map(([codigo, nombre]) => ({ codigo, nombre: nombre || codigo })),
        categorias: lineas(texto.categorias).map(([codigo, nombre]) => ({ codigo, nombre: nombre || codigo })),
        parametros: lineas(texto.parametros).map(([codigo, nombre, unidad, minimo, maximo]) => ({ codigo, nombre, unidad, minimo: nulo(minimo), maximo: nulo(maximo) })) } })
      await api('/agro/defectos', { metodo: 'PUT', cuerpo: { defectos: lineas(texto.defectos).map(([codigo, nombre]) => ({ codigo, nombre })) } })
      setTexto(null); ficha.cargar(); defectos.cargar()
    } catch (ex) { setErr(ex) }
  }
  const area = (k, alto = 6) => <textarea rows={alto} value={texto[k]} onChange={(e) => setTexto({ ...texto, [k]: e.target.value })} />
  return (
    <>
      <Encabezado titulo="Ficha del producto y defectos" descripcion="Calibres y categorías del producto (en su orden), parámetros de calidad con su rango (humedad, color ASTA, °Brix…) y la tabla de defectos de la recepción. Al productor se le paga por kilo neto recibido, por calibre y categoría." />
      <Error error={err || ficha.error || defectos.error} />
      <div className="fila">
        <label style={{ flex: 2 }}>Producto agrícola<select value={item} onChange={(e) => { setItem(e.target.value); setTexto(null) }}><option value="">Elija…</option>
          {agricolas(items).map((p) => <option key={p.id} value={p.id}>{p.codigo} · {p.descripcion}</option>)}</select></label>
        {ficha.datos && !texto && <button onClick={() => setTexto(aTexto(ficha.datos))}>Editar ficha y defectos</button>}
      </div>
      {texto && <div className="tarjeta">
        <p>Una línea por código, separada por punto y coma. Parámetros: código;nombre;unidad;mínimo;máximo.</p>
        <div className="fila">
          <label>Calibres{area('calibres')}</label><label>Categorías{area('categorias')}</label>
          <label style={{ flex: 2 }}>Parámetros{area('parametros')}</label><label>Defectos{area('defectos')}</label>
        </div>
        <button onClick={guardar}>Guardar</button><button className="secundario" onClick={() => setTexto(null)}>Cancelar</button>
      </div>}
      {ficha.datos && <div className="grilla">
        <div className="tarjeta"><h3>Calibres</h3><Tabla filas={ficha.datos.calibres} columnas={[{ campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Nombre' }]} /></div>
        <div className="tarjeta"><h3>Categorías</h3><Tabla filas={ficha.datos.categorias} columnas={[{ campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Nombre' }]} /></div>
        <div className="tarjeta"><h3>Parámetros</h3><Tabla filas={ficha.datos.parametros} columnas={[{ campo: 'nombre', titulo: 'Parámetro' }, { campo: 'unidad', titulo: 'Unidad' },
          { campo: 'minimo', titulo: 'Mínimo', num: true }, { campo: 'maximo', titulo: 'Máximo', num: true }]} /></div>
      </div>}
      <h3>Defectos</h3>
      <Tabla filas={defectos.datos} columnas={[{ campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Defecto' }]} />
    </>
  )
}

function CalidadRecepcion({ recepcion, alGuardar }) {
  const ficha = useDatos(`/agro/productos/${recepcion.item_id}/ficha`, null, [recepcion.item_id])
  const defectos = useDatos('/agro/defectos', null, [])
  const q = recepcion.calidad
  const [f, setF] = useState({ fecha: q ? q.fecha : hoyLocal(), muestra: q ? q.muestra : '', dictamen: q ? q.dictamen : 'aceptado', descuento: q?.descuento || '', observacion: q?.observacion || '' })
  const [valores, setValores] = useState(Object.fromEntries((q?.parametros || []).map((x) => [x.codigo, x.valor])))
  const [defs, setDefs] = useState(Object.fromEntries((q?.defectos || []).map((x) => [x.codigo, x.porcentaje])))
  const [clases, setClases] = useState(Object.fromEntries((q?.clases || []).map((x) => [`${x.calibre}|${x.categoria}`, x.porcentaje])))
  const [err, setErr] = useState(null)
  if (!ficha.datos) return <Error error={ficha.error} />
  const suma = Object.values(clases).reduce((s, v) => s + (Number(v) || 0), 0)
  const guardar = async () => {
    setErr(null)
    const llenos = (o) => Object.entries(o).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    const cuerpo = { fecha: f.fecha, muestra: String(f.muestra), dictamen: f.dictamen, descuento: f.dictamen === 'aceptado_descuento' ? String(f.descuento) : null,
      observacion: nulo(f.observacion), parametros: llenos(valores).map(([codigo, valor]) => ({ codigo, valor: String(valor) })),
      defectos: llenos(defs).filter(([, v]) => Number(v) > 0).map(([codigo, porcentaje]) => ({ codigo, porcentaje: String(porcentaje) })),
      clases: llenos(clases).filter(([, v]) => Number(v) > 0).map(([k, porcentaje]) => { const [calibre, categoria] = k.split('|'); return { calibre, categoria, porcentaje: String(porcentaje) } }) }
    try { await api(`/agro/recepciones/${recepcion.id}/calidad`, { metodo: 'PUT', cuerpo }); alGuardar() } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>Calidad de recepción de {recepcion.registro} · {recepcion.producto} · {kg(recepcion.neto)} netos</h3>
      <Error error={err} />
      <div className="fila">
        <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label>Muestra (kg)<input type="number" step="0.001" value={f.muestra} onChange={(e) => setF({ ...f, muestra: e.target.value })} /></label>
        <label>Dictamen<select value={f.dictamen} onChange={(e) => setF({ ...f, dictamen: e.target.value })}>
          <option value="aceptado">Aceptado</option><option value="aceptado_descuento">Aceptado con descuento</option><option value="rechazado">Rechazado</option></select></label>
        {f.dictamen === 'aceptado_descuento' && <label style={{ maxWidth: 130 }}>Descuento %<input type="number" step="0.01" value={f.descuento} onChange={(e) => setF({ ...f, descuento: e.target.value })} /></label>}
        <label style={{ flex: 2 }}>Observación<input maxLength="200" value={f.observacion} onChange={(e) => setF({ ...f, observacion: e.target.value })} /></label>
      </div>
      <div className="fila">
        {ficha.datos.parametros.map((p) => <label key={p.codigo}>{p.nombre} ({p.unidad}){p.minimo || p.maximo ? ` ${p.minimo || ''}–${p.maximo || ''}` : ''}
          <input type="number" step="0.001" value={valores[p.codigo] ?? ''} onChange={(e) => setValores({ ...valores, [p.codigo]: e.target.value })} /></label>)}
        {(defectos.datos || []).map((d) => <label key={d.codigo}>{d.nombre} %<input type="number" step="0.01" value={defs[d.codigo] ?? ''}
          onChange={(e) => setDefs({ ...defs, [d.codigo]: e.target.value })} /></label>)}
      </div>
      {f.dictamen !== 'rechazado' && <>
        <p>Reparto por calibre y categoría (% del neto): suma <b className={Math.abs(suma - 100) > 0.001 ? 'alerta' : ''}>{suma.toFixed(2)} %</b></p>
        <div className="tabla"><table><thead><tr><th>Calibre</th>{ficha.datos.categorias.map((c) => <th key={c.codigo}>{c.nombre}</th>)}</tr></thead>
          <tbody>{ficha.datos.calibres.map((k) => <tr key={k.codigo}><td>{k.nombre}</td>{ficha.datos.categorias.map((c) => <td key={c.codigo}>
            <input style={{ width: 80 }} type="number" step="0.01" value={clases[`${k.codigo}|${c.codigo}`] ?? ''}
              onChange={(e) => setClases({ ...clases, [`${k.codigo}|${c.codigo}`]: e.target.value })} /></td>)}</tr>)}</tbody></table></div>
      </>}
      <button disabled={!f.muestra} onClick={guardar}>Guardar calidad</button>
    </div>
  )
}

export function RecepcionBalanza() {
  const [periodo, setPeriodo] = useState({ desde: `${hoyLocal().slice(0, 7)}-01`, hasta: hoyLocal() })
  const lista = useDatos('/agro/recepciones', periodo, [periodo.desde, periodo.hasta])
  const items = useDatos('/maestros/items', null, [])
  const fundos = useDatos('/agro/fundos', null, [])
  const vacio = { fecha: hoyLocal(), origen: 'acopio', productor_documento: '', fundo_id: '', campana_id: '', item_id: '', variedad: '', guia: '', placa: '', envase: 'Jabas', envases: '', peso_bruto: '', tara: '0' }
  const [f, setF] = useState(vacio)
  const [sel, setSel] = useState(null)
  const [err, setErr] = useState(null)
  const campo = (k, t = 'text') => ({ type: t, value: f[k], onChange: (e) => setF({ ...f, [k]: e.target.value }) })
  const campanas = (fundos.datos || []).filter((x) => x.tenencia !== 'productor').flatMap((x) => x.lotes.flatMap((l) => l.campanas.filter((c) => c.estado === 'abierta')
    .map((c) => ({ id: c.id, texto: `${x.codigo} · ${l.codigo} · ${l.producto} · campaña ${c.codigo}`, item_id: l.item_id }))))
  const delProductor = (fundos.datos || []).filter((x) => x.tenencia === 'productor' && x.tercero_documento === f.productor_documento)
  const neto = (Number(f.peso_bruto) || 0) - (Number(f.tara) || 0)
  const registrar = async () => {
    setErr(null)
    const acopio = f.origen === 'acopio'
    const cuerpo = { fecha: f.fecha, origen: f.origen, productor_documento: acopio ? f.productor_documento : null, fundo_id: acopio ? nulo(f.fundo_id) : null,
      campana_id: acopio ? null : f.campana_id, item_id: acopio ? f.item_id : campanas.find((c) => c.id === f.campana_id)?.item_id, variedad: nulo(f.variedad),
      guia: nulo(f.guia), placa: nulo(f.placa), envase: f.envase, envases: Number(f.envases), peso_bruto: String(f.peso_bruto), tara: String(f.tara || 0) }
    try { await api('/agro/recepciones', { metodo: 'POST', cuerpo }); setF({ ...vacio, fecha: f.fecha, origen: f.origen }); lista.cargar() } catch (ex) { setErr(ex) }
  }
  const abrir = async (x) => { setErr(null); try { setSel(await api(`/agro/recepciones/${x.id}`)) } catch (ex) { setErr(ex) } }
  const filas = lista.datos || []
  return (
    <>
      <Encabezado titulo="Recepción en balanza" descripcion="Ticket de balanza del producto que entra a planta: del productor (acopio, con su guía de remisión) o de la cosecha de un lote propio o alquilado (con su campaña). El número del ticket es el código del lote de recepción." />
      <Error error={err || lista.error} />
      <div className="fila">
        <label>Desde<input type="date" value={periodo.desde} onChange={(e) => setPeriodo({ ...periodo, desde: e.target.value })} /></label>
        <label>Hasta<input type="date" value={periodo.hasta} onChange={(e) => setPeriodo({ ...periodo, hasta: e.target.value })} /></label>
      </div>
      <div className="grilla">
        <Indicador valor={filas.length} rotulo="Tickets" />
        <Indicador valor={kg(filas.filter((x) => x.estado !== 'anulada').reduce((s, x) => s + Number(x.neto), 0))} rotulo="Kilos netos recibidos" />
        <Indicador valor={filas.filter((x) => x.estado === 'por_evaluar').length} rotulo="Por evaluar calidad" tono={filas.some((x) => x.estado === 'por_evaluar') ? 'alerta' : undefined} />
        <Indicador valor={filas.filter((x) => x.estado === 'rechazado').length} rotulo="Rechazados" />
      </div>
      <div className="tarjeta">
        <h3>Nuevo ticket</h3>
        <div className="fila">
          <label>Fecha<input {...campo('fecha', 'date')} /></label>
          <label>Origen<select {...campo('origen')}><option value="acopio">Acopio a productor</option><option value="propio">Cosecha propia o de terreno alquilado</option></select></label>
          {f.origen === 'acopio' ? <>
            <label>DNI o RUC del productor<input maxLength="11" {...campo('productor_documento')} /></label>
            <label>Fundo del productor<select {...campo('fundo_id')}><option value="">—</option>{delProductor.map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.nombre}</option>)}</select></label>
            <label style={{ flex: 2 }}>Producto<select {...campo('item_id')}><option value="">Elija…</option>
              {agricolas(items).map((p) => <option key={p.id} value={p.id}>{p.codigo} · {p.descripcion}</option>)}</select></label>
            <label>Guía de remisión<input maxLength="13" placeholder="EG01-125" {...campo('guia')} /></label>
          </> : <label style={{ flex: 3 }}>Lote y campaña<select {...campo('campana_id')}><option value="">Elija…</option>{campanas.map((c) => <option key={c.id} value={c.id}>{c.texto}</option>)}</select></label>}
        </div>
        <div className="fila">
          <label>Variedad<input maxLength="40" {...campo('variedad')} /></label>
          <label style={{ maxWidth: 120 }}>Placa<input maxLength="8" {...campo('placa')} /></label>
          <label style={{ maxWidth: 140 }}>Envase<input maxLength="20" {...campo('envase')} /></label>
          <label style={{ maxWidth: 110 }}>Cantidad<input min="1" {...campo('envases', 'number')} /></label>
          <label>Peso bruto (kg)<input step="0.001" {...campo('peso_bruto', 'number')} /></label>
          <label>Tara (kg)<input step="0.001" {...campo('tara', 'number')} /></label>
          <label>Neto<input readOnly value={neto > 0 ? kg(neto) : ''} /></label>
        </div>
        <button disabled={!f.peso_bruto || !f.envases || (f.origen === 'acopio' ? !f.item_id || !f.productor_documento || !f.guia : !f.campana_id)} onClick={registrar}>Registrar ticket</button>
      </div>
      {sel && <CalidadRecepcion key={sel.id} recepcion={sel} alGuardar={() => { setSel(null); lista.cargar() }} />}
      <Tabla filas={lista.datos} alClic={abrir} columnas={[{ campo: 'registro', titulo: 'Ticket', ver: (x) => <b>{x.registro}</b> }, { campo: 'fecha', titulo: 'Fecha' },
        { campo: 'origen', titulo: 'Origen', ver: (x) => (x.origen === 'acopio' ? x.productor : `${x.fundo} · ${x.lote_campo} · ${x.campana}`) },
        { campo: 'producto', titulo: 'Producto' }, { campo: 'guia', titulo: 'Guía' }, { campo: 'envases', titulo: 'Envases', num: true, ver: (x) => `${x.envases} ${x.envase}` },
        { campo: 'neto', titulo: 'Neto', num: true, ver: (x) => kg(x.neto) }, { campo: 'estado', titulo: 'Calidad', ver: (x) => ESTADO[x.estado] }]} />
    </>
  )
}
