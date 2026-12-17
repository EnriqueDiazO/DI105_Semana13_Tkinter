"""Fórmulas en notación LaTeX dentro de la interfaz Tk.

Cualquier texto que se pase a componentes.ver() puede llevar fórmulas entre
signos de dólar, por ejemplo:

    ver(f, r"$h_t = \\tanh(w_x x_t + w_h h_{t-1} + b)$", fuerte=True)
    ver(f, r"Paso 2 · $S = \\dfrac{Q K^\\top}{\\sqrt{d_k}}$")

Se dibujan con mathtext de matplotlib (ya es dependencia del laboratorio), así
que no hace falta instalar TeX. Si una expresión no se puede interpretar, se
muestra el texto tal cual, sin detener la aplicación.
"""
import base64
from functools import lru_cache
import io
import re
import tkinter as tk

_FORMULA = re.compile(r"(?<!\\)\$[^$]+(?<!\\)\$")


def tiene_formula(texto):
    return isinstance(texto, str) and bool(_FORMULA.search(texto))


def texto_plano(texto):
    """Versión legible sin marcas, para lectores de pantalla y copias."""
    return texto.replace("$", "").replace("\\", "")


@lru_cache(maxsize=256)
def _png(texto, color, puntos, dpi, negrita):
    import matplotlib
    from matplotlib import mathtext
    from matplotlib.font_manager import FontProperties

    with matplotlib.rc_context({"mathtext.fontset": "dejavusans"}):
        salida = io.BytesIO()
        mathtext.math_to_image(texto, salida, dpi=dpi, format="png", color=color,
                               prop=FontProperties(size=puntos, weight="bold" if negrita else "normal"))
    return base64.b64encode(salida.getvalue())


def imagen(widget, texto, *, color="#101b33", puntos=11, negrita=False):
    """PhotoImage con el texto y sus fórmulas; None si no se puede dibujar."""
    dpi = round(72 * widget.winfo_fpixels("1p"))  # mismo tamaño que una fuente Tk de esos puntos
    try:
        datos = _png(texto, color, puntos, dpi, negrita)
    except (ValueError, RuntimeError):  # ParseFatalException hereda de ValueError
        return None
    return tk.PhotoImage(master=widget, data=datos)
