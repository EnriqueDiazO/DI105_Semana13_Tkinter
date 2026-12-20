"""Descripciones verbales de las fórmulas para quien no puede verlas.

``describir()`` convierte el LaTeX de la interfaz en una frase en español que
se puede escuchar o copiar, por ejemplo

    $y = \\gamma \\odot \\dfrac{x - \\mu}{\\sqrt{\\sigma^2 + \\varepsilon}} + \\beta$
    → «y igual a gamma, elemento a elemento por, la fracción con numerador
       x menos mu y denominador la raíz cuadrada de sigma al cuadrado más
       épsilon, fin de la fracción, más beta»

Cubre el subconjunto de LaTeX que usa el laboratorio (fracciones, raíces,
subíndices, potencias, letras griegas y nombres de funciones). Lo que no
reconoce se lee tal cual, sin detener la aplicación.

Tk 8.6 y 9.0 no exponen el contenido de sus widgets a los lectores de pantalla,
así que la descripción se ofrece por tres vías que no dependen de ello: la voz
del sistema (``leer``), el portapapeles (``copiar``) y la barra de estado.
"""
import re
import shutil
import subprocess
import sys

from .latex import _FORMULA

GRIEGAS = {
    "alpha": "alfa", "beta": "beta", "gamma": "gamma", "delta": "delta", "epsilon": "épsilon",
    "varepsilon": "épsilon", "theta": "theta", "lambda": "lambda", "mu": "mu", "pi": "pi",
    "sigma": "sigma", "tau": "tau", "phi": "fi", "Phi": "fi mayúscula", "omega": "omega",
    "ell": "ele", "Delta": "delta mayúscula", "Sigma": "sigma mayúscula",
}
PREFIJOS = {  # se leen delante de lo que afectan: «gradiente de W»
    "nabla": "gradiente de", "log": "logaritmo de", "tanh": "tangente hiperbólica de",
    "exp": "exponencial de", "sin": "seno de", "cos": "coseno de",
}
OPERADORES = {
    "=": "igual a", "+": "más", "-": "menos", "/": "entre", ">": "mayor que", "<": "menor que",
    ",": ",", ";": ";", "rightarrow": "; después,", "to": "; después,", "cdot": "; luego,",
    "odot": "elemento a elemento por", "times": "por", "mid": "concatenada con",
    "leq": "menor o igual que", "geq": "mayor o igual que", "approx": "aproximadamente igual a",
}
ESPACIOS = {",", ";", ":", "!", " ", "quad", "qquad"}
FUNCIONES = {"softmax", "ReLU", "GELU", "LN"}  # \mathrm{f}(x) → «f de x»
_TOKEN = re.compile(r"\\[A-Za-z]+|\\.|\d+(?:\.\d+)?|\S")


