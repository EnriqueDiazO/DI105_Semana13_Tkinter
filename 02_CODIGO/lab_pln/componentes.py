"""Controles reutilizables del laboratorio. No cargan pesos ni abren ventanas."""
import sys
import tkinter as tk
from tkinter import ttk

MONO = "Consolas" if sys.platform == "win32" else "DejaVu Sans Mono"
TINTA = "#172440"
COLORES = {"Q": "#ccdefb", "K": "#fce4bf", "V": "#ceebd9", "A": "#e1d8f8", "Z": "#ceebd9"}
GUIA = "00_NOTAS/DI105_Semana_13_Guia_Principal.pdf"
NB = "01_NOTEBOOKS/{}_{}.ipynb"


def ver(parent, texto, *, ancho=970, fuerte=False):
    """Texto de la vista. Las partes entre $…$ se dibujan como fórmulas LaTeX (ver latex.py)."""
    from . import latex

    if latex.tiene_formula(texto):
        img = latex.imagen(parent, texto, color="#302ab1" if fuerte else TINTA,
                           puntos=15 if fuerte else 11, negrita=fuerte)
        if img is not None:
            w = ttk.Label(parent, image=img, text=latex.texto_plano(texto), compound="image")
            w.image = img  # Tk no guarda la referencia: sin esto la imagen desaparece.
            w.pack(anchor="w", pady=(1, 5))
            return formula_accesible(w, texto)
        w = ttk.Label(parent, text=latex.texto_plano(texto), wraplength=ancho, justify="left",
                      style="Section.TLabel" if fuerte else "TLabel")
        w.pack(anchor="w", pady=(1, 5))
        return formula_accesible(w, texto)
    w = ttk.Label(parent, text=texto, wraplength=ancho, justify="left",
                  style="Section.TLabel" if fuerte else "TLabel")
    w.pack(anchor="w", pady=(1, 5))
    return w


_COPIAR = ("<Control-c>", "<Command-c>") if sys.platform == "darwin" else ("<Control-c>",)
_MENU = ("<Button-3>", "<Shift-F10>") + (("<Button-2>",) if sys.platform == "darwin" else ())
# Acción → secuencias de Tk. Para cambiar un atajo basta con editar esta tabla.
TECLAS_FORMULA = {
    "enfocar": ("<FocusIn>",),
    "desenfocar": ("<FocusOut>",),
    "clic": ("<Button-1>",),
    "leer": ("<Return>", "<KP_Enter>", "<space>", "<F2>"),
    "copiar": _COPIAR,
    "menu": _MENU,
}


def formula_accesible(w, texto):
    """Hace que una fórmula se alcance con Tab y se pueda escuchar o copiar.

    Tk no expone sus widgets a los lectores de pantalla; por eso la descripción
    verbal (lectura.describir) se ofrece con la voz del sistema, el portapapeles
    y el evento <<FormulaEnfocada>>, que la ventana muestra en la barra de estado.
    Teclas: Intro, espacio o F2 leen; Ctrl+C (⌘C en macOS) copia; Mayús+F10 o el
    botón derecho abren el menú.
    """
    from . import lectura

    w.descripcion = lectura.describir(texto)
    w.latex = texto
    w.configure(takefocus=True, cursor="hand2", padding=2)

    def leer(_e=None):
        if not lectura.leer(w.descripcion):
            lectura.copiar(w, w.descripcion)
            w.event_generate("<<FormulaSinVoz>>")
        return "break"

    def copiar(_e=None, que="descripcion"):
        lectura.copiar(w, getattr(w, que))
        w.event_generate("<<FormulaCopiada>>")
        return "break"

    menu = tk.Menu(w, tearoff=False)
    for etiqueta, atajo, orden in (("Leer en voz alta", "Intro", leer),
                                   ("Copiar descripción", "", copiar),
                                   ("Copiar LaTeX", "", lambda: copiar(que="latex"))):
        menu.add_command(label=etiqueta, accelerator=atajo, command=orden)

    def abrir_menu(e):
        w.focus_set()
        x = e.x_root if e.x_root else w.winfo_rootx() + 10
        y = e.y_root if e.y_root else w.winfo_rooty() + w.winfo_height()
        menu.tk_popup(x, y)
        return "break"

    def enfocar(_e):
        w.configure(relief="solid")
        w.event_generate("<<FormulaEnfocada>>")

    acciones = {
        "enfocar": enfocar,
        "desenfocar": lambda _e: w.configure(relief="flat"),
        "clic": lambda _e: w.focus_set(),
        "leer": leer,
        "copiar": copiar,
        "menu": abrir_menu,
    }
    for accion, teclas in TECLAS_FORMULA.items():
        for tecla in teclas:
            w.bind(tecla, acciones[accion])
    return w


def cifra(x, precision=6):
    v = float(x)
    if v == float("-inf"):
        return "−∞"
    if v == float("inf"):
        return "+∞"
    return f"{v:.{precision}g}"


def vector(datos):
    return "(" + ", ".join(cifra(x) for x in datos) + ")"


def caja(parent, titulo):
    w = ttk.LabelFrame(parent, text=titulo, padding=6)
    w.pack(side="left", anchor="n", padx=(0, 7), pady=(0, 4))
    return w


