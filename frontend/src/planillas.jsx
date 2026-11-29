// Planillas, bloques P.1 y P.2 (contrato de Planillas v0.1, D-128): trabajadores y contratos, planilla del mes y parámetros legales.
import { useState } from 'react'
import { api, descargar, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const REGIMEN = { general: 'General', pequena: 'Pequeña empresa', micro: 'Microempresa' }
const AFPS = ['HABITAT', 'INTEGRA', 'PRIMA', 'PROFUTURO']
const mesAnterior = () => { const d = new Date(); d.setDate(1); d.setMonth(d.getMonth() - 1); return d.toISOString().slice(0, 7) }

export function Trabajadores() {
  const { datos, error, cargar } = useDatos('/planillas/contratos', null, [])
  const [n, setN] = useState(null)
  const [cese, setCese] = useState(null)
  const [err, setErr] = useState(null)
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    try {
      await api('/planillas/contratos', { metodo: 'POST', cuerpo: { trabajador: { tipo_documento: n.tipo_documento, numero_documento: n.numero_documento, nombre: n.nombre },
        regimen: n.regimen, cargo: n.cargo, centro_costo: n.centro_costo, pago: n.pago || 'mensual', remuneracion: (n.pago || 'mensual') === 'mensual' ? n.remuneracion : '0', asignacion_familiar: n.asignacion_familiar, pension: n.pension,
        ingreso: n.ingreso, salud: n.regimen === 'micro' ? n.salud : 'essalud', ...(n.pension === 'AFP' ? { afp: n.afp, comision: n.comision, ...(n.cuspp ? { cuspp: n.cuspp } : {}) } : {}) } })
      setN(null); cargar()
    } catch (ex) { setErr(ex) }
  }
  const cesar = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api(`/planillas/contratos/${cese.id}/cese`, { metodo: 'PUT', cuerpo: { fecha: cese.fecha } }); setCese(null); cargar() } catch (ex) { setErr(ex) }
  }
  const vigentes = (datos || []).filter((k) => !k.cese)
  return (
    <>
      <Encabezado titulo="Trabajadores" descripcion="Contrato de cada trabajador: régimen, cargo, centro de costo, remuneración mensual (o a destajo: su remuneración es el destajo del mes que trae Confección), asignación familiar y sistema de pensiones. El trabajador queda entre los terceros de la empresa.">
        {!n && <button onClick={() => setN({ tipo_documento: '1', numero_documento: '', nombre: '', regimen: 'general', cargo: '', centro_costo: 'PRO', remuneracion: '',
          asignacion_familiar: false, pension: 'ONP', afp: 'HABITAT', comision: 'flujo', cuspp: '', salud: 'essalud', ingreso: hoyLocal() })}>+ Nuevo contrato</button>}
      </Encabezado>
      <Error error={err || error} />
      {n && <form className="tarjeta" onSubmit={guardar}>
        <div className="fila">
          <label style={{ maxWidth: 170 }}>Documento<select value={n.tipo_documento} onChange={(e) => setN({ ...n, tipo_documento: e.target.value })}>
            <option value="1">DNI</option><option value="4">Carné de extranjería</option><option value="7">Pasaporte</option></select></label>
          <label style={{ maxWidth: 170 }}>Número<input required value={n.numero_documento} onChange={(e) => setN({ ...n, numero_documento: e.target.value.toUpperCase() })} /></label>
          <label style={{ flex: 3 }}>Apellidos y nombres<input required value={n.nombre} onChange={(e) => setN({ ...n, nombre: e.target.value })} /></label></div>
        <div className="fila">
          <label>Régimen<select value={n.regimen} onChange={(e) => setN({ ...n, regimen: e.target.value })}>{Object.entries(REGIMEN).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          <label style={{ flex: 2 }}>Cargo<input required value={n.cargo} onChange={(e) => setN({ ...n, cargo: e.target.value })} /></label>
          <label style={{ maxWidth: 140 }}>Centro de costo<input required value={n.centro_costo} onChange={(e) => setN({ ...n, centro_costo: e.target.value.toUpperCase() })} /></label>
          <label style={{ maxWidth: 190 }}>Pago<select value={n.pago || 'mensual'} onChange={(e) => setN({ ...n, pago: e.target.value })}><option value="mensual">Mensual</option>
            <option value="destajo">Destajo del taller</option><option value="domicilio">Trabajo a domicilio</option></select></label>
          {(n.pago || 'mensual') === 'mensual' && <label style={{ maxWidth: 160 }}>Remuneración<input required value={n.remuneracion} placeholder="0.00" onChange={(e) => setN({ ...n, remuneracion: e.target.value })} /></label>}
          <label style={{ maxWidth: 190 }}>Ingreso<input type="date" value={n.ingreso} onChange={(e) => setN({ ...n, ingreso: e.target.value })} /></label></div>
        <div className="fila">
          {n.regimen === 'micro' && <label style={{ maxWidth: 230 }}>Seguro de salud<select value={n.salud} onChange={(e) => setN({ ...n, salud: e.target.value })}>
            <option value="essalud">EsSalud 9 %</option><option value="sis">SIS semicontributivo</option></select></label>}
          <label style={{ maxWidth: 230 }} title={n.regimen === 'general' ? '' : 'En MYPE no es obligatoria: solo si la empresa la otorga'}>Asignación familiar{n.regimen !== 'general' && ' (voluntaria)'}<select value={n.asignacion_familiar ? 'si' : 'no'} onChange={(e) => setN({ ...n, asignacion_familiar: e.target.value === 'si' })}>
            <option value="no">No</option><option value="si">Sí</option></select></label>
          <label style={{ maxWidth: 140 }}>Pensión<select value={n.pension} onChange={(e) => setN({ ...n, pension: e.target.value })}><option value="ONP">ONP</option><option value="AFP">AFP</option></select></label>
          {n.pension === 'AFP' && <>
            <label style={{ maxWidth: 180 }}>AFP<select value={n.afp} onChange={(e) => setN({ ...n, afp: e.target.value })}>{AFPS.map((a) => <option key={a}>{a}</option>)}</select></label>
            <label style={{ maxWidth: 170 }}>Comisión<select value={n.comision} onChange={(e) => setN({ ...n, comision: e.target.value })}><option value="flujo">Sobre flujo</option><option value="mixta">Mixta (sobre saldo)</option></select></label>
            <label style={{ maxWidth: 190 }}>CUSPP<input value={n.cuspp} onChange={(e) => setN({ ...n, cuspp: e.target.value.toUpperCase() })} /></label></>}
          <button>Guardar</button><button type="button" className="secundario" onClick={() => setN(null)}>Cancelar</button></div>
      </form>}
      {cese && <form className="tarjeta fila" onSubmit={cesar}>
        <b style={{ alignSelf: 'center' }}>Cese de {cese.nombre}</b>
        <label style={{ maxWidth: 200 }}>Fecha de cese<input type="date" value={cese.fecha} onChange={(e) => setCese({ ...cese, fecha: e.target.value })} /></label>
        <button className="peligro">Registrar cese</button><button type="button" className="secundario" onClick={() => setCese(null)}>Cancelar</button></form>}
      <div className="grilla"><Indicador valor={vigentes.length} rotulo="Contratos vigentes" />
        <Indicador valor={`S/ ${soles(vigentes.reduce((s, k) => s + Number(k.remuneracion), 0))}`} rotulo="Remuneraciones mensuales" /></div>
      <Tabla filas={datos} columnas={[{ campo: 'nombre', titulo: 'Trabajador', ver: (k) => <b>{k.nombre}</b> }, { campo: 'numero_documento', titulo: 'Documento' },
        { campo: 'cargo', titulo: 'Cargo' }, { campo: 'regimen', titulo: 'Régimen', ver: (k) => REGIMEN[k.regimen] }, { campo: 'centro_costo', titulo: 'Centro' },
        { campo: 'remuneracion', titulo: 'Remuneración', num: true, ver: (k) => soles(k.remuneracion) }, { campo: 'pension', titulo: 'Pensión', ver: (k) => (k.afp ? `${k.afp} · ${k.comision}` : 'ONP') }, { campo: 'salud', titulo: 'Salud', ver: (k) => (k.salud === 'sis' ? 'SIS' : 'EsSalud') },
        { campo: 'ingreso', titulo: 'Ingreso', ver: (k) => <span style={{ whiteSpace: 'nowrap' }}>{k.ingreso}</span> }, { campo: 'cese', titulo: 'Cese', ver: (k) => k.cese || <button className="secundario" onClick={() => setCese({ id: k.id, nombre: k.nombre, fecha: hoyLocal() })}>Cesar</button> }]} />
    </>
  )
}

