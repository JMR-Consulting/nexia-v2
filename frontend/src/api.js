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

export const soles = (v) => (v === null || v === undefined ? '' : Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 }))
export const periodoActual = () => new Date().toISOString().slice(0, 7)
