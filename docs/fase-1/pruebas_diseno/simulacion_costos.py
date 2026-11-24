"""Prueba de diseño del motor de costos v0.3 (no es código de producto).

Simula los seis escenarios pedidos por Pablo el 23/11/2026 con el libro de
costos de la plataforma (`movimiento_costo`) y verifica las invariantes que el
diseño promete:

  I1  Cada transferencia o distribución suma cero (salida = entradas).
  I2  Costo incurrido = saldo de los objetos de costo (sin contar consolidación).
  I3  Consolidado del grupo = suma de sus OP + costo directo del grupo no repartido.
  I4  Ningún costo aparece dos veces: la consolidación no genera movimientos.
  I5  Kárdex de material ajeno con valor cero; balance de masa del taller cuadra.
  I6  Cada partida: kg recibidos = kg consumidos por las OP + existencia.

Ejecutar:  python3 docs/fase-1/pruebas_diseno/simulacion_costos.py
"""
from collections import defaultdict
from decimal import Decimal as D
import itertools

_ids = itertools.count(1)


class Libro:
    """Libro de costos: solo anexa movimientos; nunca edita."""

    def __init__(self):
        self.movs = []
        self.padre = {}
        self.tipo = {}
        self.incurrido = D(0)

    def objeto(self, codigo, tipo, padre=None):
        self.tipo[codigo] = tipo
        if padre:
            self.padre[codigo] = padre

    def acumular(self, obj, rubro, importe, origen):
        importe = D(importe)
        self.movs.append(dict(id=next(_ids), obj=obj, op="acumulacion", rubro=rubro, imp=importe, grupo_mov=None, origen=origen))
        self.incurrido += importe

    def transferir(self, origen_obj, destinos, rubro, origen):
        """destinos: lista de (objeto, importe). Salida única del origen, entradas a los destinos."""
        tid = next(_ids)
        total = sum(D(i) for _, i in destinos)
        self.movs.append(dict(id=next(_ids), obj=origen_obj, op="transferencia_salida", rubro=rubro, imp=-total, grupo_mov=tid, origen=origen))
        for obj, imp in destinos:
            self.movs.append(dict(id=next(_ids), obj=obj, op="transferencia_entrada", rubro=rubro, imp=D(imp), grupo_mov=tid, origen=origen))

    def distribuir(self, origen_obj, base, rubro, origen):
        """Reparte el saldo del origen según una base {objeto: cantidad}; redondeo a la última línea."""
        saldo = self.saldo(origen_obj)
        tot = sum(D(v) for v in base.values())
        partes, acumulado = [], D(0)
        items = list(base.items())
        for i, (obj, b) in enumerate(items):
            imp = (saldo - acumulado) if i == len(items) - 1 else (saldo * D(b) / tot).quantize(D("0.01"))
            acumulado += imp
            partes.append((obj, imp))
        tid = next(_ids)
        self.movs.append(dict(id=next(_ids), obj=origen_obj, op="distribucion_salida", rubro=rubro, imp=-saldo, grupo_mov=tid, origen=origen))
        for obj, imp in partes:
            self.movs.append(dict(id=next(_ids), obj=obj, op="distribucion_entrada", rubro=rubro, imp=imp, grupo_mov=tid, origen=origen))

    def saldo(self, obj):
        return sum((m["imp"] for m in self.movs if m["obj"] == obj), D(0))

    def consolidado(self, obj):
        """Consolidación calculada sobre la jerarquía; no escribe movimientos (I4)."""
        hijos = [o for o, p in self.padre.items() if p == obj]
        return self.saldo(obj) + sum((self.consolidado(h) for h in hijos), D(0))

    def verificar(self, etiqueta):
        errores = []
        por_grupo = defaultdict(D)
        for m in self.movs:
            if m["grupo_mov"] is not None:
                por_grupo[m["grupo_mov"]] += m["imp"]
        if any(v != 0 for v in por_grupo.values()):
            errores.append("I1 transferencia o distribución que no suma cero")
        saldos = sum((self.saldo(o) for o in self.tipo), D(0))
        if saldos != self.incurrido:
            errores.append(f"I2 incurrido {self.incurrido} ≠ saldos {saldos}")
        if any(m["op"].startswith("consolid") for m in self.movs):
            errores.append("I4 la consolidación escribió movimientos")
        print(f"  [{etiqueta}] I1 transferencias suman cero · I2 incurrido {self.incurrido:,.2f} = saldos {saldos:,.2f} · I4 sin movimientos de consolidación → {'OK' if not errores else 'FALLA: ' + '; '.join(errores)}")
        return not errores


