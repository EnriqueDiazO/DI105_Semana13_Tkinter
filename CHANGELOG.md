# Historial de cambios

Este archivo reúne los cambios que afectan al uso del laboratorio DI105. Seguimos la [política de versionado semántico](VERSIONADO.md). Las fechas oficiales y los archivos descargables se consultan en [GitHub Releases](https://github.com/EnriqueDiazO/DI105_Semana13_Tkinter/releases).

## Sin publicar

Cambios propuestos que aún no forman parte de una versión publicada. Se mueven a «Funciones disponibles» de la versión que corresponda cuando se integren.

### Propuestas en revisión

- [#4](https://github.com/EnriqueDiazO/DI105_Semana13_Tkinter/pull/4) · Validación de pesos, vocabularios, corpus y entradas con mensajes que nombran el archivo y cómo recuperarlo, y protección contra sobrescribir los pesos publicados. Impacto: menor, candidata a `1.1.0` según la hoja de ruta; no cambia los pesos `S13-v1` ni el esquema `DI105-S13/1`.

## 1.0.0

Primera versión del laboratorio independiente de la Semana 13. La [base auditada del código y los materiales](https://github.com/EnriqueDiazO/DI105_Semana13_Tkinter/commit/9e3b792069f2ff633de5b3d9a499a7de972a637a) incluye las contribuciones #3 y #6.

### Funciones disponibles

- Explorar redes densas, convolucionales y recurrentes en Tkinter. Seguir consultas, claves, valores, máscaras y cabezas de atención hasta el bloque Transformer.
- Clasificar texto, consultar similitud léxica, hacer predicciones Word2Vec y generar secuencias con MiniGPT. Los pesos y el corpus se incluyen para trabajar en CPU sin conexión tras la instalación.
- Exportar resultados y trazas en JSON con el esquema `DI105-S13/1`.
- Seguir las prácticas con la guía principal, las notas, cuatro cuadernos ejecutables, nueve videos con subtítulos y la matriz de controles.

### Contribuciones integradas

- [#3 · Pruebas automáticas](https://github.com/EnriqueDiazO/DI105_Semana13_Tkinter/pull/3). Armando Morales incorporó pytest, las dependencias de desarrollo y nueve casos de tokenización, atención e inferencia.
- [#6 · Fórmulas del laboratorio](https://github.com/EnriqueDiazO/DI105_Semana13_Tkinter/pull/6). Armando Morales incorporó las fórmulas con MathText, una alternativa textual y 26 pruebas de detección y representación.

### Compatibilidad

La referencia de esta versión es CPython 3.14 de 64 bits con Tcl/Tk y PyTorch en CPU. Se verificó en Ubuntu 22.04 x86-64. MiniGPT conserva la revisión `S13-v1`. Consulta las [notas bilingües](releases/v1.0.0.md) para conocer los límites de la comprobación y las propuestas que quedaron fuera.
