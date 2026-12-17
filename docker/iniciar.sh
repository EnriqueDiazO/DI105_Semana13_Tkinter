#!/bin/sh
# Arranca el escritorio virtual, el puente noVNC y el laboratorio.
set -eu

if [ ! -f /lab/02_CODIGO/abrir_laboratorio.py ]; then
  echo "No encuentro /lab/02_CODIGO/abrir_laboratorio.py." >&2
  echo "Ejecuta «docker compose up» desde la carpeta que contiene este README." >&2
  exit 1
fi

Xvfb "$DISPLAY" -screen 0 "$RESOLUCION" -nolisten tcp >/dev/null 2>&1 &
pantalla="/tmp/.X11-unix/X${DISPLAY#:}"
i=0
while [ ! -e "$pantalla" ]; do
  i=$((i + 1))
  [ "$i" -gt 100 ] && { echo "El escritorio virtual no arrancó." >&2; exit 1; }
  sleep 0.1
done

openbox >/dev/null 2>&1 &
x11vnc -display "$DISPLAY" -forever -shared -nopw -localhost -rfbport 5900 -quiet >/dev/null 2>&1 &
websockify --web /usr/share/novnc 6080 localhost:5900 >/dev/null 2>&1 &

echo "Laboratorio listo. Ábrelo en el navegador:"
echo "  http://localhost:6080/vnc.html?autoconnect=1&resize=scale"
echo "Para terminar: Ctrl+C aquí o «docker compose down»."

cd /lab
exec python 02_CODIGO/abrir_laboratorio.py
