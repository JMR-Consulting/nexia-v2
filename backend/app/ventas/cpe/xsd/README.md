# Esquemas UBL 2.1 (OASIS)

Copia de los esquemas oficiales de OASIS UBL 2.1 (versión OS del 4 de noviembre de 2013), tomados de
http://docs.oasis-open.org/ubl/os-UBL-2.1/xsd/ el 08/12/2026, con sus avisos de copyright de OASIS, que permiten copiarlos y
distribuirlos sin cambios.

Se incluyen los documentos que emite NEX.IA (Invoice, CreditNote y DebitNote) y los módulos comunes que importan. No se incluye
el árbol de esquemas de firmas de UBL (CommonSignatureComponents y sus dependencias): `app/ventas/cpe/esquema.py` lo resuelve como
un esquema vacío porque ext:ExtensionContent se valida en modo «lax»; la firma XMLDSig se comprueba criptográficamente aparte (D-194).

D-250: `maindoc/UBL-DespatchAdvice-2.1.xsd` (guía de remisión electrónica) es el esquema OASIS UBL 2.1 OS en su versión «runtime»
(la que OASIS publica sin las anotaciones de documentación, http://docs.oasis-open.org/ubl/os-UBL-2.1/xsdrt/), con su aviso de copyright,
tomado el 25/12/2026 de la copia pública github.com/thegreenter/ubl-validator (src/xsd/2.1/maindoc) porque el servidor de OASIS no
es accesible desde el entorno de desarrollo; SHA-256 6b1959a914dbaeec264884d732edbf8440c0606b220c442b06ed80c4dea991b4. Importa los
mismos módulos comunes de esta carpeta.

D-252: `v20/` tiene el esquema UBL 2.0 del comprobante de retención electrónico de SUNAT (`maindoc/UBL-Retention-2.0.xsd`, espacio de nombres
urn:sunat:names:specification:ubl:peru:schema:xsd:Retention-1) con los módulos comunes UBL 2.0 de OASIS y las extensiones de SUNAT
(`common/UBLPE-SunatAggregateComponents-1.0.xsd`), tomados el 25/12/2026 de github.com/thegreenter/ubl-validator (src/xsd/2.0) con sus
avisos de copyright. SHA-256 de UBL-Retention-2.0.xsd: 4a46d98444723888b4a0e04097b863c189cc425a1489875a4747a98922550955; de
UBLPE-SunatAggregateComponents-1.0.xsd: 26c6d09d7bfeb2f918181f6cf9c4b59ff30cfe190b19660396da1f682bc32f50.

D-255: `v20/maindoc/UBL-Perception-2.0.xsd` (comprobante de percepción electrónico, espacio de nombres
urn:sunat:names:specification:ubl:peru:schema:xsd:Perception-1), de la misma fuente y fecha, con sus avisos de copyright; usa los módulos
comunes ya copiados. SHA-256: 00954c0499551493fd512f4c44aed42f3434d8a824b0f727ba5047dca1a3a552.
