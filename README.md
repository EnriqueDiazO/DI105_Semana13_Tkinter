# DI105 · Semana 13 · Laboratorio Tkinter

Repositorio independiente del laboratorio de Arquitectura de Redes Neuronales Profundas. Incluye la aplicación, sus datos y pesos, la guía principal, las notas, los cuatro cuadernos y los nueve videos con voz y subtítulos. No necesita el repositorio del curso ni las carpetas de otras semanas.

## Instalar y abrir

Clona o descarga el repositorio completo. Si lo descargaste como ZIP, extráelo primero. Abre una terminal en la carpeta que contiene este README, el archivo requirements.txt y la carpeta 02_CODIGO. No muevas por separado el lanzador ni las carpetas numeradas.

Usa **CPython 3.14 de 64 bits con Tcl/Tk** y un escritorio gráfico. En Windows, conserva el componente Tcl/Tk al instalar Python. En Linux, si el intérprete no tiene Tk, instala el soporte Tcl/Tk de esa misma distribución de Python. Tkinter no se instala con pip.

### Opción sin instalar Python · Docker

Si prefieres no instalar Python ni Tcl/Tk, usa [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows, macOS o Linux). Desde la carpeta que contiene este README:

```bash
docker compose up --build
```

La primera vez descarga e instala las dependencias (unos minutos). Después abre en el navegador <http://localhost:6080/vnc.html?autoconnect=1&resize=scale>: verás la ventana del laboratorio dentro de la página. El código, los datos y los pesos se leen directamente de esta carpeta, así que no hay que reconstruir la imagen al actualizar el repositorio. Para cerrar, usa Ctrl+C en la terminal o `docker compose down`.

Los cuadernos también pueden abrirse en el contenedor con `docker compose --profile cuadernos up cuadernos`. JupyterLab queda en <http://localhost:8888> y el enlace con su token aparece en la terminal. Los botones de **Material** que abren PDF o MP4 no tienen visor dentro del contenedor: abre esos archivos desde tu equipo, en la misma carpeta.

### Linux

```bash
python3.14 -m venv .venv
.venv/bin/python -m tkinter
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python 02_CODIGO/abrir_laboratorio.py
```

