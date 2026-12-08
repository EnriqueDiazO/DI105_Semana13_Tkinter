# Corpus local

Copia sin cambios del archivo original Semana12/fuente/03_DATOS/corpus_texto.json. Contiene 24 frases preparadas para el curso, en español, repartidas en 16 para entrenamiento, 4 para validación y 4 para prueba. No contiene datos de pacientes ni un conjunto externo de evaluación. S12 permite su uso y adaptación educativa junto al material.

Los clasificadores recurrentes usan las etiquetas 0 = biología y 1 = astronomía. En MiniGPT se conservan las mismas particiones por frase y no se usan las etiquetas de tema. Cada frase recibe marcadores de comienzo y fin. El vocabulario se fija usando entrenamiento y los cuatro tokens reservados. No se permite que las claves de relleno intervengan en la atención ni que se contabilicen objetivos de relleno.

El corpus permite comprobar reproducibilidad y formas. No sirve como estudio estadístico de capacidad lingüística general. Véase la guía principal, capítulo 6, y el informe de entrenamiento de la carpeta 06_RESULTADOS.
