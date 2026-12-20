"""Descripciones verbales de las fórmulas y su acceso con teclado."""
import ast
import re
import tkinter as tk

import pytest
from lab_pln import componentes, latex, lectura

CODIGO = __import__("pathlib").Path(latex.__file__).parent


def _formulas():
    for archivo in sorted(CODIGO.glob("*.py")):
        if archivo.name in ("latex.py", "lectura.py"):
            continue
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Constant) and latex.tiene_formula(nodo.value) and "…" not in nodo.value:
                yield pytest.param(nodo.value, id=f"{archivo.stem}:{nodo.lineno}")


@pytest.mark.parametrize("texto", list(_formulas()))
def test_cada_formula_de_la_interfaz_tiene_descripcion_sin_marcas(texto):
    frase = lectura.describir(texto)
    assert frase
    assert not re.search(r"[\\{}_^$]", frase), frase
    assert " por por " not in frase and ",," not in frase


@pytest.mark.parametrize("latex_, esperado", [
    (r"y = \gamma \odot \dfrac{x - \mu}{\sqrt{\sigma^2 + \varepsilon}} + \beta",
     ("y igual a gamma elemento a elemento por la fracción con numerador x menos mu y denominador "
     "la raíz cuadrada de sigma al cuadrado más épsilon, fin de la raíz, fin de la fracción, más beta")),
    (r"S = P\,/\,\sqrt{d_k}", "S igual a P entre la raíz cuadrada de d sub k"),
    (r"\frac{1}{n}", "la fracción con numerador 1 y denominador n, fin de la fracción"),
    (r"P = Q\,K^{\top}", "P igual a Q por K transpuesta"),
    (r"h_{t-1}", "h con subíndice t menos 1"),
    (r"A = \mathrm{softmax}_{\mathrm{fila}}(S + M)", "A igual a softmax sub fila de, S más M"),
    (r"G = \mathrm{GELU}(H)", "G igual a GELU de H"),
    (r"L = -\log p[y]", "L igual a menos logaritmo de p en la posición y"),
    (r"C = [\,Z_1 \mid Z_2\,]", "C igual a la concatenación de Z sub 1 concatenada con Z sub 2"),
])
def test_descripciones_de_referencia(latex_, esperado):
    assert lectura.describir_formula(latex_) == esperado


def test_texto_sin_formulas_no_cambia_y_no_falla_con_latex_desconocido():
    assert lectura.describir("Cuesta 5 pesos") == "Cuesta 5 pesos"
    frase = lectura.describir(r"$\unknown{x}$")
    assert "unknown" in frase and "x" in frase and "\\" not in frase
    assert lectura.describir(None) == ""


@pytest.mark.parametrize("plataforma, programa", [("darwin", "say"), ("win32", "powershell"),
                                                  ("linux", "spd-say")])
def test_elige_la_voz_del_sistema(monkeypatch, plataforma, programa):
    monkeypatch.setattr(lectura.shutil, "which", lambda p: p == programa and f"/bin/{p}")
    orden = lectura.orden_de_voz("O'Brien", plataforma)
    assert orden[0] == programa
    if programa == "powershell":
        assert "O''Brien" in orden[-1]


def test_sin_voz_no_hay_orden(monkeypatch):
    monkeypatch.setattr(lectura.shutil, "which", lambda p: None)
    assert lectura.orden_de_voz("hola", "linux") is None
    assert lectura.leer("hola") is False


@pytest.fixture(scope="module")
def raiz():
    try:
        r = tk.Tk()
    except tk.TclError as e:
        pytest.skip(f"sin pantalla para Tk: {e}")
    r.withdraw()
    yield r
    r.destroy()


def test_la_formula_se_enfoca_se_escucha_y_se_copia(raiz, monkeypatch):
    leidas, eventos = [], []
    monkeypatch.setattr(lectura, "leer", lambda t: leidas.append(t) or True)
    ventana = tk.Toplevel(raiz)
    w = componentes.ver(ventana, r"$Z = A\,V$")
    for ev in ("<<FormulaEnfocada>>", "<<FormulaCopiada>>"):
        w.bind(ev, lambda e, ev=ev: eventos.append(ev), add="+")
    assert w.descripcion == "Z igual a A por V"
    assert str(w.cget("takefocus")) in ("1", "True")
    ventana.update()
    w.focus_force()
    ventana.update()
    w.event_generate("<Return>")
    w.event_generate("<Control-c>")
    ventana.update()
    assert leidas == ["Z igual a A por V"]
    assert raiz.clipboard_get() == "Z igual a A por V"
    assert eventos == ["<<FormulaEnfocada>>", "<<FormulaCopiada>>"]
    ventana.destroy()


def test_sin_voz_copia_y_avisa(raiz, monkeypatch):
    monkeypatch.setattr(lectura, "leer", lambda t: False)
    ventana = tk.Toplevel(raiz)
    w = componentes.ver(ventana, r"$X = E + P$")
    avisos = []
    w.bind("<<FormulaSinVoz>>", lambda e: avisos.append(1))
    ventana.update()
    w.focus_force()
    ventana.update()
    w.event_generate("<F2>")
    ventana.update()
    assert avisos == [1] and raiz.clipboard_get() == "X igual a E más P"
    ventana.destroy()


def test_el_texto_normal_no_se_vuelve_enfocable(raiz):
    ventana = tk.Toplevel(raiz)
    w = componentes.ver(ventana, "Texto sin fórmulas")
    assert not hasattr(w, "descripcion")
    ventana.destroy()
