// Estados financieros y Libro de Inventarios y Balances (D-249): Estado de Situación Financiera y Estado de Resultados con los rubros de la
// tabla 34 del PLE (catálogo 01, SMV Sector Diversas), archivos 3.x a una fecha de balance y la asignación de cuentas a rubros.
// D-253: flujos de efectivo (directo e indirecto), cambios en el patrimonio, resultados integrales, cuentas de efectivo (3.2) y rubros de flujos.
// D-254: 3.6, 3.8, 3.9 (desde Activo fijo), 3.15 y 3.16; títulos de inversión, capital y accionistas.
import { useState } from 'react'
import { api, descargar, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Tabla, useDatos } from './comunes.jsx'

const LIBROS = [['030100', '3.1 Situación'], ['032000', '3.20 Resultados'], ['031700', '3.17 Comprobación'], ['030200', '3.2 Cuenta 10'], ['030300', '3.3 Cuentas 12-13'], ['030400', '3.4 Cuenta 14'],
  ['030500', '3.5 Cuentas 16-17'], ['030700', '3.7 Inventarios'], ['031100', '3.11 Cuenta 41'], ['031200', '3.12 Cuentas 42-43'], ['031300', '3.13 Cuentas 46-47'],
  ['031800', '3.18 Flujos directo'], ['031900', '3.19 Patrimonio'], ['032400', '3.24 Resultados integrales'], ['032500', '3.25 Flujos indirecto'],
  ['030600', '3.6 Cuenta 19'], ['030800', '3.8 Cuenta 30'], ['030900', '3.9 Intangibles', '/activo-fijo/ple/inventarios-balances'], ['031500', '3.15 Cuentas 37-49'],
  ['031601', '3.16.1 Capital'], ['031602', '3.16.2 Accionistas']]
const rutaLibro = (fecha, [l, , base]) => `${base || '/contabilidad/ple/inventarios-balances'}/${fecha}/${l}`
const COLUMNAS = [['capital', 'Capital'], ['acciones_inversion', 'Acciones de inversión'], ['capital_adicional', 'Capital adicional'], ['resultados_no_realizados', 'Resultados no realizados'],
  ['reservas_legales', 'Reservas legales'], ['otras_reservas', 'Otras reservas'], ['resultados_acumulados', 'Resultados acumulados'], ['resultado_ejercicio', 'Resultado del ejercicio'],
  ['excedente_revaluacion', 'Excedente de revaluación'], ['total', 'Total']]
const finDeAnio = () => `${hoyLocal().slice(0, 4)}-12-31`

function Estado({ titulo, filas }) {
  return <>
    <h3>{titulo}</h3>
    <Tabla filas={filas} columnas={[{ campo: 'codigo', titulo: 'Rubro' },
      { campo: 'nombre', titulo: 'Concepto', ver: (x) => (x.total ? <b>{x.nombre}</b> : x.nombre) },
      { campo: 'importe', titulo: 'Importe', num: true, ver: (x) => (x.total ? <b>{soles(x.importe)}</b> : soles(x.importe)) }]} />
  </>
}

