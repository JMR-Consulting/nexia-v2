// Planillas, bloques P.1 y P.2 (contrato de Planillas v0.1, D-128): trabajadores y contratos, planilla del mes y parámetros legales.
import { useState } from 'react'
import { api, descargar, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const REGIMEN = { general: 'General', pequena: 'Pequeña empresa', micro: 'Microempresa', construccion: 'Construcción civil', agrario: 'Agrario (Ley 31110)' }
const CATEGORIA = { operario: 'Operario', oficial: 'Oficial', peon: 'Peón' }
const AFPS = ['HABITAT', 'INTEGRA', 'PRIMA', 'PROFUTURO']
// D-131: modalidades del contrato (TUO del D. Leg. 728) y sectores del perfil laboral
const MODALIDAD = { indeterminado: 'Plazo indeterminado', necesidad_mercado: 'Necesidades del mercado', inicio_actividad: 'Inicio o incremento de actividad',
  reconversion: 'Reconversión empresarial', ocasional: 'Ocasional', suplencia: 'Suplencia', emergencia: 'Emergencia', especifico: 'Obra o servicio específico',
  intermitente: 'Intermitente', temporada: 'Temporada', exportacion: 'Exportación no tradicional (D. L. 22342)' }
const SECTORES = { comercio: 'Comercio', servicios: 'Servicios', industria: 'Industria', textil: 'Textil y confección', agrario: 'Agrario y agroindustrial',
  construccion: 'Construcción', pesca: 'Pesca', mineria: 'Minería', transporte: 'Transporte', otros: 'Otros' }
const ALERTA = { vencido: 'Vencido', por_vencer: 'Por vencer', vence_hoy: 'Vence hoy', sin_registro: 'Sin presentar a la AAT', fin_prueba: 'Fin del periodo de prueba', tope_cinco_anios: 'Tope de 5 años' }
// D-175: tabla 17 del T-Registro (motivos más usados en el sector privado)
const MOTIVO_CESE = { '01': 'Renuncia', '02': 'Renuncia con incentivos', '03': 'Despido', '04': 'Cese colectivo', '05': 'Jubilación', '06': 'Invalidez absoluta permanente',
  '07': 'Término de obra o servicio, vencimiento del plazo', '08': 'Mutuo disenso', '09': 'Fallecimiento', '17': 'No se inició la relación laboral' }
const FICHA_VACIA = { apellido_paterno: '', apellido_materno: '', nombres: '', nacimiento: '', sexo: '1', nacionalidad: '', pais_emisor: '', celular: '', correo: '',
  via_tipo: '1', via_nombre: '', via_numero: '', departamento: '', interior: '', manzana: '', lote: '', kilometro: '', block: '', etapa: '', zona_tipo: '', zona_nombre: '',
  referencia: '', ubigeo: '', situacion_educativa: '07', ocupacion: '', discapacidad: false, sindicalizado: false, jornada_atipica: false, jornada_maxima: true,
  nocturno: false, categoria_ocupacional: '02', situacion_especial: '0', tipo_pago: '2', sctr_salud: '', sctr_pension: '0', eps: '' }
const mesAnterior = () => { const d = new Date(); d.setDate(1); d.setMonth(d.getMonth() - 1); return d.toISOString().slice(0, 7) }

export function Trabajadores() {
  const { datos, error, cargar } = useDatos('/planillas/contratos', null, [])
  const perfil = useDatos('/planillas/perfil', null, []).datos
  const avisos = useDatos('/planillas/alertas', null, []).datos
  const [n, setN] = useState(null)
  const [cese, setCese] = useState(null)
  const [sel, setSel] = useState(null)
  const regimenes = perfil?.regimenes || ['general']
  const [err, setErr] = useState(null)
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    try {
      await api('/planillas/contratos', { metodo: 'POST', cuerpo: { trabajador: { tipo_documento: n.tipo_documento, numero_documento: n.numero_documento, nombre: n.nombre },
        regimen: n.regimen, cargo: n.cargo, centro_costo: n.centro_costo, pago: n.regimen === 'construccion' ? 'jornal' : (n.pago || 'mensual'),
        remuneracion: n.regimen !== 'construccion' && (n.pago || 'mensual') === 'mensual' ? n.remuneracion : '0',
        ...(n.regimen === 'construccion' ? { categoria: n.categoria || 'operario', obra: n.obra, hijos_escolares: Number(n.hijos_escolares || 0), ...((n.categoria || 'operario') === 'operario' && n.especialidad ? { especialidad: n.especialidad } : {}) } : {}),
        ...(n.regimen === 'agrario' ? { area: 'operativa', prorratea: n.prorratea !== false } : {}),
        ...(n.cts_entidad ? { cts_entidad: n.cts_entidad } : {}), ...(n.cts_cuenta ? { cts_cuenta: n.cts_cuenta } : {}), asignacion_familiar: n.asignacion_familiar, pension: n.pension,
        ingreso: n.ingreso, salud: n.regimen === 'micro' ? n.salud : 'essalud', ...(n.pension === 'AFP' ? { afp: n.afp, comision: n.comision, ...(n.cuspp ? { cuspp: n.cuspp } : {}) } : {}),
        modalidad: n.modalidad, horas_semana: n.horas_semana, prueba_meses: Number(n.prueba_meses), ...(n.modalidad !== 'indeterminado' ? { causa: n.causa } : {}),
        ...(!['indeterminado', 'intermitente'].includes(n.modalidad) ? { fin: n.fin } : {}), ...(n.funciones ? { funciones: n.funciones } : {}), ...(n.domicilio ? { domicilio: n.domicilio } : {}) } })
      setN(null); cargar()
    } catch (ex) { setErr(ex) }
  }
  const cesar = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api(`/planillas/contratos/${cese.id}/cese`, { metodo: 'PUT', cuerpo: { fecha: cese.fecha, motivo: cese.motivo || null } }); setCese(null); cargar() } catch (ex) { setErr(ex) }
  }
  const vigentes = (datos || []).filter((k) => !k.cese)
  return (
    <>
      <Encabezado titulo="Trabajadores" descripcion="Contrato de cada trabajador: régimen, cargo, centro de costo, remuneración mensual (o a destajo: su remuneración es el destajo del mes que trae Confección), asignación familiar y sistema de pensiones. El trabajador queda entre los terceros de la empresa.">
        {!n && <button onClick={() => setN({ tipo_documento: '1', numero_documento: '', nombre: '', regimen: 'general', cargo: '', centro_costo: 'PRO', remuneracion: '',
          asignacion_familiar: false, pension: 'ONP', afp: 'HABITAT', comision: 'flujo', cuspp: '', salud: 'essalud', ingreso: hoyLocal(), modalidad: 'indeterminado', fin: '',
          causa: '', funciones: '', domicilio: '', horas_semana: '48', prueba_meses: '3' })}>+ Nuevo contrato</button>}
      </Encabezado>
      <Error error={err || error} />
      {n && <form className="tarjeta" onSubmit={guardar}>
        <div className="fila">
          <label style={{ maxWidth: 170 }}>Documento<select value={n.tipo_documento} onChange={(e) => setN({ ...n, tipo_documento: e.target.value })}>
            <option value="1">DNI</option><option value="4">Carné de extranjería</option><option value="7">Pasaporte</option></select></label>
          <label style={{ maxWidth: 170 }}>Número<input required value={n.numero_documento} onChange={(e) => setN({ ...n, numero_documento: e.target.value.toUpperCase() })} /></label>
          <label style={{ flex: 3 }}>Apellidos y nombres<input required value={n.nombre} onChange={(e) => setN({ ...n, nombre: e.target.value })} /></label></div>
        <div className="fila">
          <label>Régimen<select value={n.regimen} onChange={(e) => setN({ ...n, regimen: e.target.value })}>{regimenes.map((k) => <option key={k} value={k}>{REGIMEN[k]}</option>)}</select></label>
          <label style={{ flex: 2 }}>Cargo<input required value={n.cargo} onChange={(e) => setN({ ...n, cargo: e.target.value })} /></label>
          <label style={{ maxWidth: 140 }}>Centro de costo<input required value={n.centro_costo} onChange={(e) => setN({ ...n, centro_costo: e.target.value.toUpperCase() })} /></label>
          {n.regimen === 'construccion' && <>
            <label style={{ maxWidth: 160 }}>Categoría<select value={n.categoria || 'operario'} onChange={(e) => setN({ ...n, categoria: e.target.value })}>{Object.entries(CATEGORIA).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
            {(n.categoria || 'operario') === 'operario' && <label style={{ maxWidth: 230 }}>Especialidad (BAE)<select value={n.especialidad || ''} onChange={(e) => setN({ ...n, especialidad: e.target.value })}>
              <option value="">Sin especialidad</option>{Object.entries(ESPECIALIDAD).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>}
            <label style={{ maxWidth: 160 }}>Obra (código)<input required value={n.obra || ''} onChange={(e) => setN({ ...n, obra: e.target.value.toUpperCase() })} /></label>
            <label style={{ maxWidth: 170 }}>Hijos en edad escolar<input type="number" min="0" max="20" value={n.hijos_escolares || 0} onChange={(e) => setN({ ...n, hijos_escolares: e.target.value })} /></label></>}
          {n.regimen === 'agrario' && <label style={{ display: 'flex', gap: 6, alignItems: 'center', maxWidth: 300 }}><input type="checkbox" checked={n.prorratea !== false}
            onChange={(e) => setN({ ...n, prorratea: e.target.checked })} />Gratificación y CTS prorrateadas en el mes</label>}
          {n.regimen !== 'construccion' && n.regimen !== 'agrario' && <label style={{ maxWidth: 190 }}>Pago<select value={n.pago || 'mensual'} onChange={(e) => setN({ ...n, pago: e.target.value })}><option value="mensual">Mensual</option>
            <option value="destajo">Destajo del taller</option><option value="domicilio">Trabajo a domicilio</option></select></label>}
          {n.regimen !== 'construccion' && (n.pago || 'mensual') === 'mensual' && <label style={{ maxWidth: 160 }}>Remuneración<input required value={n.remuneracion} placeholder="0.00" onChange={(e) => setN({ ...n, remuneracion: e.target.value })} /></label>}
          <label style={{ maxWidth: 190 }}>Ingreso<input type="date" value={n.ingreso} onChange={(e) => setN({ ...n, ingreso: e.target.value })} /></label></div>
        <div className="fila">
          <label style={{ maxWidth: 230 }}>Seguro de salud<select value={n.salud} onChange={(e) => setN({ ...n, salud: e.target.value })}>
            <option value="essalud">EsSalud 9 %</option><option value="eps">EsSalud con EPS</option>{n.regimen === 'micro' && <option value="sis">SIS semicontributivo</option>}</select></label>
          <label style={{ maxWidth: 230 }} title={n.regimen === 'general' ? '' : 'En MYPE no es obligatoria: solo si la empresa la otorga'}>Asignación familiar{n.regimen !== 'general' && ' (voluntaria)'}<select value={n.asignacion_familiar ? 'si' : 'no'} onChange={(e) => setN({ ...n, asignacion_familiar: e.target.value === 'si' })}>
            <option value="no">No</option><option value="si">Sí</option></select></label>
          <label style={{ maxWidth: 140 }}>Pensión<select value={n.pension} onChange={(e) => setN({ ...n, pension: e.target.value })}><option value="ONP">ONP</option><option value="AFP">AFP</option></select></label>
          {n.pension === 'AFP' && <>
            <label style={{ maxWidth: 180 }}>AFP<select value={n.afp} onChange={(e) => setN({ ...n, afp: e.target.value })}>{AFPS.map((a) => <option key={a}>{a}</option>)}</select></label>
            <label style={{ maxWidth: 170 }}>Comisión<select value={n.comision} onChange={(e) => setN({ ...n, comision: e.target.value })}><option value="flujo">Sobre flujo</option><option value="mixta">Mixta (sobre saldo)</option></select></label>
            <label style={{ maxWidth: 190 }}>CUSPP<input value={n.cuspp} onChange={(e) => setN({ ...n, cuspp: e.target.value.toUpperCase() })} /></label></>}
        </div>
        <div className="fila">
          <label style={{ maxWidth: 260 }}>Modalidad<select value={n.modalidad} onChange={(e) => setN({ ...n, modalidad: e.target.value })}>{Object.entries(MODALIDAD).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          {!['indeterminado', 'intermitente'].includes(n.modalidad) && <label style={{ maxWidth: 190 }}>Vence<input type="date" required value={n.fin} onChange={(e) => setN({ ...n, fin: e.target.value })} /></label>}
          <label style={{ maxWidth: 150 }}>Horas por semana<input required value={n.horas_semana} onChange={(e) => setN({ ...n, horas_semana: e.target.value })} /></label>
          <label style={{ maxWidth: 170 }}>Periodo de prueba<select value={n.prueba_meses} onChange={(e) => setN({ ...n, prueba_meses: e.target.value })}><option value="3">3 meses</option><option value="6">6 meses (confianza)</option><option value="12">12 meses (dirección)</option></select></label>
          <label style={{ maxWidth: 200 }}>Entidad de su CTS<input value={n.cts_entidad || ''} onChange={(e) => setN({ ...n, cts_entidad: e.target.value })} /></label>
          <label style={{ maxWidth: 200 }}>Cuenta CTS<input value={n.cts_cuenta || ''} onChange={(e) => setN({ ...n, cts_cuenta: e.target.value })} /></label>
          <label style={{ flex: 2 }}>Domicilio del trabajador<input value={n.domicilio} onChange={(e) => setN({ ...n, domicilio: e.target.value })} /></label></div>
        {n.modalidad !== 'indeterminado' && <label>Causa objetiva de la contratación temporal<textarea required minLength={20} rows={2} value={n.causa} onChange={(e) => setN({ ...n, causa: e.target.value })} /></label>}
        <label>Funciones<textarea rows={2} value={n.funciones} onChange={(e) => setN({ ...n, funciones: e.target.value })} /></label>
        <div className="acciones"><button>Guardar</button><button type="button" className="secundario" onClick={() => setN(null)}>Cancelar</button></div>
      </form>}
      {sel && <ContratoAcciones k={sel} alCambiar={() => { setSel(null); cargar() }} />}
      {cese && <form className="tarjeta fila" onSubmit={cesar}>
        <b style={{ alignSelf: 'center' }}>Cese de {cese.nombre}</b>
        <label style={{ maxWidth: 200 }}>Fecha de cese<input type="date" value={cese.fecha} onChange={(e) => setCese({ ...cese, fecha: e.target.value })} /></label>
        <label style={{ maxWidth: 280 }}>Motivo (T-Registro)<select value={cese.motivo || ''} onChange={(e) => setCese({ ...cese, motivo: e.target.value })}>
          <option value="">—</option>{Object.entries(MOTIVO_CESE).map(([c, n]) => <option key={c} value={c}>{c} · {n}</option>)}</select></label>
        <button className="peligro">Registrar cese</button><button type="button" className="secundario" onClick={() => setCese(null)}>Cancelar</button></form>}
      {perfil && !perfil.perfil && <div className="error">Registre el perfil laboral de la empresa (Planillas › Perfil laboral): sin él solo se ofrece el régimen general y no se arman los contratos.</div>}
      <div className="grilla"><Indicador valor={vigentes.length} rotulo="Contratos vigentes" />
        <Indicador valor={(avisos?.alertas || []).length} rotulo="Avisos de contratos" tono={(avisos?.alertas || []).length ? 'alerta' : ''} />
        <Indicador valor={`S/ ${soles(vigentes.reduce((s, k) => s + Number(k.remuneracion), 0))}`} rotulo="Remuneraciones mensuales" /></div>
      <Tabla filas={datos} alClic={setSel} columnas={[{ campo: 'nombre', titulo: 'Trabajador', ver: (k) => <b>{k.nombre}</b> }, { campo: 'numero_documento', titulo: 'Documento' },
        { campo: 'modalidad', titulo: 'Contrato', ver: (k) => MODALIDAD[k.modalidad] }, { campo: 'vence', titulo: 'Vence', ver: (k) => k.vence || '—' },
        { campo: 'cargo', titulo: 'Cargo' }, { campo: 'regimen', titulo: 'Régimen', ver: (k) => REGIMEN[k.regimen] }, { campo: 'centro_costo', titulo: 'Centro' },
        { campo: 'remuneracion', titulo: 'Remuneración', num: true, ver: (k) => soles(k.remuneracion) }, { campo: 'pension', titulo: 'Pensión', ver: (k) => (k.afp ? `${k.afp} · ${k.comision}` : 'ONP') }, { campo: 'salud', titulo: 'Salud', ver: (k) => ({ sis: 'SIS', eps: 'EsSalud con EPS' }[k.salud] || 'EsSalud') },
        { campo: 'ingreso', titulo: 'Ingreso', ver: (k) => <span style={{ whiteSpace: 'nowrap' }}>{k.ingreso}</span> }, { campo: 'cese', titulo: 'Cese', ver: (k) => k.cese || <button className="secundario" onClick={() => setCese({ id: k.id, nombre: k.nombre, fecha: hoyLocal() })}>Cesar</button> }]} />
    </>
  )
}

const NOV = [['faltas', 'Faltas (días)'], ['tardanza', 'Tardanza (min)'], ['horas_25', 'H. extra 25 %'], ['horas_35', 'H. extra 35 %'], ['otros_ingresos', 'Otros ingresos'], ['adelantos', 'Adelantos'], ['vacaciones', 'Vacaciones (días)']]

function ContratoAcciones({ k, alCambiar }) {
  const [p, setP] = useState({ hasta: '', causa: k.causa || '' })
  const [reg, setReg] = useState({ fecha: hoyLocal(), prorroga: '' })
  const [err, setErr] = useState(null)
  const modal = !['indeterminado', 'intermitente'].includes(k.modalidad) && !k.cese
  const prorrogar = async (e) => { e.preventDefault(); setErr(null); try { await api(`/planillas/contratos/${k.id}/prorrogas`, { metodo: 'POST', cuerpo: p }); alCambiar() } catch (ex) { setErr(ex) } }
  const registrar = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api(`/planillas/contratos/${k.id}/registro`, { metodo: 'PUT', cuerpo: { fecha: reg.fecha, ...(reg.prorroga ? { prorroga: Number(reg.prorroga) } : {}) } }); alCambiar() } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3 className="titulo-bloque">{k.nombre} · contrato {MODALIDAD[k.modalidad].toLowerCase()}{k.vence ? ` · vence ${k.vence}` : ''}{k.prorrogas ? ` · ${k.prorrogas} prórroga(s)` : ''}</h3>
      <Error error={err} />
      <div className="acciones">
        <button onClick={() => descargar(`/planillas/contratos/${k.id}/documento`).catch(setErr)}>Contrato en Word</button>
        {Array.from({ length: k.prorrogas }, (_, i) => <button key={i} className="secundario" onClick={() => descargar(`/planillas/contratos/${k.id}/documento`, { prorroga: i + 1 }).catch(setErr)}>Prórroga {i + 1}</button>)}
      </div>
      {modal && <form onSubmit={prorrogar}><div className="fila">
        <label style={{ maxWidth: 190 }}>Prorrogar hasta<input type="date" required value={p.hasta} onChange={(e) => setP({ ...p, hasta: e.target.value })} /></label>
        <label style={{ flex: 3 }}>Causa que subsiste<input required minLength={20} value={p.causa} onChange={(e) => setP({ ...p, causa: e.target.value })} /></label>
        <button>Prorrogar</button></div></form>}
      {k.modalidad !== 'indeterminado' && <form onSubmit={registrar}><div className="fila">
        <label style={{ maxWidth: 220 }}>Presentado a la AAT el<input type="date" value={reg.fecha} onChange={(e) => setReg({ ...reg, fecha: e.target.value })} /></label>
        <label style={{ maxWidth: 200 }}>Documento<select value={reg.prorroga} onChange={(e) => setReg({ ...reg, prorroga: e.target.value })}><option value="">Contrato</option>
          {Array.from({ length: k.prorrogas }, (_, i) => <option key={i} value={i + 1}>Prórroga {i + 1}</option>)}</select></label>
        <button className="secundario">Registrar presentación</button>
        <span className="nota">{k.registro_aat ? `Contrato presentado el ${k.registro_aat}` : 'Contrato aún no presentado'}</span></div></form>}
    </div>
  )
}

