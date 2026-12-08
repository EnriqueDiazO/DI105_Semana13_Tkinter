"""Fórmulas de las notas: observaciones por filas y una salida por caso.

No importa PyTorch, no entrena ni escribe archivos al importar.
Los ejemplos se calculan en float64 para comprobar derivadas.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import numpy as np
from numpy.typing import NDArray

Array = NDArray[np.float64]
Parametros = dict[str, Array]


def cargar_caso(raiz: Path) -> tuple[Array, Array, Parametros]:
    """Lee las cuatro entradas heredadas y las etiquetas didácticas nuevas."""
    carpeta = Path(raiz) / "03_DATOS"
    tabla = np.genfromtxt(carpeta / "red_3_2_1.csv", delimiter=",",
                          names=True, dtype=None, encoding="utf-8")
    X = np.column_stack([tabla[n] for n in ("x1", "x2", "x3")]).astype(float)
    Y = np.asarray(tabla["y"], dtype=float).reshape(-1, 1)
    valores = json.loads((carpeta / "parametros_semana2.json").read_text())
    parametros = {k: np.asarray(v, dtype=float) for k, v in valores.items()}
    return X, Y, parametros


def sigmoide(z: Array) -> Array:
    """Versión estable: exp recibe un argumento no positivo."""
    z = np.asarray(z, dtype=float)
    t = np.exp(-np.abs(z))
    return np.where(z >= 0, 1 / (1 + t), t / (1 + t))


def validar_pares(pred: Array, objetivo: Array) -> None:
    """Rechaza broadcasting accidental y lotes vacíos."""
    if pred.shape != objetivo.shape or pred.ndim != 2 or pred.shape[1] != 1:
        raise ValueError("Predicción y objetivo deben tener la misma forma (B, 1).")
    if pred.shape[0] == 0:
        raise ValueError("La pérdida media no está definida para un lote vacío.")
    if not (np.isfinite(pred).all() and np.isfinite(objetivo).all()):
        raise ValueError("Los datos de la pérdida deben ser finitos.")


def mse(pred: Array, objetivo: Array) -> float:
    """L = mean((pred - objetivo)**2); no incluye 1/2."""
    validar_pares(pred, objetivo)
    return float(np.mean((pred - objetivo) ** 2))


def bce_logits(z: Array, objetivo: Array) -> float:
    """BCE media estable para etiquetas binarias y logits, no probabilidades."""
    validar_pares(z, objetivo)
    if not np.isin(objetivo, [0.0, 1.0]).all():
        raise ValueError("En este caso las etiquetas deben ser 0 o 1.")
    return float(np.mean(np.logaddexp(0, z) - objetivo * z))


def forward(X: Array, p: Parametros) -> dict[str, Array]:
    """Red de Semana 2: 3 entradas, 2 ReLU, 1 logit y su sigmoide."""
    X = np.asarray(X, dtype=float)
    formas = {"W1": (3, 2), "b1": (2,), "W2": (2, 1), "b2": (1,)}
    if X.ndim != 2 or X.shape[1] != 3 or not np.isfinite(X).all():
        raise ValueError("X debe ser finita y tener forma (B, 3).")
    if set(p) != set(formas):
        raise ValueError("Se requieren W1, b1, W2 y b2.")
    for nombre, forma in formas.items():
        if p[nombre].shape != forma or not np.isfinite(p[nombre]).all():
            raise ValueError(f"Forma o valores incorrectos en {nombre}.")
    Z1 = X @ p["W1"] + p["b1"]
    A1 = np.maximum(Z1, 0)
    Z2 = A1 @ p["W2"] + p["b2"]
    return {"Z1": Z1, "A1": A1, "Z2": Z2, "P": sigmoide(Z2)}


def retropropagacion(X: Array, Y: Array, p: Parametros) -> tuple[float, Parametros]:
    """Deriva BCE media; no modifica parámetros. ReLU usa derivada 0 en z=0."""
    c = forward(X, p)
    perdida = bce_logits(c["Z2"], Y)
    B = X.shape[0]
    D2 = (c["P"] - Y) / B
    G_W2 = c["A1"].T @ D2
    G_b2 = D2.sum(axis=0)
    D1 = (D2 @ p["W2"].T) * (c["Z1"] > 0)
    G_W1 = X.T @ D1
    G_b1 = D1.sum(axis=0)
    return perdida, {"W1": G_W1, "b1": G_b1, "W2": G_W2, "b2": G_b2}


def actualizar(p: Parametros, grad: Parametros, eta: float) -> Parametros:
    """Devuelve nuevos parámetros; todos los gradientes pertenecen al estado p."""
    if not np.isfinite(eta) or eta < 0:
        raise ValueError("eta debe ser finita y no negativa.")
    if set(p) != set(grad):
        raise ValueError("Los nombres de los parámetros y gradientes deben coincidir.")
    for k in p:
        if p[k].shape != grad[k].shape or not np.isfinite(grad[k]).all():
            raise ValueError(f"Gradiente incompatible en {k}.")
    return {k: p[k] - eta * grad[k] for k in p}


def diferencias_centrales(funcion: Callable[[Parametros], float],
                          p: Parametros, h: float = 1e-6) -> Parametros:
    """Dos evaluaciones por parámetro; sólo para comprobar modelos pequeños."""
    if not np.isfinite(h) or h <= 0:
        raise ValueError("h debe ser positivo y finito.")
    grad = {k: np.zeros_like(v, dtype=float) for k, v in p.items()}
    for nombre, valores in p.items():
        for indice in np.ndindex(valores.shape):
            mas = {k: v.copy() for k, v in p.items()}
            menos = {k: v.copy() for k, v in p.items()}
            mas[nombre][indice] += h
            menos[nombre][indice] -= h
            grad[nombre][indice] = (funcion(mas) - funcion(menos)) / (2 * h)
    return grad


def gradientes_recta(X: Array, Y: Array, w: float, b: float) -> tuple[float, float, float]:
    """MSE de una salida: grad_w = 2 mean(e*x), grad_b = 2 mean(e)."""
    pred = X * w + b
    perdida = mse(pred, Y)
    e = pred - Y
    return perdida, float(2 * np.mean(e * X)), float(2 * np.mean(e))


def entrenar_recta(X: Array, Y: Array, *, lote: int = 4, epocas: int = 20,
                   eta: float = 0.05, semilla: int = 7) -> tuple[Array, list[dict]]:
    """GD o recorrido barajado por minilotes. Registra MSE global tras cada paso.

    Misma inicialización w=1, b=0. El último lote usa su tamaño efectivo.
    No representa una evaluación de generalización.
    """
    validar_pares(X, Y)
    if isinstance(lote, bool) or not isinstance(lote, int) or not 1 <= lote <= len(X):
        raise ValueError("lote debe ser un entero entre 1 y n.")
    if isinstance(epocas, bool) or not isinstance(epocas, int) or epocas < 0:
        raise ValueError("epocas debe ser un entero no negativo.")
    if not np.isfinite(eta) or eta < 0:
        raise ValueError("eta debe ser finita y no negativa.")
    rng = np.random.default_rng(semilla)
    w, b, paso = 1.0, 0.0, 0
    historia = [dict(paso=0, epoca=0, lote_efectivo=0, w=w, b=b,
                     mse_global=mse(X * w + b, Y), indices="inicio")]
    for epoca in range(1, epocas + 1):
        orden = np.arange(len(X)) if lote == len(X) else rng.permutation(len(X))
        for inicio in range(0, len(X), lote):
            idx = orden[inicio:inicio + lote]
            _, gw, gb = gradientes_recta(X[idx], Y[idx], w, b)
            w, b = w - eta * gw, b - eta * gb
            if not np.isfinite([w, b]).all():
                raise FloatingPointError("Parámetros no finitos: revise eta y escalas.")
            paso += 1
            historia.append(dict(paso=paso, epoca=epoca, lote_efectivo=len(idx),
                                 w=w, b=b, mse_global=mse(X * w + b, Y),
                                 indices=";".join(str(i) for i in idx)))
    return np.array([w, b]), historia
