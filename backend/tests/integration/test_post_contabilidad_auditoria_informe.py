"""POST /api/contabilidad/auditoria/informe: informe preliminar con el resultado del análisis y el expediente de fehaciencia guardado (D-267)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
)

URL = '/api/contabilidad/auditoria/informe'
ANALISIS = {
    'contribuyente': '20601234567', 'periodos': ['202501', '202502'], 'semaforo': 'rojo', 'rojos': 1, 'ambar': 2, 'exposicion': '18450.00',
    'revisiones': [
        {'id': 'cuadre', 'titulo': 'Cuadre Diario – Mayor', 'estado': 'verde', 'resumen': 'Diario y Mayor coinciden cuenta por cuenta', 'exposicion': '0.00',
         'nota': 'Riesgo de multa (art. 175 num. 10 del Código Tributario)', 'detalle': [], 'filas': 0},
        {'id': 'banc', 'titulo': 'Bancarización', 'estado': 'ambar', 'resumen': '2 comprobantes desde S/ 2,000 o US$ 500 sin indicador de medio de pago',
         'exposicion': '2450.00', 'nota': 'Sin medio de pago no hay crédito fiscal ni gasto (Ley 28194)'},
        {'id': 'prov', 'titulo': 'Proveedores observados', 'estado': 'rojo', 'resumen': '2 de 5 proveedores con señales', 'exposicion': '16000.00', 'nota': ''},
        {'id': 'nc', 'titulo': 'Notas de crédito de exportación', 'estado': 'ambar', 'resumen': '1 nota(s) de crédito sobre exportaciones: confirmar la rectificación de la DAM',
         'exposicion': '0.00', 'nota': 'Riesgo de multa aduanera'}],
    'observados': [{'ruc': '20555555551', 'proveedor': 'Servicios Norte', 'senales': ['Marcado no habido (error tipo 2)'], 'comprobantes': 3},
                   {'ruc': '10456789012', 'proveedor': 'Juan Taller', 'senales': ['RUC 10 con compras altas', 'Concentra 40 % de las compras']}]}


def test_arma_el_informe_con_el_expediente_y_la_firma_sin_guardar_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for doc in ('comprobante', 'orden', 'contrato', 'guia', 'almacen', 'pago', 'coordinacion', 'prestacion'):
        cliente.put(f'/api/contabilidad/auditoria/fehaciencia/20601234567/20555555551/{doc}', headers=cabecera(t), json={'archivado': True})
    cliente.put('/api/contabilidad/auditoria/fehaciencia/20601234567/10456789012/pago', headers=cabecera(t), json={'archivado': True})
    cliente.put('/api/contabilidad/auditoria/fehaciencia/20609876543/10456789012/orden', headers=cabecera(t), json={'archivado': True})
    antes = ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_fehaciencia WHERE empresa_id = %s', (e['id'],))
    r = cliente.post(URL, headers=cabecera(t), json=ANALISIS)
    assert (r.status_code, r.json()) == (200, {'texto': '\n'.join([
        'INFORME PRELIMINAR DE AUDITORÍA TRIBUTARIA PREVENTIVA', 'Contribuyente: RUC 20601234567', 'Libros analizados: 01/2025, 02/2025', '',
        'Resultado: ROJO (1 revisión en rojo, 2 en ámbar)', 'Exposición estimada: S/ 18,450 (IGV y 29.5 % de Impuesto a la Renta; sin multas ni intereses)', '',
        'HALLAZGOS',
        '1. Cuadre Diario – Mayor [verde]: Diario y Mayor coinciden cuenta por cuenta. Riesgo de multa (art. 175 num. 10 del Código Tributario)',
        '2. Bancarización [ámbar]: 2 comprobantes desde S/ 2,000 o US$ 500 sin indicador de medio de pago. Exposición: S/ 2,450',
        '3. Proveedores observados [rojo]: 2 de 5 proveedores con señales. Exposición: S/ 16,000',
        '4. Notas de crédito de exportación [ámbar]: 1 nota(s) de crédito sobre exportaciones: confirmar la rectificación de la DAM. Riesgo de multa aduanera', '',
        'EXPEDIENTE DE FEHACIENCIA',
        '- Servicios Norte (RUC 20555555551): Marcado no habido (error tipo 2). Expediente completo',
        '- Juan Taller (RUC 10456789012): RUC 10 con compras altas; Concentra 40 % de las compras. Faltan 7 de 8 documentos (Comprobante de pago y su registro; '
        'Orden de compra o de servicio; Contrato o cotización aceptada…)', '',
        'RECOMENDACIONES', '1. Completar el expediente de fehaciencia de los proveedores observados antes de cualquier requerimiento.',
        '2. Pedir al agente de aduana la rectificación de las DAM de las notas de crédito de exportación pendientes.',
        '3. Pagar todo desde S/ 2,000 o US$ 500 con medio de pago bancarizado y registrarlo en el Registro de Compras.', '', 'Administrador', e['razon_social']])})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_fehaciencia WHERE empresa_id = %s', (e['id'],)) == antes


def test_sin_hallazgos_ni_observados_no_lleva_expediente_ni_recomendaciones(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    cuerpo = {'contribuyente': '20601234567', 'periodos': [], 'semaforo': 'verde', 'rojos': 0, 'ambar': 0, 'exposicion': '0',
              'revisiones': [{'id': 'cuadre', 'titulo': 'Cuadre Diario – Mayor', 'estado': 'verde', 'resumen': 'Diario y Mayor coinciden', 'exposicion': '0'}]}
    texto = cliente.post(URL, headers=cabecera(t), json=cuerpo).json()['texto']
    assert texto.split('\n')[:8] == ['INFORME PRELIMINAR DE AUDITORÍA TRIBUTARIA PREVENTIVA', 'Contribuyente: RUC 20601234567', 'Libros analizados: sin periodo identificado', '',
                                     'Resultado: VERDE (0 revisiones en rojo, 0 en ámbar)', 'Exposición estimada: S/ 0 (IGV y 29.5 % de Impuesto a la Renta; sin multas ni intereses)',
                                     '', 'HALLAZGOS']
    assert 'EXPEDIENTE' not in texto and 'RECOMENDACIONES' not in texto


def test_cuerpo_invalido_sin_modulo_y_sin_token(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    for cambio in ({'contribuyente': '206012345'}, {'semaforo': 'azul'}, {'rojos': -1}, {'exposicion': '-1'}, {'extra': 1}, {'periodos': ['2025'] * 37},
                   {'revisiones': [{**ANALISIS['revisiones'][0], 'id': 'otra'}]}, {'revisiones': [{**ANALISIS['revisiones'][0], 'titulo': 'x' * 81}]},
                   {'observados': [{'ruc': '1045678901X'}]}, {'observados': [{'ruc': '10456789012', 'senales': ['a'] * 6}]}):
        assert cliente.post(URL, headers=cabecera(t), json={**ANALISIS, **cambio}).status_code == 422, cambio
    r = cliente.post(URL, headers=cabecera(token(cliente, empresa(url_admin_bd, edicion='confeccion')['admin'])), json=ANALISIS)
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.post(URL, json=ANALISIS).status_code == 401