export function VencimientosContratos() {
  const [fecha, setFecha] = useState(hoyLocal())
  const { datos, error } = useDatos('/planillas/alertas', { fecha }, [fecha])
  return (
    <>
      <Encabezado titulo="Vencimientos de contratos" descripcion="Contratos que vencen dentro de los días de aviso del perfil laboral, vencidos sin cese ni prórroga (si el trabajador sigue, el contrato pasa a indeterminado), sin presentar a la Autoridad de Trabajo, al final del periodo de prueba o por encima del tope de cinco años." />
      <Error error={error} />
      <div className="tarjeta"><div className="fila"><label style={{ maxWidth: 200 }}>Al<input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} /></label>
        {datos && <span className="nota">Aviso con {datos.dias_alerta} días de anticipación.</span>}</div></div>
      <div className="grilla">{Object.entries(ALERTA).map(([t, r]) => <Indicador key={t} valor={(datos?.alertas || []).filter((x) => x.tipo === t).length} rotulo={r} tono={t === 'vencido' && (datos?.alertas || []).some((x) => x.tipo === t) ? 'alerta' : ''} />)}</div>
      <Tabla filas={datos?.alertas} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'tipo', titulo: 'Aviso', ver: (x) => <span className={x.tipo === 'vencido' ? 'texto-alerta' : ''}>{ALERTA[x.tipo]}</span> },
        { campo: 'nombre', titulo: 'Trabajador' }, { campo: 'cargo', titulo: 'Cargo' }, { campo: 'modalidad', titulo: 'Contrato', ver: (x) => MODALIDAD[x.modalidad] }, { campo: 'mensaje', titulo: 'Detalle' }]} />
    </>
  )
}

