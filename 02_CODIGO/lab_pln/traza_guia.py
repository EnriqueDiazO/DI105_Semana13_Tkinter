"""Inspección sin entrenamiento de una ejecución real y sus proyecciones."""
import torch

from .inferencia import _gpt
from .rutas import GPT, huella


@torch.inference_mode()
def inspeccionar(texto="la célula"):
    from .texto import codificar

    modelo, datos = _gpt(True)
    vocab = datos["vocabulario"]
    inv = {i: t for t, i in vocab.items()}
    ent = codificar(texto, vocab, modelo.c.contexto, "izquierda", inicio=True)
    ids = torch.tensor([ent.ids])
    # Un hook por bloque conserva la misma entrada normalizada que alimenta QKV.
    norm = {}
    enganches = [b.norm1.register_forward_hook(
        lambda _m, _i, o, j=j: norm.update({j: o[0].double()})
    ) for j, b in enumerate(modelo.bloques)]
    try:
        logits, ts, (e, p) = modelo(ids, inspeccionar=True)
    finally:
        for enganche in enganches:
            enganche.remove()
    referencia = modelo(ids)[0]
    torch.testing.assert_close(logits, referencia, atol=2e-6, rtol=2e-5)
    nombres = ["<PAD>", "<UNK>", "<BOS>"]
    permitido = torch.tensor([inv[i] not in nombres for i in range(len(inv))])
    bruto = logits[0, -1].double()
    proba = bruto.masked_fill(~permitido, -torch.inf).softmax(-1)
    w = [b.qkv.weight.double() for b in modelo.bloques]
    bias = [b.qkv.bias.double() for b in modelo.bloques]
    return {"tokens": [inv[i] for i in ent.ids], "originales": ent.tokens, "ids": ent.ids,
            "logits": bruto, "p": proba, "candidatos": permitido, "vocabulario": inv,
            "trazas": ts, "entrada": (e[0] + p).double(), "emb": e[0].double(),
            "pos": p.double(), "norma": norm, "W": w, "b": bias,
            "dim": modelo.c.d_model, "config": datos["config"], "revision": datos["revision"],
            "sha256": huella(GPT), "parametros": sum(p.numel() for p in modelo.parameters())}


def reconstruir(tr, capa=0, cabeza=0, consulta=-1):
    """Reconstrucción en doble precisión de las matrices de esa misma cabeza."""
    k = tr["config"]["d_model"] // tr["config"]["cabezas"]
    ancho = tr["config"]["d_model"]
    seleccion = tr["trazas"][capa]
    ln = tr["norma"][capa]
    i = consulta % ln.shape[0]
    slices = [slice(e * ancho + cabeza*k, e * ancho + (cabeza+1)*k) for e in range(3)]
    proy = [ln @ tr["W"][capa][s].T + tr["b"][capa][s] for s in slices]
    ori = [t[0, cabeza].double() for t in (seleccion.q, seleccion.k, seleccion.v)]
    for nuevo, original in zip(proy, ori):
        torch.testing.assert_close(nuevo, original, atol=2e-6, rtol=2e-5)
    q, k, v = ori
    s = seleccion.s[0, cabeza].double()
    a, z = seleccion.a[0, cabeza].double(), seleccion.z[0, cabeza].double()
    m = seleccion.permitida[0, cabeza]
    prod = k * q[i]
    mezcla = a[i, :, None] * v
    torch.testing.assert_close(prod.sum(-1) / k.shape[1]**.5, s[i], atol=2e-6, rtol=2e-5)
    torch.testing.assert_close(mezcla.sum(0), z[i], atol=2e-6, rtol=2e-5)
    return {"Q": q, "K": k, "V": v, "S": s, "A": a, "Z": z, "M": s.new_zeros(s.shape).masked_fill(~m, -torch.inf),
            "q_pesos": tr["W"][capa][slices[0]], "q_sesgos": tr["b"][capa][slices[0]],
            "entrada_norm": ln[i], "productos_q": tr["W"][capa][slices[0]] * ln[i],
            "productos_s": prod, "mezcla": mezcla, "i": i}


if __name__ == "__main__":
    torch.set_num_threads(1)
    r = inspeccionar()
    l = reconstruir(r)
    print(r["ids"], r["config"], r["parametros"], r["sha256"])
    print(l["A"][-1], l["Z"][-1])
