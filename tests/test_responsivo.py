"""Barras responsivas: siguen accesibles al reducir y ampliar, y no retienen widgets destruidos."""
import tkinter as tk
from tkinter import ttk

import pytest

from lab_pln import responsivo


@pytest.fixture(scope="module")
def tk_raiz():
    # Un solo intérprete Tk por módulo: crear varios seguidos falla en macOS.
    try:
        r = tk.Tk()
    except tk.TclError as e:
        pytest.skip(f"sin pantalla para Tk: {e}")
    r.withdraw()
    responsivo.activar(r)
    yield r
    r.destroy()


@pytest.fixture
def root(tk_raiz):
    ventana = tk.Toplevel(tk_raiz)
    ventana.geometry("1220x835")
    yield ventana
    ventana.destroy()
    tk_raiz.update()


def _barra(root):
    marco = ttk.Frame(root)
    marco.pack(fill="x")
    botones = [ttk.Button(marco, text=f"Botón largo número {i}") for i in range(3)]
    for b in botones:
        b.pack(side="left", padx=4)
    ttk.Button(marco, text="Exportar JSON").pack(side="right", padx=4)
    ttk.Button(marco, text="Ver código y procedencia").pack(side="right", padx=4)
    return marco


def _redimensionar(root, geometria):
    root.geometry(geometria)
    for _ in range(5):
        root.update()


def _visibles(marco):
    hijos = marco.winfo_children()
    ancho, alto = marco.winfo_width(), marco.winfo_height()
    return all(h.winfo_ismapped() and h.winfo_x() + h.winfo_width() <= ancho
               and h.winfo_y() + h.winfo_height() <= alto for h in hijos)


def test_pixeles_acepta_unidades_y_objetos_tcl(root):
    marco = ttk.Frame(root, height="2c")
    assert responsivo._pixeles(marco, marco.cget("height")) == marco.winfo_pixels("2c")
    assert responsivo._pixeles(marco, "") == 0


def test_barra_accesible_al_reducir_y_ampliar(root):
    marco = _barra(root)
    _redimensionar(root, "1220x835")
    assert _visibles(marco)
    _redimensionar(root, "400x720")
    assert marco in responsivo._flujo, "la barra debió repartirse en varias filas"
    assert _visibles(marco)
    _redimensionar(root, "1220x835")
    assert marco not in responsivo._flujo
    assert _visibles(marco)


def test_altura_en_unidades_no_rompe_el_reparto(root):
    marco = _barra(root)
    marco.configure(height="1c")
    _redimensionar(root, "400x720")
    assert _visibles(marco)


def test_marcos_destruidos_no_quedan_retenidos(root):
    for _ in range(3):
        marco = _barra(root)
        _redimensionar(root, "400x720")
        marco.destroy()
        root.update()
        _redimensionar(root, "1220x835")
    assert not any(not str(m) or not m.winfo_exists() for m in responsivo._flujo)
    assert not hasattr(responsivo, "_original")