export function PerfilLaboral() {
  const { datos, error, cargar } = useDatos('/planillas/perfil', null, [])
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  if (!datos) return <Error error={error} />
  const v = f || (datos.perfil ? { ...datos.perfil, remype: datos.perfil.remype || '', remype_desde: datos.perfil.remype_desde || '' }
    : { sectores: [], remype: '', remype_desde: '', dias_alerta: 30, correos_avisos: [] })
  const guardar = async (e) => {
    e.preventDefault(); setErr(null); setOk(false)
    const { actualizado_en, ...c } = v
    const correos = (typeof c.correos_avisos === 'string' ? c.correos_avisos.split(/[,;\s]+/) : c.correos_avisos).filter(Boolean)
    try { await api('/planillas/perfil', { metodo: 'PUT', cuerpo: { ...c, correos_avisos: correos, dias_alerta: Number(c.dias_alerta), remype: c.remype || null, remype_desde: c.remype ? c.remype_desde : null } }); setF(null); setOk(true); cargar() } catch (ex) { setErr(ex) }
  }
  const sector = (k) => setF({ ...v, sectores: v.sectores.includes(k) ? v.sectores.filter((x) => x !== k) : [...v.sectores, k] })
  return (
    <form onSubmit={guardar}>
      <Encabezado titulo="Perfil laboral" descripcion="Sectores de la empresa y su acreditación en el REMYPE: deciden qué regímenes laborales se ofrecen en los contratos. El régimen es de cada contrato: una MYPE mantiene en el régimen general a quien ingresó antes del REMYPE; la agraria tiene a su personal administrativo fuera del régimen agrario; la constructora aplica construcción civil solo en obras de más de 50 UIT." />
      <Error error={err} />{ok && <div className="ok">Perfil guardado.</div>}
      <div className="tarjeta">
        <div className="fila" style={{ flexWrap: 'wrap' }}>{Object.entries(SECTORES).map(([k, t]) => <label key={k} style={{ display: 'flex', gap: 6, alignItems: 'center', flex: '0 0 auto' }}>
          <input type="checkbox" checked={v.sectores.includes(k)} onChange={() => sector(k)} />{t}</label>)}</div>
        <div className="fila">
          <label style={{ maxWidth: 220 }}>REMYPE<select value={v.remype} onChange={(e) => setF({ ...v, remype: e.target.value })}><option value="">No acreditada</option><option value="micro">Microempresa</option><option value="pequena">Pequeña empresa</option></select></label>
          {v.remype && <label style={{ maxWidth: 200 }}>Acreditada desde<input type="date" required value={v.remype_desde} onChange={(e) => setF({ ...v, remype_desde: e.target.value })} /></label>}
          {v.sectores.includes('agrario') && <label style={{ display: 'flex', gap: 6, alignItems: 'center', maxWidth: 320 }}><input type="checkbox" checked={!!v.agraria_grande}
            onChange={(e) => setF({ ...v, agraria_grande: e.target.checked })} />Agraria con 100 o más trabajadores o ventas sobre 1,700 UIT (EsSalud general)</label>}
          <label style={{ maxWidth: 170 }}>Aviso de vencimiento (días)<input required value={v.dias_alerta} onChange={(e) => setF({ ...v, dias_alerta: e.target.value })} /></label>
          <label style={{ flex: 2 }}>Correos que reciben los avisos (hasta 5, separados por coma)<input value={Array.isArray(v.correos_avisos) ? v.correos_avisos.join(', ') : v.correos_avisos} placeholder="rrhh@empresa.pe, gerencia@empresa.pe" onChange={(e) => setF({ ...v, correos_avisos: e.target.value })} /></label></div>
        <p className="nota" style={{ margin: 0 }}>El domicilio y el representante legal que van en los contratos se registran en Configuración › Datos de la empresa.</p>
        <p className="nota" style={{ margin: 0 }}>Regímenes disponibles: {datos.regimenes.map((r) => REGIMEN[r]).join(', ')}{datos.pendientes.length ? ` · En desarrollo para su sector: ${datos.pendientes.join(', ')}` : ''}</p>
      </div>
      <div className="acciones pie"><button>Guardar</button></div>
    </form>
  )
}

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
        .map(([contrato_id, v]) => ({ contrato_id, ...Object.fromEntries(Object.entries(v).filter(([, x]) => x !== '').map(([k, x]) => [k, k === 'tardanza' || k === 'vacaciones' ? Number(x) : x])) })) } })
      setEdit(null); nov.cargar(); previa.cargar()
    } catch (ex) { setErr(ex) }
  }
  const cerrar = async () => {
    setErr(null)
    try { const r = await api('/planillas/planillas', { metodo: 'POST', cuerpo: { periodo } }); setAviso(`${r.registro} cerrada${r.asiento_id ? ' con su asiento' : ''}`); cerradas.cargar() } catch (ex) { setErr(ex) }
  }
  const t = d?.totales
  // columnas según los regímenes y modalidades de la empresa: solo las que tienen importes en el mes
  const hay = (...cs) => (d?.lineas || []).some((x) => cs.some((c) => Number(x[c] || 0) !== 0))
  return (
    <>
      <Encabezado titulo="Planilla del mes" descripcion="Registre las novedades del mes (faltas, tardanzas, horas extra, otros ingresos y adelantos), revise el cálculo y ciérrela: queda el asiento de remuneraciones, aportes, retenciones y provisiones, y las boletas de pago.">
        {cerrada && <button className="secundario" onClick={() => descargar(`/planillas/planillas/${cerrada.id}/boletas`)}>Boletas en PDF</button>}
        {['rem', 'jor', 'snl'].map((a) => <button key={a} className="secundario" title="Archivo de importación del PDT PLAME (0601): planilla del mes cerrada y semanas de construcción civil pagadas en el mes"
          onClick={() => descargar(`/planillas/plame/${periodo}/${a}`).catch(setErr)}>PLAME .{a}</button>)}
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
        ...(hay('horas_extra') ? [{ campo: 'horas_extra', titulo: 'Horas extra', num: true, ver: (x) => soles(x.horas_extra) }] : []),
        ...(hay('vacaciones_gozadas') ? [{ campo: 'vacaciones_gozadas', titulo: 'Vacaciones gozadas', num: true, ver: (x) => soles(x.vacaciones_gozadas) }] : []),
        ...(hay('grati_pagada', 'cts_pagada') ? [{ campo: 'grati_pagada', titulo: 'Grat. + CTS agrarias', num: true, ver: (x) => soles(Number(x.grati_pagada) + Number(x.cts_pagada)) }] : []),
        ...(hay('beta') ? [{ campo: 'beta', titulo: 'BETA', num: true, ver: (x) => soles(x.beta) }] : []),
        ...(hay('subsidio') ? [{ campo: 'subsidio', titulo: 'Subsidio EsSalud', num: true, ver: (x) => `${soles(x.subsidio)} (${Number(x.dias_subsidio)} d)` }] : []),
        ...(hay('a_cuenta', 'defectos', 'por_retener') ? [{ campo: 'a_cuenta', titulo: 'Destajo pagado', num: true, ver: (x) => soles(x.a_cuenta) },
          { campo: 'defectos', titulo: 'Defectos', num: true, ver: (x) => soles(x.defectos) },
          { campo: 'por_retener', titulo: 'Retener en destajo', num: true, ver: (x) => soles(x.por_retener) }] : []),
        { campo: 'neto', titulo: 'Neto', num: true, ver: (x) => <b>{soles(x.neto)}</b> }, { campo: 'essalud', titulo: hay('sis') ? 'EsSalud / SIS' : 'EsSalud', num: true, ver: (x) => soles(Number(x.essalud) + Number(x.sis)) }]} />}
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

