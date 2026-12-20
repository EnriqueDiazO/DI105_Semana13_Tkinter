# Laboratorio DI105 · Semana 13 en un contenedor.
# La ventana Tkinter se dibuja en un escritorio virtual (Xvfb) y se ve en el
# navegador mediante noVNC. No hace falta instalar Python, Tcl/Tk ni un servidor X.
FROM python:3.14-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DISPLAY=:1 \
    RESOLUCION=1280x860x24 \
    MPLCONFIGDIR=/tmp/matplotlib

# Tcl/Tk para tkinter, escritorio virtual, servidor VNC y cliente web noVNC.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      libtk8.6 xvfb openbox x11vnc novnc websockify fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

# Sólo los requisitos: el código, los datos y los videos se montan desde el
# repositorio en solo lectura (ver compose.yaml), así la imagen es ligera y
# siempre usa la versión que tienes descargada. Ningún secreto entra en la imagen.
COPY requirements.txt /tmp/req/requirements.txt
COPY 02_CODIGO/requirements.txt 02_CODIGO/requirements-notebooks.txt /tmp/req/02_CODIGO/
RUN pip install --no-cache-dir -r /tmp/req/requirements.txt && rm -rf /tmp/req

COPY docker/iniciar.sh /usr/local/bin/iniciar-laboratorio
COPY docker/preparar-trabajo.sh /usr/local/bin/preparar-trabajo
RUN chmod 755 /usr/local/bin/iniciar-laboratorio /usr/local/bin/preparar-trabajo \
 && useradd --create-home --uid 1000 alumno
USER alumno
WORKDIR /lab

EXPOSE 6080 8888
CMD ["iniciar-laboratorio"]