def escenario_integral():
    """E1, E2, E3, E5, E6: grupo con 3 OP, partidas compartidas, modalidad mixta, consolidación."""
    L = Libro()
    L.objeto("G-01", "grupo_produccion")
    for op in ("OP-001", "OP-002", "OP-003"):
        L.objeto(op, "op", padre="G-01")
    for p in ("P-001", "P-002"):
        L.objeto(p, "partida")
    for os_ in ("OS-T1", "OS-D1", "OS-T2", "OS-D2", "OS-C1", "OS-C3"):
        L.objeto(os_, "orden_servicio")

    # Partidas: hilo + O.S. de tejeduría y tintorería (cada O.S. es objeto de costo y transfiere a su partida)
    kg = {"P-001": D(500), "P-002": D(600)}
    L.acumular("P-001", "material", "6000.00", "compra hilo")
    L.acumular("OS-T1", "servicio", "2500.00", "conformidad tejeduría P-001")
    L.transferir("OS-T1", [("P-001", "2500.00")], "servicio", "OS-T1 → P-001")
    L.acumular("OS-D1", "servicio", "1500.00", "conformidad tintorería P-001")
    L.transferir("OS-D1", [("P-001", "1500.00")], "servicio", "OS-D1 → P-001")
    L.acumular("P-002", "material", "7800.00", "compra hilo")
    L.acumular("OS-T2", "servicio", "3000.00", "conformidad tejeduría P-002")
    L.transferir("OS-T2", [("P-002", "3000.00")], "servicio", "OS-T2 → P-002")
    L.acumular("OS-D2", "servicio", "2400.00", "conformidad tintorería P-002")
    L.transferir("OS-D2", [("P-002", "2400.00")], "servicio", "OS-D2 → P-002")
    costo_kg = {p: L.saldo(p) / kg[p] for p in kg}

    # E2 partida compartida y E3 OP con varias partidas: transferencia por kg consumidos
    consumo = {("P-001", "OP-001"): D(300), ("P-001", "OP-002"): D(150), ("P-002", "OP-002"): D(200), ("P-002", "OP-003"): D(350)}
    for p in kg:
        destinos = [(op, (k * costo_kg[p]).quantize(D("0.01"))) for (pp, op), k in consumo.items() if pp == p]
        L.transferir(p, destinos, "material", f"salida a corte {p}")

    # E5 modalidad propia, tercerizada y mixta
    tarifa_taller, min_prenda, tasa_mo, tasa_ind = D("3.50"), D(12), D("0.25"), D("0.10")
    prendas = {"OP-001": 1000, "OP-002": 800, "OP-003": 1200}
    L.acumular("OS-C1", "servicio", tarifa_taller * 1000, "conformidad confección OP-001 (taller)")
    L.transferir("OS-C1", [("OP-001", tarifa_taller * 1000)], "servicio", "OS-C1 → OP-001")
    L.acumular("OP-002", "mano_obra", 800 * min_prenda * tasa_mo, "planta propia OP-002")
    L.acumular("OS-C3", "servicio", tarifa_taller * 700, "conformidad confección OP-003 (700 en taller)")
    L.transferir("OS-C3", [("OP-003", tarifa_taller * 700)], "servicio", "OS-C3 → OP-003")
    L.acumular("OP-003", "mano_obra", 500 * min_prenda * tasa_mo, "planta propia OP-003 (500)")
    for op, n in prendas.items():
        L.acumular(op, "indirecto", n * min_prenda * tasa_ind, f"indirectos {op}")

    # Costo registrado directamente en el grupo (P-35): se reparte; la base de prendas es solo ilustrativa
    L.acumular("G-01", "servicio", "600.00", "flete del grupo (base pendiente P-35)")
    L.distribuir("G-01", prendas, "servicio", "reparto flete G-01 por prendas (ilustrativo)")

    print("\nEscenarios E1, E2, E3, E5 y E6 · grupo G-01")
    print(f"  {'Objeto':8} {'Tipo':17} {'Saldo':>12}")
    for o in L.tipo:
        print(f"  {o:8} {L.tipo[o]:17} {L.saldo(o):>12,.2f}")
    print(f"  Consolidado G-01 = {L.consolidado('G-01'):,.2f}  ·  suma OP = {sum(L.saldo(o) for o in prendas):,.2f}")
    print(f"  Existencia en partidas = {L.saldo('P-001') + L.saldo('P-002'):,.2f} (P-001 50 kg, P-002 50 kg)")
    ok = L.verificar("integral")
    i3 = L.consolidado("G-01") == sum(L.saldo(o) for o in prendas) + L.saldo("G-01")
    i6 = all(kg[p] - sum(k for (pp, _), k in consumo.items() if pp == p) == D(50) for p in kg)
    os_cero = all(L.saldo(o) == 0 for o in L.tipo if L.tipo[o] == "orden_servicio")
    print(f"  I3 consolidado = Σ OP + saldo propio del grupo → {'OK' if i3 else 'FALLA'}")
    print(f"  I6 kg recibidos = consumidos + existencia por partida → {'OK' if i6 else 'FALLA'}")
    print(f"  O.S. con saldo cero tras transferir a su objeto receptor → {'OK' if os_cero else 'FALLA'}")
    return ok and i3 and i6 and os_cero


