"""Intercambio local con metadatos, formato JSON estricto y UTF-8."""
import json
from pathlib import Path
import sys

import torch


def exportar(destino, resultado, seleccion=None):
    datos = {
        "esquema": "DI105-S13/1",
        "entorno": {"python": sys.version.split()[0], "torch": str(torch.__version__)},
        "resultado": resultado, "seleccion_visual": seleccion,
        "convencion_mascara": "null representa -infinito (posición bloqueada)",
    }
    Path(destino).write_text(json.dumps(datos, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                             encoding="utf-8")