export function EstadosFinancieros({ ir }) {
  const [fecha, setFecha] = useState(finDeAnio())
  const { datos, error } = useDatos('/contabilidad/eeff', { fecha }, [fecha])
  const comp = useDatos('/contabilidad/eeff/complementarios', { fecha }, [fecha]).datos
  const visibles = (filas) => (filas || []).filter((x) => x.total || Number(x.importe) !== 0)
  const [ple, setPle] = useState(null)
  const [errPle, setErrPle] = useState(null)
  const [revisando, setRevisando] = useState(false)
  const validar = async () => {
    setRevisando(true); setErrPle(null); setPle(null)
    try { setPle(await Promise.all(LIBROS.map((x) => api(`${rutaLibro(fecha, x)}/validacion`).catch((ex) => ({ libro: x[0], nombre_libro: x[1], archivo: '—', registros: 0,
      observaciones: [{ registro: 0, campo: 0, mensaje: ex.message || 'no disponible' }] }))))) } catch (ex) { setErrPle(ex) } finally { setRevisando(false) }
  }
  const con = (datos?.situacion || []).filter((x) => x.total || Number(x.importe) !== 0)
  const res = (datos?.resultados || []).filter((x) => x.total || Number(x.importe) !== 0)
  return (
    <>
      <Encabezado titulo="Estados financieros" descripcion="Estado de Situación Financiera y Estado de Resultados a la fecha, con los rubros de la tabla 34 del PLE. El resultado del ejercicio entra a resultados acumulados. Los archivos del Libro de Inventarios y Balances salen a la misma fecha; al 31 de diciembre van con la oportunidad 01 y a otra fecha como libre propósito." />
      <div className="fila"><label>Al<input type="date" value={fecha} onChange={(e) => { setFecha(e.target.value); setPle(null) }} /></label>
        <button className="secundario" onClick={() => ir('rubros-eeff')}>Rubros de los estados</button>
        <button className="secundario" onClick={() => ir('cuentas-efectivo')}>Cuentas de efectivo y rubros de flujos</button>
        <button className="secundario" onClick={() => ir('capital-titulos')}>Capital, accionistas e inversiones</button>
        <button className="secundario" onClick={validar} disabled={revisando}>{revisando ? 'Revisando…' : 'Validar Libro de Inventarios y Balances'}</button></div>
      <div className="fila">{LIBROS.map((x) => <button key={x[0]} className="secundario" onClick={() => descargar(rutaLibro(fecha, x)).catch(() => {})}>PLE {x[1]}</button>)}</div>
      <Error error={error || errPle} />
      {ple && <div className="tarjeta" style={{ marginBottom: 12 }}>
        {ple.map((x) => <p key={x.libro} style={{ margin: '4px 0' }}><b>{x.nombre_libro}</b> · {x.archivo} · {x.registros} registros · {x.observaciones.length
          ? <span className="error">{x.observaciones.length} observaciones</span> : 'sin observaciones: listo para el PLE'}</p>)}
        {ple.some((x) => x.observaciones.length > 0) && <Tabla filas={ple.flatMap((x) => x.observaciones.map((o) => ({ ...o, libro: x.libro })))}
          columnas={[{ campo: 'libro', titulo: 'Libro' }, { campo: 'registro', titulo: 'Registro', ver: (o) => o.registro || 'Archivo' },
            { campo: 'campo', titulo: 'Campo', ver: (o) => o.campo || '—' }, { campo: 'mensaje', titulo: 'Observación' }]} />}
      </div>}
      {datos && <>
        <p className={datos.cuadra ? 'nota' : 'error'}>{datos.cuadra ? 'El activo iguala al pasivo más el patrimonio y el resultado coincide en ambos estados.' : 'Los estados no cuadran: revise las cuentas sin rubro.'}
          {' '}Resultado del ejercicio: <b>{soles(datos.resultado_ejercicio)}</b>.{datos.sin_rubro.length > 0 && <> Cuentas sin rubro: {datos.sin_rubro.join(', ')}.</>}</p>
        <Estado titulo="Estado de Situación Financiera" filas={con} />
        <Estado titulo="Estado de Resultados" filas={res} />
      </>}
      {comp && <>
        <p className={comp.cuadra ? 'nota' : 'error'}>{comp.cuadra ? 'Los flujos de efectivo terminan en el saldo de la cuenta 10 y el patrimonio final es el del Estado de Situación Financiera.' : 'Los estados complementarios no cuadran.'}</p>
        <Estado titulo="Estado de Flujos de Efectivo · método directo" filas={visibles(comp.flujo_directo)} />
        <Estado titulo="Estado de Flujos de Efectivo · método indirecto" filas={visibles(comp.flujo_indirecto)} />
        <Estado titulo="Estado de Resultados Integrales" filas={visibles(comp.resultados_integrales)} />
        <h3>Estado de Cambios en el Patrimonio Neto</h3>
        <Tabla filas={comp.cambios_patrimonio.filter((x) => Number(x.total) !== 0 || x.codigo.endsWith('ST') || x.codigo.endsWith('01'))} columnas={[
          { campo: 'codigo', titulo: 'Rubro' }, { campo: 'nombre', titulo: 'Concepto', ver: (x) => `${x.nombre}${x.codigo.startsWith('4D01') ? ' (ejercicio anterior)' : ''}` },
          ...COLUMNAS.map(([k, t]) => ({ campo: k, titulo: t, num: true, ver: (x) => soles(x[k]) }))]} />
      </>}
    </>
  )
}