// ---- D-133: construcción civil, planilla semanal por obra ----
const lunesDe = (f) => { const d = new Date(f + 'T00:00:00'); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return d.toISOString().slice(0, 10) }
const ESPECIALIDAD = { equipo_mediano: 'Operario de equipo mediano', equipo_pesado: 'Operario de equipo pesado', electromecanico: 'Electromecánico', soldador_6g: 'Soldador homologado 6G', topografo: 'Topógrafo' }
const TAREO = [['dias', 'Días'], ['horas_1', 'H. extra (2 primeras)'], ['horas_2', 'H. extra (resto)'], ['dias_altura', 'Días en altura'], ['dias_asfalto', 'Días con asfalto'], ['feriados', 'Feriados no laborados'],
  ['dias_nocturno', 'Días turno nocturno'], ['dias_agua', 'Días en contacto con agua'], ['feriados_laborados', 'Feriados laborados']]
// D-221: tasas del régimen por vigencia, editables (nocturno y agua en % del jornal básico; escolaridad en jornales al año por hijo)
const TASAS_CC = [['cts', 'CTS'], ['vacaciones', 'Vacaciones'], ['gratificacion', 'Gratificación'], ['conafovicer', 'Conafovicer'], ['capacitacion', 'Fondo de capacitación'],
  ['extra_1', 'H. extra 2 primeras'], ['extra_2', 'H. extra resto'], ['altura', 'Altura'], ['asfalto', 'Asfalto S/ por día'], ['bae_equipo_mediano', 'BAE equipo mediano'],
  ['bae_equipo_pesado', 'BAE equipo pesado'], ['bae_electromecanico', 'BAE electromecánico'], ['bae_soldador_6g', 'BAE soldador 6G'], ['bae_topografo', 'BAE topógrafo'],
  ['nocturno', 'Turno nocturno'], ['agua', 'Contacto con agua'], ['escolaridad_jornales', 'Escolaridad (jornales/año por hijo)'],
  ['feriado_sobretasa', 'Feriado laborado: sobretasa'], ['feriado_buc', 'Feriado laborado: % BUC'], ['feriado_bae', 'Feriado laborado: % BAE']]
const COLS_CC = [{ campo: 'nombre', titulo: 'Obrero', ver: (x) => <b>{x.nombre}</b> }, { campo: 'categoria', titulo: 'Categoría', ver: (x) => CATEGORIA[x.categoria] },
  { campo: 'dias', titulo: 'Días', num: true }, { campo: 'basico', titulo: 'Básico', num: true, ver: (x) => soles(x.basico) }, { campo: 'dominical', titulo: 'Dominical', num: true, ver: (x) => soles(x.dominical) },
  { campo: 'buc', titulo: 'BUC', num: true, ver: (x) => soles(x.buc) }, { campo: 'horas_extra', titulo: 'H. extra', num: true, ver: (x) => soles(x.horas_extra) },
  { campo: 'altura', titulo: 'Altura, BAE y feriados', num: true, ver: (x) => soles(Number(x.altura) + Number(x.bae) + Number(x.feriados) + Number(x.feriado_laborado)) },
  { campo: 'nocturno', titulo: 'Nocturno y agua', num: true, ver: (x) => soles(Number(x.nocturno) + Number(x.agua)) }, { campo: 'escolaridad', titulo: 'Escolaridad', num: true, ver: (x) => soles(x.escolaridad) },
  { campo: 'movilidad', titulo: 'Movilidad y asfalto', num: true, ver: (x) => soles(Number(x.movilidad) + Number(x.asfalto)) }, { campo: 'onp', titulo: 'ONP / AFP', num: true, ver: (x) => soles(Number(x.onp) + Number(x.afp)) },
  { campo: 'conafovicer', titulo: 'Conafovicer', num: true, ver: (x) => soles(x.conafovicer) }, { campo: 'renta5', titulo: '5.ª cat.', num: true, ver: (x) => soles(x.renta5) }, { campo: 'neto', titulo: 'Neto', num: true, ver: (x) => <b>{soles(x.neto)}</b> },
  { campo: 'cts', titulo: 'CTS', num: true, ver: (x) => soles(x.cts) }, { campo: 'gratificacion', titulo: 'Gratif.', num: true, ver: (x) => soles(x.gratificacion) }]