const NOV = [['faltas', 'Faltas (días)'], ['tardanza', 'Tardanza (min)'], ['horas_25', 'H. extra 25 %'], ['horas_35', 'H. extra 35 %'], ['otros_ingresos', 'Otros ingresos'], ['adelantos', 'Adelantos']]

export function PlanillaMes() {
  const [periodo, setPeriodo] = useState(mesAnterior())
  const cerradas = useDatos('/planillas/planillas', null, [])
  const cerrada = (cerradas.datos || []).find((p) => p.periodo === periodo)
  const previa = useDatos(cerrada ? null : '/planillas/planillas/previa', { periodo }, [periodo, cerrada?.id])
  const detalle = useDatos(cerrada ? `/planillas/planillas/${cerrada.id}` : null, null, [cerrada?.id])
  const nov = useDatos(cerrada ? null : `/planillas/novedades/${periodo}`, null, [periodo, cerrada?.id])
  const [edit, setEdit] = useState(null)
  const [err, setErr] = useState(null)
  const [aviso, setAviso] = useState(null)
  const d = cerrada ? detalle.datos : previa.datos
  const abrir = () => setEdit(Object.fromEntries((d?.lineas || []).map((x) => {
    const v = (nov.datos || []).find((n) => n.contrato_id === x.contrato_id) || {}
    return [x.contrato_id, Object.fromEntries(NOV.map(([k]) => [k, v[k] && Number(v[k]) ? String(v[k]) : '']))]
  })))
  const guardar = async () => {
    setErr(null)
    try {
      await api(`/planillas/novedades/${periodo}`, { metodo: 'PUT', cuerpo: { novedades: Object.entries(edit).filter(([, v]) => Object.values(v).some((x) => x && Number(x)))
        .map(([contrato_id, v]) => ({ contrato_id, ...Object.fromEntries(Object.entries(v).filter(([, x]) => x !== '').map(([k, x]) => [k, k === 'tardanza' ? Number(x) : x])) })) } })
      setEdit(null); nov.cargar(); previa.cargar()
    } catch (ex) { setErr(ex) }
  }
  const cerrar = async () => {
    setErr(null)
    try { const r = await api('/planillas/planillas', { metodo: 'POST', cuerpo: { periodo } }); setAviso(`${r.registro} cerrada${r.asiento_id ? ' con su asiento' : ''}`); cerradas.cargar() } catch (ex) { setErr(ex) }
  }
  const t = d?.totales
  return (
    <>
      <Encabezado titulo="Planilla del mes" descripcion="Registre las novedades del mes (faltas, tardanzas, horas extra, otros ingresos y adelantos), revise el cálculo y ciérrela: queda el asiento de remuneraciones, aportes, retenciones y provisiones, y las boletas de pago.">
        {cerrada && <button className="secundario" onClick={() => descargar(`/planillas/planillas/${cerrada.id}/boletas`)}>Boletas en PDF</button>}
        {!cerrada && d && !edit && <button className="secundario" onClick={abrir}>Novedades del mes</button>}
        {!cerrada && d && !edit && <button onClick={cerrar}>Cerrar la planilla</button>}
      </Encabezado>
      <div className="tarjeta"><div className="fila"><label style={{ maxWidth: 200 }}>Mes<input type="month" value={periodo} onChange={(e) => { setPeriodo(e.target.value); setEdit(null); setAviso(null) }} /></label>
        <p className="nota" style={{ alignSelf: 'center' }}>{cerrada ? `Cerrada: ${cerrada.registro}` : 'Abierta: el cálculo se actualiza con cada novedad'}</p></div></div>
      <Error error={err || previa.error || detalle.error} />
      {aviso && <div className="ok">{aviso}</div>}
      {edit && <div className="tarjeta">
        <table className="matriz"><thead><tr><th>Trabajador</th>{NOV.map(([k, v]) => <th key={k} className="n">{v}</th>)}</tr></thead>
          <tbody>{d.lineas.map((x) => <tr key={x.contrato_id}><td>{x.nombre}</td>{NOV.map(([k]) => <td key={k} className="n">
            <input style={{ width: 90, textAlign: 'right' }} value={edit[x.contrato_id][k]} onChange={(e) => setEdit({ ...edit, [x.contrato_id]: { ...edit[x.contrato_id], [k]: e.target.value } })} /></td>)}</tr>)}</tbody></table>
        <div className="acciones" style={{ marginTop: 10 }}><button onClick={guardar}>Guardar novedades</button><button className="secundario" onClick={() => setEdit(null)}>Cancelar</button></div></div>}
      {t && <div className="grilla"><Indicador valor={`S/ ${soles(t.afecta)}`} rotulo="Remuneraciones" /><Indicador valor={`S/ ${soles(t.neto)}`} rotulo="Neto a pagar" />
        <Indicador valor={`S/ ${soles(Number(t.essalud) + Number(t.sis))}`} rotulo="EsSalud y SIS" /><Indicador valor={`S/ ${soles(Number(t.gratificacion) + Number(t.bonificacion) + Number(t.cts) + Number(t.vacaciones))}`} rotulo="Provisiones del mes" /></div>}
      {d && <Tabla filas={d.lineas} total={t && { nombre: 'Total', afecta: soles(t.afecta), onp: soles(t.onp), afp: soles(Number(t.afp_aporte) + Number(t.afp_prima) + Number(t.afp_comision)),
        renta5: soles(t.renta5), adelantos: soles(t.adelantos), neto: soles(t.neto), essalud: soles(Number(t.essalud) + Number(t.sis)) }} columnas={[
        { campo: 'nombre', titulo: 'Trabajador' }, { campo: 'dias', titulo: 'Días', num: true, ver: (x) => Number(x.dias) },
        { campo: 'afecta', titulo: 'Remuneración', num: true, ver: (x) => soles(x.afecta) }, { campo: 'onp', titulo: 'ONP', num: true, ver: (x) => soles(x.onp) },
        { campo: 'afp', titulo: 'AFP', num: true, ver: (x) => soles(Number(x.afp_aporte) + Number(x.afp_prima) + Number(x.afp_comision)) },
        { campo: 'renta5', titulo: '5.ª cat.', num: true, ver: (x) => soles(x.renta5) }, { campo: 'adelantos', titulo: 'Adelantos', num: true, ver: (x) => soles(x.adelantos) },
        { campo: 'a_cuenta', titulo: 'Destajo pagado', num: true, ver: (x) => soles(x.a_cuenta) }, { campo: 'defectos', titulo: 'Defectos', num: true, ver: (x) => soles(x.defectos) },
        { campo: 'por_retener', titulo: 'Retener en destajo', num: true, ver: (x) => soles(x.por_retener) },
        { campo: 'neto', titulo: 'Neto', num: true, ver: (x) => <b>{soles(x.neto)}</b> }, { campo: 'essalud', titulo: 'EsSalud / SIS', num: true, ver: (x) => soles(Number(x.essalud) + Number(x.sis)) }]} />}
    </>
  )
}

