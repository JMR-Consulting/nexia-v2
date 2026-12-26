// D-259: Caja del negocio, la primera microapp. Pensada para el celular: botones grandes, un toque por venta o gasto, la caja del día
// arriba y el cierre contando el efectivo. Lo anotado no se borra: se anula con su motivo.
import { useState } from 'react'
import { api, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const MEDIOS = [['efectivo', 'Efectivo'], ['yape', 'Yape'], ['plin', 'Plin']]
const NOMBRE_MEDIO = Object.fromEntries(MEDIOS)

export function CajaNegocio() {
  const [fecha, setFecha] = useState(hoyLocal())
  const [medio, setMedio] = useState('efectivo')
  const [colaborador, setColaborador] = useState(null)
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const [contado, setContado] = useState('')
  const cfg = useDatos('/caja-negocio/configuracion', null, [])
  const conceptos = useDatos('/caja-negocio/conceptos', null, [])
  const colaboradores = useDatos('/caja-negocio/colaboradores', null, [])
  const dia = useDatos('/caja-negocio/dia', { fecha }, [fecha])
  const movs = useDatos('/caja-negocio/movimientos', { fecha }, [fecha])
  const recargar = () => { dia.cargar(); movs.cargar() }
  const cerrado = !!dia.datos?.cierre
  const anotar = async (c) => {
    if (ocupado) return
    let importe = c.precio
    if (!importe || c.tipo === 'gasto') {
      const v = window.prompt(`${c.nombre}: ¿cuánto? (S/)`, c.precio || '')
      if (v === null) return
      importe = v.trim().replace(',', '.')
    }
    setErr(null); setOcupado(true)
    try {
      await api('/caja-negocio/movimientos', { metodo: 'POST', cuerpo: { fecha, concepto_id: c.id, medio, importe,
        colaborador_id: c.tipo === 'venta' ? colaborador : null } })
      recargar()
    } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  const anular = async (m) => {
    const motivo = window.prompt(`Anular ${m.concepto} de S/ ${soles(m.importe)}. Motivo:`)
    if (!motivo) return
    setErr(null); setOcupado(true)
    try { await api(`/caja-negocio/movimientos/${m.id}/anulacion`, { metodo: 'POST', cuerpo: { motivo } }); recargar() } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  const cerrar = async (e) => {
    e.preventDefault(); setErr(null); setOcupado(true)
    try { await api('/caja-negocio/cierres', { metodo: 'POST', cuerpo: { fecha, efectivo_contado: contado.replace(',', '.') } }); setContado(''); recargar() }
    catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  const activos = (conceptos.datos || []).filter((c) => c.activo)
  const d = dia.datos
  return (
    <div className="caja-negocio">
      <Encabezado titulo={cfg.datos?.nombre || 'Caja del negocio'} descripcion="Toque un botón por cada venta o gasto. Elija antes cómo le pagaron y, si quiere, quién atendió." />
      <Error error={cfg.error || conceptos.error || dia.error || movs.error || err} />
      {cfg.datos && !cfg.datos.nombre && <div className="aviso">Configure primero el nombre y el giro del negocio en «Configurar mi negocio».</div>}
      <div className="fila"><label>Día<input type="date" value={fecha} max={hoyLocal()} onChange={(e) => setFecha(e.target.value)} /></label></div>
      {d && <div className="grilla">
        <Indicador valor={`S/ ${soles(d.quedo)}`} rotulo="Quedó hoy" tono="destacado" />
        <Indicador valor={`S/ ${soles(d.ventas)}`} rotulo={`Entró · ${d.numero_ventas} ventas`} />
        <Indicador valor={`S/ ${soles(d.gastos)}`} rotulo="Salió" />
        <Indicador valor={`S/ ${soles(d.por_medio.yape)} · S/ ${soles(d.por_medio.plin)}`} rotulo="Yape · Plin" />
      </div>}
      {cerrado ? <div className="aviso">Caja cerrada por {d.cierre.cerrado_por}: se contó S/ {soles(d.cierre.efectivo_contado)} y se esperaba S/ {soles(d.cierre.efectivo_esperado)} (diferencia S/ {soles(d.cierre.diferencia)}).</div> : <>
        <h3 className="titulo-bloque">¿Cómo le pagaron?</h3>
        <div className="botones-grandes">{MEDIOS.map(([k, n]) => <button key={k} type="button" className={medio === k ? '' : 'secundario'} onClick={() => setMedio(k)}>{n}</button>)}</div>
        {!!colaboradores.datos?.filter((k) => k.activo).length && <>
          <h3 className="titulo-bloque">¿Quién atendió?</h3>
          <div className="botones-grandes">
            <button type="button" className={colaborador ? 'secundario' : ''} onClick={() => setColaborador(null)}>Nadie en especial</button>
            {colaboradores.datos.filter((k) => k.activo).map((k) => <button key={k.id} type="button" className={colaborador === k.id ? '' : 'secundario'} onClick={() => setColaborador(k.id)}>{k.nombre}</button>)}
          </div></>}
        <h3 className="titulo-bloque">Vendí</h3>
        <div className="botones-grandes">{activos.filter((c) => c.tipo === 'venta').map((c) => <button key={c.id} type="button" className="venta" disabled={ocupado} onClick={() => anotar(c)}>{c.nombre}{c.precio ? ` · S/ ${soles(c.precio)}` : ''}</button>)}</div>
        <h3 className="titulo-bloque">Gasté</h3>
        <div className="botones-grandes">{activos.filter((c) => c.tipo === 'gasto').map((c) => <button key={c.id} type="button" className="gasto" disabled={ocupado} onClick={() => anotar(c)}>{c.nombre}</button>)}</div>
      </>}
      {!!d?.por_colaborador.length && <>
        <h3 className="titulo-bloque">Por colaborador</h3>
        <Tabla nombre="caja-por-colaborador" filas={d.por_colaborador} columnas={[{ campo: 'colaborador', titulo: 'Colaborador' }, { campo: 'ventas', titulo: 'Ventas' },
          { campo: 'importe', titulo: 'Importe (S/)', ver: (x) => soles(x.importe) }]} />
      </>}
      <h3 className="titulo-bloque">Lo anotado</h3>
      <Tabla nombre="caja-del-dia" filas={movs.datos || []} columnas={[{ campo: 'hora', titulo: 'Hora' },
        { campo: 'concepto', titulo: 'Concepto', ver: (m) => <span style={m.anulado ? { textDecoration: 'line-through' } : null}>{m.tipo === 'gasto' ? 'Gasto · ' : ''}{m.concepto}{m.colaborador ? ` · ${m.colaborador}` : ''}<br /><small>{NOMBRE_MEDIO[m.medio]}</small></span> },
        { campo: 'importe', titulo: 'S/', ver: (m) => soles(m.importe) },
        { campo: 'accion', titulo: '', ver: (m) => (m.anulado ? <span className="nota">Anulado: {m.motivo_anulacion}</span>
          : !cerrado && <button type="button" className="secundario" disabled={ocupado} onClick={() => anular(m)}>Anular</button>) }]} />
      {d && !cerrado && <form onSubmit={cerrar}>
        <h3 className="titulo-bloque">Cerrar el día</h3>
        <p className="nota">En efectivo debería haber S/ {soles(d.efectivo_esperado)}. Cuente la caja y anote lo que hay.</p>
        <div className="fila"><label>Efectivo contado (S/)<input inputMode="decimal" required value={contado} onChange={(e) => setContado(e.target.value)} /></label>
          <button disabled={ocupado}>Cerrar el día</button></div>
      </form>}
    </div>
  )
}

export function ConfigCajaNegocio() {
  const cfg = useDatos('/caja-negocio/configuracion', null, [])
  const conceptos = useDatos('/caja-negocio/conceptos', null, [])
  const colaboradores = useDatos('/caja-negocio/colaboradores', null, [])
  const [f, setF] = useState(null)
  const [nuevo, setNuevo] = useState({ tipo: 'venta', nombre: '', precio: '' })
  const [persona, setPersona] = useState('')
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const c = f ?? (cfg.datos && { nombre: cfg.datos.nombre || '', giro: cfg.datos.giro || 'servicio' })
  const llamar = async (fn) => { setErr(null); setOcupado(true); try { await fn() } catch (ex) { setErr(ex) } finally { setOcupado(false) } }
  const guardar = (e) => { e.preventDefault(); llamar(async () => { await api('/caja-negocio/configuracion', { metodo: 'PUT', cuerpo: c }); setF(null); cfg.cargar() }) }
  const agregar = (e) => { e.preventDefault(); llamar(async () => {
    await api('/caja-negocio/conceptos', { metodo: 'POST', cuerpo: { tipo: nuevo.tipo, nombre: nuevo.nombre, precio: nuevo.precio ? nuevo.precio.replace(',', '.') : null } })
    setNuevo({ ...nuevo, nombre: '', precio: '' }); conceptos.cargar() }) }
  const cambiar = (x) => llamar(async () => { await api(`/caja-negocio/conceptos/${x.id}`, { metodo: 'PUT', cuerpo: { nombre: x.nombre, precio: x.precio, activo: !x.activo } }); conceptos.cargar() })
  const agregarPersona = (e) => { e.preventDefault(); llamar(async () => { await api('/caja-negocio/colaboradores', { metodo: 'POST', cuerpo: { nombre: persona } }); setPersona(''); colaboradores.cargar() }) }
  const cambiarPersona = (x) => llamar(async () => { await api(`/caja-negocio/colaboradores/${x.id}`, { metodo: 'PUT', cuerpo: { nombre: x.nombre, activo: !x.activo } }); colaboradores.cargar() })
  return (
    <>
      <Encabezado titulo="Configurar mi negocio" descripcion="El nombre, si vende mercadería o servicios (de eso depende la cuenta de la venta), los botones de venta y de gasto con su precio y quiénes atienden." />
      <Error error={cfg.error || conceptos.error || colaboradores.error || err} />
      {c && <form onSubmit={guardar}><div className="fila">
        <label>Nombre del negocio<input required minLength={2} maxLength={80} value={c.nombre} onChange={(e) => setF({ ...c, nombre: e.target.value })} /></label>
        <label>Vende<select value={c.giro} onChange={(e) => setF({ ...c, giro: e.target.value })}><option value="servicio">Servicios (barbería, peluquería)</option><option value="mercaderia">Mercadería (puesto, bodega)</option></select></label>
        <button disabled={ocupado}>Guardar</button></div></form>}
      <h3 className="titulo-bloque">Botones de venta y de gasto</h3>
      <form onSubmit={agregar}><div className="fila">
        <label>Tipo<select value={nuevo.tipo} onChange={(e) => setNuevo({ ...nuevo, tipo: e.target.value })}><option value="venta">Venta</option><option value="gasto">Gasto</option></select></label>
        <label>Nombre<input required minLength={2} maxLength={60} value={nuevo.nombre} onChange={(e) => setNuevo({ ...nuevo, nombre: e.target.value })} /></label>
        <label>Precio (S/, opcional)<input inputMode="decimal" value={nuevo.precio} onChange={(e) => setNuevo({ ...nuevo, precio: e.target.value })} /></label>
        <button disabled={ocupado}>Agregar</button></div></form>
      <Tabla nombre="conceptos-caja" filas={conceptos.datos || []} columnas={[{ campo: 'tipo', titulo: 'Tipo', ver: (x) => (x.tipo === 'venta' ? 'Venta' : 'Gasto') },
        { campo: 'nombre', titulo: 'Nombre' }, { campo: 'precio', titulo: 'Precio (S/)', ver: (x) => (x.precio ? soles(x.precio) : '—') },
        { campo: 'activo', titulo: '', ver: (x) => <button type="button" className="secundario" disabled={ocupado} onClick={() => cambiar(x)}>{x.activo ? 'Desactivar' : 'Activar'}</button> }]} />
      <h3 className="titulo-bloque">Quiénes atienden</h3>
      <form onSubmit={agregarPersona}><div className="fila">
        <label>Nombre<input required minLength={2} maxLength={60} value={persona} onChange={(e) => setPersona(e.target.value)} /></label>
        <button disabled={ocupado}>Agregar</button></div></form>
      <Tabla nombre="colaboradores-caja" filas={colaboradores.datos || []} columnas={[{ campo: 'nombre', titulo: 'Nombre' },
        { campo: 'activo', titulo: '', ver: (x) => <button type="button" className="secundario" disabled={ocupado} onClick={() => cambiarPersona(x)}>{x.activo ? 'Desactivar' : 'Activar'}</button> }]} />
    </>
  )
}