export function ConstruccionCivil() {
  const obras = useDatos('/planillas/construccion/obras', null, [])
  const lista = useDatos('/planillas/construccion/semanas', null, [])
  const tabla = useDatos('/planillas/construccion/tabla', null, []).datos
  const [obra, setObra] = useState('')
  const [semana, setSemana] = useState(lunesDe(hoyLocal()))
  const [tareo, setTareo] = useState({})
  const [nueva, setNueva] = useState(null)
  const [vig, setVig] = useState(null)
  const [err, setErr] = useState(null)
  const previa = useDatos(obra ? '/planillas/construccion/semanas/previa' : null, { obra_id: obra, semana }, [obra, semana])
  const p = previa.datos
  const guardado = useDatos(obra ? `/planillas/construccion/tareo/${obra}/${semana}` : null, null, [obra, semana, p])
  const fila = (x) => {
    const g = (guardado.datos || []).find((y) => y.contrato_id === x.contrato_id)
    return tareo[x.contrato_id] || { dias: x.dias, horas_1: g?.horas_1 || '0', horas_2: g?.horas_2 || '0', dias_altura: g?.dias_altura || '0', dias_asfalto: g?.dias_asfalto || '0', feriados: g?.feriados || '0',
      dias_nocturno: g?.dias_nocturno || '0', dias_agua: g?.dias_agua || '0',
      feriados_laborados: g?.feriados_laborados || '0' }
  }
  const guardarTareo = async () => {
    setErr(null)
    try {
      await api(`/planillas/construccion/tareo/${obra}/${semana}`, { metodo: 'PUT', cuerpo: { lineas: p.lineas.map((x) => ({ contrato_id: x.contrato_id, ...fila(x) })) } })
      setTareo({}); previa.cargar()
    } catch (ex) { setErr(ex) }
  }
  const cerrar = async () => {
    if (!window.confirm(`¿Cerrar la planilla de la semana del ${semana}?`)) return
    setErr(null)
    try { await api('/planillas/construccion/semanas', { metodo: 'POST', cuerpo: { obra_id: obra, semana } }); lista.cargar(); previa.cargar() } catch (ex) { setErr(ex) }
  }
  const crearObra = async (e) => {
    e.preventDefault(); setErr(null)
    const { renocc, fin, ...c } = nueva
    try { await api('/planillas/construccion/obras', { metodo: 'POST', cuerpo: { ...c, ...(renocc ? { renocc } : {}), ...(fin ? { fin } : {}) } }); setNueva(null); obras.cargar() } catch (ex) { setErr(ex) }
  }
  const vigente = (tabla?.jornales || []).filter((j) => j.desde === (tabla?.tasas || []).slice(-1)[0]?.desde)
  const ultimaTasa = (tabla?.tasas || []).slice(-1)[0]
  const abrirVigencia = () => {
    const { desde, ...t } = ultimaTasa || {}
    setVig({ desde: hoyLocal(), jornales: ['operario', 'oficial', 'peon'].map((c) => { const j = vigente.find((x) => x.categoria === c) || {}; return { categoria: c, jornal: j.jornal || '', buc: j.buc || '', movilidad: j.movilidad || '' } }),
      tasas: { escolaridad_pago: 'mensual', escolaridad_mes: 3, ...t } })
  }
  const guardarVigencia = async (e) => {
    e.preventDefault(); setErr(null)
    try {
      await api('/planillas/construccion/tabla', { metodo: 'POST', cuerpo: { ...vig, tasas: { ...vig.tasas, escolaridad_mes: Number(vig.tasas.escolaridad_mes) } } })
      setVig(null); window.location.reload()
    } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Construcción civil" descripcion="Planilla semanal (lunes a domingo) de los obreros de cada obra de más de 50 UIT: jornal de su categoría, dominical, BUC, movilidad y horas extra; ONP o AFP y Conafovicer; EsSalud, Fondo de capacitación y provisiones de CTS, vacaciones y gratificación. Renta de 5.ª del mes retenida en sus semanas; horas extra al 60 % y 100 % y gratificación de 40 jornales por semestre con su bonificación (tabla CAPECO-FTCCP).">
        <button className="secundario" onClick={() => setNueva({ codigo: '', nombre: '', ubicacion: '', valor: '', renocc: '', centro_costo: '', inicio: hoyLocal(), fin: '' })}>+ Nueva obra</button>
        <button className="secundario" onClick={abrirVigencia}>Tabla y tasas del régimen</button>
      </Encabezado>
      <Error error={err || previa.error || obras.error} />
      {nueva && <form className="tarjeta" onSubmit={crearObra}><div className="fila">
        <label style={{ maxWidth: 130 }}>Código<input required value={nueva.codigo} onChange={(e) => setNueva({ ...nueva, codigo: e.target.value.toUpperCase() })} /></label>
        <label style={{ flex: 2 }}>Nombre<input required value={nueva.nombre} onChange={(e) => setNueva({ ...nueva, nombre: e.target.value })} /></label>
        <label style={{ flex: 2 }}>Ubicación<input required value={nueva.ubicacion} onChange={(e) => setNueva({ ...nueva, ubicacion: e.target.value })} /></label>
        <label style={{ maxWidth: 160 }}>Valor S/<input required value={nueva.valor} onChange={(e) => setNueva({ ...nueva, valor: e.target.value })} /></label></div>
        <div className="fila"><label style={{ maxWidth: 160 }}>RENOCC<input value={nueva.renocc} onChange={(e) => setNueva({ ...nueva, renocc: e.target.value })} /></label>
        <label style={{ maxWidth: 160 }}>Centro de costo<input required value={nueva.centro_costo} onChange={(e) => setNueva({ ...nueva, centro_costo: e.target.value.toUpperCase() })} /></label>
        <label style={{ maxWidth: 190 }}>Inicio<input type="date" value={nueva.inicio} onChange={(e) => setNueva({ ...nueva, inicio: e.target.value })} /></label>
        <label style={{ maxWidth: 190 }}>Fin<input type="date" value={nueva.fin} onChange={(e) => setNueva({ ...nueva, fin: e.target.value })} /></label>
        <button>Registrar obra</button><button type="button" className="secundario" onClick={() => setNueva(null)}>Cancelar</button></div></form>}
      {vig && <form className="tarjeta" onSubmit={guardarVigencia}>
        <div className="fila"><label style={{ maxWidth: 190 }}>Vigente desde<input type="date" required value={vig.desde} onChange={(e) => setVig({ ...vig, desde: e.target.value })} /></label></div>
        {vig.jornales.map((j, i) => <div className="fila" key={j.categoria}><b style={{ minWidth: 90 }}>{CATEGORIA[j.categoria]}</b>
          {[['jornal', 'Jornal S/'], ['buc', 'BUC (tasa)'], ['movilidad', 'Movilidad S/']].map(([c, r]) => <label key={c} style={{ maxWidth: 150 }}>{r}<input required value={j[c]}
            onChange={(e) => setVig({ ...vig, jornales: vig.jornales.map((y, k) => k === i ? { ...y, [c]: e.target.value } : y) })} /></label>)}</div>)}
        <div className="fila" style={{ flexWrap: 'wrap' }}>{TASAS_CC.map(([c, r]) => <label key={c} style={{ maxWidth: 170 }}>{r}<input value={vig.tasas[c] ?? ''}
          onChange={(e) => setVig({ ...vig, tasas: { ...vig.tasas, [c]: e.target.value } })} /></label>)}
          <label style={{ maxWidth: 200 }}>Pago de escolaridad<select value={vig.tasas.escolaridad_pago} onChange={(e) => setVig({ ...vig, tasas: { ...vig.tasas, escolaridad_pago: e.target.value } })}>
            <option value="mensual">Fraccionada cada mes</option><option value="anual">Completa en un mes</option></select></label>
          {vig.tasas.escolaridad_pago === 'anual' && <label style={{ maxWidth: 120 }}>Mes de pago<input type="number" min="1" max="12" value={vig.tasas.escolaridad_mes}
            onChange={(e) => setVig({ ...vig, tasas: { ...vig.tasas, escolaridad_mes: e.target.value } })} /></label>}</div>
        <div className="fila"><button>Guardar vigencia</button><button type="button" className="secundario" onClick={() => setVig(null)}>Cancelar</button></div></form>}
      <div className="grilla">{vigente.map((j) => <Indicador key={j.categoria} valor={`S/ ${soles(j.jornal)}`} rotulo={`Jornal ${CATEGORIA[j.categoria].toLowerCase()} · BUC ${(Number(j.buc) * 100).toFixed(0)} %`} />)}</div>
      <div className="tarjeta"><div className="fila">
        <label style={{ flex: 2 }}>Obra<select value={obra} onChange={(e) => setObra(e.target.value)}><option value="">— elija la obra —</option>
          {(obras.datos || []).map((o) => <option key={o.id} value={o.id}>{o.codigo} · {o.nombre} · {o.obreros} obreros</option>)}</select></label>
        <label style={{ maxWidth: 190 }}>Semana del lunes<input type="date" value={semana} onChange={(e) => setSemana(lunesDe(e.target.value))} /></label>
        {p && <><button type="button" className="secundario" onClick={guardarTareo}>Guardar tareo</button><button type="button" onClick={cerrar}>Cerrar semana</button></>}</div></div>
      {p && <>
        <Tabla filas={p.lineas.map((x) => ({ ...x, ...fila(x) }))} columnas={[{ campo: 'nombre', titulo: 'Obrero' }, { campo: 'categoria', titulo: 'Categoría', ver: (x) => CATEGORIA[x.categoria] },
          ...TAREO.map(([c, titulo]) => ({ campo: c, titulo,
            ver: (x) => <input style={{ width: 70 }} value={fila(x)[c]} onChange={(e) => setTareo({ ...tareo, [x.contrato_id]: { ...fila(x), [c]: e.target.value } })} /> }))]} />
        <div className="grilla"><Indicador valor={`S/ ${soles(p.totales.afecta)}`} rotulo="Remuneraciones" /><Indicador valor={`S/ ${soles(p.totales.neto)}`} rotulo="Neto a pagar" />
          <Indicador valor={`S/ ${soles(p.totales.conafovicer)}`} rotulo="Conafovicer" /></div>
        <Tabla filas={p.lineas} columnas={COLS_CC} />
      </>}
      <h3>Semanas cerradas</h3>
      <Tabla filas={lista.datos} columnas={[{ campo: 'registro', titulo: 'Planilla' }, { campo: 'obra', titulo: 'Obra' }, { campo: 'semana', titulo: 'Del' }, { campo: 'hasta', titulo: 'Al' },
        { campo: 'obreros', titulo: 'Obreros', num: true }, { campo: 'remuneraciones', titulo: 'Remuneraciones', num: true, ver: (x) => soles(x.remuneraciones) },
        { campo: 'neto', titulo: 'Neto', num: true, ver: (x) => soles(x.neto) },
        { campo: 'id', titulo: '', ver: (x) => <button className="secundario" onClick={() => descargar(`/planillas/construccion/semanas/${x.id}/boletas`).catch(setErr)}>Boletas</button> }]} />
    </>
  )
}

