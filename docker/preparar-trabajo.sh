#!/bin/sh
# Prepara la carpeta escribible /lab/trabajo dentro del material de solo lectura /lab.
# Al estar dentro de /lab, los cuadernos copiados siguen encontrando 02_CODIGO.
set -eu
T=/lab/trabajo
if [ ! -w "$T" ]; then
  echo "No puedo escribir en /lab/trabajo. Crea la carpeta «trabajo» junto al README" >&2
  echo "y comprueba que tu usuario puede escribir en ella." >&2
  exit 1
fi
mkdir -p "$T/exportaciones"
# Copia los cuadernos sólo la primera vez: no pisa lo que el alumno ya guardó.
if [ ! -d "$T/cuadernos" ]; then
  cp -R /lab/01_NOTEBOOKS "$T/cuadernos"
fi
