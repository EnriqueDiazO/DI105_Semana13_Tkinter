"""Los datos publicados pasan las comprobaciones y los dañados dan un mensaje claro."""
import json
import subprocess
import sys

import pytest

from lab_pln import validacion
from lab_pln.rutas import CORPUS, GPT, PESOS_S12, RAIZ
from lab_pln.texto import codificar


@pytest.mark.parametrize("ruta", sorted(PESOS_S12.glob("*.pt")), ids=lambda r: r.name)
def test_pesos_de_s12_publicados_son_validos(ruta):
    datos = validacion.cargar_pesos(ruta)
    comprobar = validacion.clasificador if ruta.name.startswith("clasificador_") else validacion.tabla
    comprobar(datos, ruta.name)


def test_minigpt_y_corpus_publicados_son_validos():
    validacion.gpt(validacion.cargar_pesos(GPT), GPT.name)
    validacion.corpus(json.loads(CORPUS.read_text(encoding="utf-8")))


def test_pesos_truncados_dan_un_mensaje_comprensible(tmp_path):
    dañado = tmp_path / "mini_gpt.pt"
    dañado.write_bytes(GPT.read_bytes()[:2000])
    with pytest.raises(ValueError, match="dañado o incompleto"):
        validacion.cargar_pesos(dañado)


def test_detecta_un_puntero_de_git_lfs(tmp_path):
    puntero = tmp_path / "cbow.pt"
    puntero.write_text("version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 10\n")
    with pytest.raises(ValueError, match="Git LFS"):
        validacion.cargar_pesos(puntero)


def test_corpus_con_frase_sin_clase_se_rechaza():
    datos = {"train": [{"texto": "la célula"}], "val": [{"texto": "a", "clase": 0}],
             "test": [{"texto": "b", "clase": 1}]}
    with pytest.raises(ValueError, match="frase 0 de «train»"):
        validacion.corpus(datos)


def test_vocabulario_con_huecos_en_los_ids_se_rechaza():
    with pytest.raises(ValueError, match="contiguos"):
        validacion.vocabulario({"<PAD>": 0, "<UNK>": 1, "sol": 5}, "prueba.pt")


@pytest.mark.parametrize("maximo, recorte", [(0, "derecha"), (3, "centro"), (True, "derecha")])
def test_codificar_rechaza_parametros_invalidos(maximo, recorte):
    with pytest.raises(ValueError):
        codificar("la célula", {"<PAD>": 0, "<UNK>": 1}, maximo, recorte)


def test_entrenar_no_sobrescribe_los_pesos_publicados_sin_permiso():
    r = subprocess.run([sys.executable, "02_CODIGO/entrenar_mini_gpt.py", "--salida", "06_RESULTADOS"],
                       cwd=RAIZ, capture_output=True, text=True, timeout=60)
    assert r.returncode == 2
    assert "pesos publicados" in r.stderr
