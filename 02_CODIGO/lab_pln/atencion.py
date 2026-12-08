"""Atención por producto escalado con una traza del mismo cálculo."""
from dataclasses import dataclass
from math import sqrt

import torch


@dataclass
class Traza:
    q: torch.Tensor
    k: torch.Tensor
    v: torch.Tensor
    s: torch.Tensor
    permitida: torch.Tensor
    a: torch.Tensor
    z: torch.Tensor


def mascara_claves(n, *, causal, validas=None, device=None):
    """True permite una clave. Se enmascaran columnas, no filas de padding."""
    permitida = torch.ones((n, n), dtype=torch.bool, device=device)
    if causal:
        permitida = permitida.tril()
    if validas is not None:
        if validas.dtype != torch.bool or validas.ndim != 2 or validas.shape[1] != n:
            raise ValueError("Claves válidas debe ser una máscara booleana (lote, pasos).")
        permitida = permitida & validas[:, None, None, :]
    return permitida


def producto_escalado(q, k, v, permitida):
    """Últimos ejes: Q (...,nq,dk), K (...,nk,dk), V (...,nk,dv)."""
    s = (q @ k.transpose(-2, -1)) / sqrt(q.shape[-1])
    permitida = torch.broadcast_to(permitida, s.shape)
    if not bool(permitida.any(dim=-1).all()):
        raise ValueError("Cada consulta debe tener al menos una clave válida.")
    a = s.masked_fill(~permitida, -torch.inf).softmax(dim=-1)
    return Traza(q, k, v, s, permitida, a, a @ v)


TOKENS = ["la", "célula", "recibe"]


@torch.inference_mode()
def ejemplo_numerico(causal=False):
    x = torch.tensor([[1., 0.], [0., 1.], [1., 1.]], dtype=torch.float64)
    wq = torch.eye(2, dtype=x.dtype)
    wk = x.new_tensor([[1., 1.], [0., 1.]])
    wv = x.new_tensor([[1., 2.], [3., 0.]])
    q, k, v = x @ wq, x @ wk, x @ wv
    traza = producto_escalado(q, k, v, mascara_claves(len(x), causal=causal))
    validar(traza)
    return x, (wq, wk, wv), traza


def validar(traza):
    a = traza.a
    if not torch.isfinite(a).all() or not torch.isfinite(traza.z).all():
        raise ValueError("La atención contiene valores no finitos.")
    if (a[~traza.permitida] != 0).any():
        raise ValueError("Una clave bloqueada recibió peso distinto de cero.")
    torch.testing.assert_close(a.sum(-1), torch.ones_like(a[..., 0]), atol=2e-6, rtol=0)


def cabeza_publicable(traza, lote=None, cabeza=None):
    def convertir(tensor):
        if lote is not None:
            tensor = tensor[lote, cabeza]
        return tensor.tolist()
    p = convertir(traza.permitida)
    return {
        "Q": convertir(traza.q), "K": convertir(traza.k), "V": convertir(traza.v),
        "S": convertir(traza.s), "A": convertir(traza.a), "Z": convertir(traza.z),
        "permitida": p, "M": [[0 if ok else None for ok in fila] for fila in p],
    }
