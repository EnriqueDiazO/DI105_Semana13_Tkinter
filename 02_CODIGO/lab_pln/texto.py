"""Reglas S12: normalizar a NFC, conservar tildes y extraer letras."""
from dataclasses import dataclass, asdict
import re
import unicodedata

MAX_CARACTERES = 10_000


def tokenizar(texto):
    if len(texto) > MAX_CARACTERES:
        raise ValueError(f"El límite de entrada es {MAX_CARACTERES:,} caracteres.")
    tokens = re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", texto).lower())
    if not tokens:
        raise ValueError("Escribe al menos una palabra. Los números y signos se descartan.")
    return tokens


@dataclass
class Entrada:
    tokens: list[str]
    ids: list[int]
    posiciones: list[int]
    desconocidos: list[str]
    descartados: int
    recorte: str

    def datos(self):
        return asdict(self)


def codificar(texto, vocabulario, maximo, recorte="derecha", inicio=False):
    palabras = tokenizar(texto)
    if inicio:
        palabras.insert(0, "<BOS>")
    descartados = max(0, len(palabras) - maximo)
    tokens = palabras[-maximo:] if recorte == "izquierda" else palabras[:maximo]
    ids = [vocabulario.get(t, vocabulario["<UNK>"]) for t in tokens]
    raros = [t for t in tokens if t not in vocabulario]
    return Entrada(tokens, ids, list(range(len(ids))), raros, descartados, recorte)