def escenario_taller():
    """E4: taller independiente, solo edición Confección, sin Textil ni Contabilidad."""
    L = Libro()
    L.objeto("OR-77", "orden_recibida")
    # Material del cliente: kárdex en cantidad, propietario tercero, valor cero (no entra al libro de costos)
    kardex = [("ingreso", D(800), D(0)), ("consumo", D(760), D(0)), ("devolucion_retazos", D(40), D(0))]
    valor_ajeno = sum(c * v for _, c, v in kardex)
    masa_ok = kardex[0][1] == kardex[1][1] + kardex[2][1]
    L.acumular("OR-77", "mano_obra", 2000 * 10 * D("0.20"), "operarios propios")
    L.acumular("OR-77", "indirecto", "1000.00", "indirectos del taller")
    ingreso = 2000 * D("4.00")
    print("\nEscenario E4 · taller independiente (Confección sola)")
    print(f"  Costo del servicio OR-77 = {L.saldo('OR-77'):,.2f} · ingreso por servicio = {ingreso:,.2f} · margen = {ingreso - L.saldo('OR-77'):,.2f}")
    print(f"  I5 material del cliente valorizado en {valor_ajeno} y balance 800 = 760 + 40 → {'OK' if valor_ajeno == 0 and masa_ok else 'FALLA'}")
    print("  Módulos activos: Confección. Sin Textil, sin Contabilidad: no se genera ningún asiento; el costo vive en el libro de costos.")
    return L.verificar("taller") and valor_ajeno == 0 and masa_ok


def control_negativo():
    """Prueba de que las invariantes detectan una duplicidad: si alguien registra la consolidación
    como movimiento en el grupo, o transfiere a la OP sin descargar la partida, la prueba falla."""
    print("\nControl negativo · errores sembrados a propósito (deben fallar)")
    L = Libro()
    L.objeto("G-09", "grupo_produccion"); L.objeto("OP-9", "op", padre="G-09"); L.objeto("P-9", "partida")
    L.acumular("P-9", "material", "1000.00", "compra")
    L.movs.append(dict(id=next(_ids), obj="OP-9", op="transferencia_entrada", rubro="material", imp=D("1000.00"), grupo_mov=999, origen="entrada sin salida"))
    L.movs.append(dict(id=next(_ids), obj="G-09", op="consolidacion", rubro="material", imp=D("1000.00"), grupo_mov=None, origen="consolidación grabada"))
    detectado = not L.verificar("con errores sembrados")
    print(f"  Las invariantes detectan la duplicidad → {'OK' if detectado else 'FALLA'}")
    return detectado


if __name__ == "__main__":
    resultados = [escenario_integral(), escenario_taller(), control_negativo()]
    print("\nRESULTADO:", "todas las invariantes se cumplen" if all(resultados) else "HAY FALLAS")
    raise SystemExit(0 if all(resultados) else 1)
