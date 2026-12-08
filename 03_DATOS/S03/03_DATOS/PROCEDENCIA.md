# Procedencia y construcción de los datos

No se descargó un dataset externo. Los números provienen de los ejemplos didácticos locales recibidos y de ampliaciones explícitas para esta semana.

## Red fija 3–2–1

El origen es el módulo `src/datos_demo.py` del material original, contrastado con Semana 2, §1.5, pp. 14–16. Se transcribieron literalmente sus cuatro entradas a `red_3_2_1.csv` y sus parámetros decimales a `parametros_semana2.json`.

| Identificador nuevo | x1 | x2 | x3 | Etiqueta nueva |
|---|---:|---:|---:|---:|
| S2-01 | 1 | 2 | −1 | 1 |
| S2-02 | 0 | 1 | 1 | 0 |
| S2-03 | −1 | 0.5 | 2 | 0 |
| S2-04 | 2 | −1 | 0 | 1 |

Los identificadores sólo facilitan la correspondencia entre filas. **Las etiquetas no estaban en el forward original**: se eligieron para ilustrar clasificación binaria y definir una BCE. No significan una categoría observada del mundo real.

Las matrices se leen en float64. En la fuente eran float32. Se preservan los decimales declarados, no se asegura la misma representación binaria. El modelo tiene ReLU oculta y sigmoide para la probabilidad final; la BCE estable se calcula directamente a partir del logit.

## Recta del ZIP base

El origen es `Semana_03/proyecto_backprop_gradiente/src/utils.py`. Conserva `x=[−1,0,1,2]` y la regla `y=2*x+1`, por lo que `y=[−1,1,3,5]`. Se guardó la tabla en `recta_base.csv`, añadiendo identificadores LIN-01 a LIN-04. No se interpoló, duplicó ni completó una serie observada.

## Dataset de resultados

`proyecto_backprop_gradiente/resultados/recta_lote_4.csv`, `_2.csv` y `_1.csv` son registros del entrenamiento, no nuevos datos de entrada. Cada fila posterior a la inicial representa una actualización. Se registran paso, época, tamaño efectivo, parámetros, MSE global y posiciones que formaron el lote.

Los tres modos parten de w=1/b=0, semilla 7, tasa 0.05 y 20 épocas. Cada época de los modos pequeños baraja los cuatro índices sin reemplazo. La fila inicial tiene paso 0 y ninguna actualización. Se generan, respectivamente, 20, 40 y 80 pasos (21, 41 y 81 filas incluyendo el inicio).

El MSE global se calcula después de cada paso sobre las mismas cuatro observaciones. No es error de validación ni de prueba. La comparación por épocas cambia el número de actualizaciones; no se utiliza para declarar un modo superior en general.

## Reproducción y controles

El notebook 03 reproduce los resultados y expone las operaciones de uno y dos pasos. Los notebooks 02 y 04 comparan derivación, diferencias centrales y autograd. Antes de distribuir la entrega se comprobaron casos manuales, división por el tamaño efectivo y determinismo.

Los hashes de los datos preparados están en `procedencia.json`. Regenerar las evidencias no modifica las fuentes originales. Si cambia una etiqueta, una entrada o una condición del experimento, actualice la procedencia y vuelva a verificar todo el argumento.
