"""Cálculos compartidos de la Guía, notebooks y laboratorio (float64, CPU).

Los parámetros aquí son didácticos. El checkpoint se inspecciona en traza_guia.
No se altera el modelo ni se entrena en este módulo.
"""
from math import sqrt

import torch
import torch.nn.functional as F

from .atencion import TOKENS, ejemplo_numerico, mascara_claves, producto_escalado, validar


def matriz(valor):
    try:
        m = torch.as_tensor(valor, dtype=torch.float64, device="cpu")
    except (ValueError, TypeError, OverflowError, RuntimeError) as exc:
        raise ValueError("Se necesita una matriz rectangular de números.") from exc
    if m.ndim != 2 or min(m.shape) == 0 or not torch.isfinite(m).all():
        raise ValueError("La matriz debe tener dos ejes, sin filas vacías, NaN ni infinitos.")
    return m


def capas_atencion(q, k, v, permitidas, *, escalada=True):
    """Nivel de inspección sobre producto_escalado. True designa una clave válida."""
    q, k, v = map(matriz, (q, k, v))
    if q.shape[1] != k.shape[1] or k.shape[0] != v.shape[0]:
        raise ValueError("Q y K necesitan el mismo ancho, y K y V el mismo número de filas.")
    permiso = torch.as_tensor(permitidas, dtype=torch.bool)
    if permiso.shape != (q.shape[0], k.shape[0]):
        raise ValueError("La máscara debe tener una fila por consulta y una columna por clave.")
    bruto = q @ k.T
    if not torch.isfinite(bruto).all():
        raise ValueError("El producto interno desborda. Usa entradas de menor magnitud.")
    factor = sqrt(q.shape[1]) if escalada else 1.0
    # Para el contraste sin escalado se cancela analíticamente el factor del núcleo.
    tr = producto_escalado(q if escalada else q * sqrt(q.shape[1]), k, v, permiso)
    validar(tr)
    suma = tr.s.masked_fill(~permiso, -torch.inf)
    maximo = suma.amax(dim=-1, keepdim=True)
    exp = (suma - maximo).exp()
    den = exp.sum(-1, keepdim=True)
    return {"Q": q, "K": k, "V": v, "P": bruto, "S": tr.s, "permitida": permiso,
            "M": torch.zeros_like(bruto).masked_fill(~permiso, -torch.inf),
            "L": suma, "max": maximo, "E": exp, "D": den, "A": tr.a, "Z": tr.z,
            "escala": factor}


def self_attention(x, wq, wk, wv, *, causal=False, validas=None, escalada=True):
    x, wq, wk, wv = map(matriz, (x, wq, wk, wv))
    n, d = x.shape
    if any(w.shape[0] != d for w in (wq, wk, wv)):
        raise ValueError(f"Cada W necesita {d} filas para multiplicarse por X.")
    if wq.shape[1] != wk.shape[1]:
        raise ValueError("W_Q y W_K deben producir el mismo número de columnas.")
    permiso = mascara_claves(n, causal=causal)
    if validas is not None:
        v = torch.as_tensor(validas, dtype=torch.bool)
        if v.shape != (n,):
            raise ValueError("Selecciona una marca de validez por clave.")
        permiso = permiso & v
    return {"X": x, "W_Q": wq, "W_K": wk, "W_V": wv,
            **capas_atencion(x @ wq, x @ wk, x @ wv, permiso, escalada=escalada)}


def historica(*, causal=False, escalada=True):
    x, ws, _ = ejemplo_numerico()
    return self_attention(x, *ws, causal=causal, escalada=escalada)


def cuatro_mascaras():
    base = historica()
    x = torch.cat((base["X"], torch.zeros((1, 2), dtype=torch.float64)))
    ws = tuple(base[k] for k in ("W_Q", "W_K", "W_V"))
    validas = [True, True, True, False]
    return {
        "Libre": self_attention(x, *ws),
        "Causal": self_attention(x, *ws, causal=True),
        "Padding": self_attention(x, *ws, validas=validas),
        "Causal + padding": self_attention(x, *ws, causal=True, validas=validas),
    }


def proyecciones_distintas():
    return self_attention(historica()["X"], [[1, 1], [1, 0]],
                          [[0, 1], [1, 1]], [[1, 0, 1], [0, 2, 1]])


def dos_cabezas():
    x = [[1, 0, 1, 0], [0, 1, 0, 1], [1, 1, 1, 0]]
    ws1 = ([[1, 0], [0, 1], [0, 0], [0, 0]],
           [[1, 1], [0, 1], [0, 0], [0, 0]],
           [[1, 2], [3, 0], [0, 0], [0, 0]])
    ws2 = ([[0, 0], [0, 0], [1, 0], [0, 1]],
           [[0, 0], [0, 0], [0, 1], [1, 1]],
           [[0, 1], [1, 0], [1, 0], [0, 1]])
    h = tuple(self_attention(x, *ws, causal=True) for ws in (ws1, ws2))
    unido = torch.cat(tuple(a["Z"] for a in h), dim=-1)
    wo = matriz([[1, 0, 1, 0], [0, 1, 0, 1], [1, 0, 0, 0], [0, 1, 0, 0]])
    return {"X": matriz(x), "cabezas": h, "C": unido, "W_O": wo, "O": unido @ wo}


