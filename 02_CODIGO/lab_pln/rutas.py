"""Una única raíz relativa tanto en los ZIP como en el repositorio."""
from functools import cache
import hashlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CORPUS = RAIZ / "03_DATOS" / "corpus_texto.json"
PESOS_S12 = RAIZ / "06_RESULTADOS" / "texto_s12"
GPT = RAIZ / "06_RESULTADOS" / "mini_gpt.pt"


@cache
def huella(ruta):
    if not ruta.is_file():
        raise FileNotFoundError(f"Falta el recurso local {ruta.name}. Comprueba que descargaste el repositorio completo.")
    return hashlib.sha256(ruta.read_bytes()).hexdigest()
