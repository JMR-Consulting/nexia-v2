// Estados financieros y Libro de Inventarios y Balances (D-249): Estado de Situación Financiera y Estado de Resultados con los rubros de la
// tabla 34 del PLE (catálogo 01, SMV Sector Diversas), archivos 3.x a una fecha de balance y la asignación de cuentas a rubros.
import { useState } from 'react'
import { api, descargar, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Tabla, useDatos } from './comunes.jsx'

const LIBROS = [['030100', '3.1 Situación'], ['032000', '3.20 Resultados'], ['031700', '3.17 Comprobación'], ['030300', '3.3 Cuentas 12-13'], ['030400', '3.4 Cuenta 14'],
  ['030500', '3.5 Cuentas 16-17'], ['030700', '3.7 Inventarios'], ['031100', '3.11 Cuenta 41'], ['031200', '3.12 Cuentas 42-43'], ['031300', '3.13 Cuentas 46-47']]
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
