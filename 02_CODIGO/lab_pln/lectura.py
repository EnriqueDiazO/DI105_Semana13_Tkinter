"""Descripciones verbales de las fórmulas para quien no puede verlas.

``describir()`` convierte el LaTeX de la interfaz en una frase en español que
se puede escuchar o copiar, por ejemplo

    $y = \\gamma \\odot \\dfrac{x - \\mu}{\\sqrt{\\sigma^2 + \\varepsilon}} + \\beta$
    → «y igual a gamma elemento a elemento por la fracción con numerador
       x menos mu y denominador la raíz cuadrada de sigma al cuadrado más
       épsilon, fin de la raíz, fin de la fracción, más beta»

Cubre el subconjunto de LaTeX que usa el laboratorio. Para admitir un símbolo
nuevo basta con añadirlo a una de las tablas de abajo; los comandos con
argumentos se registran en ``_Lector.COMANDOS``. Lo que no se reconoce se lee
tal cual, sin detener la aplicación.

Tk 8.6 y 9.0 no exponen el contenido de sus widgets a los lectores de pantalla,
así que la descripción se ofrece por tres vías que no dependen de ello: la voz
del sistema (``leer``), el portapapeles (``copiar``) y la barra de estado.
"""
import re
import shutil
import subprocess
import sys
from enum import Enum, auto
from typing import NamedTuple

from .latex import _FORMULA

# ── Vocabulario ────────────────────────────────────────────────────────────────

GRIEGAS = {
    "alpha": "alfa", "beta": "beta", "gamma": "gamma", "delta": "delta", "epsilon": "épsilon",
    "varepsilon": "épsilon", "theta": "theta", "lambda": "lambda", "mu": "mu", "pi": "pi",
    "sigma": "sigma", "tau": "tau", "phi": "fi", "Phi": "fi mayúscula", "omega": "omega",
    "ell": "ele", "Delta": "delta mayúscula", "Sigma": "sigma mayúscula",
}
SIMBOLOS = {**GRIEGAS, "top": "transpuesta"}  # se leen como un valor más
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
ESPACIOS = frozenset({",", ";", ":", "!", " ", "quad", "qquad"})
FUNCIONES = frozenset({"softmax", "ReLU", "GELU", "LN"})  # \mathrm{f}(x) → «f de x»
PALABRAS_ESPECIALES = {"1": "la indicadora de"}         # \mathbf{1}(…) → indicadora
POTENCIAS = {"2": "al cuadrado", "transpuesta": "transpuesta"}  # el resto: «elevado a …»
CIERRES = {"(": ")", "[": "]", "{": "}"}

_TOKEN = re.compile(r"\\[A-Za-z]+|\\.|\d+(?:\.\d+)?|\S")


class Tipo(Enum):
    VALOR = auto()       # algo que se puede multiplicar: «X», «la raíz de d»
    FUNCION = auto()     # nombre que se aplica a un paréntesis: «softmax»
    PREFIJO = auto()     # se lee antes de su argumento: «logaritmo de»
    OPERADOR = auto()    # «igual a», «más», pausas
    PARENTESIS = auto()  # (…): argumento o agrupación según lo anterior
    CORCHETE = auto()    # […]: índice o concatenación según lo anterior


class Pieza(NamedTuple):
    tipo: Tipo
    texto: str
    compuesta: bool = False  # el contenido tiene operadores: hace falta marcar su fin


OPERANDOS = frozenset({Tipo.VALOR, Tipo.FUNCION})  # tras ellos, otro operando es un producto


# ── Análisis ───────────────────────────────────────────────────────────────────

