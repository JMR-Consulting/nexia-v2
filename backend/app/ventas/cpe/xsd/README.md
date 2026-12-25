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

