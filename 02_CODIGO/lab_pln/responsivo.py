"""Ajustes para que las vistas se adapten al ancho de la ventana.

No cambia cómo se construye cada vista: escucha los cambios de tamaño de los
marcos y, sólo cuando hace falta,
  · reparte en varias filas los controles de una barra que ya no caben
    (y vuelve a la fila original cuando hay espacio);
  · ajusta el ancho de ajuste de línea de los textos largos al espacio visible.
"""
import tkinter as tk

MARGEN = 12
ANCHO_LECTURA = 1100  # Más allá de esto una línea de texto se lee mal.
_TEXTOS = ("TLabel", "Label")
_flujo = {}      # marco -> (hijos en orden de empaquetado, opciones de pack, fill original)


def activar(root):
    """Se llama una vez: cubre también las vistas que se montan o rehacen después."""
    for clase in ("TFrame", "Frame", "TLabelframe", "Labelframe"):
        root.bind_class(clase, "<Configure>", _al_cambiar, add="+")
        root.bind_class(clase, "<Destroy>", _al_destruir, add="+")


def _al_destruir(evento):
    """Libera el estado de un marco destruido para no retener widgets muertos."""
    _flujo.pop(evento.widget, None)


def _pixeles(w, valor):
    """Convierte una dimensión de Tk a píxeles.

    Tk 8.6 devuelve las dimensiones como ``_tkinter.Tcl_Obj`` y admite unidades
    («2c», «1i»), así que ``int()`` no sirve; ``winfo_pixels`` acepta ambas.
    """
    return w.winfo_pixels(str(valor or 0))


def _al_cambiar(evento):
    marco = evento.widget
    if isinstance(marco, str) or not marco.winfo_exists():
        return
    try:
        _ajustar_textos(marco)
        _ajustar_barra(marco)
    except tk.TclError:
        pass  # El marco se destruyó mientras se procesaba el evento.


def _ancho_visible(w):
    """Ancho útil de w, recortado por el lienzo desplazable que lo contenga."""
    ancho = w.winfo_width()
    padre = w.master
    while padre is not None:
        if isinstance(padre, tk.Canvas):
            ancho = min(ancho, padre.winfo_width() - (w.winfo_rootx() - padre.winfo_rootx()))
            break
        padre = padre.master
    return ancho


def _ajustar_textos(marco):
    disponible = _ancho_visible(marco) - 2 * MARGEN
    if disponible < 100:
        return
    for hijo in marco.pack_slaves():
        if hijo.winfo_class() not in _TEXTOS or hijo.pack_info().get("side") not in ("top", None):
            continue
        actual = _pixeles(hijo, hijo.cget("wraplength"))
        if not actual:
            continue
        nuevo = max(240, min(disponible, ANCHO_LECTURA))
        if abs(nuevo - actual) > 8:
            hijo.configure(wraplength=nuevo)


def _candidata(marco, hijos):
    if len(hijos) < 2 or marco.winfo_manager() != "pack":
        return False
    for h in hijos:
        info = h.pack_info()
        if info.get("side") not in ("left", "right") or info.get("expand") in (1, True, "1"):
            return False
        if info.get("fill") in ("y", "both"):
            return False
    return True


def _necesario(hijos, infos):
    total = 0
    for h, info in zip(hijos, infos):
        total += h.winfo_reqwidth() + _relleno(info.get("padx", 0))
    return total


def _relleno(valor):
    if isinstance(valor, (tuple, list)):
        return sum(int(v) for v in valor)
    return 2 * int(valor or 0)


