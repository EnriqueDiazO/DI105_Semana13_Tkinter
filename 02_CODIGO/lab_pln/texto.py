"""Reglas S12: normalizar a NFC, conservar tildes y extraer letras."""
from dataclasses import dataclass, asdict
import re
import unicodedata

MAX_CARACTERES = 10_000


RECORTES = ("derecha", "izquierda")


def tokenizar(texto):
    if not isinstance(texto, str):
        raise ValueError("La entrada debe ser texto.")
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
    if isinstance(maximo, bool) or not isinstance(maximo, int) or maximo < 1:
        raise ValueError("La longitud máxima debe ser un entero positivo.")
    if recorte not in RECORTES:
        raise ValueError("El recorte debe ser «derecha» o «izquierda».")
    if "<UNK>" not in vocabulario:
        raise ValueError("El vocabulario no tiene el token <UNK>.")
    palabras = tokenizar(texto)
    if inicio:
        palabras.insert(0, "<BOS>")
    descartados = max(0, len(palabras) - maximo)
    tokens = palabras[-maximo:] if recorte == "izquierda" else palabras[:maximo]
    ids = [vocabulario.get(t, vocabulario["<UNK>"]) for t in tokens]
    raros = [t for t in tokens if t not in vocabulario]
    return Entrada(tokens, ids, list(range(len(ids))), raros, descartados, recorte)
