"""Adaptadores para los pesos entregados en S12. No importan entrenamiento."""
from functools import lru_cache
import torch
from torch import nn
from torch.nn import functional as F

from .rutas import PESOS_S12, RAIZ, huella
from .texto import codificar, tokenizar
from . import validacion

TIPOS = {"RNN": nn.RNN, "LSTM": nn.LSTM, "GRU": nn.GRU}
MODOS = ("conjunta", "local_congelada", "local_afinada")
CLASIFICADORES = tuple(f"{tipo} · {modo}" for tipo in TIPOS for modo in MODOS)
TABLAS = {"CBOW": "cbow.pt", "Skip-gram": "skip_gram.pt"}
S12 = "Semana12/fuente/02_CODIGO/"


class ClasificadorTexto(nn.Module):
    """Mismos nombres, dimensiones y operación que predecir_texto.py de S12."""

    def __init__(self, datos):
        super().__init__()
        d, h = datos["dimension"], datos["ocultas"]
        self.embedding = nn.Embedding(len(datos["vocabulario"]), d, padding_idx=0)
        self.recurrente = TIPOS[datos["tipo"]](d, h, batch_first=True)
        self.cabeza = nn.Linear(h, 2)

    def forward(self, ids):
        vectores = self.embedding(ids)
        secuencia, _ = self.recurrente(vectores)
        return self.cabeza(secuencia[:, -1, :]), vectores


def _meta(ruta, nombre, lugar):
    return {
        "modelo": nombre,
        "estado": "Modelo entrenado",
        "dispositivo": "CPU",
        "semilla_entrenamiento": 202612,
        "checkpoint": ruta.relative_to(RAIZ).as_posix(),
        "sha256": huella(ruta),
        "procedencia": lugar,
    }


@lru_cache(maxsize=12)
def _cargar(ruta):
    huella(ruta)
    datos = validacion.cargar_pesos(ruta)
    if ruta.name.startswith("clasificador_"):
        validacion.clasificador(datos, ruta.name)
    else:
        validacion.tabla(datos, ruta.name)
    return datos


@lru_cache(maxsize=9)
def _clasificador(ruta):
    datos = _cargar(ruta)
    red = ClasificadorTexto(datos)
    validacion.cargar_estado(red, datos["pesos"], ruta.name)
    return red.eval(), datos


@torch.inference_mode()
def clasificar(texto, modelo):
    if modelo not in CLASIFICADORES:
        raise ValueError("Elige uno de los nueve clasificadores de la Semana 12.")
    tipo, modo = modelo.split(" · ")
    ruta = PESOS_S12 / f"clasificador_{tipo}_{modo}.pt"
    red, datos = _clasificador(ruta)
    entrada = codificar(texto, datos["vocabulario"], datos["max_T"])
    logits, vectores = red(torch.tensor([entrada.ids]))
    p = logits.softmax(-1)[0]
    return {
        "meta": _meta(ruta, modelo, S12 + "predecir_texto.py: predecir"),
        "tarea": "Clasificación temática",
        "texto": texto,
        "representacion": entrada.datos() | {
            "embedding": vectores[0].tolist(), "d": datos["dimension"],
            "vocabulario": len(datos["vocabulario"]), "tipo_posicion": "Orden recurrente",
        },
        "clase": datos["clases"][int(p.argmax())],
        "salida": [
            {"token": c, "logit": float(logits[0, i]), "valor": float(p[i])}
            for i, c in enumerate(datos["clases"])
        ],
        "unidad": "Masa softmax entre las dos clases; no es certeza ni probabilidad de acierto.",
        "limite": "Clasificación forzada entre biología y astronomía. No hay atención en esta red.",
    }


@torch.inference_mode()
def word2vec(texto, modelo, tarea):
    if modelo not in TABLAS:
        raise ValueError("Elige CBOW o Skip-gram.")
    if tarea not in {"Similitud léxica", "Predicción Word2Vec"}:
        raise ValueError("Elige una tarea de Word2Vec.")
    palabras = tokenizar(texto)
    permitido = (1, 2) if tarea == "Similitud léxica" else ((2,) if modelo == "CBOW" else (1,))
    if len(palabras) not in permitido:
        requeridas = "una o dos palabras" if len(permitido) == 2 else f"{permitido[0]} palabra(s)"
        raise ValueError(f"Esta consulta requiere {requeridas}.")
    ruta = PESOS_S12 / TABLAS[modelo]
    datos = _cargar(ruta)
    vocab = datos["vocabulario"]
    entrada = codificar(texto, vocab, max(permitido))
    if entrada.desconocidos:
        raise ValueError("Sin vector aprendido para: " + ", ".join(entrada.desconocidos))
    e, u = datos["E"], datos["U"]
    vectores = e[entrada.ids]
    candidatos = [(t, i) for t, i in vocab.items() if i >= 2]
    if tarea == "Similitud léxica":
        unidad = "Coseno entre filas de E; de −1 a 1. No es una probabilidad."
        limite = "Vecindad de palabras en el corpus diminuto, no búsqueda semántica de frases."
        if len(palabras) == 2:
            coseno = F.cosine_similarity(vectores[0], vectores[1], dim=0)
            salida = [{"token": " ↔ ".join(palabras), "valor": float(coseno)}]
        else:
            scores = F.cosine_similarity(e, vectores[0].unsqueeze(0), dim=-1)
            salida = _ranking([(t, i) for t, i in candidatos if t != palabras[0]], scores)
    else:
        p = (u @ vectores.mean(0)).softmax(-1)
        salida = _ranking(candidatos, p)
        unidad = "Masa softmax sobre todo el vocabulario; se muestran sólo palabras (top 5)."
        limite = ("Predice la palabra central a partir de dos vecinos." if modelo == "CBOW" else
                  "Predice un vecino sin distinguir izquierda de derecha; no genera frases.")
    return {
        "meta": _meta(ruta, modelo, S12 + "embeddings_texto.py"),
        "tarea": tarea, "texto": texto, "salida": salida, "unidad": unidad, "limite": limite,
        "representacion": entrada.datos() | {
            "embedding": vectores.tolist(), "d": datos["dimension"],
            "vocabulario": len(vocab), "tipo_posicion": "Sin vector posicional",
        },
    }


def _ranking(candidatos, scores):
    pares = sorted(((float(scores[i]), t) for t, i in candidatos), key=lambda p: (-p[0], p[1]))
    return [{"token": t, "valor": valor} for valor, t in pares[:5]]
