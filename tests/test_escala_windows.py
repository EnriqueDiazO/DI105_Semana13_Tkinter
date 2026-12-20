"""Escalado de pantalla en Windows: tamaño de ventana y conciencia de DPI."""
import sys
import types

import pytest

from lab_pln import gui


@pytest.mark.parametrize("ppp, esperado", [
    (96, (1220, 835, 870, 620)),     # 100 %
    (120, (1525, 1044, 1088, 775)),  # 125 %
    (144, (1830, 1252, 1305, 930)),  # 150 %
])
def test_ventana_crece_con_la_escala(ppp, esperado):
    assert gui.geometria_inicial(ppp, 3840, 2160) == esperado


def test_ventana_no_sale_de_la_pantalla():
    ancho, alto, min_ancho, min_alto = gui.geometria_inicial(192, 1920, 1080)
    assert (ancho, alto) == (1880, 1000)
    assert min_ancho <= ancho and min_alto <= alto


def test_escala_menor_a_100_no_encoge():
    assert gui.geometria_inicial(72, 3840, 2160)[:2] == (1220, 835)


def _windll(llamadas, shcore_falla=False):
    def shcore(valor):
        if shcore_falla:
            raise OSError("sin shcore")
        llamadas.append(("shcore", valor))
    return types.SimpleNamespace(
        shcore=types.SimpleNamespace(SetProcessDpiAwareness=shcore),
        user32=types.SimpleNamespace(SetProcessDPIAware=lambda: llamadas.append(("user32",))))


@pytest.mark.parametrize("falla, esperado", [(False, [("shcore", 1)]), (True, [("user32",)])])
def test_declara_conciencia_de_dpi_en_windows(monkeypatch, falla, esperado):
    import ctypes
    llamadas = []
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(ctypes, "windll", _windll(llamadas, falla), raising=False)
    gui._nitidez_windows()
    assert llamadas == esperado


def test_fuera_de_windows_no_toca_ctypes(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    gui._nitidez_windows()  # no debe acceder a ctypes.windll
