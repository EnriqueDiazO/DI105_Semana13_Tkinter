"""Transformer decoder-only de CPU, con atención accesible en el propio forward."""
from dataclasses import dataclass

import torch
from torch import nn

from .atencion import mascara_claves, producto_escalado


@dataclass(frozen=True)
class Config:
    vocabulario: int
    contexto: int = 18
    d_model: int = 24
    cabezas: int = 3
    capas: int = 2
    d_ff: int = 48


class Bloque(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.h = c.cabezas
        self.d = c.d_model // c.cabezas
        self.norm1 = nn.LayerNorm(c.d_model)
        self.qkv = nn.Linear(c.d_model, 3 * c.d_model)
        self.mezclar = nn.Linear(c.d_model, c.d_model)
        self.norm2 = nn.LayerNorm(c.d_model)
        self.ffn = nn.Sequential(nn.Linear(c.d_model, c.d_ff), nn.GELU(),
                                 nn.Linear(c.d_ff, c.d_model))

    def forward(self, x, permitida):
        n, t, ancho = x.shape
        q, k, v = self.qkv(self.norm1(x)).reshape(n, t, 3, self.h, self.d).permute(2, 0, 3, 1, 4)
        traza = producto_escalado(q, k, v, permitida)
        mezcla = traza.z.transpose(1, 2).reshape(n, t, ancho)
        x = x + self.mezclar(mezcla)
        x = x + self.ffn(self.norm2(x))
        return x, traza


class MiniGPT(nn.Module):
    def __init__(self, c):
        super().__init__()
        if c.d_model % c.cabezas:
            raise ValueError("d_model debe ser divisible entre el número de cabezas.")
        self.c = c
        self.embedding = nn.Embedding(c.vocabulario, c.d_model, padding_idx=0)
        self.posiciones = nn.Embedding(c.contexto, c.d_model)
        self.bloques = nn.ModuleList(Bloque(c) for _ in range(c.capas))
        self.norm = nn.LayerNorm(c.d_model)
        self.salida = nn.Linear(c.d_model, c.vocabulario)

    def forward(self, ids, inspeccionar=False):
        _n, t = ids.shape
        if t == 0 or t > self.c.contexto:
            raise ValueError("Longitud fuera del contexto configurado.")
        pos = torch.arange(t, device=ids.device)
        validas = ids != 0
        if not bool(validas[:, 0].all()):
            raise ValueError("Cada ejemplo debe empezar con un token real, no con relleno.")
        permitida = mascara_claves(t, causal=True, validas=validas, device=ids.device)
        e, p = self.embedding(ids), self.posiciones(pos)
        x = e + p
        trazas = []
        for bloque in self.bloques:
            x, traza = bloque(x, permitida)
            if inspeccionar:
                trazas.append(traza)
        logits = self.salida(self.norm(x))
        return logits, trazas, (e, p) if inspeccionar else None
