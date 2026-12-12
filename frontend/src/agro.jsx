// NEXIA Agroexportación A.1 y A.2 (D-178): fundos, lotes de campo y campañas; ficha del producto (calibres, categorías y parámetros) y defectos;
// ticket de recepción en balanza y calidad de recepción con el reparto de los kilos netos por calibre y categoría.
import { useState } from 'react'
import { api, descargar, hoyLocal, soles } from './api.js'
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
          <label style={{ maxWidth: 200 }}>Cultivo<select value={lote.cultivo || 'anual'} onChange={(e) => setLote({ ...lote, cultivo: e.target.value })}><option value="anual">Anual o estacional (231101)</option><option value="permanente">Plantación permanente (352201)</option></select></label>
          <button disabled={!lote.codigo || !lote.item_id || !lote.hectareas} onClick={() => enviar(`/agro/fundos/${lote.fundo.id}/lotes`,
            { codigo: lote.codigo, item_id: lote.item_id, variedad: nulo(lote.variedad), hectareas: lote.hectareas, cultivo: lote.cultivo || 'anual' }, () => setLote(null))}>Guardar lote</button>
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

// D-200: el ítem de la fruta de cosecha propia del producto; su costo (valor razonable, NIC 41) no se promedia con el de la fruta comprada
function FrutaPropia({ item, items }) {
  const d = useDatos(`/agro/productos/${item}/fruta-propia`, null, [item])
  const [elegido, setElegido] = useState('')
  const [err, setErr] = useState(null)
  const guardar = async () => {
    setErr(null)
    try { await api(`/agro/productos/${item}/fruta-propia`, { metodo: 'PUT', cuerpo: { item_propio_id: elegido } }); setElegido(''); d.cargar() } catch (ex) { setErr(ex) }
  }
  if (!d.datos) return <Error error={d.error} />
  return (
    <div className="tarjeta">
      <h3 className="titulo-bloque">Fruta de cosecha propia</h3>
      <Error error={err} />
      <p>{d.datos.item_propio ? <>La cosecha propia entra al kárdex como <b>{d.datos.item_propio}</b> · {d.datos.descripcion_propio}, con su propio costo.</>
        : 'Sin ítem de fruta propia: la cosecha propia no se puede valorizar hasta registrarlo.'}</p>
      <div className="fila">
        <label style={{ flex: 2 }}>Ítem de la fruta propia (misma unidad, rubro almacenable)<select value={elegido} onChange={(e) => setElegido(e.target.value)}><option value="">Elija…</option>
          {(items.datos || []).filter((x) => x.id !== item).map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
        <button disabled={!elegido} onClick={guardar}>Guardar</button>
      </div>
    </div>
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
      </div>
      {item && <FrutaPropia item={item} items={items} />}
      <div className="fila">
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
      {item && <Precios item={item} />}
    </>
  )
}

function Precios({ item }) {
  const lista = useDatos(`/agro/productos/${item}/precios`, null, [item])
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const guardar = async () => {
    setErr(null)
    const precios = f.texto.split('\n').map((l) => l.split(';').map((c) => c.trim())).filter((x) => x[0]).map(([calibre, categoria, precio]) => ({ calibre, categoria, precio }))
    try { await api(`/agro/productos/${item}/precios`, { metodo: 'PUT', cuerpo: { desde: f.desde, precios } }); setF(null); lista.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <h3>Precios al productor (por kilo neto, sin IGV)</h3>
      <Error error={err || lista.error} />
      {!f && <button onClick={() => setF({ desde: hoyLocal(), texto: '' })}>Nueva lista de precios</button>}
      {f && <div className="tarjeta">
        <p>Una línea por calibre y categoría: calibre;categoría;precio. El descuento por calidad rebaja este precio al liquidar.</p>
        <div className="fila"><label>Vigente desde<input type="date" value={f.desde} onChange={(e) => setF({ ...f, desde: e.target.value })} /></label>
          <label style={{ flex: 3 }}>Precios<textarea rows={6} value={f.texto} onChange={(e) => setF({ ...f, texto: e.target.value })} /></label></div>
        <button onClick={guardar}>Guardar lista</button><button className="secundario" onClick={() => setF(null)}>Cancelar</button>
      </div>}
      <Tabla filas={lista.datos} columnas={[{ campo: 'desde', titulo: 'Desde' }, { campo: 'calibre', titulo: 'Calibre' }, { campo: 'categoria', titulo: 'Categoría' },
        { campo: 'precio', titulo: 'S/ por kg', num: true }]} />
    </>
  )
}

const COMPROBANTE = { '01': 'Factura', '04': 'Liquidación de compra' }

export function LiquidacionesProductor() {
  const [periodo, setPeriodo] = useState({ desde: `${hoyLocal().slice(0, 7)}-01`, hasta: hoyLocal() })
  const lista = useDatos('/agro/liquidaciones', periodo, [periodo.desde, periodo.hasta])
  const vacio = { fecha: hoyLocal(), productor_documento: '', comprobante: '01', serie: '', numero: '', afectacion: 'gravado', detraccion_codigo: '', almacen: '' }
  const [f, setF] = useState(vacio)
  const [desde, setDesde] = useState(`${hoyLocal().slice(0, 4)}-01-01`)
  const recepciones = useDatos(f.productor_documento.length >= 8 ? '/agro/recepciones' : null, { desde, hasta: hoyLocal() }, [f.productor_documento, desde])
  const [marcadas, setMarcadas] = useState({})
  const [previa, setPrevia] = useState(null)
  const [err, setErr] = useState(null)
  const campo = (k) => ({ value: f[k], onChange: (e) => { setF({ ...f, [k]: e.target.value }); setPrevia(null) } })
  const pendientes = (recepciones.datos || []).filter((x) => x.productor_documento === f.productor_documento && !x.liquidacion && ['aceptado', 'aceptado_descuento'].includes(x.estado))
  const cuerpo = () => ({ ...f, detraccion_codigo: nulo(f.detraccion_codigo), almacen: nulo(f.almacen), recepciones: Object.keys(marcadas).filter((k) => marcadas[k]) })
  const calcular = async () => { setErr(null); try { setPrevia(await api('/agro/liquidaciones/vista-previa', { metodo: 'POST', cuerpo: cuerpo() })) } catch (ex) { setErr(ex) } }
  const registrar = async () => {
    setErr(null)
    try { await api('/agro/liquidaciones', { metodo: 'POST', cuerpo: cuerpo() }); setPrevia(null); setMarcadas({}); setF({ ...vacio, fecha: f.fecha }); lista.cargar(); recepciones.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Liquidación al productor" descripcion="Se paga por kilo neto recibido, por calibre y categoría, al precio de la lista vigente a la fecha de la recepción, rebajado por el descuento de calidad. Con factura del acopiador o con liquidación de compra (la empresa retiene el IGV y lo paga a SUNAT). La detracción se calcula sobre el total. Pasa a Por pagar y al asiento." />
      <Error error={err || lista.error} />
      <div className="tarjeta">
        <h3>Nueva liquidación</h3>
        <div className="fila">
          <label>Fecha<input type="date" {...campo('fecha')} /></label>
          <label>DNI o RUC del productor<input maxLength="11" {...campo('productor_documento')} /></label>
          <label>Comprobante<select {...campo('comprobante')}>{Object.entries(COMPROBANTE).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          <label style={{ maxWidth: 100 }}>Serie<input maxLength="4" {...campo('serie')} /></label>
          <label style={{ maxWidth: 130 }}>Número<input maxLength="8" {...campo('numero')} /></label>
          <label>IGV<select {...campo('afectacion')}><option value="gravado">Gravado</option><option value="exonerado">Exonerado</option></select></label>
          <label style={{ maxWidth: 140 }}>Detracción<input maxLength="3" placeholder="032" {...campo('detraccion_codigo')} /></label>
          <label style={{ maxWidth: 160 }}>Almacén<input maxLength="20" {...campo('almacen')} /></label>
        </div>
        <div className="fila"><label>Recepciones desde<input type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></label></div>
        <Tabla filas={pendientes} columnas={[{ campo: 'sel', titulo: '', ver: (x) => <input type="checkbox" checked={!!marcadas[x.id]} onChange={(e) => { setMarcadas({ ...marcadas, [x.id]: e.target.checked }); setPrevia(null) }} /> },
          { campo: 'registro', titulo: 'Ticket' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'producto', titulo: 'Producto' }, { campo: 'guia', titulo: 'Guía' },
          { campo: 'neto', titulo: 'Neto', num: true, ver: (x) => kg(x.neto) }, { campo: 'estado', titulo: 'Calidad', ver: (x) => ESTADO[x.estado] }]} />
        <button disabled={!Object.values(marcadas).some(Boolean) || !f.serie || !f.numero} onClick={calcular}>Calcular</button>
        {previa && <>
          <Tabla filas={previa.lineas.map((x, i) => ({ ...x, id: i }))} columnas={[{ campo: 'recepcion', titulo: 'Ticket' }, { campo: 'calibre', titulo: 'Calibre' }, { campo: 'categoria', titulo: 'Categoría' },
            { campo: 'kilos', titulo: 'Kilos', num: true, ver: (x) => kg(x.kilos) }, { campo: 'precio', titulo: 'Precio', num: true }, { campo: 'descuento', titulo: 'Desc. %', num: true },
            { campo: 'importe', titulo: 'Importe', num: true, ver: (x) => soles(x.importe) }]} />
          <div className="grilla">
            <Indicador valor={`S/ ${soles(previa.base)}`} rotulo="Valor" /><Indicador valor={`S/ ${soles(previa.igv)}`} rotulo={previa.comprobante === '04' ? 'IGV retenido (401113)' : 'IGV'} />
            <Indicador valor={`S/ ${soles(previa.total)}`} rotulo="Total" /><Indicador valor={`S/ ${soles(previa.a_pagar)}`} rotulo="A pagar al productor" />
            {previa.detraccion && <Indicador valor={`S/ ${soles(previa.detraccion)}`} rotulo={`Detracción ${previa.detraccion_codigo}`} />}
          </div>
          <button onClick={registrar}>Registrar liquidación</button>
        </>}
      </div>
      <div className="fila">
        <label>Desde<input type="date" value={periodo.desde} onChange={(e) => setPeriodo({ ...periodo, desde: e.target.value })} /></label>
        <label>Hasta<input type="date" value={periodo.hasta} onChange={(e) => setPeriodo({ ...periodo, hasta: e.target.value })} /></label>
      </div>
      <Tabla filas={lista.datos} columnas={[{ campo: 'registro', titulo: 'Liquidación', ver: (x) => <b>{x.registro}</b> }, { campo: 'fecha', titulo: 'Fecha' },
        { campo: 'productor', titulo: 'Productor' }, { campo: 'numero', titulo: 'Comprobante', ver: (x) => `${COMPROBANTE[x.comprobante]} ${x.numero}` },
        { campo: 'total', titulo: 'Total', num: true, ver: (x) => soles(x.total) }, { campo: 'a_pagar', titulo: 'A pagar', num: true, ver: (x) => soles(x.a_pagar) },
        { campo: 'detraccion', titulo: 'Detracción', num: true, ver: (x) => (x.detraccion ? soles(x.detraccion) : '') }]} />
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

// ---- A.4: orden de proceso (packing) y su costo (D-184) ----
function DetalleProceso({ id, alCambiar }) {
  const d = useDatos(`/agro/procesos/${id}`, null, [id])
  const pres = useDatos('/agro/presentaciones', null, [])
  const recs = useDatos('/agro/recepciones', { desde: '2026-01-01', hasta: hoyLocal() }, [id])
  const items = useDatos('/maestros/items', null, [])
  const [vale, setVale] = useState({ fecha: hoyLocal(), recepcion_id: '', kilos: '', almacen: 'PRINCIPAL' })
  const [parte, setParte] = useState({ fecha: hoyLocal(), presentacion: '', calibre: '', categoria: '', cajas: '', nacional: '', desecho: '' })
  const [cierre, setCierre] = useState({ fecha: hoyLocal(), almacen: 'PRINCIPAL', descarte_item_id: '', valor_kilo_nacional: '' })
  const [err, setErr] = useState(null)
  const p = d.datos
  if (!p) return <Error error={d.error} />
  const hacer = async (ruta, cuerpo) => {
    setErr(null)
    try { await api(`/agro/procesos/${id}/${ruta}`, { metodo: 'POST', cuerpo }); d.cargar(); alCambiar() } catch (ex) { setErr(ex) }
  }
  const aceptadas = (recs.datos || []).filter((r) => r.item_id === p.item_id && ['aceptado', 'aceptado_descuento'].includes(r.estado))
  const abierta = p.estado === 'abierta'
  const c = p.cierre
  const kg = (v) => `${Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 })} kg`
  return (
    <div className="tarjeta">
      <h3>Orden de proceso {p.registro} · {p.producto} · {p.estado}</h3>
      <Error error={err} />
      <div className="grilla">
        <Indicador rotulo="Entró" valor={kg(p.kilos_entrada)} /><Indicador rotulo="En cajas" valor={kg(p.kilos_cajas)} />
        <Indicador rotulo="Descarte" valor={kg(p.kilos_descarte)} />
        <Indicador rotulo="Rendimiento" valor={Number(p.kilos_entrada) ? `${(100 * p.kilos_cajas / p.kilos_entrada).toFixed(1)} %` : '—'} />
      </div>
      <h4>Lotes de recepción</h4>
      <Tabla filas={p.lotes} columnas={[{ campo: 'recepcion', titulo: 'Recepción' }, { campo: 'vale', titulo: 'Vale' }, { campo: 'fecha', titulo: 'Fecha' },
        { campo: 'kilos', titulo: 'Kilos', num: true }, { campo: 'costo', titulo: 'Costo S/', num: true, ver: (x) => soles(x.costo) }]} />
      {abierta && (
        <div className="fila">
          <label style={{ flex: 2 }}>Recepción aceptada<select value={vale.recepcion_id} onChange={(e) => setVale({ ...vale, recepcion_id: e.target.value })}><option value="">Elija…</option>
            {aceptadas.map((r) => <option key={r.id} value={r.id}>{r.registro} · {r.productor || r.fundo} · {r.neto} kg</option>)}</select></label>
          <label>Kilos<input type="number" step="0.001" value={vale.kilos} onChange={(e) => setVale({ ...vale, kilos: e.target.value })} /></label>
          <label>Almacén<input value={vale.almacen} onChange={(e) => setVale({ ...vale, almacen: e.target.value })} /></label>
          <label>Fecha<input type="date" value={vale.fecha} onChange={(e) => setVale({ ...vale, fecha: e.target.value })} /></label>
          <button disabled={!vale.recepcion_id || !vale.kilos} onClick={() => hacer('lotes', { ...vale, kilos: String(vale.kilos) })}>Vale al proceso</button>
        </div>)}
      <h4>Producción</h4>
      <Tabla filas={p.cajas} columnas={[{ campo: 'presentacion', titulo: 'Presentación' }, { campo: 'calibre', titulo: 'Calibre' }, { campo: 'categoria', titulo: 'Categoría' },
        { campo: 'cajas', titulo: 'Cajas', num: true }, { campo: 'kilos', titulo: 'Kilos', num: true }]} />
      <Tabla filas={p.descarte} columnas={[{ campo: 'destino', titulo: 'Descarte', ver: (x) => (x.destino === 'nacional' ? 'Mercado nacional' : 'Desecho') }, { campo: 'kilos', titulo: 'Kilos', num: true }]} />
      {abierta && (
        <div className="fila">
          <label>Presentación<select value={parte.presentacion} onChange={(e) => setParte({ ...parte, presentacion: e.target.value })}><option value="">—</option>
            {(pres.datos || []).map((x) => <option key={x.codigo} value={x.codigo}>{x.nombre}</option>)}</select></label>
          <label>Calibre<input maxLength="10" value={parte.calibre} onChange={(e) => setParte({ ...parte, calibre: e.target.value })} /></label>
          <label>Categoría<input maxLength="10" value={parte.categoria} onChange={(e) => setParte({ ...parte, categoria: e.target.value })} /></label>
          <label>Cajas<input type="number" min="1" value={parte.cajas} onChange={(e) => setParte({ ...parte, cajas: e.target.value })} /></label>
          <label>Descarte nacional kg<input type="number" step="0.001" value={parte.nacional} onChange={(e) => setParte({ ...parte, nacional: e.target.value })} /></label>
          <label>Desecho kg<input type="number" step="0.001" value={parte.desecho} onChange={(e) => setParte({ ...parte, desecho: e.target.value })} /></label>
          <button onClick={() => hacer('produccion', { fecha: parte.fecha,
            cajas: parte.presentacion && Number(parte.cajas) > 0 ? [{ presentacion: parte.presentacion, calibre: parte.calibre || null, categoria: parte.categoria || null, cajas: Number(parte.cajas) }] : [],
            descarte: [['nacional', parte.nacional], ['desecho', parte.desecho]].filter(([, k]) => Number(k) > 0).map(([destino, k]) => ({ destino, kilos: String(k) })) })}>
            Registrar parte</button>
        </div>)}
      {abierta && (
        <div className="fila">
          <label>Fecha de cierre<input type="date" value={cierre.fecha} onChange={(e) => setCierre({ ...cierre, fecha: e.target.value })} /></label>
          <label>Almacén de cajas<input value={cierre.almacen} onChange={(e) => setCierre({ ...cierre, almacen: e.target.value })} /></label>
          <label>Ítem del descarte vendible<select value={cierre.descarte_item_id} onChange={(e) => setCierre({ ...cierre, descarte_item_id: e.target.value })}><option value="">—</option>
            {(items.datos || []).map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
          <label>Precio de mercado del descarte S/ por kg<input type="number" step="0.0001" value={cierre.valor_kilo_nacional} onChange={(e) => setCierre({ ...cierre, valor_kilo_nacional: e.target.value })} /></label>
          <button onClick={() => hacer('cierre', { fecha: cierre.fecha, almacen: cierre.almacen, descarte_item_id: cierre.descarte_item_id || null,
            valor_kilo_nacional: cierre.valor_kilo_nacional ? String(cierre.valor_kilo_nacional) : null })}>Cerrar al costo real</button>
        </div>)}
      {c && (
        <>
          <h4>Cierre {c.registro} del {c.fecha}</h4>
          <Tabla filas={[c]} columnas={[{ campo: 'material', titulo: 'Producto y materiales', num: true, ver: (x) => soles(x.material) }, { campo: 'mano_obra', titulo: 'Mano de obra', num: true, ver: (x) => soles(x.mano_obra) },
            { campo: 'servicio', titulo: 'Servicios', num: true, ver: (x) => soles(x.servicio) }, { campo: 'cif', titulo: 'CIF', num: true, ver: (x) => soles(Number(x.cif_variable) + Number(x.cif_fijo)) },
            { campo: 'costo_descarte', titulo: 'Descarte (VNR)', num: true, ver: (x) => soles(x.costo_descarte) }, { campo: 'costo_cajas', titulo: 'Costo de las cajas', num: true, ver: (x) => soles(x.costo_cajas) },
            { campo: 'merma', titulo: 'Merma', num: true, ver: (x) => kg(x.merma) }, { campo: 'costo_kilo', titulo: 'S/ por kilo exportable', num: true }]} />
        </>)}
    </div>
  )
}

export function ProcesoPacking() {
  const items = useDatos('/maestros/items', null, [])
  const lista = useDatos('/agro/procesos', null, [])
  const [nuevo, setNuevo] = useState({ fecha: hoyLocal(), item_id: '' })
  const [sel, setSel] = useState(null)
  const [err, setErr] = useState(null)
  const crear = async () => {
    setErr(null)
    try { const x = await api('/agro/procesos', { metodo: 'POST', cuerpo: nuevo }); lista.cargar(); setSel(x.id) } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Proceso y empaque" descripcion="La orden de proceso toma producto de los lotes de recepción aceptados (vale desde el kárdex), produce cajas por presentación, calibre y categoría y deja descarte y merma. La mano de obra, el empaque, los servicios y los CIF se cargan a su objeto de costo; al cerrarla el descarte vendible entra a su precio de mercado y el resto del costo va a las cajas." />
      <Error error={err || lista.error} />
      <div className="fila">
        <label style={{ flex: 2 }}>Producto agrícola<select value={nuevo.item_id} onChange={(e) => setNuevo({ ...nuevo, item_id: e.target.value })}><option value="">Elija…</option>
          {(items.datos || []).filter((x) => x.tipo === 'agricola').map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
        <label>Fecha<input type="date" value={nuevo.fecha} onChange={(e) => setNuevo({ ...nuevo, fecha: e.target.value })} /></label>
        <button disabled={!nuevo.item_id} onClick={crear}>Abrir orden de proceso</button>
      </div>
      <Tabla alClic={(x) => setSel(x.id)} filas={lista.datos} columnas={[{ campo: 'registro', titulo: 'Orden' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'producto', titulo: 'Producto' },
        { campo: 'kilos_entrada', titulo: 'Entró kg', num: true }, { campo: 'kilos_cajas', titulo: 'En cajas kg', num: true }, { campo: 'estado', titulo: 'Estado' }]} />
      {sel && <DetalleProceso id={sel} alCambiar={() => lista.cargar()} />}
    </>
  )
}

export function Presentaciones() {
  const d = useDatos('/agro/presentaciones', null, [])
  const items = useDatos('/maestros/items', null, [])
  const [filas, setFilas] = useState(null)
  const [err, setErr] = useState(null)
  const lista = filas || d.datos || []
  const cambiar = (i, k, v) => setFilas(lista.map((x, j) => (j === i ? { ...x, [k]: v } : x)))
  const guardar = async () => {
    setErr(null)
    try {
      await api('/agro/presentaciones', { metodo: 'PUT', cuerpo: { presentaciones: lista.map((x) => ({ codigo: x.codigo, nombre: x.nombre, item_id: x.item_id, kilos_caja: String(x.kilos_caja) })) } })
      setFilas(null); d.cargar()
    } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Presentaciones de caja" descripcion="Caja o envase de venta: el producto terminado con el que entra al kárdex y sus kilos por caja. Una presentación ya producida no se quita." />
      <Error error={err || d.error} />
      <div className="tabla"><table>
        <thead><tr><th>Código</th><th>Nombre</th><th>Producto terminado</th><th className="n">Kilos por caja</th><th /></tr></thead>
        <tbody>{lista.map((x, i) => (
          <tr key={i}>
            <td><input style={{ width: 100 }} maxLength="12" value={x.codigo} onChange={(e) => cambiar(i, 'codigo', e.target.value.toUpperCase())} /></td>
            <td><input maxLength="80" value={x.nombre} onChange={(e) => cambiar(i, 'nombre', e.target.value)} /></td>
            <td><select value={x.item_id} onChange={(e) => cambiar(i, 'item_id', e.target.value)}><option value="">Elija…</option>
              {(items.datos || []).filter((y) => y.tipo !== 'servicio').map((y) => <option key={y.id} value={y.id}>{y.codigo} · {y.descripcion}</option>)}</select></td>
            <td className="n"><input type="number" step="0.001" style={{ width: 90 }} value={x.kilos_caja} onChange={(e) => cambiar(i, 'kilos_caja', e.target.value)} /></td>
            <td><button className="secundario" onClick={() => setFilas(lista.filter((_, j) => j !== i))}>Quitar</button></td>
          </tr>))}</tbody>
      </table></div>
      <div className="fila">
        <button className="secundario" onClick={() => setFilas([...lista, { codigo: '', nombre: '', item_id: '', kilos_caja: '' }])}>Agregar</button>
        <button disabled={!filas} onClick={guardar}>Guardar presentaciones</button>
      </div>
    </>
  )
}

// ---- A.6: pallets y despacho (D-185) ----
export function PalletsDespacho() {
  const pallets = useDatos('/agro/pallets', null, [])
  const procesos = useDatos('/agro/procesos', { estado: 'cerrada' }, [])
  const hoy = hoyLocal()
  const despachos = useDatos('/agro/despachos', { desde: `${hoy.slice(0, 4)}-01-01`, hasta: hoy }, [])
  const [pal, setPal] = useState({ codigo: '', fecha: hoy, camara: '', proceso_id: '', presentacion: '', calibre: '', categoria: '', cajas: '' })
  const [des, setDes] = useState({ fecha: hoy, contenedor: '', precinto: '', termografo: '', certificado_fitosanitario: '', certificado_origen: '', cliente_documento: '', puerto_destino: '' })
  const [sel, setSel] = useState([])
  const [ver, setVer] = useState(null)
  const [err, setErr] = useState(null)
  const det = useDatos(ver ? `/agro/pallets/${ver}` : null, null, [ver])
  const proc = useDatos(pal.proceso_id ? `/agro/procesos/${pal.proceso_id}` : null, null, [pal.proceso_id])
  const nulo = (v) => v || null
  const armar = async () => {
    setErr(null)
    try {
      await api('/agro/pallets', { metodo: 'POST', cuerpo: { codigo: pal.codigo, fecha: pal.fecha, camara: nulo(pal.camara), cajas: [{ proceso_id: pal.proceso_id, presentacion: pal.presentacion,
        calibre: nulo(pal.calibre), categoria: nulo(pal.categoria), cajas: Number(pal.cajas) }] } })
      setPal({ ...pal, codigo: '', cajas: '' }); pallets.cargar()
    } catch (ex) { setErr(ex) }
  }
  const despachar = async () => {
    setErr(null)
    try {
      await api('/agro/despachos', { metodo: 'POST', cuerpo: { ...Object.fromEntries(Object.entries(des).map(([k, v]) => [k, nulo(v)])), pallets: sel } })
      setSel([]); pallets.cargar(); despachos.cargar()
    } catch (ex) { setErr(ex) }
  }
  const libres = (pallets.datos || []).filter((p) => !p.despacho)
  const clase = (x) => `${x.presentacion}|${x.calibre || ''}|${x.categoria || ''}`
  return (
    <>
      <Encabezado titulo="Pallets y despacho" descripcion="Pallets con cajas de órdenes de proceso cerradas y despacho en contenedor con precinto, termógrafo y certificados. Desde el pallet se llega a la orden de proceso, al lote de recepción y al productor o lote de campo." />
      <Error error={err || pallets.error} />
      <div className="tarjeta">
        <h3>Armar pallet</h3>
        <div className="fila">
          <label>Código<input maxLength="20" value={pal.codigo} onChange={(e) => setPal({ ...pal, codigo: e.target.value })} /></label>
          <label>Fecha<input type="date" value={pal.fecha} onChange={(e) => setPal({ ...pal, fecha: e.target.value })} /></label>
          <label>Cámara<input maxLength="30" value={pal.camara} onChange={(e) => setPal({ ...pal, camara: e.target.value })} /></label>
          <label>Orden cerrada<select value={pal.proceso_id} onChange={(e) => setPal({ ...pal, proceso_id: e.target.value })}><option value="">Elija…</option>
            {(procesos.datos || []).map((p) => <option key={p.id} value={p.id}>{p.registro} · {p.producto}</option>)}</select></label>
          <label>Cajas de<select value={clase(pal)} onChange={(e) => { const [presentacion, calibre, categoria] = e.target.value.split('|'); setPal({ ...pal, presentacion, calibre, categoria }) }}>
            <option value="||">Elija…</option>{(proc.datos?.cajas || []).map((x) => <option key={clase(x)} value={clase(x)}>{[x.presentacion, x.calibre, x.categoria].filter(Boolean).join(' ')} · {x.cajas}</option>)}</select></label>
          <label>Cajas<input type="number" min="1" value={pal.cajas} onChange={(e) => setPal({ ...pal, cajas: e.target.value })} /></label>
          <button disabled={!pal.codigo || !pal.presentacion || !pal.cajas} onClick={armar}>Armar pallet</button>
        </div>
      </div>
      <Tabla alClic={(x) => setVer(x.id)} filas={pallets.datos} columnas={[{ campo: 'sel', titulo: '', ver: (p) => (p.despacho ? '' : <input type="checkbox" checked={sel.includes(p.id)}
        onClick={(e) => e.stopPropagation()} onChange={(e) => setSel(e.target.checked ? [...sel, p.id] : sel.filter((i) => i !== p.id))} />) },
        { campo: 'codigo', titulo: 'Pallet' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'camara', titulo: 'Cámara' }, { campo: 'cajas', titulo: 'Cajas', num: true },
        { campo: 'kilos', titulo: 'Kilos', num: true }, { campo: 'despacho', titulo: 'Despacho' }]} />
      {det.datos && <div className="tarjeta"><h3>Trazabilidad del pallet {det.datos.codigo}</h3>
        <Tabla filas={det.datos.origen} columnas={[{ campo: 'proceso', titulo: 'Orden' }, { campo: 'recepcion', titulo: 'Recepción' }, { campo: 'fecha', titulo: 'Fecha' },
          { campo: 'origen', titulo: 'Origen' }, { campo: 'productor', titulo: 'Productor' }, { campo: 'fundo', titulo: 'Fundo' }, { campo: 'lote_campo', titulo: 'Lote de campo' }]} /></div>}
      {libres.length > 0 && (
        <div className="tarjeta">
          <h3>Despachar {sel.length} pallets</h3>
          <div className="fila">
            <label>Fecha<input type="date" value={des.fecha} onChange={(e) => setDes({ ...des, fecha: e.target.value })} /></label>
            {[['contenedor', 'Contenedor', 11], ['precinto', 'Precinto', 20], ['termografo', 'Termógrafo', 30], ['certificado_fitosanitario', 'Cert. fitosanitario', 30],
              ['certificado_origen', 'Cert. de origen', 30], ['cliente_documento', 'RUC del cliente', 11], ['puerto_destino', 'Puerto de destino', 60]].map(([k, n, l]) => (
              <label key={k}>{n}<input maxLength={l} value={des[k]} onChange={(e) => setDes({ ...des, [k]: e.target.value })} /></label>))}
            <button disabled={!sel.length || !des.contenedor || !des.precinto || !des.puerto_destino} onClick={despachar}>Despachar</button>
          </div>
        </div>)}
      <Tabla filas={despachos.datos} columnas={[{ campo: 'registro', titulo: 'Despacho' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'contenedor', titulo: 'Contenedor' },
        { campo: 'puerto_destino', titulo: 'Destino' }, { campo: 'pallets', titulo: 'Pallets', num: true },
        { campo: 'pl', titulo: '', ver: (x) => <button className="secundario" onClick={() => descargar(`/agro/despachos/${x.id}/packing-list`).catch(setErr)}>Packing list</button> }]} />
    </>
  )
}

// ---- A.7: tablero (D-186) ----
export function TableroAgro() {
  const hoy = hoyLocal()
  const [p, setP] = useState({ desde: `${hoy.slice(0, 7)}-01`, hasta: hoy })
  const d = useDatos('/agro/tablero', p, [p.desde, p.hasta])
  const x = d.datos
  const kgs = (v) => Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 })
  const suma = (l, k) => (l || []).reduce((s, y) => s + Number(y[k] || 0), 0)
  return (
    <>
      <Encabezado titulo="Tablero de agroexportación" descripcion="Kilos recibidos por producto y origen, rendimiento y costo por kilo exportable de las órdenes de proceso cerradas, costo por caja y contenedores despachados." />
      <div className="fila">
        <label>Desde<input type="date" value={p.desde} onChange={(e) => setP({ ...p, desde: e.target.value })} /></label>
        <label>Hasta<input type="date" value={p.hasta} onChange={(e) => setP({ ...p, hasta: e.target.value })} /></label>
      </div>
      <Error error={d.error} />
      {x && (
        <>
          <div className="grilla">
            <Indicador rotulo="Kilos recibidos" valor={kgs(suma(x.recepcion, 'neto'))} />
            <Indicador rotulo="Kilos en cajas" valor={kgs(suma(x.procesos, 'kilos_cajas'))} />
            <Indicador rotulo="Rendimiento" valor={suma(x.procesos, 'kilos_entrada') ? `${(100 * suma(x.procesos, 'kilos_cajas') / suma(x.procesos, 'kilos_entrada')).toFixed(1)} %` : '—'} />
            <Indicador rotulo="Contenedores" valor={x.despachos.length} />
          </div>
          <h3>Recepción</h3>
          <Tabla filas={x.recepcion} columnas={[{ campo: 'producto', titulo: 'Producto' }, { campo: 'origen', titulo: 'Origen' }, { campo: 'de', titulo: 'Productor o fundo' },
            { campo: 'recepciones', titulo: 'Tickets', num: true }, { campo: 'neto', titulo: 'Neto kg', num: true }, { campo: 'aceptado', titulo: 'Aceptado', num: true },
            { campo: 'rechazado', titulo: 'Rechazado', num: true }, { campo: 'por_evaluar', titulo: 'Por evaluar', num: true }]} />
          <h3>Órdenes de proceso cerradas</h3>
          <Tabla filas={x.procesos} columnas={[{ campo: 'proceso', titulo: 'Orden' }, { campo: 'cierre', titulo: 'Cierre' }, { campo: 'producto', titulo: 'Producto' },
            { campo: 'kilos_entrada', titulo: 'Entró kg', num: true }, { campo: 'kilos_cajas', titulo: 'En cajas', num: true }, { campo: 'rendimiento', titulo: 'Rend. %', num: true },
            { campo: 'descarte', titulo: 'Descarte', num: true }, { campo: 'merma', titulo: 'Merma', num: true }, { campo: 'costo', titulo: 'Costo S/', num: true, ver: (y) => soles(y.costo) },
            { campo: 'costo_kilo', titulo: 'S/ por kg exportable', num: true }]} />
          <h3>Cajas por presentación</h3>
          <Tabla filas={x.cajas} columnas={[{ campo: 'nombre', titulo: 'Presentación' }, { campo: 'cajas', titulo: 'Cajas', num: true }, { campo: 'kilos', titulo: 'Kilos', num: true },
            { campo: 'costo_caja', titulo: 'S/ por caja', num: true }]} />
          <h3>Despachos</h3>
          <Tabla filas={x.despachos} columnas={[{ campo: 'despacho', titulo: 'Despacho' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'contenedor', titulo: 'Contenedor' },
            { campo: 'puerto_destino', titulo: 'Destino' }, { campo: 'pallets', titulo: 'Pallets', num: true }, { campo: 'cajas', titulo: 'Cajas', num: true }, { campo: 'kilos', titulo: 'Kilos', num: true }]} />
        </>)}
    </>
  )
}

// D-189: A.5 campo: costo de la campaña y cosecha propia a valor razonable (NIC 41); reglas propuestas por confirmar (P-94)
export function CampoCosecha() {
  const fundos = useDatos('/agro/fundos', null, [])
  const campanas = (fundos.datos || []).flatMap((f) => f.lotes.flatMap((l) => (l.campanas || []).map((c) => ({ ...c, rotulo: `${f.codigo} · ${l.codigo} · campaña ${c.codigo}` }))))
  const [id, setId] = useState('')
  const c = useDatos(id ? `/agro/campanas/${id}/costo` : null, null, [id])
  const recs = useDatos('/agro/recepciones', { desde: '2026-01-01', hasta: hoyLocal() }, [id, c.datos?.cosechas?.length])
  const [f, setF] = useState({ fecha: hoyLocal(), recepcion_id: '', almacen: 'PRINCIPAL', valor_kilo: '' })
  const [cierre, setCierre] = useState(hoyLocal())
  const [err, setErr] = useState(null)
  const x = c.datos
  const valorizadas = new Set((x?.cosechas || []).map((k) => k.recepcion))
  const pendientes = (recs.datos || []).filter((r) => r.origen === 'propio' && x && r.lote_campo === x.lote_campo && r.campana === x.codigo && !valorizadas.has(r.registro)
    && ['aceptado', 'aceptado_descuento'].includes(r.estado))
  const enviar = async (ruta, cuerpo) => { setErr(null); try { await api(ruta, { metodo: 'POST', cuerpo }); c.cargar() } catch (ex) { setErr(ex) } }
  return (
    <>
      <Encabezado titulo="Campo y cosecha propia" descripcion="Cada campaña es un objeto de costo: los insumos (vale de salida del almacén), la mano de obra, los servicios y los CIF se le cargan desde sus módulos. La cosecha propia (ticket de balanza de origen propio, aceptado en calidad) entra al kárdex a su valor razonable menos costos de venta por kilo, contra la ganancia por medición (NIC 41), y pasa al proceso como la fruta del acopio. Al cerrar, Costos da el costo real y el resultado de la campaña. Reglas y cuentas propuestas, por confirmar (P-94)." />
      <Error error={err || fundos.error || c.error} />
      <form className="tarjeta" onSubmit={(e) => { e.preventDefault(); enviar('/agro/campanas/proceso', { fecha: cierre }) }}><div className="fila">
        <label style={{ maxWidth: 200 }}>Cierre del mes al<input type="date" required value={cierre} onChange={(e) => setCierre(e.target.value)} /></label>
        <button>Llevar el costo de las campañas a la 231101 / 352201</button></div></form>
      <div className="tarjeta"><div className="fila"><label>Campaña<select value={id} onChange={(e) => setId(e.target.value)}><option value="">—</option>
        {campanas.map((k) => <option key={k.id} value={k.id}>{k.rotulo}{k.estado === 'cerrada' ? ' (cerrada)' : ''}</option>)}</select></label>
        {x && <span className="nota">Objeto de costo {x.objeto} · {x.hectareas} ha · {x.producto} · cultivo {x.clase} (su cuenta la pone la plantilla)</span>}</div></div>
      {x && <>
        <div className="grilla"><Indicador valor={kg(x.kilos)} rotulo="Cosechado" /><Indicador valor={soles(x.valor)} rotulo="Valor razonable" />
          {x.cierre && <><Indicador valor={soles(x.cierre.costo)} rotulo="Costo de la campaña" /><Indicador valor={soles(x.cierre.resultado)} rotulo="Resultado" tono={Number(x.cierre.resultado) < 0 ? 'alerta' : ''} /></>}</div>
        {x.estado === 'abierta' && <form className="tarjeta" onSubmit={(e) => { e.preventDefault(); enviar(`/agro/campanas/${id}/cosechas`, f).then(() => setF({ ...f, recepcion_id: '', valor_kilo: '' })) }}><div className="fila">
          <label>Ticket de cosecha<select required value={f.recepcion_id} onChange={(e) => setF({ ...f, recepcion_id: e.target.value })}><option value="">—</option>
            {pendientes.map((r) => <option key={r.id} value={r.id}>{r.registro} · {kg(r.neto)}</option>)}</select></label>
          <label style={{ maxWidth: 170 }}>Fecha<input type="date" required value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
          <label style={{ maxWidth: 150 }}>Almacén<input required value={f.almacen} onChange={(e) => setF({ ...f, almacen: e.target.value })} /></label>
          <label style={{ maxWidth: 200 }}>Valor razonable − costos de venta (S/ por kg)<input required value={f.valor_kilo} onChange={(e) => setF({ ...f, valor_kilo: e.target.value })} /></label>
          <button>Valorizar cosecha</button></div></form>}
        <Tabla filas={x.cosechas} columnas={[{ campo: 'registro', titulo: 'Cosecha' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'recepcion', titulo: 'Ticket' },
          { campo: 'kilos', titulo: 'Kilos', num: true, ver: (k) => kg(k.kilos) }, { campo: 'valor_kilo', titulo: 'S/ por kg', num: true },
          { campo: 'valor', titulo: 'Valor', num: true, ver: (k) => soles(k.valor) }, { campo: 'costo', titulo: 'Costo de campaña', num: true, ver: (k) => soles(k.costo) },
          { campo: 'diferencia', titulo: 'Diferencia (762201)', num: true, ver: (k) => soles(k.diferencia) }]} />
        {x.estado === 'abierta' ? <form className="tarjeta" onSubmit={(e) => { e.preventDefault(); enviar(`/agro/campanas/${id}/cierre`, { fecha: cierre }) }}><div className="fila">
          <label style={{ maxWidth: 200 }}>Cerrar la campaña al<input type="date" required value={cierre} onChange={(e) => setCierre(e.target.value)} /></label>
          <button>Cerrar campaña</button></div></form>
          : x.cierre && <Tabla filas={[{ ...x.cierre, id: 1 }]} columnas={['material', 'mano_obra', 'servicio', 'cif_variable', 'cif_fijo', 'costo', 'valor', 'resultado'].map((k) => (
            { campo: k, titulo: { material: 'Material', mano_obra: 'Mano de obra', servicio: 'Servicios', cif_variable: 'CIF variable', cif_fijo: 'CIF fijo', costo: 'Costo', valor: 'Valor cosechado', resultado: 'Resultado' }[k], num: true, ver: (r) => soles(r[k]) }))} />}
      </>}
    </>
  )
}