// ---- D-136: gratificación de julio y diciembre, depósito de CTS de mayo y noviembre ----
export function Beneficios() {
  const hoy = hoyLocal()
  const [f, setF] = useState({ tipo: 'gratificacion', periodo: `${hoy.slice(0, 4)}-12` })
  const [err, setErr] = useState(null)
  const lista = useDatos('/planillas/beneficios', null, [])
  const previa = useDatos('/planillas/beneficios/previa', f, [f.tipo, f.periodo])
  const meses = f.tipo === 'gratificacion' ? ['07', '12'] : ['05', '11']
  const cerrar = async () => {
    if (!window.confirm(`¿Cerrar ${f.tipo === 'cts' ? 'el depósito de CTS' : 'la gratificación'} de ${f.periodo}?`)) return
    setErr(null)
    try { await api('/planillas/beneficios', { metodo: 'POST', cuerpo: f }); lista.cargar(); previa.cargar() } catch (ex) { setErr(ex) }
  }
  const p = previa.datos
  return (
    <>
      <Encabezado titulo="Gratificaciones y CTS" descripcion="Gratificación de julio y diciembre (una remuneración por semestre en sextos por mes completo, con la bonificación extraordinaria) y depósito de CTS de mayo y noviembre (remuneración más 1/6 de la gratificación, en dozavos y treintavos). Ajusta la provisión mensual al importe real y deja lo de cada trabajador por pagar en Tesorería." />
      <Error error={err || previa.error} />
      <div className="tarjeta"><div className="fila">
        <label style={{ maxWidth: 220 }}>Beneficio<select value={f.tipo} onChange={(e) => setF({ tipo: e.target.value, periodo: `${f.periodo.slice(0, 4)}-${e.target.value === 'cts' ? '11' : '12'}` })}>
          <option value="gratificacion">Gratificación</option><option value="cts">Depósito de CTS</option></select></label>
        <label style={{ maxWidth: 120 }}>Año<input value={f.periodo.slice(0, 4)} onChange={(e) => setF({ ...f, periodo: `${e.target.value}-${f.periodo.slice(5)}` })} /></label>
        <label style={{ maxWidth: 160 }}>Mes<select value={f.periodo.slice(5)} onChange={(e) => setF({ ...f, periodo: `${f.periodo.slice(0, 4)}-${e.target.value}` })}>
          {meses.map((m) => <option key={m} value={m}>{m}</option>)}</select></label>
        {p && p.lineas.length > 0 && <button onClick={cerrar}>Cerrar</button>}</div>
        {p && <p className="nota" style={{ margin: 0 }}>Semestre del {p.desde} al {p.hasta}.</p>}</div>
      {p && p.avisos.map((a) => <div key={a} className="error">{a}</div>)}
      {p && <>
        <div className="grilla"><Indicador valor={`S/ ${soles(Number(p.totales.importe) + Number(p.totales.bonificacion))}`} rotulo="A pagar" />
          <Indicador valor={`S/ ${soles(p.totales.provisionado)}`} rotulo="Provisionado" /><Indicador valor={`S/ ${soles(p.totales.ajuste)}`} rotulo="Ajuste de la provisión" /></div>
        <Tabla filas={p.lineas} columnas={[{ campo: 'nombre', titulo: 'Trabajador', ver: (x) => <b>{x.nombre}</b> }, { campo: 'regimen', titulo: 'Régimen', ver: (x) => REGIMEN[x.regimen] },
          { campo: 'meses', titulo: 'Meses', num: true }, { campo: 'dias', titulo: 'Días', num: true }, { campo: 'variables', titulo: 'Horas extra (prom.)', num: true, ver: (x) => soles(x.variables) },
          { campo: 'computable', titulo: 'Computable', num: true, ver: (x) => soles(x.computable) },
          { campo: 'importe', titulo: f.tipo === 'cts' ? 'CTS' : 'Gratificación', num: true, ver: (x) => soles(x.importe) },
          ...(f.tipo === 'gratificacion' ? [{ campo: 'bonificacion', titulo: 'Bonificación', num: true, ver: (x) => soles(x.bonificacion) }] : [{ campo: 'cts_entidad', titulo: 'Entidad' }]),
          { campo: 'provisionado', titulo: 'Provisionado', num: true, ver: (x) => soles(x.provisionado) }, { campo: 'ajuste', titulo: 'Ajuste', num: true, ver: (x) => soles(x.ajuste) }]} />
      </>}
      <h3>Cerrados</h3>
      <Tabla filas={lista.datos} columnas={[{ campo: 'registro', titulo: 'Documento' }, { campo: 'tipo', titulo: 'Beneficio', ver: (x) => (x.tipo === 'cts' ? 'CTS' : 'Gratificación') },
        { campo: 'periodo', titulo: 'Periodo' }, { campo: 'trabajadores', titulo: 'Trabajadores', num: true }, { campo: 'total', titulo: 'Total', num: true, ver: (x) => soles(x.total) }]} />
    </>
  )
}

