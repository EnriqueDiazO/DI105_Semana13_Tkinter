# Cómo se versiona el laboratorio DI105

El proyecto sigue [Versionado Semántico 2.0.0](https://semver.org/lang/es/). El número de versión tiene la forma `MAYOR.MENOR.PARCHE`. La etiqueta de Git añade el prefijo `v`. Por ejemplo, `1.0.0` corresponde a `v1.0.0`.

## Qué significa mantener la compatibilidad

La primera versión establece los compromisos que permiten repetir una práctica de clase dentro de la serie 1.x.

- **Inicio y prácticas.** Se conserva el lanzador `02_CODIGO/abrir_laboratorio.py` y se mantienen operativas las rutas, los ejemplos y las llamadas documentadas de los cuatro cuadernos. Los cambios internos de organización pueden acompañarse de adaptadores.
- **Modelos.** Las prácticas existentes pueden seguir usando los pesos, el corpus y el vocabulario de referencia. Las comparaciones numéricas aplican las [tolerancias documentadas](06_RESULTADOS/MODELOS.md). Un nuevo conjunto de pesos necesita su propia identificación y resultados de referencia.
- **Intercambio.** Los lectores del esquema `DI105-S13/1` deben poder seguir interpretando los campos existentes de los [JSON exportados](02_CODIGO/lab_pln/exportacion.py). Se pueden añadir campos opcionales sin alterar el significado de los anteriores.

La revisión de un modelo, como `S13-v1`, y el identificador del esquema JSON tienen ciclos propios. Para decidir la versión del laboratorio se evalúa el efecto del cambio en las prácticas y los archivos existentes.

## Elegir el siguiente número

| Cambio de mayor impacto desde la última versión | Incremento desde 1.0.0 | Ejemplo |
|---|---|---|
| Corrige un fallo y preserva el uso documentado | `1.0.1` · parche | Corregir un enlace de la guía o un mensaje de error incorrecto |
| Añade una función compatible o marca una interfaz pública como obsoleta | `1.1.0` · menor | Incorporar una práctica adicional sin cambiar las existentes |
| Rompe el uso documentado y exige una migración | `2.0.0` · mayor | Retirar el lanzador actual o sustituir el formato JSON por uno incompatible |

Al incrementar una posición se reinician a cero las que quedan a su derecha. Si concurren varios cambios se aplica el incremento de mayor impacto. Para una prueba pública previa se puede usar `v1.1.0-rc.1` y marcarla como versión preliminar en GitHub.

## Preparar y publicar una versión

1. Registrar en [CHANGELOG.md](CHANGELOG.md) los cambios integrados. Durante el desarrollo, agruparlos en una sección «Sin publicar». Separar las propuestas abiertas de las funciones disponibles.
2. Elegir el número, actualizar el README y preparar las notas en español e inglés en `releases/vX.Y.Z.md`. Reconocer las contribuciones con enlaces a sus PR. Revisar que [MANIFEST.txt](MANIFEST.txt) incluya todos los archivos que forman parte de la entrega.
3. Comprobar el árbol que se distribuirá. Ejecutar pytest, abrir y cerrar Tkinter, repetir los ejemplos de PLN, comprobar las fórmulas, ejecutar los cuadernos desde kernels nuevos y cotejar los recursos con el inventario. Registrar las plataformas que se probaron.
4. Revisar el commit final y los controles de la rama principal. Tras la aprobación, crear una etiqueta anotada sobre ese commit, verificar su destino y subir únicamente esa etiqueta. En GitHub Releases, elegir la etiqueta existente y revisar las notas en borrador.
5. Publicar y comprobar que la descarga reproduce el material verificado. Conservar las etiquetas publicadas. Si aparece un error, preparar una nueva versión y describir la corrección en el historial.

### Etiqueta anotada y GitHub Release

Una [etiqueta anotada](https://git-scm.com/docs/git-tag) registra un nombre, una persona responsable, una fecha y un mensaje que identifican un commit. Un [GitHub Release](https://docs.github.com/es/repositories/releasing-projects-on-github/managing-releases-in-a-repository) presenta esa versión con sus notas y archivos descargables.

Ejemplo para la primera publicación. Ejecuta cada etapa únicamente después de aprobar el contenido y de integrar la preparación en `main`. Trabaja en una copia limpia, actualizada y con el commit revisado como punta de `main`.

```bash
git fetch origin --tags
git status --short --branch
git log -1 --oneline origin/main
git tag --list v1.0.0
```

Comprueba que la etiqueta esté libre y que el SHA completo de `git rev-parse origin/main` corresponda a la entrega verificada. Si cambió el contenido, repite las pruebas antes de continuar.

```bash
destino=$(git rev-parse origin/main)
git tag -a v1.0.0 "$destino" -m "DI105 · Semana 13 · Laboratorio Tkinter v1.0.0"
git show --no-patch v1.0.0
git rev-parse 'v1.0.0^{commit}'
```

La etiqueta sigue siendo local. Tras comparar el último SHA con el destino revisado y confirmar la publicación, envía solo esa referencia.

```bash
git push origin refs/tags/v1.0.0
```

En GitHub abre **Releases → Draft a new release**, selecciona la etiqueta existente y copia el contenido de `releases/v1.0.0.md`. Con [GitHub CLI](https://cli.github.com/manual/gh_release_create) puedes crear el mismo borrador desde la raíz de la entrega. Elige una de las dos vías.

```bash
gh release create v1.0.0 --verify-tag --draft \
  --title "DI105 · Semana 13 · Laboratorio Tkinter v1.0.0" \
  --notes-file releases/v1.0.0.md
```

`--verify-tag` exige que la etiqueta exista en el remoto. `--draft` deja las notas pendientes de publicación en GitHub. Comprueba de nuevo la etiqueta, ambos idiomas y los archivos. Para una versión estable deja desmarcada la opción de versión preliminar y elige **Publish release**.

## Propuesta para próximas versiones

Estas opciones dependen de la revisión técnica. Los números ilustran una secuencia posible, sin fechas comprometidas.

| Versión orientativa | Objetivo | Condición para incluirlo |
|---|---|---|
| `1.0.1` | Correcciones puntuales detectadas en clase | Reproducir el fallo y añadir una prueba de regresión cuando corresponda |
| `1.1.0` | Ampliar la validación de datos y la compatibilidad de escritorio | Revisar de nuevo [#4](https://github.com/EnriqueDiazO/DI105_Semana13_Tkinter/pull/4) con datos dañados y [#2](https://github.com/EnriqueDiazO/DI105_Semana13_Tkinter/pull/2) en los sistemas anunciados |
| `1.2.0` | Mejorar la navegación en pantallas pequeñas y ofrecer instalación alternativa | Comprobar [#5](https://github.com/EnriqueDiazO/DI105_Semana13_Tkinter/pull/5) con Tk 8.6 y 9 y validar el acceso, los volúmenes y el reinicio de [#1](https://github.com/EnriqueDiazO/DI105_Semana13_Tkinter/pull/1) |
| `2.0.0` | Reservar el cambio mayor para incompatibilidades justificadas | Documentar la migración con un ejemplo que reproduzca una práctica anterior |

Cada PR se decide por separado. Si una propuesta necesita más trabajo, las contribuciones independientes pueden avanzar. El alcance realmente integrado determina el número definitivo.