def cruzada():
    d, f = matriz([[1, 0], [0, 1]]), historica()["X"]
    wq, wk, wv = map(matriz, ([[1, 1], [1, 0]], [[1, 0], [1, 1]], [[1, 2], [3, 0]]))
    tr = capas_atencion(d @ wq, f @ wk, f @ wv, torch.ones((2, 3), dtype=torch.bool))
    return {"X_d": d, "X_f": f, "W_Q": wq, "W_K": wk, "W_V": wv, **tr}


def normalizar(x, gamma=None, beta=None, eps=1e-5):
    ancho = x.shape[-1]
    g = x.new_ones(ancho) if gamma is None else x.new_tensor(gamma)
    b = x.new_zeros(ancho) if beta is None else x.new_tensor(beta)
    mu = x.mean(-1, keepdim=True)
    var = ((x - mu) ** 2).mean(-1, keepdim=True)
    sd = (var + eps).sqrt()
    u = (x - mu) / sd
    return {"entrada": x, "mu": mu, "var": var, "sd": sd, "estandar": u,
            "gamma": g, "beta": b, "eps": eps, "salida": g * u + b}


def posicion_residual():
    e, p, r = map(matriz, ([[1, 0, 2, 3]], [[0, 2, 1, 1]], [[-.5, 0, .5, 1]]))
    x = e + p
    z = x + r
    return {"E": e, "pos": p, "X": x, "R": r, "U": z, "control": normalizar(x),
            "LN": normalizar(z, [1, 2, .5, 1], [0, .1, -.2, .3])}


def bloque(emb=None, pos=None):
    """Bloque didáctico pre-LN 2×2 y cabeza para 4 IDs (0 PAD, 1 BOS, 2 la, 3 EOS)."""
    e, p = map(matriz, ([[1, 0], [0, 1]] if emb is None else emb,
                        [[0, .5], [.25, 0]] if pos is None else pos))
    if e.shape != (2, 2) or p.shape != e.shape:
        raise ValueError("En el bloque didáctico E y P deben ser de 2 × 2.")
    x = e + p
    l1 = normalizar(x)
    norm = l1["salida"]
    wq, wk, wv = map(matriz, ([[1, 0], [0, 1]], [[1, 0], [0, 1]], [[1, 0], [0, .5]]))
    bq, bk, bv = map(matriz, ([[.1, 0]], [[0, -.1]], [[0, .25]]))
    tr = capas_atencion(norm @ wq + bq, norm @ wk + bk, norm @ wv + bv,
                        mascara_claves(2, causal=True))
    wo, bo = map(matriz, ([[1, .5], [0, 1]], [[.1, -.1]]))
    rama = tr["Z"] @ wo + bo
    u = x + rama
    l2 = normalizar(u)
    w1, b1 = map(matriz, ([[1, 0], [0, 1]], [[.25, 0]]))
    w2, b2 = map(matriz, ([[.5, 1], [-1, .5]], [[0, -.2]]))
    h = l2["salida"] @ w1 + b1
    g = F.gelu(h, approximate="none")
    ff = g @ w2 + b2
    y = u + ff
    l3 = normalizar(y)
    wh, bh = map(matriz, ([[0, .5, 1, -.5], [0, -.5, .25, 1]], [[.1, .2, -.1, .2]]))
    logits = l3["salida"] @ wh + bh
    objetivos = torch.tensor([2, 3, 0])
    con_pad = torch.cat((logits, torch.zeros_like(logits[:1])))
    perdida = F.cross_entropy(con_pad, objetivos, ignore_index=0, reduction="none")
    return {"E": e, "pos": p, "X": x, "LN1": l1, "W_Q": wq, "W_K": wk, "W_V": wv,
            "b_Q": bq, "b_K": bk, "b_V": bv, "at": tr, "W_O": wo, "b_O": bo,
            "rama": rama, "U": u, "LN2": l2, "W1": w1, "b1": b1, "W2": w2,
            "b2": b2, "H": h, "G": g, "F": ff, "Y": y, "LNf": l3,
            "W_vocab": wh, "b_vocab": bh, "logits": logits, "p": logits.softmax(-1),
            "objetivos": objetivos, "logits_con_pad": con_pad, "perdida": perdida,
            "media": perdida[:2].mean()}


def pasos(tr):
    """Estos nombres, fórmulas y matrices alimentan la navegación del laboratorio."""
    def prod(clave, izq, der, formula, texto):
        return (clave, formula, ((izq, tr[izq]), (der, tr[der])), tr[clave], "producto", texto)

    return [
        prod("Q", "X", "W_Q", r"$Q = X\,W_Q$", "Cada posición prepara una consulta."),
        prod("K", "X", "W_K", r"$K = X\,W_K$", "Cada posición prepara una clave para ser comparada."),
        prod("V", "X", "W_V", r"$V = X\,W_V$", "Se proyecta el contenido que otras posiciones recibirán."),
        ("P", r"$P = Q\,K^{\top}$", (("Q", tr["Q"]), ("Kᵀ", tr["K"].T)), tr["P"], "producto",
         "Una fila de Q contra una columna de Kᵀ: consulta i y clave j."),
        ("S", r"$S = P\,/\,\sqrt{d_k}$", (("P", tr["P"]),), tr["S"], "escala",
         "El divisor depende del ancho de las claves, no del número de tokens."),
        ("A", r"$A = \mathrm{softmax}_{\mathrm{fila}}(S + M)$", (("S", tr["S"]), ("M", tr["M"])), tr["A"], "softmax",
         "La máscara excluye claves y el denominador sólo suma la fila actual."),
        prod("Z", "A", "V", r"$Z = A\,V$", "La fila reparte su masa entre valores; conserva el ancho d_v."),
    ]
