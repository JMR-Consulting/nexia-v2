"""Utilidad: certificado digital de prueba (autofirmado, generado en cada corrida; no hay certificados en el repositorio), el
emisor configurado y una venta confirmada lista para emitir. No son lo que se prueba en la generación ni en el envío."""
import base64
import datetime

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

from tests.integration.utils.datos import cabecera


def certificado(titular: str = 'EMPRESA DE PRUEBA', dias: int = 365, clave: str = 'clave-pfx') -> dict:
    llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nombre = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, titular)])
    hoy = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(nombre).issuer_name(nombre).public_key(llave.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(hoy - datetime.timedelta(days=1)).not_valid_after(hoy + datetime.timedelta(days=dias)).sign(llave, hashes.SHA256()))
    pfx = pkcs12.serialize_key_and_certificates(b'nexia', llave, cert, None, serialization.BestAvailableEncryption(clave.encode()))
    return {'pfx': base64.b64encode(pfx).decode(), 'clave': clave, 'pem': cert.public_bytes(serialization.Encoding.PEM).decode(),
            'titular': f'CN={titular}', 'vence': cert.not_valid_after_utc.date().isoformat()}


def configurar_emisor(cliente, t: str, **extra) -> dict:
    c = certificado()
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera(t), json={'certificado_pfx': c['pfx'], 'certificado_clave': c['clave'], **extra})
    assert r.status_code == 200, r.text
    return c


def venta(cliente, t: str, m: dict, tipo: str = '01', serie: str = 'F001', numero: str = '1', **extra) -> dict:
    """m: maestros de tests.integration.utils.ventas. Una línea de servicio gravado por S/ 1,000."""
    cuerpo = {'tipo': tipo, 'cliente_id': m['cliente'], 'serie': serie, 'numero': numero, 'fecha_emision': '2026-11-10',
              'lineas': [{'item_id': m['servicio'], 'cantidad': '2', 'base': '1000.00'}], **extra}
    r = cliente.post('/api/ventas', headers=cabecera(t), json=cuerpo)
    assert r.status_code == 201, r.text
    return r.json()


def aceptada(cliente, t: str, url: str, venta_id: str, dias: int = 0) -> None:
    """D-248: comprobante generado y aceptado por SUNAT hace `dias` días (la CDR se simula; el envío real se prueba en el módulo de envío)."""
    r = cliente.post(f'/api/ventas/{venta_id}/cpe', headers=cabecera(t))
    assert r.status_code == 201, r.text
    from tests.integration.utils.datos import ejecutar
    ejecutar(url, """UPDATE venta_cpe SET estado = 'aceptado', codigo = '0', cdr = 'cdr', intentos = 1,
                     enviado_en = clock_timestamp() - make_interval(days => %s) WHERE documento_id = %s RETURNING 1""", (dias, venta_id))


def baja_aceptada(url: str, baja_id: str) -> None:
    """D-248: la comunicación de baja enviada y aceptada por SUNAT (ticket y CDR simulados)."""
    from tests.integration.utils.datos import ejecutar
    ejecutar(url, """UPDATE venta_baja SET estado = 'aceptado', ticket = '1703154974517', codigo = '0', cdr = 'cdr', intentos = 1,
                     enviado_en = clock_timestamp(), consultado_en = clock_timestamp() WHERE id = %s RETURNING 1""", (baja_id,))