class _Lector:
    """Analizador descendente: cada símbolo se resuelve con una tabla."""

    def __init__(self, latex):
        self.tokens = _TOKEN.findall(latex)
        self.i = 0
        self.COMANDOS = {
            "frac": self._fraccion, "dfrac": self._fraccion, "tfrac": self._fraccion,
            "sqrt": self._raiz,
            "mathrm": self._nombre, "mathbf": self._nombre, "text": self._nombre,
            "operatorname": self._nombre,
        }
        self.APERTURAS = {"(": self._parentesis, "[": self._corchete, "{": self._llaves}
        # Comandos sin argumentos: tabla → tipo de pieza.
        self.SIMPLES = ((SIMBOLOS, Tipo.VALOR), (PREFIJOS, Tipo.PREFIJO), (OPERADORES, Tipo.OPERADOR))

    # Lectura de tokens
    def _ver(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def _tomar(self):
        tok = self._ver()
        self.i += 1
        return tok

    def _hasta(self, cierre):
        piezas = self.secuencia(cierre)
        self._tomar()
        return piezas

    def _argumento(self):
        """{…} o un único átomo."""
        if self._ver() == "{":
            self._tomar()
            return self._hasta("}")
        return self.secuencia(None, uno=True)

    def secuencia(self, fin, uno=False):
        piezas = []
        while (tok := self._ver()) is not None and tok != fin and not (fin is None and tok == "}" and not uno):
            pieza = self._atomo()
            if pieza is None:
                continue
            piezas.append(pieza)
            if uno and pieza.tipo is Tipo.VALOR:
                break
        return piezas

    def _atomo(self):
        tok = self._tomar()
        if tok in OPERADORES:
            return Pieza(Tipo.OPERADOR, OPERADORES[tok])
        if tok in self.APERTURAS:
            return self.APERTURAS[tok]()
        if tok in CIERRES.values():
            return None
        if not tok.startswith("\\"):
            return self._sufijos(tok)
        nombre = tok[1:]
        if nombre in ESPACIOS:
            return None
        if nombre in self.COMANDOS:
            return self.COMANDOS[nombre]()
        for tabla, tipo in self.SIMPLES:
            if nombre in tabla:
                return self._sufijos(tabla[nombre]) if tipo is Tipo.VALOR else Pieza(tipo, tabla[nombre])
        return self._sufijos(nombre)  # desconocido: se lee su nombre

    # Construcciones con argumentos
    def _fraccion(self):
        num, den = frase(self._argumento()), frase(self._argumento())
        return self._sufijos(f"la fracción con numerador {num} y denominador {den}, fin de la fracción,")

    def _raiz(self):
        arg = self._argumento()
        fin = ", fin de la raíz," if _compuesta(arg) else ""
        return self._sufijos(f"la raíz cuadrada de {frase(arg)}{fin}")

    def _nombre(self):
        """\\mathrm{softmax}: una palabra, no un producto de letras."""
        palabra = self._literal()
        if palabra in PALABRAS_ESPECIALES:
            return Pieza(Tipo.PREFIJO, PALABRAS_ESPECIALES[palabra])
        return self._sufijos(palabra, Tipo.FUNCION if palabra in FUNCIONES else Tipo.VALOR)

    def _literal(self):
        if self._ver() != "{":
            return self._tomar()
        self._tomar()
        trozos = []
        while self._ver() not in (None, "}"):
            tok = self._tomar()
            trozos.append(" " if tok[1:] in ESPACIOS else tok.lstrip("\\"))
        self._tomar()
        return "".join(trozos).strip()

    def _llaves(self):
        return self._sufijos(frase(self._hasta("}")))

    def _parentesis(self):
        piezas = self._hasta(")")
        return self._sufijos(Pieza(Tipo.PARENTESIS, frase(piezas), _compuesta(piezas, ignorar=(",",))))

    def _corchete(self):
        return self._sufijos(Pieza(Tipo.CORCHETE, frase(self._hasta("]"))))

    # Subíndices y potencias
    def _sufijos(self, base, tipo=Tipo.VALOR):
        pieza = base if isinstance(base, Pieza) else Pieza(tipo, base)
        while (marca := self._ver()) in ("_", "^"):
            self._tomar()
            arg = self._argumento()
            texto = _subindice(arg) if marca == "_" else _potencia(arg)
            pieza = Pieza(pieza.tipo if pieza.tipo in OPERANDOS else Tipo.VALOR,
                          f"{_como_valor(pieza)} {texto}")
        return pieza


def _compuesta(piezas, ignorar=()):
    return any(p.tipo is Tipo.OPERADOR and p.texto not in ignorar for p in piezas)


def _subindice(arg):
    # h_{t-1} no es h_t − 1: un subíndice con operadores se marca y se cierra.
    plantilla = "con subíndice {}," if _compuesta(arg) else "sub {}"
    return plantilla.format(frase(arg))


def _potencia(arg):
    contenido = frase(arg)
    return POTENCIAS.get(contenido, f"elevado a {contenido}")


def _como_valor(pieza):
    """Texto de una pieza leída por sí sola, p. ej. un paréntesis con potencia."""
    return frase([pieza]).rstrip(",") if pieza.tipo in (Tipo.PARENTESIS, Tipo.CORCHETE) else pieza.texto


# ── Redacción ──────────────────────────────────────────────────────────────────

class Lectura(NamedTuple):
    texto: str
    aplicada: bool  # se aplica a lo anterior: no lleva «por» delante


def _parentesis(pieza, previo):
    if previo in OPERANDOS:  # f(x): se aplica una función
        return Lectura(f"de, {pieza.texto}," if pieza.compuesta else f"de {pieza.texto}", True)
    if previo is Tipo.PREFIJO:
        return Lectura(pieza.texto, False)
    return Lectura(f"entre paréntesis, {pieza.texto}, cierra paréntesis,", False)


def _corchete(pieza, previo):
    if previo in OPERANDOS:  # p[y]: índice
        return Lectura(f"en la posición {pieza.texto}", True)
    return Lectura(f"la concatenación de {pieza.texto}", False)


AGRUPACIONES = {Tipo.PARENTESIS: _parentesis, Tipo.CORCHETE: _corchete}


def frase(piezas):
    """Une las piezas: «por» entre dos operandos seguidos; los paréntesis según el contexto."""
    salida, previo = [], None
    for pieza in piezas:
        if pieza.tipo in AGRUPACIONES:
            (texto, aplicada), tipo = AGRUPACIONES[pieza.tipo](pieza, previo), Tipo.VALOR
        else:
            texto, tipo, aplicada = pieza.texto, pieza.tipo, False
        if not aplicada and tipo is not Tipo.OPERADOR and previo in OPERANDOS:
            salida.append("por")
        salida.append(texto)
        previo = tipo
    return re.sub(r"\s+([,;])", r"\1", " ".join(salida)).strip()


_LIMPIEZA = ((r"(,\s*)+", ", "), (r",\s*;", ";"), (r"\s{2,}", " "))


def describir_formula(latex):
    """Descripción verbal de una expresión LaTeX sin los signos de dólar."""
    lector = _Lector(latex)
    piezas = lector.secuencia(None)
    while lector._ver() is not None:  # llaves sueltas: se ignoran
        lector._tomar()
        piezas += lector.secuencia(None)
    texto = frase(piezas)
    for patron, reemplazo in _LIMPIEZA:
        texto = re.sub(patron, reemplazo, texto)
    return texto.strip(" ,;")


def describir(texto):
    """El texto con cada fórmula $…$ sustituida por su descripción verbal."""
    if not isinstance(texto, str):
        return ""
    resultado = _FORMULA.sub(lambda m: describir_formula(m.group(0)[1:-1]), texto)
    return re.sub(r"\s{2,}", " ", resultado).strip()


# ── Voz y portapapeles ─────────────────────────────────────────────────────────

def _powershell(texto):
    seguro = texto.replace("'", "''")
    return ["powershell", "-NoProfile", "-Command",
            ("Add-Type -AssemblyName System.Speech; "
            f"(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('{seguro}')")]


# Por plataforma, voces candidatas en orden de preferencia: (programa, orden).
VOCES = {
    "darwin": [("say", lambda t: ["say", t])],
    "win32": [("powershell", _powershell)],
    "otras": [("spd-say", lambda t: ["spd-say", "-l", "es", t]),
              ("espeak-ng", lambda t: ["espeak-ng", "-v", "es", t]),
              ("espeak", lambda t: ["espeak", "-v", "es", t])],
}


def orden_de_voz(texto, plataforma=None):
    """Comando de la voz del sistema para leer el texto, o None si no hay ninguna."""
    candidatas = VOCES.get(plataforma or sys.platform, VOCES["otras"])
    return next((orden(texto) for programa, orden in candidatas if shutil.which(programa)), None)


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