class _Lector:
    def __init__(self, latex):
        self.t = _TOKEN.findall(latex)
        self.i = 0

    def _ver(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def _tomar(self):
        tok = self._ver()
        self.i += 1
        return tok

    def _grupo(self):
        """Argumento: {…} o un solo átomo."""
        if self._ver() == "{":
            self._tomar()
            partes = self.secuencia("}")
            self._tomar()
            return partes
        return self.secuencia(None, uno=True)

    def _literal(self):
        """Texto de \\mathrm{…}: una palabra, no un producto de letras."""
        if self._ver() != "{":
            return self._tomar()
        self._tomar()
        trozos = []
        while (tok := self._ver()) not in (None, "}"):
            self._tomar()
            trozos.append(" " if tok in ("\\,", "\\ ", "\\;") else tok.lstrip("\\"))
        self._tomar()
        return "".join(trozos).strip()

    def secuencia(self, fin, uno=False):
        """Lista de (tipo, texto): tipo 'op' para operadores, 'v' para valores."""
        partes = []
        while (tok := self._ver()) is not None and tok != fin:
            if fin is None and not uno and tok == "}":
                break
            item = self._atomo()
            if item is None:
                continue
            partes.append(item)
            if uno and item[0] == "v":
                break
        return partes

    def _atomo(self):
        tok = self._tomar()
        nombre = tok[1:] if tok.startswith("\\") else None
        if nombre in ESPACIOS:
            return None
        if tok in OPERADORES:
            return ("op", OPERADORES[tok])
        if nombre in OPERADORES:
            return ("op", OPERADORES[nombre])
        if nombre in ("frac", "dfrac", "tfrac"):
            num, den = _frase(self._grupo()), _frase(self._grupo())
            return self._sufijos(f"la fracción con numerador {num} y denominador {den}, fin de la fracción,")
        if nombre == "sqrt":
            arg = self._grupo()
            dentro = _frase(arg)
            if sum(1 for k, _ in arg if k == "op"):
                return self._sufijos(f"la raíz cuadrada de {dentro}, fin de la raíz,")
            return self._sufijos(f"la raíz cuadrada de {dentro}")
        if nombre in ("mathrm", "mathbf", "text", "operatorname"):
            palabra = self._literal()
            if nombre == "mathbf" and palabra == "1":
                return ("pre", "la indicadora de")
            return self._sufijos(palabra, funcion=palabra in FUNCIONES)
        if nombre in PREFIJOS:
            return ("pre", PREFIJOS[nombre])
        if nombre in GRIEGAS:
            return self._sufijos(GRIEGAS[nombre])
        if nombre == "top":
            return self._sufijos("transpuesta")
        if tok == "{":  # agrupación sin significado propio
            partes = self.secuencia("}")
            self._tomar()
            return self._sufijos(_frase(partes))
        if tok == "(":
            partes = self.secuencia(")")
            self._tomar()
            varios = any(k == "op" and x not in (",",) for k, x in partes)
            return self._sufijos(("par", _frase(partes), varios))
        if tok == "[":
            partes = self.secuencia("]")
            self._tomar()
            return self._sufijos(("cor", _frase(partes), False))
        if tok in ")]}":
            return None
        return self._sufijos(nombre if nombre else tok)

    def _sufijos(self, base, funcion=False):
        texto = base
        while self._ver() in ("_", "^"):
            marca = self._tomar()
            arg = self._grupo()
            if marca == "_":
                compuesto = any(k == "op" for k, _ in arg)  # h_{t-1} no es h_t − 1
                texto = _unir(texto, ("con subíndice {}," if compuesto else "sub {}").format(_frase(arg)))
            elif [x for _, x in arg] == ["2"]:
                texto = _unir(texto, "al cuadrado")
            elif [x for _, x in arg] == ["transpuesta"]:
                texto = _unir(texto, "transpuesta")
            else:
                texto = _unir(texto, "elevado a " + _frase(arg))
        return ("f" if funcion else "v", texto)


def _unir(base, extra):
    if isinstance(base, tuple):  # paréntesis o corchete con sufijo: (…)ᵀ
        base = _frase([("v", base)]).rstrip(",")
    return f"{base} {extra}"


def _frase(partes):
    """Une los elementos: «por» entre dos valores seguidos, «de» tras una función."""
    salida, previo = [], None
    for tipo, texto in partes:
        if isinstance(texto, tuple):
            clase, dentro, varios = texto
            if clase == "par":
                if previo in ("v", "f"):  # f(x): se aplica una función
                    salida.append(f"de, {dentro}," if varios else f"de {dentro}")
                    previo = "v"
                    continue
                texto = dentro if previo == "pre" else f"entre paréntesis, {dentro}, cierra paréntesis,"
            else:  # corchete
                texto = f"en la posición {dentro}" if previo in ("v", "f") else f"la concatenación de {dentro}"
                if previo in ("v", "f"):
                    salida.append(texto)
                    previo = "v"
                    continue
        if tipo in ("v", "f", "pre") and previo in ("v", "f"):
            salida.append("por")
        salida.append(texto)
        previo = tipo
    frase = " ".join(salida)
    return re.sub(r"\s+([,;])", r"\1", frase).strip()


def describir_formula(latex):
    """Descripción verbal de una expresión LaTeX sin los signos de dólar."""
    lector = _Lector(latex)
    partes = lector.secuencia(None)
    while lector._ver() is not None:  # llaves sueltas: se ignoran
        lector._tomar()
        partes += lector.secuencia(None)
    frase = _frase(partes)
    frase = re.sub(r"(,\s*)+", ", ", frase)
    frase = re.sub(r",\s*;", ";", frase)
    return re.sub(r"\s{2,}", " ", frase).strip(" ,;")


def describir(texto):
    """El texto con cada fórmula $…$ sustituida por su descripción verbal."""
    if not isinstance(texto, str):
        return ""
    resultado = _FORMULA.sub(lambda m: describir_formula(m.group(0)[1:-1]), texto)
    return re.sub(r"\s{2,}", " ", resultado).strip()


def orden_de_voz(texto, plataforma=None):
    """Comando de la voz del sistema para leer el texto, o None si no hay ninguna."""
    plataforma = plataforma or sys.platform
    if plataforma == "darwin" and shutil.which("say"):
        return ["say", texto]
    if plataforma == "win32" and shutil.which("powershell"):
        seguro = texto.replace("'", "''")
        return ["powershell", "-NoProfile", "-Command",
                "Add-Type -AssemblyName System.Speech; "
                f"(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('{seguro}')"]
    for programa, opciones in (("spd-say", ["-l", "es"]), ("espeak-ng", ["-v", "es"]), ("espeak", ["-v", "es"])):
        if shutil.which(programa):
            return [programa, *opciones, texto]
    return None


def leer(texto):
    """Lee el texto con la voz del sistema sin bloquear la interfaz. Devuelve si pudo."""
    orden = orden_de_voz(texto)
    if orden is None:
        return False
    try:
        subprocess.Popen(orden, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return True


def copiar(widget, texto):
    widget.clipboard_clear()
    widget.clipboard_append(texto)
