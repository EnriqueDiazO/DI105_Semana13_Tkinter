"""Comprobaciones de los datos y pesos locales antes de usarlos.

Si un archivo falta, está incompleto o no tiene la forma esperada, el mensaje
dice cuál es y qué hacer, en lugar de un KeyError o un error de forma de PyTorch
en medio de la inferencia.
"""
import pickle
import zipfile

import torch

TIPOS_RECURRENTES = ("RNN", "LSTM", "GRU")
PARTICIONES = ("train", "val", "test")


def _error(nombre, motivo):
    return ValueError(f"{nombre}: {motivo}. Vuelve a descargar el repositorio completo.")


def cargar_pesos(ruta):
    """torch.load seguro (sólo tensores y tipos básicos) con mensajes comprensibles."""
    if not ruta.is_file():
        raise FileNotFoundError(f"Falta el recurso local {ruta.name}. "
                                "Comprueba que descargaste el repositorio completo.")
    with open(ruta, "rb") as f:
        inicio = f.read(64)
    if inicio.startswith(b"version https://git-lfs"):
        raise _error(ruta.name, "es un puntero de Git LFS, no el archivo de pesos "
                                "(ejecuta «git lfs pull»)")
    try:
        return torch.load(ruta, map_location="cpu", weights_only=True)
    except (RuntimeError, EOFError, pickle.UnpicklingError, zipfile.BadZipFile) as e:
        raise _error(ruta.name, "el archivo de pesos está dañado o incompleto") from e


def _claves(datos, requeridas, nombre):
    if not isinstance(datos, dict):
        raise _error(nombre, "el contenido no es un diccionario de pesos")
    faltan = [k for k in requeridas if k not in datos]
    if faltan:
        raise _error(nombre, "faltan los campos " + ", ".join(faltan))


def _entero_positivo(valor, campo, nombre):
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
        raise _error(nombre, f"«{campo}» debe ser un entero positivo")


def vocabulario(vocab, nombre, especiales=("<PAD>", "<UNK>")):
    """IDs únicos y contiguos desde 0, con <PAD> = 0 (padding_idx e ignore_index)."""
    if not isinstance(vocab, dict) or not vocab:
        raise _error(nombre, "el vocabulario está vacío o no es un diccionario")
    if not all(isinstance(t, str) and t for t in vocab):
        raise _error(nombre, "el vocabulario contiene tokens que no son texto")
    ids = sorted(vocab.values())
    if not all(isinstance(i, int) for i in ids) or ids != list(range(len(ids))):
        raise _error(nombre, "los IDs del vocabulario deben ser únicos y contiguos desde 0")
    faltan = [t for t in especiales if t not in vocab]
    if faltan:
        raise _error(nombre, "faltan los tokens especiales " + ", ".join(faltan))
    if vocab.get("<PAD>") != 0:
        raise _error(nombre, "<PAD> debe tener el ID 0")


def clasificador(datos, nombre):
    _claves(datos, ("pesos", "vocabulario", "tipo", "dimension", "ocultas", "max_T", "clases"), nombre)
    if datos["tipo"] not in TIPOS_RECURRENTES:
        raise _error(nombre, f"tipo de red desconocido «{datos['tipo']}»")
    for campo in ("dimension", "ocultas", "max_T"):
        _entero_positivo(datos[campo], campo, nombre)
    clases = datos["clases"]
    if not isinstance(clases, (list, tuple)) or len(clases) != 2 or not all(isinstance(c, str) for c in clases):
        raise _error(nombre, "se esperaban dos clases con nombre")
    vocabulario(datos["vocabulario"], nombre)


def tabla(datos, nombre):
    _claves(datos, ("E", "U", "vocabulario", "dimension"), nombre)
    vocabulario(datos["vocabulario"], nombre)
    _entero_positivo(datos["dimension"], "dimension", nombre)
    forma = (len(datos["vocabulario"]), datos["dimension"])
    for campo in ("E", "U"):
        t = datos[campo]
        if not isinstance(t, torch.Tensor) or tuple(t.shape) != forma:
            raise _error(nombre, f"la tabla {campo} debe tener forma {forma}")
        if not torch.isfinite(t).all():
            raise _error(nombre, f"la tabla {campo} contiene NaN o infinitos")


def gpt(obj, nombre):
    _claves(obj, ("pesos", "vocabulario", "config", "semilla", "revision"), nombre)
    vocabulario(obj["vocabulario"], nombre, ("<PAD>", "<UNK>", "<BOS>", "<EOS>"))
    c = obj["config"]
    _claves(c, ("vocabulario", "contexto", "d_model", "cabezas", "capas", "d_ff"), nombre)
    for campo, valor in c.items():
        _entero_positivo(valor, f"config.{campo}", nombre)
    if c["vocabulario"] != len(obj["vocabulario"]):
        raise _error(nombre, "config.vocabulario no coincide con el tamaño del vocabulario")
    if c["d_model"] % c["cabezas"]:
        raise _error(nombre, "d_model debe ser múltiplo del número de cabezas")


def corpus(datos, nombre="corpus_texto.json"):
    """Particiones train/val/test con frases {"texto": str, "clase": 0 | 1}."""
    if not isinstance(datos, dict):
        raise _error(nombre, "el corpus debe ser un objeto con particiones")
    _claves(datos, PARTICIONES, nombre)
    for particion in PARTICIONES:
        frases = datos[particion]
        if not isinstance(frases, list) or not frases:
            raise _error(nombre, f"la partición «{particion}» está vacía")
        for i, f in enumerate(frases):
            if (not isinstance(f, dict) or not isinstance(f.get("texto"), str) or not f["texto"].strip()
                    or f.get("clase") not in (0, 1)):
                raise _error(nombre, f"la frase {i} de «{particion}» debe tener texto y clase 0 o 1")