### Windows · PowerShell

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m tkinter
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe 02_CODIGO/abrir_laboratorio.py
```

Cierra la ventana de prueba de Tkinter antes de continuar con pip. La instalación necesita conexión a PyPI y al índice CPU de PyTorch. Una vez instaladas las dependencias, los cálculos, las notas y los videos funcionan localmente. El botón **Artículo original (web)** y los enlaces bibliográficos externos sí requieren conexión. No necesitas una GPU ni herramientas de edición.

### Primera comprobación

En el laboratorio, abre **PLN → Aplicaciones de PLN**, conserva **Clasificación temática** y **LSTM · conjunta**, y usa **Cargar ejemplo → Ejecutar**. El ejemplo «el telescopio observa la órbita» debe aparecer como **astronomía**. En **Material** puedes abrir la Guía Principal o reproducir el primer video.

Las rutas se resuelven desde la carpeta del repositorio, no desde una ruta de usuario. Si en una nota o video se habla de la «raíz extraída», se refiere a esta carpeta. Las notas históricas se conservan como lecturas de referencia. Los archivos de otras semanas que mencionan no forman parte de esta instalación, salvo los recursos reutilizados que ya están incluidos. Para repetir las prácticas de esta versión, usa los [cuadernos y mapas enlazados abajo](#esquemas-de-inicio).

### Visores y cuadernos

Los botones de material usan los visores asociados a cada tipo de archivo. Si no se abre un PDF o MP4, ábrelo desde la videoteca de este README con un lector de PDF o un reproductor compatible con H.264/AAC. Para usar los enlaces de los mapas SVG, abre el archivo SVG directamente en un navegador desde el repositorio descargado.

Para los cuadernos, ejecuta `.venv/bin/python -m jupyterlab` en Linux o `.\.venv\Scripts\python.exe -m jupyterlab` en PowerShell, desde la raíz. En JupyterLab, abre 01_NOTEBOOKS y usa **Restart Kernel and Run All Cells**. Si el sistema no tiene asociación para archivos IPYNB, esta ruta no depende de ella. No hace falta reentrenar los modelos.

## Esquemas de inicio

Abre los SVG en un navegador para usar sus enlaces.

1. [Empieza aquí](00_EMPIEZA_AQUI.svg) para seguir la ruta del laboratorio.
2. [Cobertura de videos](01_COBERTURA_GUIA_VIDEOS.svg) para abrir una cronología.
3. [Inventario de arquitecturas](02_INVENTARIO_ARQUITECTURAS.svg) para ver qué prácticas y modelos incluye la entrega.
4. [Mapa de continuidad](03_MAPA_CONTINUIDAD_SEMANAS_12_13.svg) para identificar conceptos, pesos y datos reutilizados.

La [Guía Principal](00_NOTAS/DI105_Semana_13_Guia_Principal.pdf) desarrolla los cálculos. El laboratorio distingue modo matemático y modo aplicado. Los pesos ya entrenados se cargan al ejecutar.

Consulta la [matriz de controles con minutos y apartados](MATRIZ_CONTROLES_SEMANA_13.html) o descarga su [CSV](MATRIZ_CONTROLES_SEMANA_13.csv).

## Videoteca

<!-- inicio-videoteca -->

| Tema | Notebook | Notas del video | MP4 y duración | Origen |
|---|---|---|---|---|
| Aplicaciones de PLN | [Cuaderno](01_NOTEBOOKS/01_aplicaciones.ipynb) | [PDF](05_VIDEOS/01/notas.pdf) | [6:56](05_VIDEOS/01/video_final.mp4) · [SRT](05_VIDEOS/01/subtitulos.srt) | S12 · nueve clasificadores, dos tablas y vectores reales |
| De recurrencia a atención | [Cuaderno](01_NOTEBOOKS/04_arquitecturas.ipynb) | [PDF](05_VIDEOS/02/notas.pdf) | [3:49](05_VIDEOS/02/video_final.mp4) · [SRT](05_VIDEOS/02/subtitulos.srt) | S10–S11 · celdas escalares y estados de pronóstico |
| Atención paso a paso | [Cuaderno](01_NOTEBOOKS/02_atencion.ipynb) | [PDF](05_VIDEOS/03/notas.pdf) | [4:22](05_VIDEOS/03/video_final.mp4) · [SRT](05_VIDEOS/03/subtitulos.srt) | S13 · cálculo editable, escala, máscara y mezcla |
| Del mecanismo al Transformer | [Cuaderno](01_NOTEBOOKS/03_mini_gpt.ipynb) | [PDF](05_VIDEOS/04/notas.pdf) | [4:54](05_VIDEOS/04/video_final.mp4) · [SRT](05_VIDEOS/04/subtitulos.srt) | S13 · bloque pre-LN y pérdida |
| Un pequeño modelo tipo GPT | [Cuaderno](01_NOTEBOOKS/03_mini_gpt.ipynb) | [PDF](05_VIDEOS/05/notas.pdf) | [6:09](05_VIDEOS/05/video_final.mp4) · [SRT](05_VIDEOS/05/subtitulos.srt) | S13 · generación, recorte e inspección de pesos |
| Laboratorio interactivo de autoatención y Transformers | [Cuaderno](01_NOTEBOOKS/02_atencion.ipynb) | [PDF](05_VIDEOS/06/notas.pdf) | [5:31](05_VIDEOS/06/video_final.mp4) · [SRT](05_VIDEOS/06/subtitulos.srt) | S13 · máscaras, cruzada, cabezas y trazas |
| Redes densas · de la neurona a la regresión | [Cuaderno](01_NOTEBOOKS/04_arquitecturas.ipynb) | [PDF](05_VIDEOS/07/notas.pdf) | [4:19](05_VIDEOS/07/video_final.mp4) · [SRT](05_VIDEOS/07/subtitulos.srt) | S1–S3 · neurona, gradientes y regresión |
| Convolucionales · de las ventanas a los dígitos | [Cuaderno](01_NOTEBOOKS/04_arquitecturas.ipynb) | [PDF](05_VIDEOS/08/notas.pdf) | [3:20](05_VIDEOS/08/video_final.mp4) · [SRT](05_VIDEOS/08/subtitulos.srt) | S6–S7 · correlación, pooling y CNN con dígitos |
| Inicio, material y ruta de estudio | [Cuaderno](01_NOTEBOOKS/04_arquitecturas.ipynb) | [PDF](05_VIDEOS/09/notas.pdf) | [2:39](05_VIDEOS/09/video_final.mp4) · [SRT](05_VIDEOS/09/subtitulos.srt) | S13 · recursos enlazados y navegación |

<!-- fin-videoteca -->

## Procedencia

Los materiales, datos y modelos conservan su atribución original. Consulta [fuentes y condiciones de uso](08_FUENTES/REFERENCIAS.md) y el [inventario de modelos locales](06_RESULTADOS/MODELOS.md).