def _ajustar_barra(marco):
    estado = _flujo.get(marco)
    if estado is None:
        hijos = marco.pack_slaves()
        if not _candidata(marco, hijos):
            return
        infos = [h.pack_info() for h in hijos]
        ancho = _ancho_visible(marco)
        if ancho <= 1 or _necesario(hijos, infos) <= ancho:
            return
        _entrar(marco, hijos, infos)
        return
    hijos, infos, fill = estado
    if marco.pack_slaves() or not all(h.winfo_exists() for h in hijos):
        _salir(marco)  # La vista añadió o quitó controles: se vuelve a evaluar desde cero.
        return
    if _necesario(hijos, infos) <= _ancho_visible(marco) - 4:
        _salir(marco)
    else:
        _colocar(marco, hijos, infos)


def _entrar(marco, hijos, infos):
    fill = marco.pack_info().get("fill", "none")
    for h in hijos:
        h.pack_forget()
    marco.pack_propagate(False)
    if fill not in ("x", "both"):
        marco.pack_configure(fill="x")
    _flujo[marco] = (hijos, infos, fill)
    _colocar(marco, hijos, infos)


def _salir(marco):
    hijos, infos, fill = _flujo.pop(marco)
    for h in hijos:
        if h.winfo_exists():
            h.place_forget()
    marco.pack_propagate(True)
    if fill not in ("x", "both"):
        marco.pack_configure(fill=fill)
    for h, info in zip(hijos, infos):
        if h.winfo_exists():
            info = {k: v for k, v in info.items() if k != "in"}
            h.pack(in_=marco, **info)


def _colocar(marco, hijos, infos):
    """Los de la izquierda en su orden y después los que estaban a la derecha."""
    orden = [(h, i) for h, i in zip(hijos, infos) if i.get("side") == "left"]
    orden += [(h, i) for h, i in zip(hijos, infos) if i.get("side") == "right"][::-1]
    ancho = max(_ancho_visible(marco), 1)
    x = y = alto_fila = 0
    for h, info in orden:
        izq = info.get("padx", 0)
        izq, der = (izq if isinstance(izq, (tuple, list)) else (izq, izq))
        w, a = h.winfo_reqwidth(), h.winfo_reqheight()
        if x and x + int(izq) + w > ancho:
            x, y, alto_fila = 0, y + alto_fila + 4, 0
        h.place(in_=marco, x=x + int(izq), y=y)
        x += int(izq) + w + int(der)
        alto_fila = max(alto_fila, a)
    alto = y + alto_fila
    if _pixeles(marco, marco.cget("height")) != alto:
        marco.configure(height=alto)



_cuadernos = []


def pestanas(notebook, relleno=(10, 7), minimo=3):
    """Ajusta el relleno de las pestañas (y, si no basta, un punto la letra) para que no se corten.

    El estilo de las pestañas es común: se usa el valor que necesite el cuaderno más apretado.
    """
    from tkinter import font as tkfont, ttk

    estilo = ttk.Style(notebook)
    _cuadernos[:] = [nb for nb in _cuadernos if nb.winfo_exists()]
    _cuadernos.append(notebook)
    base = tkfont.Font(font=estilo.lookup(".", "font")).actual()

    def holgura(letra, nb):
        textos = [nb.tab(t, "text") for t in nb.tabs()]
        libre = nb.winfo_width() - sum(letra.measure(t) for t in textos) - 8 * len(textos)
        return libre // (2 * max(len(textos), 1))

    def ajustar(_evento=None):
        visibles = [nb for nb in _cuadernos if nb.winfo_exists() and nb.winfo_width() > 1]
        if not visibles:
            return
        normal = tkfont.Font(family=base["family"], size=base["size"])
        horizontal = min(holgura(normal, nb) for nb in visibles)
        letra = (base["family"], base["size"])
        if horizontal < minimo:
            menor = tkfont.Font(family=base["family"], size=base["size"] - 1)
            horizontal = min(holgura(menor, nb) for nb in visibles)
            letra = (base["family"], base["size"] - 1)
        horizontal = max(minimo, min(relleno[0], horizontal))
        estilo.configure("TNotebook.Tab", padding=(horizontal, relleno[1]), font=letra)

    notebook.bind("<Configure>", ajustar, add="+")
