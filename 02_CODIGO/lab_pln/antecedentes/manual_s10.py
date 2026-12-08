"""Cálculos recurrentes explícitos usados en notas, scripts y notebooks."""

from __future__ import annotations

import math

import torch
from torch import Tensor

SCALAR_X = (1.0, 0.5, -0.5)
SCALAR_H0 = 0.0
SCALAR_W_XH = 0.8
SCALAR_W_HH = 0.5
SCALAR_B = 0.1


def scalar_rnn_trace() -> list[dict[str, float | int]]:
    """Calcula el ejemplo escalar canónico sin depender de PyTorch."""
    hidden = SCALAR_H0
    trace: list[dict[str, float | int]] = []
    for timestep, current in enumerate(SCALAR_X, start=1):
        preactivation = SCALAR_W_XH * current + SCALAR_W_HH * hidden + SCALAR_B
        hidden = math.tanh(preactivation)
        trace.append(
            {
                "t": timestep,
                "x": current,
                "preactivation": preactivation,
                "h": hidden,
            }
        )
    return trace


def manual_rnn_sequence(
    x: Tensor,
    w_xh: Tensor,
    w_hh: Tensor,
    b: Tensor,
    h0: Tensor | None = None,
) -> Tensor:
    """Procesa ``x`` con la ecuación de una RNN tanh explícita.

    Args:
        x: tensor ``(batch, pasos, características)``.
        w_xh: matriz ``(hidden_size, input_size)``.
        w_hh: matriz ``(hidden_size, hidden_size)``.
        b: sesgo ``(hidden_size,)``.
        h0: estado inicial opcional ``(batch, hidden_size)``.

    Returns:
        Estados de todos los pasos, forma ``(batch, pasos, hidden_size)``.
    """
    if x.ndim != 3:
        raise ValueError("x debe tener forma (batch, pasos, características)")
    batch, _, input_size = x.shape
    hidden_size = w_xh.shape[0]
    if tuple(w_xh.shape) != (hidden_size, input_size):
        raise ValueError("w_xh no embona con las características de x")
    if tuple(w_hh.shape) != (hidden_size, hidden_size):
        raise ValueError("w_hh debe ser cuadrada con lado hidden_size")
    if tuple(b.shape) != (hidden_size,):
        raise ValueError("b debe tener forma (hidden_size,)")
    if h0 is None:
        hidden = x.new_zeros((batch, hidden_size))
    else:
        if tuple(h0.shape) != (batch, hidden_size):
            raise ValueError("h0 no embona con batch y hidden_size")
        hidden = h0
    states = []
    for timestep in range(x.shape[1]):
        hidden = torch.tanh(x[:, timestep, :] @ w_xh.T + hidden @ w_hh.T + b)
        states.append(hidden)
    return torch.stack(states, dim=1)