export function ParametrosPlanilla() {
  const { datos, error, cargar } = useDatos('/planillas/parametros', null, [])
  const [p, setP] = useState(null)
  const [a, setA] = useState(null)
  const [err, setErr] = useState(null)
  const enviar = async (e, ruta, cuerpo, fin) => { e.preventDefault(); setErr(null); try { await api(ruta, { metodo: 'POST', cuerpo }); fin(); cargar() } catch (ex) { setErr(ex) } }
  const pct = (v) => `${(Number(v) * 100).toFixed(2)} %`
  return (
    <>
      <Encabezado titulo="Parámetros de planilla" descripcion="Valores legales con su fecha de vigencia y tasas de las AFP por mes de devengue. Las tasas se traen de la SBS cada mes en forma automática; aquí se pueden corregir. La planilla usa los vigentes al último día del mes.">
        {!p && <button className="secundario" onClick={() => setP({ desde: hoyLocal(), uit: '', rmv: '', essalud: '0.09', onp: '0.13', afp_aporte: '0.10', sis: '15.00' })}>+ Nueva vigencia</button>}
        {!a && <button onClick={() => setA({ afp: 'HABITAT', desde: hoyLocal().slice(0, 7), comision_flujo: '', prima: '', tope_prima: '' })}>+ Tasas AFP del mes</button>}
      </Encabezado>
      <Error error={err || error} />
      {p && <form className="tarjeta fila" onSubmit={(e) => enviar(e, '/planillas/parametros', p, () => setP(null))}>
        <label style={{ maxWidth: 190 }}>Desde<input type="date" value={p.desde} onChange={(e) => setP({ ...p, desde: e.target.value })} /></label>
        {[['uit', 'UIT'], ['rmv', 'RMV'], ['essalud', 'EsSalud (tasa)'], ['onp', 'ONP (tasa)'], ['afp_aporte', 'Aporte AFP (tasa)'], ['sis', 'SIS empleador (S/)']].map(([k, t]) =>
          <label key={k} style={{ maxWidth: 140 }}>{t}<input required value={p[k]} onChange={(e) => setP({ ...p, [k]: e.target.value })} /></label>)}
        <button>Guardar</button><button type="button" className="secundario" onClick={() => setP(null)}>Cancelar</button></form>}
      {a && <form className="tarjeta fila" onSubmit={(e) => enviar(e, '/planillas/afp', a, () => setA(null))}>
        <label style={{ maxWidth: 170 }}>AFP<select value={a.afp} onChange={(e) => setA({ ...a, afp: e.target.value })}>{AFPS.map((x) => <option key={x}>{x}</option>)}</select></label>
        <label style={{ maxWidth: 170 }}>Devengue desde<input type="month" value={a.desde} onChange={(e) => setA({ ...a, desde: e.target.value })} /></label>
        {[['comision_flujo', 'Comisión flujo (tasa)'], ['prima', 'Prima de seguro (tasa)'], ['tope_prima', 'Rem. máxima asegurable']].map(([k, t]) =>
          <label key={k} style={{ maxWidth: 170 }}>{t}<input required value={a[k]} onChange={(e) => setA({ ...a, [k]: e.target.value })} /></label>)}
        <button>Guardar</button><button type="button" className="secundario" onClick={() => setA(null)}>Cancelar</button></form>}
      <h3>Valores legales</h3>
      <Tabla filas={datos?.parametros} columnas={[{ campo: 'desde', titulo: 'Desde' }, { campo: 'uit', titulo: 'UIT', num: true, ver: (x) => soles(x.uit) },
        { campo: 'rmv', titulo: 'RMV', num: true, ver: (x) => soles(x.rmv) }, { campo: 'essalud', titulo: 'EsSalud', num: true, ver: (x) => pct(x.essalud) },
        { campo: 'onp', titulo: 'ONP', num: true, ver: (x) => pct(x.onp) }, { campo: 'afp_aporte', titulo: 'Aporte AFP', num: true, ver: (x) => pct(x.afp_aporte) },
        { campo: 'sis', titulo: 'SIS empleador', num: true, ver: (x) => soles(x.sis) }]} />
      <h3>Tasas de las AFP</h3>
      <Tabla filas={datos?.afp} columnas={[{ campo: 'afp', titulo: 'AFP' }, { campo: 'desde', titulo: 'Devengue desde' },
        { campo: 'comision_flujo', titulo: 'Comisión flujo', num: true, ver: (x) => pct(x.comision_flujo) }, { campo: 'prima', titulo: 'Prima de seguro', num: true, ver: (x) => pct(x.prima) },
        { campo: 'tope_prima', titulo: 'Rem. máxima asegurable', num: true, ver: (x) => soles(x.tope_prima) }]} />
    </>
  )
}
