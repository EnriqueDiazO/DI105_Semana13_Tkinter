"""API compartida por Tkinter, notebooks y demostraciones."""
from functools import cache
from threading import Event

import torch

from .atencion import TOKENS, cabeza_publicable, ejemplo_numerico, validar
from .demo_original_s13 import MiniTransformer
from .historico import CLASIFICADORES, TABLAS, clasificar, word2vec
from .rutas import GPT, RAIZ, huella
from .texto import codificar
from .transformer import Config, MiniGPT
from . import validacion

GPT_ENTRENADO = "MiniGPT · entrenado"
GPT_ALEATORIO = "MiniGPT · sin entrenar"
MODELOS = {
    "Clasificación temática": CLASIFICADORES,
    "Similitud léxica": tuple(TABLAS),
    "Predicción Word2Vec": tuple(TABLAS),
    "Siguiente token y generación": (GPT_ENTRENADO, GPT_ALEATORIO),
}
EJEMPLOS = {
    "Clasificación temática": "el telescopio observa la órbita",
    "Similitud léxica": "célula estrella",
    "Predicción Word2Vec": {"CBOW": "la recibe", "Skip-gram": "célula"},
    "Siguiente token y generación": "la célula",
}


class Cancelado(Exception):
    """La tarea no debe publicar ningún resultado."""


def _comprobar(evento):
    if evento is not None and evento.is_set():
        raise Cancelado()


def ejecutar(tarea, texto, modelo, pasos=6, cancelar: Event | None = None, progreso=None):
    if not isinstance(texto, str):
        raise ValueError("La entrada debe ser texto.")
    if tarea not in MODELOS or modelo not in MODELOS[tarea]:
        raise ValueError("Modelo o tarea no disponible.")
    _comprobar(cancelar)
    if progreso:
        progreso("Cargando recursos locales…")
    if tarea == "Clasificación temática":
        resultado = clasificar(texto, modelo)
    elif tarea == "Siguiente token y generación":
        resultado = generar(texto, modelo, pasos, cancelar, progreso)
    else:
        resultado = word2vec(texto, modelo, tarea)
    _comprobar(cancelar)
    return resultado


def didactica(causal=False):
    x, (wq, wk, wv), t = ejemplo_numerico(causal)
    return {
        "meta": {"modelo": "Tres tokens / una cabeza", "estado": "Ejemplo numérico didáctico",
                 "dispositivo": "CPU", "procedencia": "Semana13 · atencion.py: ejemplo_numerico",
                 "mascara": "Causal" if causal else "Sin máscara"},
        "tokens": TOKENS, "X": x.tolist(), "W_Q": wq.tolist(),
        "W_K": wk.tolist(), "W_V": wv.tolist(),
        "capas": [[cabeza_publicable(t)]],
    }


@torch.inference_mode()
def demo_original():
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(7)
        red = MiniTransformer().eval()
    ids = torch.arange(15).reshape(3, 5) % 12
    tokens = red.embedding(ids)
    bloque = red.block
    valores, pesos = bloque.attention(tokens, tokens, tokens, need_weights=True,
                                     average_attn_weights=False)
    esperado = red(ids)
    logits = red.classifier(bloque.norm(tokens + valores).mean(1))
    torch.testing.assert_close(logits, esperado, atol=1e-6, rtol=1e-5)
    torch.testing.assert_close(pesos.sum(-1), torch.ones_like(pesos[..., 0]))
    assert torch.isfinite(pesos).all()
    cabezas = [{"A": p.tolist(), "permitida": torch.ones_like(p, dtype=torch.bool).tolist()}
               for p in pesos[0]]
    return {"meta": {"modelo": "Prototipo S13 · MiniTransformer", "estado": "Modelo sin entrenar",
                     "dispositivo": "CPU", "mascara": "Sin máscara", "semilla": 7,
                     "procedencia": "Semana13/proyecto_atencion_transformers/src/models.py"},
            "tokens": [f"id {i}" for i in ids[0].tolist()], "capas": [cabezas],
            "forma_logits": list(logits.shape)}


@cache
def _gpt(entrenado):
    huella(GPT)
    obj = validacion.cargar_pesos(GPT)
    validacion.gpt(obj, GPT.name)
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(obj["semilla"])
        red = MiniGPT(Config(**obj["config"]))
    if entrenado:
        validacion.cargar_estado(red, obj["pesos"], GPT.name)
    return red.eval(), obj


@torch.inference_mode()
def generar(texto, modelo, pasos, cancelar=None, progreso=None):
    if isinstance(pasos, bool) or not isinstance(pasos, int) or not 1 <= pasos <= 12:
        raise ValueError("Pide entre 1 y 12 tokens nuevos.")
    if modelo not in (GPT_ENTRENADO, GPT_ALEATORIO):
        raise ValueError("MiniGPT: modelo no disponible.")
    entrenado = modelo == GPT_ENTRENADO
    red, obj = _gpt(entrenado)
    vocab = obj["vocabulario"]
    inverso = {i: t for t, i in vocab.items()}
    entrada = codificar(texto, vocab, red.c.contexto, "izquierda", inicio=True)
    ids = list(entrada.ids)
    continuacion = []
    terminado = False
    for paso in range(pasos):
        _comprobar(cancelar)
        if progreso:
            progreso(f"Predicción autorregresiva {paso + 1}/{pasos}…")
        _comprobar(cancelar)
        contexto = ids[-red.c.contexto:]
        logits, trazas, emb = red(torch.tensor([contexto]), inspeccionar=(paso == 0))
        scores = logits[0, -1].clone()
        scores[[vocab[t] for t in ("<PAD>", "<UNK>", "<BOS>")]] = -torch.inf
        p = scores.softmax(-1)
        nuevo = int(p.argmax())
        if paso == 0:
            salida = [{"token": inverso[int(i)], "valor": float(p[i])} for i in p.topk(5).indices]
            e, pos = emb
            capas = []
            for traza in trazas:
                validar(traza)
                capas.append([cabeza_publicable(traza, 0, h) for h in range(red.c.cabezas)])
            representacion = entrada.datos() | {
                "embedding": e[0].tolist(), "posicional": pos.tolist(),
                "entrada_bloque": (e[0] + pos).tolist(), "d": red.c.d_model,
                "vocabulario": len(vocab), "tipo_posicion": "Vector posicional aprendido",
            }
        if nuevo == vocab["<EOS>"]:
            terminado = True
            break
        ids.append(nuevo)
        continuacion.append(inverso[nuevo])
    return {
        "meta": {
            "modelo": modelo, "estado": "Modelo entrenado" if entrenado else "Modelo sin entrenar",
            "dispositivo": "CPU", "semilla": obj["semilla"], "revision": obj["revision"],
            "checkpoint": GPT.relative_to(RAIZ).as_posix() if entrenado else None,
            "sha256": huella(GPT) if entrenado else None, "config": obj["config"],
            "procedencia": "Semana13 · transformer.py: MiniGPT.forward",
            "mascara": "Causal fija, claves PAD excluidas",
            "decodificacion": "argmax; candidatos sin PAD, UNK ni BOS",
            "max_nuevos": pasos,
        },
        "tarea": "Siguiente token y generación", "texto": texto,
        "representacion": representacion, "salida": salida, "generados": continuacion, "eos": terminado,
        "unidad": "Masa softmax condicional sobre candidatos del primer paso (incluye fin).",
        "limite": "Corpus local diminuto. No es un asistente ni una medida de comprensión.",
        "atencion": {"tokens": entrada.tokens, "capas": capas,
                     "alcance": "Prefijo del primer paso, antes de agregar ningún token."},
    }
