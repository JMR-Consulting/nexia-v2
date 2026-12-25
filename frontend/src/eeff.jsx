// Estados financieros y Libro de Inventarios y Balances (D-249): Estado de Situación Financiera y Estado de Resultados con los rubros de la
// tabla 34 del PLE (catálogo 01, SMV Sector Diversas), archivos 3.x a una fecha de balance y la asignación de cuentas a rubros.
// D-253: flujos de efectivo (directo e indirecto), cambios en el patrimonio, resultados integrales, cuentas de efectivo (3.2) y rubros de flujos.
import { useState } from 'react'
import { api, descargar, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Tabla, useDatos } from './comunes.jsx'

const LIBROS = [['030100', '3.1 Situación'], ['032000', '3.20 Resultados'], ['031700', '3.17 Comprobación'], ['030200', '3.2 Cuenta 10'], ['030300', '3.3 Cuentas 12-13'], ['030400', '3.4 Cuenta 14'],
  ['030500', '3.5 Cuentas 16-17'], ['030700', '3.7 Inventarios'], ['031100', '3.11 Cuenta 41'], ['031200', '3.12 Cuentas 42-43'], ['031300', '3.13 Cuentas 46-47'],
  ['031800', '3.18 Flujos directo'], ['031900', '3.19 Patrimonio'], ['032400', '3.24 Resultados integrales'], ['032500', '3.25 Flujos indirecto']]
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
    try { setPle(await Promise.all(LIBROS.map(([l]) => api(`/contabilidad/ple/inventarios-balances/${fecha}/${l}/validacion`)))) } catch (ex) { setErrPle(ex) } finally { setRevisando(false) }
  }
  const con = (datos?.situacion || []).filter((x) => x.total || Number(x.importe) !== 0)
  const res = (datos?.resultados || []).filter((x) => x.total || Number(x.importe) !== 0)
  return (
    <>
      <Encabezado titulo="Estados financieros" descripcion="Estado de Situación Financiera y Estado de Resultados a la fecha, con los rubros de la tabla 34 del PLE. El resultado del ejercicio entra a resultados acumulados. Los archivos del Libro de Inventarios y Balances salen a la misma fecha; al 31 de diciembre van con la oportunidad 01 y a otra fecha como libre propósito." />
      <div className="fila"><label>Al<input type="date" value={fecha} onChange={(e) => { setFecha(e.target.value); setPle(null) }} /></label>
        <button className="secundario" onClick={() => ir('rubros-eeff')}>Rubros de los estados</button>
        <button className="secundario" onClick={() => ir('cuentas-efectivo')}>Cuentas de efectivo y rubros de flujos</button>
        <button className="secundario" onClick={validar} disabled={revisando}>{revisando ? 'Revisando…' : 'Validar Libro de Inventarios y Balances'}</button></div>
      <div className="fila">{LIBROS.map(([l, t]) => <button key={l} className="secundario" onClick={() => descargar(`/contabilidad/ple/inventarios-balances/${fecha}/${l}`).catch(() => {})}>PLE {t}</button>)}</div>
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
