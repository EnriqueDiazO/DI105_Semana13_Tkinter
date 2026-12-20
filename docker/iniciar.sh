#!/bin/sh
# Arranca el escritorio virtual, el puente noVNC y el laboratorio.
set -eu

if [ ! -f /lab/02_CODIGO/abrir_laboratorio.py ]; then
  echo "No encuentro /lab/02_CODIGO/abrir_laboratorio.py." >&2
  echo "Ejecuta «docker compose up» desde la carpeta que contiene este README." >&2
  exit 1
fi
preparar-trabajo

# Credencial de la sesión: la del .env si existe; si no, una aleatoria nueva en
# cada arranque. Vive en /tmp del contenedor, nunca en la imagen ni en Git.
# VNC sólo usa los primeros 8 caracteres.
clave="${VNC_PASSWORD:-}"
if [ -z "$clave" ]; then
  clave=$(tr -dc 'A-HJ-NP-Za-km-z2-9' </dev/urandom | head -c 8)
fi
archivo_clave=$(mktemp /tmp/vnc-clave.XXXXXX)
chmod 600 "$archivo_clave"
x11vnc -storepasswd "$clave" "$archivo_clave" >/dev/null 2>&1

# Si el contenedor se reinicia, quedan el bloqueo y el socket de la sesión anterior.
pantalla="/tmp/.X11-unix/X${DISPLAY#:}"
rm -f "/tmp/.X${DISPLAY#:}-lock" "$pantalla"

Xvfb "$DISPLAY" -screen 0 "$RESOLUCION" -nolisten tcp >/dev/null 2>&1 &
i=0
while [ ! -e "$pantalla" ]; do
  i=$((i + 1))
  [ "$i" -gt 100 ] && { echo "El escritorio virtual no arrancó." >&2; exit 1; }
  sleep 0.1
done

openbox >/dev/null 2>&1 &
x11vnc -display "$DISPLAY" -forever -shared -rfbauth "$archivo_clave" -localhost -rfbport 5900 -quiet >/dev/null 2>&1 &
websockify --web /usr/share/novnc 6080 localhost:5900 >/dev/null 2>&1 &

echo "Laboratorio listo. Ábrelo en el navegador:"
echo "  http://localhost:6080/vnc.html?autoconnect=1&resize=scale"
if [ -n "${VNC_PASSWORD:-}" ]; then
  echo "Contraseña: la de VNC_PASSWORD en tu archivo .env."
else
  echo "Contraseña de esta sesión: $clave"
fi
echo "Tus exportaciones se guardan en la carpeta «trabajo» junto al README."
echo "Para terminar: Ctrl+C aquí o «docker compose down»."
unset clave VNC_PASSWORD

# El diálogo de exportación abre en el directorio actual: la carpeta escribible.
cd /lab/trabajo/exportaciones
exec python /lab/02_CODIGO/abrir_laboratorio.py
