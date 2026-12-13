// Cliente de la API. El token vive en memoria y en sessionStorage (se borra al cerrar la pestaña).
let token = null
try { token = sessionStorage.getItem('nexia_token') } catch { token = null }

export function fijarToken(t) {
  token = t
  try { t ? sessionStorage.setItem('nexia_token', t) : sessionStorage.removeItem('nexia_token') } catch { /* sin almacenamiento */ }
}
export const tokenActual = () => token

export class ErrorApi extends Error {
  constructor(estado, cuerpo) {
    super(cuerpo?.mensaje || `Error ${estado}`)
    this.estado = estado
    this.codigo = cuerpo?.codigo
    this.detalle = cuerpo?.detalle
    this.errores = cuerpo?.errores
  }
}

export async function api(ruta, { metodo = 'GET', cuerpo, params, cabeceras = {} } = {}) {
  const url = new URL('/api' + ruta, window.location.origin)
  Object.entries(params || {}).forEach(([k, v]) => v !== undefined && v !== '' && url.searchParams.set(k, v))
  const r = await fetch(url, {
    method: metodo,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...cabeceras },
    body: cuerpo ? JSON.stringify(cuerpo) : undefined,
  })
  if (r.status === 204) return null
  const datos = await r.json().catch(() => null)
  if (!r.ok) {
    if (r.status === 401 && ruta !== '/auth/login') window.dispatchEvent(new Event('nexia:sesion-vencida'))
    throw new ErrorApi(r.status, datos)
  }
  return datos
}

// Envío de un archivo (formulario multipart) con la sesión vigente
export async function subir(ruta, campos, archivo) {
  const f = new FormData()
  Object.entries(campos).forEach(([k, v]) => f.append(k, v))
  f.append('archivo', archivo)
  const r = await fetch(new URL('/api' + ruta, window.location.origin), { method: 'POST', headers: token ? { Authorization: `Bearer ${token}` } : {}, body: f })
  const datos = await r.json().catch(() => null)
  if (!r.ok) throw new ErrorApi(r.status, datos)
  return datos
}

// D-099: descarga de un reporte exportado (Excel o PDF) con la sesión vigente
// con `cuerpo`, la descarga se pide por POST con JSON (D-146: paquete del expediente)
export async function descargar(ruta, params, cuerpo) {
  const url = new URL('/api' + ruta, window.location.origin)
  Object.entries(params || {}).forEach(([k, v]) => v !== undefined && v !== '' && url.searchParams.set(k, v))
  const auth = token ? { Authorization: `Bearer ${token}` } : {}
  const r = await fetch(url, cuerpo ? { method: 'POST', headers: { ...auth, 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) } : { headers: auth })
  if (!r.ok) throw new ErrorApi(r.status, await r.json().catch(() => null))
  const cd = r.headers.get('Content-Disposition') || ''
  const utf = /filename\*=UTF-8''([^;]+)/.exec(cd)?.[1]
  const nombre = (utf && decodeURIComponent(utf)) || /filename="([^"]+)"/.exec(cd)?.[1] || 'reporte'
  const enlace = document.createElement('a')
  enlace.href = URL.createObjectURL(await r.blob()); enlace.download = nombre
  document.body.appendChild(enlace); enlace.click(); enlace.remove()
  setTimeout(() => URL.revokeObjectURL(enlace.href), 10000)
}

export const soles = (v) => (v === null || v === undefined ? '' : Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 }))
// fecha local (Lima), no UTC: después de las 19:00 la fecha UTC ya es el día siguiente
export const hoyLocal = () => { const d = new Date(); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10) }
export const periodoActual = () => hoyLocal().slice(0, 7)

// Módulos habilitados de la sesión vigente (los fija App al cargar la sesión): las pantallas muestran solo lo contratado
export const sesionActual = { modulos: [] }
export const activo = (m) => sesionActual.modulos.some((x) => x.codigo === m && x.habilitado)

// D-216: exportar una lista a CSV que Excel abre en español (separador «;», BOM UTF-8)
export function descargarCsv(nombre, filas) {
  if (!filas || !filas.length) return
  const cols = Object.keys(filas[0])
  const celda = (v) => { const s = v == null ? '' : Array.isArray(v) ? v.join(', ') : String(v); return /[";\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s }
  const texto = '﻿' + [cols.join(';'), ...filas.map((f) => cols.map((c) => celda(f[c])).join(';'))].join('\r\n')
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([texto], { type: 'text/csv;charset=utf-8' }))
  a.download = nombre
  a.click()
  URL.revokeObjectURL(a.href)
}
