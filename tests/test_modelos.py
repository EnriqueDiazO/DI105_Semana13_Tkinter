"""Pruebas de humo sobre el cálculo de atención y los pesos publicados."""
import torch

from lab_pln.atencion import ejemplo_numerico
from lab_pln.inferencia import GPT_ENTRENADO, ejecutar


def test_atencion_cada_fila_es_una_distribucion():
    _, _, traza = ejemplo_numerico()
    torch.testing.assert_close(traza.a.sum(-1), torch.ones(3, dtype=traza.a.dtype))
    assert (traza.a >= 0).all()


def test_mascara_causal_no_mira_al_futuro():
    _, _, traza = ejemplo_numerico(causal=True)
    futuro = torch.ones(3, 3, dtype=torch.bool).triu(1)
    assert (traza.a[futuro] == 0).all()


def test_primera_comprobacion_del_readme():
    r = ejecutar("Clasificación temática", "el telescopio observa la órbita", "LSTM · conjunta")
    assert r["clase"] == "astronomía"
    assert abs(sum(s["valor"] for s in r["salida"]) - 1) < 1e-6


def test_minigpt_entrenado_continua_el_prefijo_del_corpus():
    r = ejecutar("Siguiente token y generación", "la célula", GPT_ENTRENADO, pasos=3)
    assert r["salida"][0]["token"] == "recibe"
    assert r["meta"]["sha256"] and r["meta"]["revision"] == "S13-v1"
