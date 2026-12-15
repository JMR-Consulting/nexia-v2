// D-224: carga inicial de la empresa que empieza en NEX.IA. Se pega desde Excel (una fila por registro, columnas separadas por tabulación),
// todo o nada en cada paso. Orden: clientes y proveedores → plan de cuentas propio → asiento de apertura (Contabilidad › Asientos) →
// cartera pendiente al corte. La cartera inicial no genera asiento: el saldo de las cuentas 12 y 42 viene del asiento de apertura.
import { useState } from 'react'
import { api } from './api.js'
import { Encabezado, Error } from './comunes.jsx'

const filas = (texto) => texto.split(/\r?\n/).map((l) => l.split('\t').map((c) => c.trim())).filter((c) => c[0])
const si = (v) => /^(s|si|sí|x|1|true)$/i.test(v || '')
const fecha = (s) => { const m = (s || '').match(/^(\d{2})\/(\d{2})\/(\d{4})$/); return m ? `${m[3]}-${m[2]}-${m[1]}` : s || null }
const numero = (s) => (s || '').replace(/,/g, '')

const PASOS = [
  { clave: 'terceros', titulo: '1. Clientes y proveedores', columnas: 'tipo de documento (6 RUC, 1 DNI), número, nombre, cliente (sí/no), proveedor (sí/no)',
    ejemplo: '6\t20100047218\tCliente S.A.C.\tsí\tno', url: '/terceros/importacion',
    cuerpo: (t) => ({ terceros: filas(t).map(([tipo, num, nombre, cli, prov]) => ({ tipo_documento: tipo, numero_documento: num, nombre, es_cliente: si(cli), es_proveedor: si(prov) })) }),
    hecho: (r) => `${r.registrados} terceros registrados` },
  { clave: 'cuentas', titulo: '2. Plan de cuentas propio', columnas: 'código (2 a 6 dígitos), nombre, naturaleza (deudora/acreedora); solo las cuentas que la empresa agrega al plan PCGE',
    ejemplo: '104199\tCuenta corriente Banco X\tdeudora', url: '/contabilidad/cuentas/importacion',
    cuerpo: (t) => ({ cuentas: filas(t).map(([codigo, nombre, naturaleza]) => ({ codigo, nombre, naturaleza: (naturaleza || '').toLowerCase() })) }),
    hecho: (r) => `${r.registradas} cuentas registradas` },
  { clave: 'cartera', titulo: '4. Cartera pendiente al corte', columnas: 'lado (cobrar/pagar), RUC o DNI, tipo (01, 02, 03, 08), serie-número, emisión, vencimiento, moneda (PEN/USD), saldo, detracción pendiente',
    ejemplo: 'cobrar\t20100047218\t01\tF001-930\t15/12/2026\t14/01/2027\tPEN\t1180.00', url: '/tesoreria/cartera-inicial', conCorte: true,
    cuerpo: (t, corte, tc) => ({ corte, ...(tc ? { tipo_cambio: tc } : {}), documentos: filas(t).map(([lado, documento, tipo, comprobante, emision, vence, moneda, saldo, det]) => ({
      lado: lado.toLowerCase(), documento, tipo: tipo.padStart(2, '0'), comprobante: comprobante.toUpperCase(), emision: fecha(emision),
      ...(vence ? { vencimiento: fecha(vence) } : {}), moneda: (moneda || 'PEN').toUpperCase(), saldo: numero(saldo), ...(det ? { detraccion: numero(det) } : {}) })) }),
    hecho: (r) => `${r.registrados} comprobantes al ${r.corte}: ` + r.totales.map((x) => `${x.lado} ${x.moneda} ${x.saldo}`).join(' · ') },
]

function Paso({ p }) {
  const [texto, setTexto] = useState('')
  const [corte, setCorte] = useState('2026-12-31')
  const [tc, setTc] = useState('')
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(null)
  const enviar = async (e) => {
    e.preventDefault(); setErr(null); setOk(null)
    try { const r = await api(p.url, { metodo: 'POST', cuerpo: p.cuerpo(texto, corte, tc) }); setOk(p.hecho(r)); setTexto('') } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={enviar}>
      <h3>{p.titulo}</h3>
      <p className="nota">Columnas: {p.columnas}. Si una fila falla, no entra ninguna.</p>
      {p.conCorte && <div className="fila"><label style={{ maxWidth: 180 }}>Corte<input type="date" required value={corte} onChange={(e) => setCorte(e.target.value)} /></label>
        <label style={{ maxWidth: 220 }}>Tipo de cambio de cierre (si hay dólares)<input value={tc} onChange={(e) => setTc(e.target.value)} /></label></div>}
      <textarea rows={6} required value={texto} onChange={(e) => setTexto(e.target.value)} placeholder={p.ejemplo} />
      <Error error={err} />
      {ok && <p className="nota">✔ {ok}</p>}
      <div className="fila"><button>Cargar</button></div>
    </form>
  )
}

export function CargaInicial() {
  return (
    <>
      <Encabezado titulo="Carga inicial" descripcion="Datos de arranque de la empresa: péguelos desde Excel en este orden. El paso 3 es el asiento de apertura con los saldos al corte, en Contabilidad › Asientos; el inventario inicial va en Almacén › Inventario inicial." />
      <Paso p={PASOS[0]} />
      <Paso p={PASOS[1]} />
      <p className="nota">3. Asiento de apertura: regístrelo en Contabilidad › Asientos con fecha del primer día del periodo y los saldos del balance al corte (las cuentas 12 y 42 con su anexo).</p>
      <Paso p={PASOS[2]} />
    </>
  )
}