// ---- D-137: liquidación de beneficios sociales al cese ----
export function Liquidaciones() {
  const contratos = useDatos('/planillas/contratos', null, [])
  const lista = useDatos('/planillas/liquidaciones', null, [])
  const [f, setF] = useState({ contrato_id: '', vacaciones_pendientes: 0, vacaciones_vencidas: 0, despido: false })
  const [err, setErr] = useState(null)
  const liquidados = new Set((lista.datos || []).map((x) => x.contrato_id))
  const cesados = (contratos.datos || []).filter((k) => k.cese && !liquidados.has(k.id))
  const previa = useDatos(f.contrato_id ? '/planillas/liquidaciones/previa' : null, f, [f.contrato_id, f.vacaciones_pendientes, f.vacaciones_vencidas, f.despido])
  const p = f.contrato_id ? previa.datos : null
  const liquidar = async () => {
    if (!window.confirm(`¿Registrar la liquidación de ${p.nombre} por un neto de S/ ${soles(p.neto)}?`)) return
    setErr(null)
    try { await api('/planillas/liquidaciones', { metodo: 'POST', cuerpo: f }); setF({ contrato_id: '', vacaciones_pendientes: 0, vacaciones_vencidas: 0, despido: false }); lista.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Liquidación de beneficios sociales" descripcion="Al cese: CTS trunca del semestre de depósito en curso (con 1/6 de la gratificación percibida en ese semestre), gratificación trunca con su bonificación, vacaciones truncas y pendientes, indemnización vacacional y por despido arbitrario según el régimen. Retiene ONP o AFP sobre las vacaciones y la renta de 5.ª definitiva del año; aplica lo que queda de cada provisión y deja el neto por pagar en Tesorería. Requiere el cese registrado y la planilla del mes del cese cerrada." />
      <Error error={err || (f.contrato_id && previa.error)} />
      <div className="tarjeta"><div className="fila">
        <label style={{ flex: 2 }}>Trabajador cesado<select value={f.contrato_id} onChange={(e) => setF({ ...f, contrato_id: e.target.value })}>
          <option value="">Elija…</option>{cesados.map((k) => <option key={k.id} value={k.id}>{k.nombre} · cese {k.cese}</option>)}</select></label>
        <label style={{ maxWidth: 220 }}>Días de vacaciones pendientes<input type="number" min="0" max="90" value={f.vacaciones_pendientes}
          onChange={(e) => setF({ ...f, vacaciones_pendientes: Number(e.target.value) || 0 })} /></label>
        <label style={{ maxWidth: 240 }}>De esos, vencidos sin goce<input type="number" min="0" max="90" value={f.vacaciones_vencidas}
          onChange={(e) => setF({ ...f, vacaciones_vencidas: Number(e.target.value) || 0 })} /></label>
        <label style={{ maxWidth: 220 }}><span><input type="checkbox" checked={f.despido} onChange={(e) => setF({ ...f, despido: e.target.checked })} /> Despido arbitrario</span></label>
        {p && <button onClick={liquidar}>Registrar liquidación</button>}</div></div>
      {p && p.avisos.map((a) => <div key={a} className="error">{a}</div>)}
      {p && <>
        <div className="grilla"><Indicador valor={`S/ ${soles(p.total)}`} rotulo="Total de beneficios" /><Indicador valor={`S/ ${soles(Number(p.onp) + Number(p.afp) + Number(p.renta5))}`} rotulo="Retenciones" />
          <Indicador valor={`S/ ${soles(p.neto)}`} rotulo="Neto a pagar" /><Indicador valor={`S/ ${soles(p.computable)}`} rotulo="Remuneración computable" /></div>
        <Tabla filas={[
          { concepto: 'CTS trunca', tiempo: `${p.cts_meses} meses ${p.cts_dias} días`, importe: p.cts, provisionado: p.cts_provisionado },
          { concepto: 'Gratificación trunca y bonificación', tiempo: `${p.grati_meses} meses`, importe: String(Number(p.gratificacion) + Number(p.bonificacion)), provisionado: p.grati_provisionado },
          { concepto: 'Vacaciones truncas', tiempo: `${p.vac_meses} meses ${p.vac_dias} días`, importe: p.vacaciones_truncas, provisionado: p.vac_provisionado },
          { concepto: 'Vacaciones pendientes', tiempo: `${p.vac_pendientes_dias} días`, importe: p.vacaciones_pendientes, provisionado: '' },
          { concepto: 'Indemnización vacacional', tiempo: `${p.vac_vencidas_dias} días`, importe: p.indemnizacion_vacacional, provisionado: '' },
          { concepto: 'Indemnización por despido', tiempo: p.despido ? 'Despido arbitrario' : '', importe: p.indemnizacion_despido, provisionado: '' },
          { concepto: 'ONP / AFP sobre vacaciones', tiempo: '', importe: String(-(Number(p.onp) + Number(p.afp))), provisionado: '' },
          { concepto: 'Renta de 5.ª (cálculo definitivo)', tiempo: '', importe: String(-Number(p.renta5)), provisionado: '' }]}
          columnas={[{ campo: 'concepto', titulo: 'Concepto', ver: (x) => <b>{x.concepto}</b> }, { campo: 'tiempo', titulo: 'Tiempo' },
            { campo: 'importe', titulo: 'Importe', num: true, ver: (x) => soles(x.importe) },
            { campo: 'provisionado', titulo: 'Provisión aplicada', num: true, ver: (x) => (x.provisionado === '' ? '' : soles(x.provisionado)) }]} />
      </>}
      <h3>Registradas</h3>
      <Tabla filas={lista.datos} columnas={[{ campo: 'registro', titulo: 'Documento' }, { campo: 'nombre', titulo: 'Trabajador' }, { campo: 'cese', titulo: 'Cese' },
        { campo: 'cts', titulo: 'CTS', num: true, ver: (x) => soles(x.cts) }, { campo: 'gratificacion', titulo: 'Gratificación', num: true, ver: (x) => soles(x.gratificacion) },
        { campo: 'vacaciones', titulo: 'Vacaciones', num: true, ver: (x) => soles(x.vacaciones) }, { campo: 'indemnizaciones', titulo: 'Indemnizaciones', num: true, ver: (x) => soles(x.indemnizaciones) },
        { campo: 'retenciones', titulo: 'Retenciones', num: true, ver: (x) => soles(x.retenciones) }, { campo: 'neto', titulo: 'Neto', num: true, ver: (x) => soles(x.neto) }]} />
    </>
  )
}

export function TRegistro() {
  const { datos } = useDatos('/planillas/contratos', null, [])
  const [sel, setSel] = useState(null)
  const [f, setF] = useState(FICHA_VACIA)
  const [desde, setDesde] = useState('')
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState('')
  const trabajadores = Object.values(Object.fromEntries((datos || []).map((k) => [k.trabajador_id, k])))
  const abrir = async (k) => {
    setErr(null); setOk(''); setSel(k)
    try { const x = await api(`/planillas/trabajadores/${k.trabajador_id}/ficha`); setF(Object.fromEntries(Object.entries({ ...FICHA_VACIA, ...x }).map(([c, v]) => [c, v ?? '']))) }
    catch { setF(FICHA_VACIA) }
  }
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    const cuerpo = Object.fromEntries(Object.entries(f).map(([c, v]) => [c, v === '' ? null : v]))
    try { await api(`/planillas/trabajadores/${sel.trabajador_id}/ficha`, { metodo: 'PUT', cuerpo }); setOk(`Ficha de ${sel.nombre} guardada`); setSel(null) } catch (ex) { setErr(ex) }
  }
  const campo = (c, t, props = {}) => <label key={c}>{t}<input value={f[c]} onChange={(e) => setF({ ...f, [c]: e.target.value })} {...props} /></label>
  const marca = (c, t) => <label key={c} className="check"><input type="checkbox" checked={!!f[c]} onChange={(e) => setF({ ...f, [c]: e.target.checked })} />{t}</label>
  return (
    <>
      <Encabezado titulo="T-Registro" descripcion="Ficha de cada trabajador con los datos que pide el T-Registro (Anexo 3, estructuras 4, 5 y 11) y los archivos de importación RP_RUC.ide, .tra y .per para SUNAT. Sin fecha salen todos los contratos; con fecha, solo las altas y bajas desde ese día." />
      <Error error={err} />{ok && <p className="nota">{ok}</p>}
      <div className="fila">
        <label style={{ maxWidth: 200 }}>Altas y bajas desde<input type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></label>
        {['ide', 'tra', 'per'].map((a) => <button key={a} className="secundario" onClick={() => descargar(`/planillas/t-registro/${a}`, { desde }).catch(setErr)}>T-Registro .{a}</button>)}
      </div>
      {sel && <form className="tarjeta" onSubmit={guardar}>
        <h3>Ficha de {sel.nombre} ({sel.numero_documento})</h3>
        <div className="fila">{campo('apellido_paterno', 'Apellido paterno', { maxLength: 40 })}{campo('apellido_materno', 'Apellido materno', { maxLength: 40 })}{campo('nombres', 'Nombres', { maxLength: 40 })}
          {campo('nacimiento', 'Nacimiento', { type: 'date' })}
          <label>Sexo<select value={f.sexo} onChange={(e) => setF({ ...f, sexo: e.target.value })}><option value="1">Masculino</option><option value="2">Femenino</option></select></label></div>
        <div className="fila">{campo('celular', 'Celular', { maxLength: 9 })}{campo('correo', 'Correo', { maxLength: 50 })}{campo('nacionalidad', 'Nacionalidad (T4, extranjeros)', { maxLength: 4 })}{campo('pais_emisor', 'País emisor (T26, pasaporte)', { maxLength: 3 })}</div>
        <div className="fila">{campo('via_tipo', 'Tipo de vía (T5)', { maxLength: 2 })}{campo('via_nombre', 'Nombre de vía', { maxLength: 20 })}{['via_numero', 'departamento', 'interior', 'manzana', 'lote', 'kilometro', 'block', 'etapa'].map((c) => campo(c, { via_numero: 'Número', departamento: 'Dpto.', interior: 'Interior', manzana: 'Mz.', lote: 'Lote', kilometro: 'Km', block: 'Block', etapa: 'Etapa' }[c], { maxLength: 4, style: { width: 60 } }))}</div>
        <div className="fila">{campo('zona_tipo', 'Tipo de zona (T6)', { maxLength: 2 })}{campo('zona_nombre', 'Nombre de zona', { maxLength: 20 })}{campo('referencia', 'Referencia', { maxLength: 40 })}{campo('ubigeo', 'UBIGEO (T28)', { maxLength: 6 })}</div>
        <div className="fila">{campo('situacion_educativa', 'Situación educativa (T9)', { maxLength: 2 })}{campo('ocupacion', 'Ocupación (T30)', { maxLength: 6 })}
          <label>Categoría<select value={f.categoria_ocupacional} onChange={(e) => setF({ ...f, categoria_ocupacional: e.target.value })}><option value="01">Ejecutivo</option><option value="02">Obrero</option><option value="03">Empleado</option></select></label>
          <label>Tipo de pago<select value={f.tipo_pago} onChange={(e) => setF({ ...f, tipo_pago: e.target.value })}><option value="1">Efectivo</option><option value="2">Depósito en cuenta</option><option value="3">Otros</option></select></label>
          {campo('situacion_especial', 'Situación especial (T35)', { maxLength: 1 })}</div>
        <div className="fila">
          <label>SCTR salud<select value={f.sctr_salud} onChange={(e) => setF({ ...f, sctr_salud: e.target.value })}><option value="">Sin SCTR</option><option value="1">EsSalud</option><option value="2">EPS</option></select></label>
          <label>SCTR pensión<select value={f.sctr_pension} onChange={(e) => setF({ ...f, sctr_pension: e.target.value })}><option value="0">Ninguno</option><option value="1">ONP</option><option value="2">Compañía privada</option></select></label>
          {campo('eps', 'EPS (T14, si su salud es EPS)', { maxLength: 1 })}
          {marca('discapacidad', 'Discapacidad')}{marca('sindicalizado', 'Sindicalizado')}{marca('jornada_atipica', 'Jornada atípica')}{marca('jornada_maxima', 'Jornada máxima')}{marca('nocturno', 'Horario nocturno')}</div>
        <div className="fila"><button>Guardar ficha</button><button type="button" className="secundario" onClick={() => setSel(null)}>Cancelar</button></div>
      </form>}
      <Tabla filas={trabajadores} columnas={[{ campo: 'nombre', titulo: 'Trabajador', ver: (k) => <b>{k.nombre}</b> }, { campo: 'numero_documento', titulo: 'Documento' },
        { campo: 'regimen', titulo: 'Régimen', ver: (k) => REGIMEN[k.regimen] }, { campo: 'cese', titulo: 'Cese', ver: (k) => k.cese || '—' },
        { campo: 'trabajador_id', titulo: '', ver: (k) => <button className="secundario" onClick={() => abrir(k)}>Ficha</button> }]} />
    </>
  )
}