export function RubrosEeff() {
  const d = useDatos('/contabilidad/eeff/rubros', null, [])
  const [filas, setFilas] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  const [ocupado, setOcupado] = useState(false)
  const lista = filas || (d.datos || []).map(({ prefijo, codigo, codigo_contrario }) => ({ prefijo, codigo, codigo_contrario: codigo_contrario || '' }))
  const cambiar = (i, campo, v) => { setOk(false); setFilas(lista.map((x, j) => (j === i ? { ...x, [campo]: v.trim().toUpperCase() } : x))) }
  const guardar = async () => {
    setErr(null); setOcupado(true)
    try {
      await api('/contabilidad/eeff/rubros', { metodo: 'PUT', cuerpo: { rubros: lista.filter((x) => x.prefijo).map((x) => ({ ...x, codigo_contrario: x.codigo_contrario || null })) } })
      setFilas(null); setOk(true); d.cargar()
    } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  return (
    <>
      <Encabezado titulo="Rubros de los estados financieros" descripcion="Cada cuenta va al rubro del prefijo más largo que coincida (p. ej. 4017 antes que 40). Las clases 1 a 5 van al Estado de Situación Financiera (códigos 1D) y las clases 6 a 9 al Estado de Resultados (2D). El rubro contrario recibe la cuenta cuando su saldo es de naturaleza contraria, como el IGV a favor de la 40. NEX.IA trae la asignación del PCGE; cámbiela a su criterio." />
      <Error error={d.error || err} />
      {ok && <p className="nota">Asignación guardada.</p>}
      <Tabla filas={lista.map((x, i) => ({ ...x, i }))} columnas={[
        { campo: 'prefijo', titulo: 'Prefijo de cuenta', ver: (x) => <input value={x.prefijo} maxLength={6} onChange={(e) => cambiar(x.i, 'prefijo', e.target.value)} /> },
        { campo: 'codigo', titulo: 'Rubro', ver: (x) => <input value={x.codigo} maxLength={6} onChange={(e) => cambiar(x.i, 'codigo', e.target.value)} /> },
        { campo: 'codigo_contrario', titulo: 'Rubro si el saldo es contrario', ver: (x) => <input value={x.codigo_contrario} maxLength={6} onChange={(e) => cambiar(x.i, 'codigo_contrario', e.target.value)} /> },
        { campo: 'quitar', titulo: '', ver: (x) => <button className="secundario" onClick={() => setFilas(lista.filter((_, j) => j !== x.i))}>Quitar</button> }]} />
      <div className="fila"><button className="secundario" onClick={() => setFilas([...lista, { prefijo: '', codigo: '', codigo_contrario: '' }])}>Agregar prefijo</button>
        <button onClick={guardar} disabled={ocupado}>{ocupado ? 'Guardando…' : 'Guardar asignación'}</button></div>
    </>
  )
}

const ENTIDADES = [['02', 'Banco de Crédito del Perú'], ['03', 'Interbank'], ['09', 'Scotiabank Perú'], ['11', 'BBVA (Continental)'], ['18', 'Banco de la Nación'],
  ['38', 'BanBif'], ['35', 'Banco Pichincha (Financiero)'], ['49', 'Mibanco'], ['54', 'Banco Falabella'], ['55', 'Banco Ripley'], ['56', 'Banco Santander Perú'],
  ['53', 'HSBC'], ['07', 'Citibank'], ['23', 'Banco de Comercio'], ['51', 'Agrobanco'], ['58', 'Banco Azteca'], ['99', 'Efectivo (caja) u otros']]

export function CuentasEfectivo() {
  const d = useDatos('/contabilidad/eeff/cuentas-efectivo', null, [])
  const flujo = useDatos('/contabilidad/eeff/rubros-flujo', null, [])
  const [filas, setFilas] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  const [ocupado, setOcupado] = useState(false)
  const lista = filas ?? d.datos ?? []
  const set = (i, k) => (e) => setFilas(lista.map((x, j) => (j === i ? { ...x, [k]: e.target.value, ...(k === 'entidad' && e.target.value === '99' ? { numero: '-' } : {}) } : x)))
  const guardar = async () => {
    setErr(null); setOk(false); setOcupado(true)
    try { await api('/contabilidad/eeff/cuentas-efectivo', { metodo: 'PUT', cuerpo: { cuentas: lista } }); setFilas(null); d.cargar(); setOk(true) } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  return (
    <>
      <Encabezado titulo="Cuentas de efectivo y rubros de flujos" descripcion="Para el 3.2 del Libro de Inventarios y Balances, cada cuenta 10 lleva la entidad financiera (tabla 3), el número de la cuenta y su moneda; la caja, los fondos fijos y el efectivo en tránsito van solos con la entidad 99. Abajo, el rubro del Estado de Flujos de Efectivo que toma cada contrapartida del efectivo." />
      <Error error={d.error || err || flujo.error} />
      {ok && <div className="aviso">Guardado.</div>}
      <Tabla filas={lista.map((x, i) => ({ ...x, i }))} columnas={[
        { campo: 'cuenta', titulo: 'Cuenta 10', ver: (x) => <input pattern="10[0-9]{1,22}" value={x.cuenta} onChange={set(x.i, 'cuenta')} /> },
        { campo: 'entidad', titulo: 'Entidad financiera', ver: (x) => <select value={x.entidad} onChange={set(x.i, 'entidad')}>{ENTIDADES.map(([c, n]) => <option key={c} value={c}>{c} · {n}</option>)}</select> },
        { campo: 'numero', titulo: 'Número de cuenta', ver: (x) => <input value={x.numero} onChange={set(x.i, 'numero')} /> },
        { campo: 'moneda', titulo: 'Moneda', ver: (x) => <select value={x.moneda} onChange={set(x.i, 'moneda')}><option>PEN</option><option>USD</option><option>EUR</option></select> },
        { campo: 'quitar', titulo: '', ver: (x) => <button className="secundario" onClick={() => setFilas(lista.filter((_, j) => j !== x.i))}>Quitar</button> }]} />
      <div className="fila">
        <button className="secundario" onClick={() => setFilas([...lista, { cuenta: '104101', entidad: '02', numero: '', moneda: 'PEN' }])}>Agregar cuenta</button>
        <button disabled={ocupado} onClick={guardar}>Guardar cuentas de efectivo</button>
      </div>
      {flujo.datos && <>
        <h3>Rubros del Estado de Flujos de Efectivo {flujo.datos.propia ? '(asignación de la empresa)' : '(asignación por defecto del PCGE)'}</h3>
        <Tabla filas={flujo.datos.rubros} columnas={[{ campo: 'prefijo', titulo: 'Contrapartida' }, { campo: 'nombre_cobro', titulo: 'Si entra efectivo', ver: (x) => `${x.cobro} · ${x.nombre_cobro}` },
          { campo: 'nombre_pago', titulo: 'Si sale efectivo', ver: (x) => `${x.pago} · ${x.nombre_pago}` }]} />
      </>}
    </>
  )
}

const TIPOS_TITULO = [['01', 'Valores del Estado'], ['02', 'Valores del sistema financiero'], ['03', 'Valores emitidos por la empresa'], ['04', 'Otros representativos de deuda'],
  ['05', 'Certificados de suscripción preferente'], ['06', 'Acciones de capital social'], ['07', 'Acciones de inversión'], ['08', 'Certificados de fondos'],
  ['09', 'Asociaciones en participación y consorcios'], ['10', 'Otros de derecho patrimonial'], ['99', 'Otros títulos']]
const TIPOS_ACCION = [['01', 'Acciones con derecho a voto'], ['02', 'Acciones sin derecho a voto'], ['03', 'Participaciones'], ['04', 'Otros']]

export function CapitalTitulos() {
  const terceros = useDatos('/terceros', { limite: 200 }, []).datos || []
  const tit = useDatos('/contabilidad/eeff/titulos', null, [])
  const cap = useDatos('/contabilidad/eeff/capital', null, [])
  const [titulos, setTitulos] = useState(null)
  const [capital, setCapital] = useState(null)
  const [socios, setSocios] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState('')
  const [ocupado, setOcupado] = useState(false)
  const lt = titulos ?? (tit.datos || []).map(({ cuenta, emisor_id, tipo, valor_nominal, cantidad, cuenta_desvalorizacion }) => ({ cuenta, emisor_id, tipo, valor_nominal, cantidad, cuenta_desvalorizacion: cuenta_desvalorizacion || '' }))
  const c = capital ?? (cap.datos?.capital || { valor_nominal: '', suscritas: '', pagadas: '' })
  const ls = socios ?? (cap.datos?.accionistas || []).map(({ tercero_id, tipo, acciones }) => ({ tercero_id, tipo, acciones }))
  const opciones = terceros.map((t) => <option key={t.id} value={t.id}>{t.numero_documento} · {t.nombre}</option>)
  const setT = (i, k) => (e) => setTitulos(lt.map((x, j) => (j === i ? { ...x, [k]: e.target.value } : x)))
  const setS = (i, k) => (e) => setSocios(ls.map((x, j) => (j === i ? { ...x, [k]: e.target.value } : x)))
  const guardar = async (que) => {
    setErr(null); setOk(''); setOcupado(true)
    try {
      if (que === 'titulos') {
        await api('/contabilidad/eeff/titulos', { metodo: 'PUT', cuerpo: { titulos: lt.map((x) => ({ ...x, cantidad: Number(x.cantidad), cuenta_desvalorizacion: x.cuenta_desvalorizacion || null })) } })
        setTitulos(null); tit.cargar()
      } else {
        const conCapital = c.valor_nominal !== '' && c.suscritas !== ''
        await api('/contabilidad/eeff/capital', { metodo: 'PUT', cuerpo: { capital: conCapital ? { valor_nominal: c.valor_nominal, suscritas: Number(c.suscritas), pagadas: Number(c.pagadas || 0) } : null,
          accionistas: ls.map((x) => ({ ...x, acciones: Number(x.acciones) })) } })
        setCapital(null); setSocios(null); cap.cargar()
      }
      setOk('Guardado.')
    } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  return (
    <>
      <Encabezado titulo="Capital, accionistas e inversiones" descripcion="Datos del Libro de Inventarios y Balances que no salen de los asientos. Para el 3.8, cada título de la cuenta 30 por emisor (el emisor va en el anexo del asiento): tipo (tabla 15), valor nominal, cantidad y, si la lleva, la cuenta de su desvalorización. Para el 3.16, el valor nominal y las acciones suscritas y pagadas, y cada accionista o socio con su tipo de acción (tabla 16); el importe del capital es el saldo de la cuenta 50." />
      <Error error={tit.error || cap.error || err} />
      {ok && <div className="aviso">{ok}</div>}
      <h3>Títulos de inversión (3.8)</h3>
      <Tabla filas={lt.map((x, i) => ({ ...x, i }))} columnas={[
        { campo: 'cuenta', titulo: 'Cuenta 30', ver: (x) => <input pattern="30[0-9]{4}" value={x.cuenta} onChange={setT(x.i, 'cuenta')} /> },
        { campo: 'emisor_id', titulo: 'Emisor', ver: (x) => <select value={x.emisor_id} onChange={setT(x.i, 'emisor_id')}><option value="">—</option>{opciones}</select> },
        { campo: 'tipo', titulo: 'Tipo de título', ver: (x) => <select value={x.tipo} onChange={setT(x.i, 'tipo')}>{TIPOS_TITULO.map(([k, n]) => <option key={k} value={k}>{k} · {n}</option>)}</select> },
        { campo: 'valor_nominal', titulo: 'Valor nominal', ver: (x) => <input inputMode="decimal" value={x.valor_nominal} onChange={setT(x.i, 'valor_nominal')} /> },
        { campo: 'cantidad', titulo: 'Cantidad', ver: (x) => <input inputMode="numeric" value={x.cantidad} onChange={setT(x.i, 'cantidad')} /> },
        { campo: 'cuenta_desvalorizacion', titulo: 'Cuenta de desvalorización', ver: (x) => <input pattern="[0-9]{6}" value={x.cuenta_desvalorizacion} onChange={setT(x.i, 'cuenta_desvalorizacion')} /> },
        { campo: 'quitar', titulo: '', ver: (x) => <button className="secundario" onClick={() => setTitulos(lt.filter((_, j) => j !== x.i))}>Quitar</button> }]} />
      <div className="fila">
        <button className="secundario" onClick={() => setTitulos([...lt, { cuenta: '301101', emisor_id: '', tipo: '06', valor_nominal: '', cantidad: '', cuenta_desvalorizacion: '' }])}>Agregar título</button>
        <button disabled={ocupado} onClick={() => guardar('titulos')}>Guardar títulos</button>
      </div>
      <h3>Capital y accionistas (3.16)</h3>
      <div className="fila">
        <label>Valor nominal<input inputMode="decimal" value={c.valor_nominal} onChange={(e) => setCapital({ ...c, valor_nominal: e.target.value })} /></label>
        <label>Acciones suscritas<input inputMode="numeric" value={c.suscritas} onChange={(e) => setCapital({ ...c, suscritas: e.target.value })} /></label>
        <label>Acciones pagadas<input inputMode="numeric" value={c.pagadas} onChange={(e) => setCapital({ ...c, pagadas: e.target.value })} /></label>
      </div>
      <Tabla filas={ls.map((x, i) => ({ ...x, i, porcentaje: (cap.datos?.accionistas || []).find((a) => a.tercero_id === x.tercero_id && a.tipo === x.tipo)?.porcentaje }))} columnas={[
        { campo: 'tercero_id', titulo: 'Accionista o socio', ver: (x) => <select value={x.tercero_id} onChange={setS(x.i, 'tercero_id')}><option value="">—</option>{opciones}</select> },
        { campo: 'tipo', titulo: 'Tipo', ver: (x) => <select value={x.tipo} onChange={setS(x.i, 'tipo')}>{TIPOS_ACCION.map(([k, n]) => <option key={k} value={k}>{k} · {n}</option>)}</select> },
        { campo: 'acciones', titulo: 'Acciones', ver: (x) => <input inputMode="numeric" value={x.acciones} onChange={setS(x.i, 'acciones')} /> },
        { campo: 'porcentaje', titulo: '% guardado', num: true, ver: (x) => (x.porcentaje ? `${Number(x.porcentaje).toFixed(4)} %` : '—') },
        { campo: 'quitar', titulo: '', ver: (x) => <button className="secundario" onClick={() => setSocios(ls.filter((_, j) => j !== x.i))}>Quitar</button> }]} />
      <div className="fila">
        <button className="secundario" onClick={() => setSocios([...ls, { tercero_id: '', tipo: '01', acciones: '' }])}>Agregar accionista</button>
        <button disabled={ocupado} onClick={() => guardar('capital')}>Guardar capital y accionistas</button>
      </div>
    </>
  )
}
