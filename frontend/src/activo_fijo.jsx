// D-205/D-206: Activo fijo · clases, registro de bienes y carga desde Excel, lecturas de uso, mejoras, traslados, bajas y ventas, depreciación mensual y cuadro
import { useState } from 'react'
import { api, descargar, soles, subir } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const METODOS = { linea_recta: 'Línea recta', unidades: 'Unidades de producción', saldo_decreciente: 'Saldo decreciente doble', suma_digitos: 'Suma de dígitos' }
const UNIDADES = { km: 'km', hora: 'horas', tonelada: 'toneladas', unidad: 'unidades', semana: 'semanas' }
const vacio = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v === '' ? null : v]))
const periodoActual = () => new Date().toISOString().slice(0, 7)
const MOVIMIENTOS = { mejora: 'Mejora', traslado: 'Traslado', baja: 'Baja', venta: 'Venta' }

function Movimiento({ a, alGuardar, alCancelar }) {
  const [m, setM] = useState({ tipo: 'mejora', fecha: new Date().toISOString().slice(0, 10), motivo: '', importe: '', comprobante: '', vida_util_meses: '', centro_costo: '', ubicacion: '' })
  const [err, setErr] = useState(null)
  const campo = (k) => (e) => setM({ ...m, [k]: e.target.value })
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const usa = { mejora: ['importe', 'comprobante', 'vida_util_meses'], traslado: ['centro_costo', 'ubicacion'], baja: [], venta: ['importe', 'comprobante'] }[m.tipo]
    const cuerpo = vacio({ tipo: m.tipo, fecha: m.fecha, motivo: m.motivo, ...Object.fromEntries(usa.map((k) => [k, m[k]])) })
    if (cuerpo.vida_util_meses) cuerpo.vida_util_meses = Number(cuerpo.vida_util_meses)
    if ((m.tipo === 'baja' || m.tipo === 'venta') && !window.confirm(`¿Retirar ${a.codigo}? Se genera el asiento de retiro y el bien deja de depreciarse.`)) return
    try { await api(`/activo-fijo/activos/${a.id}/movimientos`, { metodo: 'POST', cuerpo }); alGuardar() } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={enviar}>
      <Error error={err} />
      <div className="fila">
        <label style={{ maxWidth: 150 }}>Movimiento<select value={m.tipo} onChange={campo('tipo')}>{Object.entries(MOVIMIENTOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label style={{ maxWidth: 160 }}>Fecha<input type="date" required value={m.fecha} onChange={campo('fecha')} /></label>
        <label>Motivo o sustento<input required minLength={3} maxLength={300} value={m.motivo} onChange={campo('motivo')} /></label>
      </div>
      <div className="fila">
        {(m.tipo === 'mejora' || m.tipo === 'venta') && <label style={{ maxWidth: 170 }}>{m.tipo === 'mejora' ? 'Importe de la mejora' : 'Precio de venta'}<input required type="number" step="0.01" min="0.01" value={m.importe} onChange={campo('importe')} /></label>}
        {(m.tipo === 'mejora' || m.tipo === 'venta') && <label style={{ maxWidth: 170 }}>Comprobante<input maxLength={30} value={m.comprobante} onChange={campo('comprobante')} /></label>}
        {m.tipo === 'mejora' && a.metodo && <label style={{ maxWidth: 190 }}>Nueva vida útil (meses)<input type="number" min="1" placeholder={a.vida_util_meses} value={m.vida_util_meses} onChange={campo('vida_util_meses')} /></label>}
        {m.tipo === 'traslado' && <label style={{ maxWidth: 170 }}>Centro de costo destino<input maxLength={10} placeholder={a.centro_costo} value={m.centro_costo} onChange={campo('centro_costo')} /></label>}
        {m.tipo === 'traslado' && <label>Nueva ubicación<input maxLength={120} placeholder={a.ubicacion || ''} value={m.ubicacion} onChange={campo('ubicacion')} /></label>}
      </div>
      <p className="nota">{{ mejora: 'La mejora suma al costo; la depreciación pendiente se reparte en la vida útil que resta (o en la nueva).', traslado: 'Desde el periodo siguiente la depreciación va al nuevo centro de costo.',
        baja: 'Deprecie el bien hasta el mes anterior. Asiento: cargo a la depreciación acumulada y a 655141 por el valor neto, abono al costo del bien.', venta: 'Mismo asiento de retiro que la baja; el ingreso se registra con la factura de venta.' }[m.tipo]}</p>
      <div className="fila"><button>Registrar</button><button type="button" className="secundario" onClick={alCancelar}>Cancelar</button></div>
    </form>
  )
}

function Importar({ alTerminar, alCancelar }) {
  const [archivo, setArchivo] = useState(null)
  const [err, setErr] = useState(null)
  const [r, setR] = useState(null)
  const enviar = async (e) => {
    e.preventDefault(); setErr(null); setR(null)
    try { setR(await subir('/activo-fijo/activos/importacion', {}, archivo)); alTerminar() } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={enviar}>
      <p className="nota">Excel (.xlsx) o CSV con títulos en la primera fila. Obligatorias: codigo, descripcion, clase, centro_costo, adquisicion, costo. Opcionales: residual, placa, serie, marca, modelo, ubicacion,
        comprobante, inicio, vida_util_meses, tasa_tributaria, corte (AAAA-MM), acumulada_inicial, tributaria_inicial. Se registra todo o nada: si una fila falla, no entra ningún bien.</p>
      <div className="fila"><input type="file" required accept=".xlsx,.csv" onChange={(e) => setArchivo(e.target.files[0])} /><button>Cargar</button>
        <button type="button" className="secundario" onClick={alCancelar}>Cerrar</button></div>
      <Error error={err} />
      {err?.errores && <Tabla filas={err.errores} columnas={[{ campo: 'fila', titulo: 'Fila', num: true }, { campo: 'mensaje', titulo: 'Error' }]} />}
      {r && <p className="nota">Registrados {r.registrados} bienes · costo {soles(r.costo)} · depreciación acumulada inicial {soles(r.acumulada_inicial)}.</p>}
    </form>
  )
}

export function ClasesActivo() {
  const d = useDatos('/activo-fijo/clases', null, [])
  const nueva = { codigo: '', nombre: '', cuenta_activo: '33', deprecia: true, cuenta_acumulada: '395', cuenta_gasto: '683', metodo: 'linea_recta', vida_util_meses: 60, unidad: '', tasa_tributaria: '10' }
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const campo = (c) => (e) => setF({ ...f, [c]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    const { id, codigo, ...resto } = f
    const cuerpo = vacio(f.deprecia ? { ...resto, unidad: f.metodo === 'unidades' ? f.unidad : '' } : { nombre: f.nombre, cuenta_activo: f.cuenta_activo, deprecia: false, ...(id ? { activa: f.activa } : {}) })
    try {
      if (id) await api(`/activo-fijo/clases/${id}`, { metodo: 'PUT', cuerpo })
      else await api('/activo-fijo/clases', { metodo: 'POST', cuerpo: { codigo, ...cuerpo } })
      setF(null); d.cargar()
    } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Clases de activo" descripcion="Cada clase define la cuenta del bien (33), la de depreciación acumulada (39) y la de gasto (68), a 6 dígitos, con el método, la vida útil y la tasa tributaria máxima anual que toman por defecto sus bienes. Para la flota que se deprecia por kilómetro, la minería por toneladas u horas o las aves por semanas, use el método de unidades de producción.">
        <button onClick={() => setF(nueva)}>Nueva clase</button>
      </Encabezado>
      <Error error={err || d.error} />
      {f && <form className="tarjeta" onSubmit={guardar}>
        <div className="fila">
          <label style={{ maxWidth: 120 }}>Código<input required disabled={!!f.id} pattern="[A-Z0-9-]{2,10}" value={f.codigo} onChange={(e) => setF({ ...f, codigo: e.target.value.toUpperCase() })} /></label>
          <label style={{ flex: 2 }}>Nombre<input required value={f.nombre} onChange={campo('nombre')} /></label>
          <label style={{ maxWidth: 130 }}>Cuenta del bien<input required pattern="33[0-9]{4}" value={f.cuenta_activo} onChange={campo('cuenta_activo')} /></label>
          <label className="check"><input type="checkbox" checked={f.deprecia} onChange={campo('deprecia')} /> Se deprecia</label>
        </div>
        {f.deprecia && <div className="fila">
          <label style={{ maxWidth: 130 }}>Dep. acumulada<input required pattern="39[0-9]{4}" value={f.cuenta_acumulada || ''} onChange={campo('cuenta_acumulada')} /></label>
          <label style={{ maxWidth: 130 }}>Gasto<input required pattern="68[0-9]{4}" value={f.cuenta_gasto || ''} onChange={campo('cuenta_gasto')} /></label>
          <label>Método<select value={f.metodo || 'linea_recta'} onChange={campo('metodo')}>{Object.entries(METODOS).map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></label>
          {f.metodo === 'unidades' && <label style={{ maxWidth: 140 }}>Unidad<select required value={f.unidad || ''} onChange={campo('unidad')}><option value="">—</option>{Object.entries(UNIDADES).map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></label>}
          <label style={{ maxWidth: 140 }}>Vida útil (meses)<input required type="number" min="1" max="1200" value={f.vida_util_meses || ''} onChange={campo('vida_util_meses')} /></label>
          <label style={{ maxWidth: 140 }}>Tasa tributaria %<input required type="number" step="0.01" min="0.01" max="100" value={f.tasa_tributaria || ''} onChange={campo('tasa_tributaria')} /></label>
        </div>}
        <div className="acciones"><button>Guardar</button><button type="button" className="secundario" onClick={() => setF(null)}>Cancelar</button></div>
      </form>}
      <Tabla filas={d.datos} alClic={(c) => setF({ ...c, unidad: c.unidad || '', tasa_tributaria: c.tasa_tributaria || '' })} columnas={[
        { campo: 'codigo', titulo: 'Clase' }, { campo: 'nombre', titulo: 'Nombre' }, { campo: 'cuenta_activo', titulo: 'Cuenta' },
        { campo: 'cuenta_acumulada', titulo: 'Dep. acumulada' }, { campo: 'cuenta_gasto', titulo: 'Gasto' },
        { campo: 'metodo', titulo: 'Método', ver: (c) => (c.deprecia ? METODOS[c.metodo] + (c.unidad ? ` (${UNIDADES[c.unidad]})` : '') : 'No se deprecia') },
        { campo: 'vida_util_meses', titulo: 'Vida útil', num: true, ver: (c) => (c.vida_util_meses ? `${c.vida_util_meses} meses` : '') },
        { campo: 'tasa_tributaria', titulo: 'Tasa trib.', num: true, ver: (c) => (c.tasa_tributaria ? `${Number(c.tasa_tributaria)} %` : '') }]} />
    </>
  )
}

const BIEN = { codigo: '', descripcion: '', clase: '', marca: '', modelo: '', serie: '', placa: '', ubicacion: '', centro_costo: 'PRO', comprobante: '', adquisicion: '', inicio: '', costo: '', residual: '0', metodo: '', vida_util_meses: '', unidades_vida: '', tasa_tributaria: '', leasing: false, corte: '', acumulada_inicial: '0', tributaria_inicial: '0', unidades_iniciales: '0' }

function FormBien({ inicial, clases, alGuardar, alCancelar }) {
  const [f, setF] = useState(inicial)
  const [err, setErr] = useState(null)
  const campo = (c) => (e) => setF({ ...f, [c]: e.target.type === 'checkbox' ? e.target.checked : (['codigo', 'placa'].includes(c) ? e.target.value.toUpperCase() : e.target.value) })
  const k = clases.find((c) => c.codigo === f.clase)
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    const { id, ...resto } = f
    try { const r = await api(id ? `/activo-fijo/activos/${id}` : '/activo-fijo/activos', { metodo: id ? 'PUT' : 'POST', cuerpo: vacio(resto) }); alGuardar(r) } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={guardar}>
      <Error error={err} />
      <div className="fila">
        <label style={{ maxWidth: 140 }}>Código<input required value={f.codigo} onChange={campo('codigo')} /></label>
        <label style={{ flex: 3 }}>Descripción<input required value={f.descripcion} onChange={campo('descripcion')} /></label>
        <label>Clase<select required value={f.clase} onChange={campo('clase')}><option value="">—</option>{clases.filter((c) => c.activa).map((c) => <option key={c.codigo} value={c.codigo}>{c.codigo} · {c.nombre}</option>)}</select></label>
        <label style={{ maxWidth: 120 }}>Centro de costo<input required value={f.centro_costo} onChange={campo('centro_costo')} /></label>
      </div>
      <div className="fila">
        <label>Marca<input value={f.marca} onChange={campo('marca')} /></label><label>Modelo<input value={f.modelo} onChange={campo('modelo')} /></label>
        <label>Serie<input value={f.serie} onChange={campo('serie')} /></label><label style={{ maxWidth: 120 }}>Placa<input value={f.placa} onChange={campo('placa')} /></label>
        <label>Ubicación<input value={f.ubicacion} onChange={campo('ubicacion')} /></label><label>Comprobante<input value={f.comprobante} onChange={campo('comprobante')} /></label>
      </div>
      <div className="fila">
        <label>Adquisición<input required type="date" value={f.adquisicion} onChange={campo('adquisicion')} /></label>
        <label>Inicio de uso<input type="date" value={f.inicio} onChange={campo('inicio')} /></label>
        <label>Costo S/<input required type="number" step="0.01" min="0.01" value={f.costo} onChange={campo('costo')} /></label>
        {k?.deprecia !== false && <label>Valor residual<input type="number" step="0.01" min="0" value={f.residual} onChange={campo('residual')} /></label>}
      </div>
      {k?.deprecia && <div className="fila">
        <label>Método<select value={f.metodo} onChange={campo('metodo')}><option value="">De la clase ({METODOS[k.metodo]})</option>{Object.entries(METODOS).map(([m, t]) => <option key={m} value={m}>{t}</option>)}</select></label>
        <label style={{ maxWidth: 160 }}>Vida útil (meses)<input type="number" min="1" placeholder={k.vida_util_meses} value={f.vida_util_meses} onChange={campo('vida_util_meses')} /></label>
        {(f.metodo || k.metodo) === 'unidades' && <label style={{ maxWidth: 180 }}>{UNIDADES[k.unidad] || 'Unidades'} de vida útil<input required type="number" step="0.01" min="0.01" value={f.unidades_vida} onChange={campo('unidades_vida')} /></label>}
        <label style={{ maxWidth: 140 }}>Tasa tributaria %<input type="number" step="0.01" placeholder={Number(k.tasa_tributaria)} value={f.tasa_tributaria} onChange={campo('tasa_tributaria')} /></label>
        <label className="check"><input type="checkbox" checked={f.leasing} onChange={campo('leasing')} /> Arrendamiento financiero</label>
      </div>}
      {k?.deprecia && <details><summary>Carga inicial: lo depreciado antes de NEX.IA</summary><div className="fila">
        <label style={{ maxWidth: 140 }}>Corte (AAAA-MM)<input pattern="[0-9]{4}-(0[1-9]|1[0-2])" value={f.corte} onChange={campo('corte')} /></label>
        <label>Dep. contable acumulada<input type="number" step="0.01" min="0" value={f.acumulada_inicial} onChange={campo('acumulada_inicial')} /></label>
        <label>Dep. tributaria acumulada<input type="number" step="0.01" min="0" value={f.tributaria_inicial} onChange={campo('tributaria_inicial')} /></label>
        <label>Unidades ya usadas<input type="number" step="0.01" min="0" value={f.unidades_iniciales} onChange={campo('unidades_iniciales')} /></label>
      </div></details>}
      <div className="acciones"><button>Guardar</button><button type="button" className="secundario" onClick={alCancelar}>Cancelar</button></div>
    </form>
  )
}

function Ficha({ id, clases, alVolver }) {
  const d = useDatos(`/activo-fijo/activos/${id}`, null, [id])
  const [editar, setEditar] = useState(false)
  const [mover, setMover] = useState(false)
  const [lec, setLec] = useState({ periodo: periodoActual(), unidades: '' })
  const [err, setErr] = useState(null)
  const a = d.datos
  if (!a) return <Error error={d.error} />
  const leer = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api(`/activo-fijo/activos/${id}/lecturas/${lec.periodo}`, { metodo: 'PUT', cuerpo: { unidades: lec.unidades } }); setLec({ ...lec, unidades: '' }); d.cargar() } catch (ex) { setErr(ex) }
  }
  const ed = Object.fromEntries(Object.keys(BIEN).map((k) => [k, a[k] === null || a[k] === undefined ? '' : String(a[k])]))
  return (
    <>
      <Encabezado titulo={`${a.codigo} · ${a.descripcion}`} descripcion={`${a.clase_nombre} · ${a.metodo ? METODOS[a.metodo] : 'no se deprecia'} · centro de costo ${a.centro_costo}${a.placa ? ` · placa ${a.placa}` : ''}`}>
        <button className="secundario" onClick={alVolver}>Volver</button>{a.estado === 'activo' && <><button className="secundario" onClick={() => setMover(!mover)}>Movimiento</button><button onClick={() => setEditar(!editar)}>Corregir</button></>}
      </Encabezado>
      <Error error={err} />
      {editar && <FormBien inicial={{ ...ed, leasing: a.leasing, id }} clases={clases} alGuardar={() => { setEditar(false); d.cargar() }} alCancelar={() => setEditar(false)} />}
      {mover && <Movimiento a={a} alGuardar={() => { setMover(false); d.cargar() }} alCancelar={() => setMover(false)} />}
      {a.retiro && <p className="nota">Retirado el {a.retiro} ({a.estado}).</p>}
      <div className="grilla">
        <Indicador valor={soles(a.costo)} rotulo="Costo" /><Indicador valor={soles(a.acumulada)} rotulo="Depreciación acumulada" />
        <Indicador valor={soles(a.valor_neto)} rotulo="Valor neto" /><Indicador valor={soles(a.tributaria_acumulada)} rotulo="Depreciación tributaria" />
        <Indicador valor={soles(a.diferencia)} rotulo="Diferencia temporal" tono={Number(a.diferencia) ? 'alerta' : ''} />
      </div>
      {a.metodo === 'unidades' && <form className="fila" onSubmit={leer}>
        <label style={{ maxWidth: 140 }}>Periodo<input required pattern="[0-9]{4}-(0[1-9]|1[0-2])" value={lec.periodo} onChange={(e) => setLec({ ...lec, periodo: e.target.value })} /></label>
        <label style={{ maxWidth: 180 }}>{UNIDADES[a.unidad]} del mes<input required type="number" step="0.01" min="0" value={lec.unidades} onChange={(e) => setLec({ ...lec, unidades: e.target.value })} /></label>
        <button>Registrar lectura</button>
        <span className="nota">Lecturas: {a.lecturas.map((l) => `${l.periodo}: ${Number(l.unidades).toLocaleString('es-PE')}`).join(' · ') || 'ninguna'}</span>
      </form>}
      <h3>Depreciación por periodo</h3>
      <Tabla filas={a.historial} columnas={[{ campo: 'periodo', titulo: 'Periodo' }, ...(a.metodo === 'unidades' ? [{ campo: 'unidades', titulo: UNIDADES[a.unidad], num: true }] : []),
        { campo: 'contable', titulo: 'Contable', num: true, ver: (h) => soles(h.contable) }, { campo: 'acumulada', titulo: 'Acumulada', num: true, ver: (h) => soles(h.acumulada) },
        { campo: 'tributaria', titulo: 'Tributaria', num: true, ver: (h) => soles(h.tributaria) }, { campo: 'tributaria_acumulada', titulo: 'Trib. acumulada', num: true, ver: (h) => soles(h.tributaria_acumulada) }]} />
      <h3>Movimientos</h3>
      <Tabla filas={a.movimientos} columnas={[{ campo: 'registro', titulo: 'Registro' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'tipo', titulo: 'Tipo', ver: (m) => MOVIMIENTOS[m.tipo] },
        { campo: 'motivo', titulo: 'Motivo' }, { campo: 'importe', titulo: 'Importe', num: true, ver: (m) => (m.importe ? soles(m.importe) : '') },
        { campo: 'centro_costo', titulo: 'Traslado', ver: (m) => (m.tipo === 'traslado' ? [m.centro_costo && `${m.centro_costo_anterior} → ${m.centro_costo}`, m.ubicacion && `${m.ubicacion_anterior || '—'} → ${m.ubicacion}`].filter(Boolean).join(' · ') : '') },
        { campo: 'costo', titulo: 'Costo tras', num: true, ver: (m) => soles(m.costo) }, { campo: 'acumulada', titulo: 'Acumulada a la fecha', num: true, ver: (m) => soles(m.acumulada) }]} />
    </>
  )
}

export function ActivosFijos() {
  const [clase, setClase] = useState('')
  const d = useDatos('/activo-fijo/activos', clase ? { clase } : null, [clase])
  const k = useDatos('/activo-fijo/clases', null, [])
  const [nuevo, setNuevo] = useState(false)
  const [importar, setImportar] = useState(false)
  const [ficha, setFicha] = useState(null)
  if (ficha) return <Ficha id={ficha} clases={k.datos || []} alVolver={() => { setFicha(null); d.cargar() }} />
  return (
    <>
      <Encabezado titulo="Registro de activos fijos" descripcion="Cada bien con su clase, centro de costo, costo, valor residual, método y vida útil. Para empezar con bienes que ya se venían depreciando, registre su corte y la depreciación contable y tributaria acumulada a esa fecha.">
        <button className="secundario" onClick={() => setImportar(true)}>Cargar desde Excel</button><button onClick={() => setNuevo(true)}>Nuevo bien</button>
      </Encabezado>
      <Error error={d.error || k.error} />
      {importar && <Importar alTerminar={() => d.cargar()} alCancelar={() => setImportar(false)} />}
      {nuevo && k.datos && <FormBien inicial={BIEN} clases={k.datos} alGuardar={(r) => { setNuevo(false); setFicha(r.id) }} alCancelar={() => setNuevo(false)} />}
      <div className="fila"><label style={{ maxWidth: 260 }}>Clase<select value={clase} onChange={(e) => setClase(e.target.value)}><option value="">Todas</option>
        {(k.datos || []).map((c) => <option key={c.codigo} value={c.codigo}>{c.codigo} · {c.nombre}</option>)}</select></label></div>
      <Tabla filas={d.datos} alClic={(a) => setFicha(a.id)} columnas={[{ campo: 'codigo', titulo: 'Código' }, { campo: 'descripcion', titulo: 'Descripción' },
        { campo: 'clase', titulo: 'Clase' }, { campo: 'placa', titulo: 'Placa' }, { campo: 'centro_costo', titulo: 'C. costo' }, { campo: 'inicio', titulo: 'En uso desde' },
        { campo: 'metodo', titulo: 'Método', ver: (a) => (a.metodo ? METODOS[a.metodo] : 'No se deprecia') }, { campo: 'costo', titulo: 'Costo', num: true, ver: (a) => soles(a.costo) },
        { campo: 'estado', titulo: 'Estado' }]} />
    </>
  )
}

export function DepreciacionActivos() {
  const d = useDatos('/activo-fijo/depreciaciones', null, [])
  const [periodo, setPeriodo] = useState(periodoActual())
  const [ver, setVer] = useState(null)
  const [err, setErr] = useState(null)
  const procesar = async (e) => {
    e.preventDefault(); setErr(null)
    try { setVer(await api('/activo-fijo/depreciaciones', { metodo: 'POST', cuerpo: { periodo } })); d.cargar() } catch (ex) { setErr(ex) }
  }
  const abrir = async (p) => { setErr(null); try { setVer(await api(`/activo-fijo/depreciaciones/${p.id}`)) } catch (ex) { setErr(ex) } }
  const anular = async () => {
    const motivo = window.prompt('Motivo de la anulación')
    if (!motivo) return
    setErr(null)
    try { setVer(await api(`/activo-fijo/depreciaciones/${ver.id}/anulacion`, { metodo: 'POST', cuerpo: { motivo } })); d.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Depreciación del periodo" descripcion="Calcula la depreciación contable de cada bien según su método y la tributaria a la tasa máxima, con su diferencia temporal, y genera el asiento: gasto (68) por centro de costo contra la depreciación acumulada (39). Los periodos van uno tras otro; para corregir el último, anúlelo y vuelva a procesarlo." />
      <Error error={err || d.error} />
      <form className="fila" onSubmit={procesar}>
        <label style={{ maxWidth: 160 }}>Periodo<input required pattern="[0-9]{4}-(0[1-9]|1[0-2])" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <button>Depreciar el periodo</button>
      </form>
      {ver && <div className="tarjeta">
        <h3>{ver.registro} · {ver.periodo}{ver.anulada ? ' · anulada' : ''}</h3>
        <div className="grilla">
          <Indicador valor={soles(ver.contable)} rotulo="Depreciación contable" /><Indicador valor={soles(ver.tributaria)} rotulo="Depreciación tributaria" />
          <Indicador valor={soles(ver.diferencia)} rotulo="Diferencia temporal" />
        </div>
        <Tabla filas={ver.lineas} columnas={[{ campo: 'codigo', titulo: 'Bien' }, { campo: 'descripcion', titulo: 'Descripción' }, { campo: 'clase', titulo: 'Clase' },
          { campo: 'centro_costo', titulo: 'C. costo' }, { campo: 'unidades', titulo: 'Uso', num: true, ver: (l) => (l.unidades ? Number(l.unidades).toLocaleString('es-PE') : '') },
          { campo: 'contable', titulo: 'Contable', num: true, ver: (l) => soles(l.contable) }, { campo: 'tributaria', titulo: 'Tributaria', num: true, ver: (l) => soles(l.tributaria) },
          { campo: 'diferencia', titulo: 'Diferencia', num: true, ver: (l) => soles(l.diferencia) }, { campo: 'valor_neto', titulo: 'Valor neto', num: true, ver: (l) => soles(l.valor_neto) }]} />
        {!ver.anulada && <div className="acciones"><button className="secundario" onClick={anular}>Anular esta depreciación</button></div>}
      </div>}
      <Tabla filas={d.datos} alClic={abrir} columnas={[{ campo: 'registro', titulo: 'Registro' }, { campo: 'periodo', titulo: 'Periodo' },
        { campo: 'contable', titulo: 'Contable', num: true, ver: (p) => soles(p.contable) }, { campo: 'tributaria', titulo: 'Tributaria', num: true, ver: (p) => soles(p.tributaria) },
        { campo: 'anulada', titulo: 'Estado', ver: (p) => (p.anulada ? 'Anulada' : 'Vigente') }]} />
    </>
  )
}

export function CuadroDepreciacion() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const d = useDatos('/activo-fijo/cuadro', { periodo }, [periodo])
  const x = d.datos
  const [ple, setPle] = useState(null)
  const [errPle, setErrPle] = useState(null)
  const validarPle = async () => { setErrPle(null); try { setPle(await api(`/activo-fijo/ple/${periodo.slice(0, 4)}/validacion`)) } catch (ex) { setErrPle(ex) } }
  const col = [{ campo: 'costo', titulo: 'Costo' }, { campo: 'contable_ejercicio', titulo: 'Dep. del ejercicio' }, { campo: 'acumulada', titulo: 'Dep. acumulada' },
    { campo: 'valor_neto', titulo: 'Valor neto' }, { campo: 'tributaria_ejercicio', titulo: 'Trib. del ejercicio' }, { campo: 'tributaria_acumulada', titulo: 'Trib. acumulada' },
    { campo: 'diferencia', titulo: 'Diferencia temporal' }].map((c) => ({ ...c, num: true, ver: (f) => soles(f[c.campo]) }))
  return (
    <>
      <Encabezado titulo="Cuadro de depreciación" descripcion="Al cierre del periodo, por bien y por clase: costo, depreciación del ejercicio y acumulada, contable y tributaria, valor neto y diferencia temporal. La depreciación del ejercicio cuenta los periodos procesados en NEX.IA." />
      <div className="fila"><label style={{ maxWidth: 160 }}>Al cierre de<input pattern="[0-9]{4}-(0[1-9]|1[0-2])" value={periodo} onChange={(e) => { setPeriodo(e.target.value); setPle(null) }} /></label>
        {/* D-247: Registro de Activos Fijos 7.1 del ejercicio del periodo */}
        <button className="secundario" onClick={() => descargar(`/activo-fijo/ple/${periodo.slice(0, 4)}`).catch(() => {})}>PLE 7.1 del {periodo.slice(0, 4)}</button>
        <button className="secundario" onClick={validarPle}>Validar PLE 7.1</button></div>
      <Error error={d.error || errPle} />
      {ple && <p className="tarjeta">{ple.archivo} · {ple.registros} bienes · {ple.observaciones.length ? <span className="error">{ple.observaciones.length} observaciones</span> : 'sin observaciones: listo para el PLE'}</p>}
      {ple?.observaciones.length > 0 && <Tabla filas={ple.observaciones} columnas={[{ campo: 'registro', titulo: 'Registro', ver: (o) => o.registro || 'Archivo' },
        { campo: 'campo', titulo: 'Campo', ver: (o) => o.campo || '—' }, { campo: 'mensaje', titulo: 'Observación' }]} />}
      {x && <>
        <h3>Por clase</h3>
        <Tabla filas={x.clases} total={{ clase: 'Total', bienes: x.total.bienes, ...Object.fromEntries(col.map((c) => [c.campo, soles(x.total[c.campo])])) }}
          columnas={[{ campo: 'clase', titulo: 'Clase' }, { campo: 'bienes', titulo: 'Bienes', num: true }, ...col]} />
        <h3>Por bien</h3>
        <Tabla filas={x.bienes} columnas={[{ campo: 'codigo', titulo: 'Bien' }, { campo: 'descripcion', titulo: 'Descripción' }, { campo: 'clase', titulo: 'Clase' }, ...col]} />
      </>}
    </>
  )
}
