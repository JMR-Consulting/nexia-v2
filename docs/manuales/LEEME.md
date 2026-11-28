# Manuales de usuario por módulo (v1.0, 28/11/2026)

Nueve manuales .docx (MAN-NX-01 a MAN-NX-09), uno por grupo del menú, con la identidad de JMR Consulting y pantallazos reales.

| Archivo | Uso |
|---|---|
| contenido.py | Texto de cada manual (pasos, tablas, reglas, mensajes). Se edita aquí y se regenera |
| capturas.py | Toma los pantallazos del entorno de prueba (servidor local, puerto 8765). Lee el usuario y la clave de las variables NEXIA_MANUAL_CORREO y NEXIA_MANUAL_CLAVE |
| construir.js | Arma los .docx (docx-js, A4, Calibri, azul marino y dorado) |

Los pantallazos y los .docx no se versionan (las capturas no van al repositorio). Al cambiar una pantalla, se vuelve a tomar la
captura y se regenera el manual del módulo.
