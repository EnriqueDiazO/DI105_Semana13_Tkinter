# Datos locales y permiso

`air_quality_uci.csv` es copia exacta del bloque horario continuo de 1 778 filas preparado en la Semana 10. Fuente original: UCI *Air Quality*, Saverio Vito, DOI https://doi.org/10.24432/C59K5F; licencia indicada CC BY 4.0, aviso adjunto `LICENSE_CC_BY_4_0.txt`. La descripción histórica del conjunto en UCI restringe el uso a investigación y excluye uso comercial; esta entrega educativa se destina a docencia e investigación. Detalle de extracción, filtro de `-200` y bloque continuo: `Semana10/fuente/codigo/preparar_air_quality.py` y `Semana10/fuente/datos/AIR_QUALITY_PROCEDENCIA.md`. SHA-256 del CSV: `2ac79f880170f40288588be54880f5abb9e966e207535ae1958ec53cc3b54614`.

En Semana 11 se lee únicamente `temperature_c`, sin alterar el archivo: 12 horas anteriores predicen la siguiente. El notebook ajusta escala sólo con el tramo de entrenamiento.