class LienzoDesplazable(ttk.Frame):
    """Barras en ambos ejes y rueda local, sin atrapar eventos de otros tabs."""
    def __init__(self, parent):
        super().__init__(parent)
        self.c = tk.Canvas(self, highlightthickness=0, background="#f3f5fd")
        y = ttk.Scrollbar(self, orient="vertical", command=self.c.yview)
        x = ttk.Scrollbar(self, orient="horizontal", command=self.c.xview)
        self.c.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        self.c.grid(row=0, column=0, sticky="nsew")
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.interior = ttk.Frame(self.c, padding=10)
        w = self.c.create_window(0, 0, anchor="nw", window=self.interior)
        self.interior.bind("<Configure>", lambda _: self.c.configure(scrollregion=self.c.bbox("all")))
        self.c.bind("<Configure>", lambda e: self.c.itemconfigure(
            w, width=max(e.width, self.interior.winfo_reqwidth())))
        top = self.winfo_toplevel()
        # Cada instancia sólo actúa si el puntero se encuentra dentro de su lienzo.
        for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            clave = top.bind(evento, self._rueda, add="+")
            self.bind("<Destroy>", lambda e, s=evento, k=clave: self._desligar(e, top, s, k), add="+")

    def _desligar(self, e, top, sec, id_):
        if e.widget == self:
            try:
                top.unbind(sec, id_)
            except tk.TclError:
                pass

    def _rueda(self, e):
        if getattr(e.widget, "winfo_class", lambda: "")() == "Text":
            return
        if str(e.widget).startswith(str(self.c)):
            sentido = -1 if (getattr(e, "num", None) == 4 or e.delta > 0) else 1
            self.c.yview_scroll(2 * sentido, "units")


def enlaces(parent, app, seccion, *, notas=GUIA, video="03",
            codigo="02_CODIGO/lab_pln/casos_guia.py", notebook="02_atencion",
            resuelto=None, video_titulo=None):
    f = ttk.LabelFrame(parent, text="Material de estudio · " + seccion, padding=5)
    f.pack(anchor="w", fill="x", pady=(5, 6))
    datos = [
        ("Abrir notas", notas),
        ("Ejemplo resuelto", resuelto or notas),
        (video_titulo or "Ver video " + video, f"05_VIDEOS/{video}/video_final.mp4"),
        ("Consultar código", codigo),
        ("Abrir notebook", notebook if "/" in notebook else f"01_NOTEBOOKS/{notebook}.ipynb"),
    ]
    for t, p in datos:
        ttk.Button(f, text=t, command=lambda p=p: app._recurso(p)).pack(side="left", padx=(0, 5))
    return f


class Malla:
    """Matriz de etiquetas seleccionables con filas/columnas que pueden marcarse."""
    def __init__(self, parent, nombre, m, *, tags=None, coltags=None, comando=None, ancho=8):
        self.m = m
        self.titulo = nombre
        dims = tuple(m.shape)
        self.frame = caja(parent, f"{nombre} · {' × '.join(map(str, dims))}")
        self.dims = dims
        self.fondo = COLORES.get(nombre.rstrip("ᵀ₁₂"), "#f3f5fd")
        self.cells = {}
        if not dims:
            ttk.Label(self.frame, text=cifra(m)).pack()
            return
        if len(dims) == 1:
            m = m[None, :]
        self.m = m
        nr, nc = m.shape
        # Un signo, punto decimal o exponente puede exceder el ancho pedido
        # por la ficha. Conserva todo el número y deja desplazar el lienzo.
        ancho = max(ancho, max(len(cifra(v, 5)) for fila in m for v in fila))
        if tags is not None:
            for i, token in enumerate(tags[:nr]):
                ttk.Label(self.frame, text=token, padding=(1, 1, 3, 1)).grid(row=i+1, column=0, sticky="e")
        for j in range(nc):
            nombre_col = coltags[j] if coltags is not None and j < len(coltags) else str(j+1)
            ttk.Label(self.frame, text=nombre_col, anchor="center").grid(row=0, column=j+1, sticky="ew")
        for i in range(nr):
            for j in range(nc):
                color = "#d6dae3" if float(m[i, j]) == float("-inf") else self.fondo
                w = tk.Label(self.frame, text=cifra(m[i, j], 5), width=ancho, padx=1, pady=3,
                             background=color, foreground=TINTA, font=(MONO, 10),
                             cursor="hand2" if comando else "arrow", takefocus=bool(comando),
                             highlightthickness=1, highlightbackground=color)
                w.grid(row=i+1, column=j+1, padx=1, pady=1)
                self.cells[i, j] = w, color
                if comando:
                    cb = lambda _, i=i, j=j: comando(i, j)
                    w.bind("<Button-1>", cb)
                    w.bind("<Return>", cb)
                    w.bind("<space>", cb)

    def marcar(self, *, fila=None, columna=None, celda=None):
        for (i, j), (w, bg) in self.cells.items():
            on = (fila is not None and i == fila or columna is not None and j == columna)
            color = "#a9d2f6" if fila is not None else "#ffd19a"
            if on or (i, j) == celda:
                bg = "#c2a6f4" if (i, j) == celda else color
            w.configure(bg=bg, highlightbackground=("#6449a6" if (i, j) == celda else bg))


def combo(parent, var, opciones, comando, *, width=16):
    w = ttk.Combobox(parent, textvariable=var, values=opciones, state="readonly", width=width)
    w.bind("<<ComboboxSelected>>", lambda _: comando())
    w.pack(side="left", padx=(0, 6))
    return w


def borrar(frame):
    for w in frame.winfo_children():
        w.destroy()


def productos(a, b):
    prods = a * b
    terminos = " + ".join(f"({cifra(x)} × {cifra(y)})" for x, y in zip(a, b))
    return terminos + " = " + " + ".join(cifra(x) for x in prods) + " = " + cifra(prods.sum())