// D-188: descansos médicos con su CITT; los 20 primeros días de enfermedad del año los paga el empleador y desde el 21, y en maternidad, el subsidio
export function DescansosMedicos() {
  const [desde, setDesde] = useState(hoyLocal().slice(0, 8) + '01')
  const { datos, error, cargar } = useDatos('/planillas/descansos', { desde }, [desde])
  const contratos = useDatos('/planillas/contratos', null, [])
  const vacio = { contrato_id: '', tipo: 'enfermedad', citt: '', desde: '', hasta: '' }
  const [f, setF] = useState(vacio)
  const [err, setErr] = useState(null)
  const registrar = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api('/planillas/descansos', { metodo: 'POST', cuerpo: { ...f, citt: f.citt.toUpperCase() } }); setF(vacio); cargar() } catch (ex) { setErr(ex) }
  }
  const anular = async (x) => { setErr(null); try { await api(`/planillas/descansos/${x.id}`, { metodo: 'DELETE' }); cargar() } catch (ex) { setErr(ex) } }
  return (
    <>
      <Encabezado titulo="Descansos médicos" descripcion="Incapacidad temporal y maternidad con su CITT. De la incapacidad por enfermedad, los 20 primeros días del año los paga la empresa; desde el día 21, y en maternidad desde el primer día, corre el subsidio de EsSalud: la planilla lo paga y queda por cobrar a EsSalud. Reglas propuestas, por confirmar (P-95)." />
      <Error error={err || error} />
      <form className="tarjeta" onSubmit={registrar}><div className="fila">
        <label>Trabajador<select required value={f.contrato_id} onChange={(e) => setF({ ...f, contrato_id: e.target.value })}><option value="">—</option>
          {(contratos.datos || []).filter((k) => !k.cese).map((k) => <option key={k.id} value={k.id}>{k.nombre}</option>)}</select></label>
        <label style={{ maxWidth: 160 }}>Tipo<select value={f.tipo} onChange={(e) => setF({ ...f, tipo: e.target.value })}><option value="enfermedad">Enfermedad o accidente</option><option value="maternidad">Maternidad</option></select></label>
        <label style={{ maxWidth: 160 }}>CITT<input required value={f.citt} onChange={(e) => setF({ ...f, citt: e.target.value })} /></label>
        <label style={{ maxWidth: 170 }}>Desde<input type="date" required value={f.desde} onChange={(e) => setF({ ...f, desde: e.target.value })} /></label>
        <label style={{ maxWidth: 170 }}>Hasta<input type="date" required value={f.hasta} onChange={(e) => setF({ ...f, hasta: e.target.value })} /></label>
        <button>Registrar</button></div></form>
      <div className="tarjeta"><div className="fila"><label style={{ maxWidth: 200 }}>Desde el<input type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></label></div></div>
      <Tabla filas={datos} columnas={[{ campo: 'nombre', titulo: 'Trabajador' }, { campo: 'tipo', titulo: 'Tipo', ver: (x) => x.tipo === 'maternidad' ? 'Maternidad' : 'Enfermedad' },
        { campo: 'citt', titulo: 'CITT' }, { campo: 'desde', titulo: 'Desde' }, { campo: 'hasta', titulo: 'Hasta' }, { campo: 'dias', titulo: 'Días' },
        { campo: 'id', titulo: '', ver: (x) => <button type="button" className="secundario" onClick={() => anular(x)}>Anular</button> }]} />
    </>
  )
}
