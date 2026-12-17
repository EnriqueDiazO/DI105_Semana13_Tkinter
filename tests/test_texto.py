"""Reglas de tokenización de S12: NFC, minúsculas y sólo letras."""
import unicodedata

import pytest

from lab_pln.texto import codificar, tokenizar


def test_tokenizar_normaliza_y_descarta_numeros_y_signos():
    assert tokenizar("La Órbita 42, ¡niña!") == ["la", "órbita", "niña"]


def test_tokenizar_trata_igual_las_formas_nfc_y_nfd():
    descompuesta = unicodedata.normalize("NFD", "niña órbita")
    assert tokenizar(descompuesta) == tokenizar("niña órbita")


def test_tokenizar_rechaza_entradas_sin_palabras():
    with pytest.raises(ValueError, match="al menos una palabra"):
        tokenizar("123 ¿? 4.5")


@pytest.mark.parametrize("recorte, esperado", [("derecha", ["a", "b"]), ("izquierda", ["c", "d"])])
def test_codificar_recorta_por_el_lado_pedido(recorte, esperado):
    vocabulario = {"<PAD>": 0, "<UNK>": 1, "a": 2, "b": 3}
    entrada = codificar("a b c d", vocabulario, 2, recorte)
    assert entrada.tokens == esperado
    assert entrada.descartados == 2
    assert all(i in (1, 2, 3) for i in entrada.ids)
