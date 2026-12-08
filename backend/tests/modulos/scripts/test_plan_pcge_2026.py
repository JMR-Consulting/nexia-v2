"""D-193: la empresa recibe el árbol del PCGE 2026 del plan de Pablo, sus cuentas de seis dígitos y las del sistema, cada una bajo su ancestro más largo."""
from tests.integration.utils.datos import ejecutar, empresa


def test_arbol_del_pcge_2026_con_las_hojas_de_pablo_y_las_del_sistema(url_admin_bd):
    e = empresa(url_admin_bd)
    assert ejecutar(url_admin_bd, """SELECT count(*) FILTER (WHERE length(codigo) < 6), count(*) FILTER (WHERE length(codigo) = 6) FROM cuenta
                                     WHERE empresa_id = %s""", (e['id'],))[0][0] >= 1594
    assert ejecutar(url_admin_bd, """SELECT codigo, nombre, padre_codigo FROM cuenta WHERE empresa_id = %s AND codigo IN
                                     ('10', '1041', '104101', '211102', '211104', '469901', '469905', '621103', '693201', '703201', '703202', '169901', '352201', '762201')
                                     ORDER BY codigo""", (e['id'],)) == [
        ('10', 'EFECTIVO Y EQUIVALENTES AL EFECTIVO', None), ('1041', 'Cuentas corrientes operativas', '104'), ('104101', 'Banco moneda nacional', '1041'),
        ('169901', 'Otras cuentas por cobrar diversas - subsidios de EsSalud', '1699'), ('211102', 'Producto terminado segunda calidad', '2111'),
        ('211104', 'Productos terminados - saldos de producción', '2111'), ('352201', 'Activos biológicos en desarrollo - de origen vegetal (plantación permanente)', '3522'),
        ('469901', 'Otras cuentas por pagar · Tributos', '4699'), ('469905', 'Otras cuentas por pagar diversas - destajo con recibo simple', '4699'),
        ('621103', 'Salarios · Planta', '6211'), ('693201', 'Costo de ventas - servicios prestados (maquila, local)', '6932'),
        ('703201', 'Servicios prestados - local', '7032'), ('703202', 'Servicios de maquila - local', '7032'),
        ('762201', 'Ganancia por medición de activos biológicos - cosecha propia', '7622')]
    # ninguna hoja cuelga directamente de un elemento ni hay huérfanas; la 621201 del archivo (colgaba de comisiones) no se carga
    assert ejecutar(url_admin_bd, """SELECT count(*) FILTER (WHERE length(codigo) = 6 AND length(padre_codigo) < 3), count(*) FILTER (WHERE codigo = '621201')
                                     FROM cuenta WHERE empresa_id = %s""", (e['id'],)) == [(0, 0)]

