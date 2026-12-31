"""Escenario de los manuales MAN-NX-12 (Planillas), MAN-NX-13 (Activo fijo) y MAN-NX-14 (Transporte): flota de dos unidades con su activo fijo y
viajes de noviembre liquidados, seis trabajadores con planillas de enero a diciembre, beneficios, una liquidación, un descanso médico y una obra de
construcción civil. Datos inventados; se carga por la API como un usuario."""
RAZON, N = 'Industrias Demostración S.A.C.', 1


def cargar(c, url, e, token, cabecera, ejecutar):
    from tests.integration.utils import planillas, transporte
    from scripts.demo_empresa import ruc
    transporte.activar(url, e)
    planillas.activar(url, e)
    H = cabecera(token(c, e['admin']))

    def api(m, r, ok=(200, 201, 204), **kw):
        x = c.request(m, '/api' + r, headers=H, **kw)
        assert x.status_code in ok, f'{m} {r}: {x.status_code} {x.text[:300]}'
        return x.json() if x.content else None
    for a, f in (('HABITAT', '0.0147'), ('INTEGRA', '0.0155'), ('PRIMA', '0.0160'), ('PROFUTURO', '0.0169')):
        api('POST', '/planillas/afp', json={'afp': a, 'desde': '2026-01', 'comision_flujo': f, 'prima': '0.0137', 'tope_prima': '12672.65'})
    # --- Transporte: centros CIF por unidad, unidades, tarifas, mantenimiento, viajes
    for cc in ['U01','U02']:
        api('POST','/maestros/centros_costo',json={'codigo':cc,'nombre':f'Unidad {cc}','destino':'produccion','cif':True})
    u1=api('POST','/transporte/unidades',json={'placa':'ABC-123','tipo':'tracto','descripcion':'Tracto Volvo FH 460','capacidad_t':'30.00','centro_costo':'U01','odometro':'120000.0'})
    u2=api('POST','/transporte/unidades',json={'placa':'D4F-718','tipo':'camion','descripcion':'Camión Hino 500','capacidad_t':'15.00','centro_costo':'U02','odometro':'84500.0'})
    # --- Activo fijo
    bienes=[{'codigo':'VEH-001','descripcion':'Tracto Volvo FH 460','clase':'VEH','marca':'Volvo','modelo':'FH 460','placa':'ABC-123','centro_costo':'U01','comprobante':'F001-4512','adquisicion':'2026-01-15','costo':'360000.00','residual':'60000.00'},
     {'codigo':'VEH-002','descripcion':'Camión Hino 500','clase':'VEH','marca':'Hino','modelo':'500','placa':'D4F-718','centro_costo':'U02','comprobante':'F002-0881','adquisicion':'2026-02-10','costo':'210000.00','residual':'30000.00'},
     {'codigo':'MAQ-001','descripcion':'Máquina remalladora industrial','clase':'MAQ','marca':'Juki','modelo':'MO-6814','serie':'JK88213','ubicacion':'Planta, línea 1','centro_costo':'PRO','comprobante':'F001-2231','adquisicion':'2026-01-20','costo':'18500.00','residual':'0'},
     {'codigo':'CMP-001','descripcion':'Laptop contabilidad','clase':'CMP','marca':'Lenovo','modelo':'ThinkPad E14','ubicacion':'Oficina','centro_costo':'ADM','comprobante':'F004-1120','adquisicion':'2026-03-05','costo':'4200.00','residual':'0'},
     {'codigo':'EDI-001','descripcion':'Nave industrial Lurín','clase':'EDI','ubicacion':'Lurín','centro_costo':'PRO','adquisicion':'2018-06-30','costo':'850000.00','residual':'0','corte':'2025-12','acumulada_inicial':'265625.00','tributaria_inicial':'318750.00'}]
    for b in bienes: api('POST','/activo-fijo/activos',json=b)
    for p in ['2026-01','2026-02','2026-03','2026-04','2026-05','2026-06','2026-07','2026-08','2026-09','2026-10','2026-11']:
        api('POST','/activo-fijo/depreciaciones',json={'periodo':p})

    CL=[('Molinos del Sur S.A.C.',ruc(110)),('Cementos Andinos S.A.',ruc(111)),('Agrícola Valle Verde S.A.C.',ruc(112)),('Textil Pacífico E.I.R.L.',ruc(113)),('Comercial Norte S.A.C.',ruc(114))]
    PR=[('Grifos Unidos S.A.C.',ruc(150)),('Concesionaria Vial del Sur S.A.',ruc(151)),('Hilandería Andina S.A.C.',ruc(152)),('Tintorería Los Olivos E.I.R.L.',ruc(153)),('Confecciones Cono Norte E.I.R.L.',ruc(154)),('Transportes Rápidos S.A.C.',ruc(155))]
    api('POST','/terceros/importacion',json={'terceros':[{'tipo_documento':'6','numero_documento':r,'nombre':n,'es_cliente':True} for n,r in CL]+[{'tipo_documento':'6','numero_documento':r,'nombre':n,'es_proveedor':True} for n,r in PR]})
    T={t['numero_documento']:t['id'] for t in api('GET','/terceros',params={'limite':200})}
    rg=api('POST','/maestros/rubros',json={'codigo':'GTR','nombre':'Gastos de viaje','afecta_almacen':False,'cuenta_compra':'634101'})['id']
    comb=api('POST','/maestros/items',json={'codigo':'SRV-PEA','descripcion':'Peajes y combustible de ruta','tipo':'servicio','unidad_base':'ZZ','rubro_id':rg})['id']
    U={u['placa']:u for u in api('GET','/transporte/unidades')}
    api('POST','/transporte/tarifas',json={'origen':'Lima','destino':'Arequipa','modalidad':'tonelada','precio':'230.00','desde':'2026-01-01'})
    api('POST','/transporte/tarifas',json={'origen':'Arequipa','destino':'Lima','modalidad':'viaje','precio':'5200.00','desde':'2026-01-01'})
    api('POST','/transporte/tarifas',json={'origen':'Lima','destino':'Trujillo','modalidad':'viaje','precio':'3800.00','desde':'2026-06-01','cliente_documento':CL[3][1]})
    api('POST','/transporte/mantenimientos',json={'unidad_id':U['ABC-123']['id'],'tarea':'Cambio de aceite y filtros','cada_km':'10000.0','ultimo_km':'115000.0','ultima_fecha':'2026-10-01'})
    api('POST','/transporte/mantenimientos',json={'unidad_id':U['D4F-718']['id'],'tarea':'Revisión de frenos','cada_dias':180,'ultimo_km':'80000.0','ultima_fecha':'2026-07-01'})
    viajes=[('ABC-123','Lima','Arequipa','Harina de trigo','28.00',CL[0][1],'2026-11-03','120000.0','2026-11-05','121020.0',None),
            ('ABC-123','Arequipa','Lima','Cemento','25.00',CL[1][1],'2026-11-08','121020.0','2026-11-10','122000.0','5200.00'),
            ('D4F-718','Lima','Trujillo','Telas en rollo','12.00',CL[3][1],'2026-11-12','84500.0','2026-11-13','85060.0',None),
            ('D4F-718','Trujillo','Lima','Uva de mesa','14.00',CL[2][1],'2026-11-16','85060.0','2026-11-17','85620.0','3500.00'),
            ('ABC-123','Lima','Arequipa','Abarrotes','26.00',CL[4][1],'2026-11-20','122000.0','2026-11-22','123030.0',None),
            ('ABC-123','Lima','Arequipa','Harina de trigo','28.00',CL[0][1],'2026-12-02','123030.0',None,None,None)]
    n=1; hechos=[]
    for pl,o,d,carga,tn,cli,sal,os_,lle,ol,fl in viajes:
        b={'unidad_id':U[pl]['id'],'conductor':'Juan Pérez Rojas' if pl=='ABC-123' else 'Luis Quispe Huamán','origen':o,'destino':d,'carga':carga,'toneladas':tn,'salida':sal,'odometro_salida':os_,'cliente_documento':cli}
        if fl: b['flete']=fl
        v=api('POST','/transporte/viajes',json=b)
        api('POST','/compras',json={'tipo':'01','proveedor_id':T[PR[0][1]],'serie':'F120','numero':str(n),'fecha_emision':sal,'fecha_vencimiento':sal,
            'lineas':[{'item_id':comb,'cantidad':'1','base':str(380+n*45)+'.00','centro_costo':'PRO','objeto_id':v['objeto_id']}]}); n+=1
        if lle: api('POST',f"/transporte/viajes/{v['id']}/cierre",json={'llegada':lle,'odometro_llegada':ol}); hechos.append((v,cli,lle))
    # D-246: el flete de cada viaje cerrado se factura en Ventas ligado al viaje, para el margen contra lo facturado (D-215)
    rf=api('POST','/maestros/rubros',json={'codigo':'FLE','nombre':'Servicio de transporte de carga','afecta_almacen':False,'cuenta_venta':'703201'})['id']
    fle=api('POST','/maestros/items',json={'codigo':'SRV-FLE','descripcion':'Flete de transporte de carga','tipo':'servicio','unidad_base':'ZZ','rubro_id':rf})['id']
    for k,(v,cli,lle) in enumerate(hechos,1):
        api('POST','/ventas',json={'tipo':'01','cliente_id':T[cli],'serie':'F001','numero':str(k),'fecha_emision':lle,'fecha_vencimiento':lle,
            'lineas':[{'item_id':fle,'cantidad':'1','base':str(v['flete']),'centro_costo':'PRO','objeto_id':v['objeto_id']}]})
    api('POST','/contabilidad/cif',json={'periodo':'2026-11'})
    api('POST','/transporte/liquidaciones',json={'periodo':'2026-11'})

    api('PUT','/empresa/datos',json={'nombre_comercial':'Industrias Demo','domicilio':'Av. Los Próceres 123, Lurín, Lima','ubigeo':'150119','regimen_tributario':'general','ciiu':'1410',
      'representante':'Carla Ruiz Vega','representante_documento':'40111222','representante_cargo':'Gerente General','telefono':'(01) 555-1234','correo':'contabilidad@industriasdemo.pe'})
    api('PUT','/planillas/perfil',json={'sectores':['textil','comercio'],'remype':None,'remype_desde':None,'dias_alerta':30,'correos_avisos':['rrhh@industriasdemo.pe']})
    T=[('41234567','Torres Ríos, Ana María','Asistente contable','ADM','3200.00',True,'AFP','INTEGRA','mixta','2026-01-05','indeterminado',None,None),
       ('42345678','Quispe Mamani, Luis Alberto','Jefe de producción','PRO','5800.00',True,'AFP','PRIMA','flujo','2026-01-05','indeterminado',None,None),
       ('43456789','Huamán Soto, Rosa Elena','Operaria de remalle','PRO','1450.00',False,'ONP',None,None,'2026-01-12','necesidad_mercado','2026-12-31','Incremento de pedidos de exportación de la temporada 2026.'),
       ('44567890','Flores Díaz, Jorge Luis','Operario de corte','PRO','1600.00',True,'ONP',None,None,'2026-02-02','necesidad_mercado','2027-01-31','Incremento de pedidos de exportación de la temporada 2026.'),
       ('45678901','Vargas León, Carmen Rosa','Vendedora','VEN','2500.00',False,'AFP','HABITAT','mixta','2026-01-05','indeterminado',None,None),
       ('46789012','Ramos Paredes, Pedro Pablo','Almacenero','ADM','1800.00',False,'ONP',None,None,'2026-01-05','indeterminado',None,None)]
    K={}
    for d,n,cargo,cc,r,af,pe,afp,com,ing,mod,fin,causa in T:
        b={'trabajador':{'tipo_documento':'1','numero_documento':d,'nombre':n},'regimen':'general','cargo':cargo,'centro_costo':cc,'pago':'mensual','remuneracion':r,'asignacion_familiar':af,'pension':pe,'ingreso':ing,'modalidad':mod}
        if afp: b.update(afp=afp,comision=com,cuspp=f'6{d[:6]}ABCD1')
        if fin: b.update(fin=fin,causa=causa)
        K[d]=api('POST','/planillas/contratos',json=b)['id']
    for m in range(1,12):
        p=f'2026-{m:02d}'
        if m in (3,6,9,11): api('PUT',f'/planillas/novedades/{p}',json={'novedades':[{'contrato_id':K['43456789'],'horas_25':'6'},{'contrato_id':K['44567890'],'faltas':'1'},{'contrato_id':K['46789012'],'tardanza':30,'adelantos':'300.00'}]})
        api('POST','/planillas/planillas',json={'periodo':p})
        if m==5: api('POST','/planillas/beneficios',json={'tipo':'cts','periodo':'2026-05'})
        if m==7: api('POST','/planillas/beneficios',json={'tipo':'gratificacion','periodo':'2026-07'})
        if m==11: api('POST','/planillas/beneficios',json={'tipo':'cts','periodo':'2026-11'})
    # cese, descanso médico, construcción civil, diciembre y liquidación
    api('PUT',f"/planillas/contratos/{K['46789012']}/cese",json={'fecha':'2026-12-04','motivo':'01'})   # tabla 17: renuncia
    api('POST','/planillas/descansos',json={'contrato_id':K['43456789'],'tipo':'enfermedad','citt':'A-2026-118733','desde':'2026-12-07','hasta':'2026-12-11'})
    api('PUT','/planillas/perfil',json={'sectores':['textil','comercio','construccion'],'remype':None,'remype_desde':None,'dias_alerta':30,'correos_avisos':['rrhh@industriasdemo.pe']})
    for cat, jornal, buc in (('operario', '89.30', '0.32'), ('oficial', '69.75', '0.30'), ('peon', '62.80', '0.30')):   # tabla CAPECO-FTCCP 2026
        ejecutar(url, "INSERT INTO pla_cc_jornal (empresa_id, desde, categoria, jornal, buc, movilidad) VALUES (%s, '2026-01-01', %s, %s, %s, 8.60) RETURNING desde", (e['id'], cat, jornal, buc))
    ejecutar(url, """INSERT INTO pla_cc_tasa (empresa_id, desde, cts, vacaciones, gratificacion, conafovicer, capacitacion, extra_1, extra_2)
                     VALUES (%s, '2026-01-01', 0.15, 0.10, 0.2222, 0.02, 0.0045, 0.60, 1.00) RETURNING desde""", (e['id'],))
    o=api('POST','/planillas/construccion/obras',json={'codigo':'OB-01','nombre':'Ampliación de nave Lurín','ubicacion':'Lurín, Lima','valor':'780000.00','renocc':'R-2026-00918','centro_costo':'PRO','inicio':'2026-11-02'})
    ids=[]
    for d,n,cat in (('47890123','Chávez Rojas, Marco Antonio','operario'),('48901234','Salazar Ccori, Juan Carlos','oficial'),('49012345','Mendoza Ticona, Elías','peon')):
        ids.append(api('POST','/planillas/contratos',json={'trabajador':{'tipo_documento':'1','numero_documento':d,'nombre':n},'regimen':'construccion','cargo':cat.capitalize(),'centro_costo':'PRO',
          'pago':'jornal','remuneracion':'0','categoria':cat,'obra':'OB-01','pension':'ONP','ingreso':'2026-11-02','modalidad':'especifico','fin':'2027-03-31','causa':'Ejecución de la obra Ampliación de nave Lurín hasta su culminación.'})['id'])
    for sem in ('2026-11-02','2026-11-09','2026-11-16','2026-11-23'):
        api('PUT',f"/planillas/construccion/tareo/{o['id']}/{sem}",json={'lineas':[{'contrato_id':ids[0],'dias':'6','horas_1':'2'},{'contrato_id':ids[1],'dias':'6'},{'contrato_id':ids[2],'dias':'5'}]})
        api('POST','/planillas/construccion/semanas',json={'obra_id':o['id'],'semana':sem})
    api('PUT',f"/planillas/construccion/tareo/{o['id']}/2026-11-30",json={'lineas':[{'contrato_id':ids[0],'dias':'5'},{'contrato_id':ids[1],'dias':'5'},{'contrato_id':ids[2],'dias':'5'}]})
    # ficha del T-Registro de cada trabajador (datos ficticios), para que salgan los archivos .ide, .tra y .per
    obreros={'43456789','44567890','46789012','47890123','48901234','49012345'}
    for d,n,*_ in T+[('47890123','Chávez Rojas, Marco Antonio'),('48901234','Salazar Ccori, Juan Carlos'),('49012345','Mendoza Ticona, Elías')]:
        ap,no=n.split(', '); pat,mat=ap.split(' ',1)
        tid=ejecutar(url,'SELECT id::text FROM tercero WHERE empresa_id = %s AND numero_documento = %s',(e['id'],d))[0][0]
        cc=d in ('47890123','48901234','49012345')
        api('PUT',f'/planillas/trabajadores/{tid}/ficha',json={'apellido_paterno':pat,'apellido_materno':mat,'nombres':no,'nacimiento':f'19{80+int(d[-1])}-0{1+int(d[-2])%9}-1{d[-3]}',
            'sexo':'2' if no.split()[0] in ('Ana','Rosa','Carmen') else '1','celular':f'98{d}'[:9],'correo':f'{no.split()[0].lower()}.{d}@correo.pe','via_tipo':'2','via_nombre':'Los Pinos',
            'via_numero':d[-3:],'ubigeo':'150119','situacion_educativa':'07','ocupacion':'771003','categoria_ocupacional':'02' if d in obreros else '03','tipo_pago':'2',
            **({'sctr_salud':'1','sctr_pension':'1'} if cc else {})})
    api('POST','/planillas/planillas',json={'periodo':'2026-12'})
    api('POST','/planillas/liquidaciones',json={'contrato_id':K['46789012'],'vacaciones_pendientes':10})

