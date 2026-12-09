# Esquemas UBL 2.1 (OASIS)

Copia de los esquemas oficiales de OASIS UBL 2.1 (versión OS del 4 de noviembre de 2013), tomados de
http://docs.oasis-open.org/ubl/os-UBL-2.1/xsd/ el 08/12/2026, con sus avisos de copyright de OASIS, que permiten copiarlos y
distribuirlos sin cambios.

Se incluyen los documentos que emite NEX.IA (Invoice, CreditNote y DebitNote) y los módulos comunes que importan. No se incluye
el árbol de esquemas de firmas de UBL (CommonSignatureComponents y sus dependencias): `app/ventas/cpe/esquema.py` lo resuelve como
un esquema vacío porque ext:ExtensionContent se valida en modo «lax»; la firma XMLDSig se comprueba criptográficamente aparte (D-194).
