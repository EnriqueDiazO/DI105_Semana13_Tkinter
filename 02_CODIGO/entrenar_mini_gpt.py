"""Reentrenamiento explícito y local del modelo de siguiente token."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

import torch
from torch.nn import functional as F

from lab_pln import validacion
from lab_pln.rutas import CORPUS, GPT, huella
from lab_pln.texto import tokenizar
from lab_pln.transformer import Config, MiniGPT

SEMILLA = 13013
EPOCAS = 120
LR = 0.005


def preparar(particion, vocabulario):
    pad, unk, bos, eos = [vocabulario[t] for t in ("<PAD>", "<UNK>", "<BOS>", "<EOS>")]
    frases = [[bos] + [vocabulario.get(t, unk) for t in tokenizar(f["texto"])] + [eos]
              for f in particion]
    t = max(map(len, frases))
    lote = torch.tensor([f + [pad] * (t - len(f)) for f in frases])
    return lote[:, :-1], lote[:, 1:]


def perdida(modelo, lote):
    x, y = lote
    logits, _, _ = modelo(x)
    return F.cross_entropy(logits.flatten(0, 1), y.flatten(), ignore_index=0)


@torch.inference_mode()
def medir(modelo, lote):
    x, y = lote
    logits, _, _ = modelo(x)
    validas = y != 0
    return {
        "entropia_cruzada": float(perdida(modelo, lote)),
        "aciertos_top1": int(((logits.argmax(-1) == y) & validas).sum()),
        "tokens_objetivo": int(validas.sum()),
    }


def entrenar(salida):
    torch.set_num_threads(1)
    torch.manual_seed(SEMILLA)
    torch.use_deterministic_algorithms(True)
    try:
        datos = json.loads(CORPUS.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"{CORPUS.name}: JSON inválido en la línea {e.lineno}.") from e
    validacion.corpus(datos, CORPUS.name)
    palabras = sorted({t for f in datos["train"] for t in tokenizar(f["texto"])})
    vocab = {t: i for i, t in enumerate(["<PAD>", "<UNK>", "<BOS>", "<EOS>"] + palabras)}
    lotes = {k: preparar(datos[k], vocab) for k in ("train", "val", "test")}
    c = Config(len(vocab))
    red = MiniGPT(c)
    opt = torch.optim.AdamW(red.parameters(), lr=LR)
    inicial = {k: medir(red.eval(), lotes[k]) for k in ("train", "val")}
    mejor_val, mejor_epoca, mejor_estado = float("inf"), 0, None
    historial = []
    for epoca in range(1, EPOCAS + 1):
        red.train()
        opt.zero_grad(set_to_none=True)
        l = perdida(red, lotes["train"])
        l.backward()
        opt.step()
        val = medir(red.eval(), lotes["val"])["entropia_cruzada"]
        historial.append({"epoca": epoca, "train_antes_del_paso": float(l.detach()), "val": val})
        if val < mejor_val:
            mejor_val, mejor_epoca = val, epoca
            mejor_estado = {k: v.detach().clone() for k, v in red.state_dict().items()}
    red.load_state_dict(mejor_estado)
    informe = {
        "modelo": "MiniGPT DI105", "revision": "S13-v1", "variante": "decoder-only pre-norm",
        "dispositivo": "CPU", "semilla": SEMILLA, "epocas": EPOCAS, "mejor_epoca": mejor_epoca,
        "optimizador": "AdamW", "lr": LR, "lote": "16 frases completas",
        "python": sys.version.split()[0], "torch": str(torch.__version__),
        "corpus": "03_DATOS/corpus_texto.json", "sha256_corpus": huella(CORPUS),
        "config": asdict(c), "parametros": sum(p.numel() for p in red.parameters()),
        "particiones_frases": {k: len(v) for k, v in datos.items()},
        "inicial": inicial, "seleccion": {k: medir(red.eval(), lote) for k, lote in lotes.items()},
        "historial": historial,
    }
    salida.mkdir(exist_ok=True, parents=True)
    ruta = salida / "mini_gpt.pt"
    torch.save({"pesos": mejor_estado, "vocabulario": vocab, "config": asdict(c),
                "semilla": SEMILLA, "revision": informe["revision"]}, ruta)
    informe["sha256_checkpoint"] = huella(ruta)
    (salida / "mini_gpt_entrenamiento.json").write_text(
        json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Época seleccionada: {mejor_epoca}/{EPOCAS} | Parámetros: {informe['parametros']}")
    for k, r in informe["seleccion"].items():
        print(f"{k}: CE {r['entropia_cruzada']:.4f} | {r['aciertos_top1']}/{r['tokens_objetivo']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--salida", type=Path, required=True, help="Carpeta para nuevo checkpoint e informe.")
    p.add_argument("--sobrescribir", action="store_true",
                   help="Permite reemplazar los pesos publicados en 06_RESULTADOS.")
    args = p.parse_args()
    if (args.salida / GPT.name).resolve() == GPT.resolve() and not args.sobrescribir:
        p.error("esa carpeta contiene los pesos publicados; usa otra (p. ej. --salida experimentos) "
                "o añade --sobrescribir si de verdad quieres reemplazarlos.")
    entrenar(args.salida)
