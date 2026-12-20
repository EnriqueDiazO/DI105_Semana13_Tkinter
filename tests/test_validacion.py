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


# Casos señalados en la revisión del PR #4.

@pytest.mark.parametrize("vocab", [
    {"<PAD>": 0, "<UNK>": "1"},    # antes: TypeError al ordenar
    {"<PAD>": False, "<UNK>": True},  # booleanos
    {"<PAD>": 0, "<UNK>": 1.0},
], ids=["texto", "booleanos", "flotante"])
def test_ids_del_vocabulario_deben_ser_enteros(vocab):
    with pytest.raises(ValueError, match="prueba.pt: los IDs del vocabulario deben ser enteros"):
        validacion.vocabulario(vocab, "prueba.pt")


@pytest.mark.parametrize("clase", [True, 1.0, "1", None])
def test_corpus_rechaza_clases_que_no_son_enteros(clase):
    datos = {"train": [{"texto": "la célula", "clase": clase}],
             "val": [{"texto": "a", "clase": 0}], "test": [{"texto": "b", "clase": 1}]}
    with pytest.raises(ValueError, match="frase 0 de «train»"):
        validacion.corpus(datos)


def _gpt_publicado():
    return validacion.cargar_pesos(GPT)


def _clasificador_publicado():
    ruta = next(PESOS_S12.glob("clasificador_*.pt"))
    return ruta.name, validacion.cargar_pesos(ruta)


def test_gpt_con_nan_en_un_peso_se_rechaza():
    obj = _gpt_publicado()
    obj["pesos"]["salida.bias"][5] = float("nan")
    with pytest.raises(ValueError, match=r"mini_gpt.pt: el peso «salida.bias» contiene NaN"):
        validacion.gpt(obj, GPT.name)


@pytest.mark.parametrize("valor", [float("inf"), float("-inf")])
def test_clasificador_con_infinitos_se_rechaza(valor):
    nombre, datos = _clasificador_publicado()
    clave = next(iter(datos["pesos"]))
    datos["pesos"][clave].view(-1)[0] = valor
    with pytest.raises(ValueError, match="NaN o infinitos"):
        validacion.clasificador(datos, nombre)


@pytest.mark.parametrize("comprobar", ["gpt", "clasificador"])
def test_diccionario_de_pesos_vacio_se_rechaza(comprobar):
    if comprobar == "gpt":
        obj, nombre = _gpt_publicado(), GPT.name
    else:
        nombre, obj = _clasificador_publicado()
    obj["pesos"] = {}
    with pytest.raises(ValueError, match=f"{nombre}: el diccionario de pesos está vacío"):
        getattr(validacion, comprobar)(obj, nombre)


def test_config_con_clave_extra_no_llega_a_config():
    obj = _gpt_publicado()
    obj["config"]["dropout"] = 1
    with pytest.raises(ValueError, match="config tiene campos desconocidos dropout"):
        validacion.gpt(obj, GPT.name)


def test_pesos_incompatibles_dicen_que_archivo_fallo():
    from lab_pln.transformer import Config, MiniGPT
    obj = _gpt_publicado()
    red = MiniGPT(Config(**obj["config"]))
    obj["pesos"].pop("salida.bias")
    with pytest.raises(ValueError, match="mini_gpt.pt: los pesos no corresponden a la arquitectura") as e:
        validacion.cargar_estado(red, obj["pesos"], GPT.name)
    assert "Vuelve a descargar ese archivo" in str(e.value)


def test_exportacion_json_estricta_con_pesos_publicados():
    from lab_pln.inferencia import GPT_ENTRENADO, ejecutar, MODELOS
    tarea = next(t for t, ms in MODELOS.items() if GPT_ENTRENADO in ms)
    r = ejecutar(tarea, "la célula", GPT_ENTRENADO, pasos=3)
    json.dumps(r, allow_nan=False)
