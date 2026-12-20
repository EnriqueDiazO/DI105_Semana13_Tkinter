"""Las fórmulas de la interfaz se escriben en LaTeX y deben poder dibujarse."""
import ast
from pathlib import Path

import pytest

from lab_pln import latex

CODIGO = Path(latex.__file__).parent


def _formulas():
    for archivo in sorted(CODIGO.glob("*.py")):
        if archivo.name == "latex.py":
            continue
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Constant) and latex.tiene_formula(nodo.value):
                yield pytest.param(nodo.value, id=f"{archivo.stem}:{nodo.lineno}")


@pytest.mark.parametrize("texto", list(_formulas()))
def test_cada_formula_de_la_interfaz_se_puede_dibujar(texto):
    assert latex._png(texto, "#302ab1", 15, 96, True)


def test_reconoce_formulas_y_deja_el_texto_normal():
    assert latex.tiene_formula(r"Paso 1 · $Q = X\,W_Q$")
    assert not latex.tiene_formula("Cuesta 5 pesos")
    assert latex.texto_plano(r"$h_t = \tanh(a_t)$") == "h_t = tanh(a_t)"
