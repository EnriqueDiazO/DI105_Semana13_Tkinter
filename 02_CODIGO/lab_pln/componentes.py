"""Controles reutilizables del laboratorio. No cargan pesos ni abren ventanas."""
import sys
import tkinter as tk
from tkinter import ttk

# Tipografías del sistema: Segoe/Consolas en Windows, Helvetica Neue/Menlo en macOS
# y DejaVu en Linux (incluida la imagen Docker).
SANS, MONO = {"win32": ("Segoe UI", "Consolas"),
              "darwin": ("Helvetica Neue", "Menlo")}.get(sys.platform, ("DejaVu Sans", "DejaVu Sans Mono"))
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
            return w
        texto = latex.texto_plano(texto)
    w = ttk.Label(parent, text=texto, wraplength=ancho, justify="left",
                  style="Section.TLabel" if fuerte else "TLabel")
    w.pack(anchor="w", pady=(1, 5))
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
            num = getattr(e, "num", None)
            if num not in (4, 5) and not e.delta:
                return  # macOS envía eventos de trackpad con delta 0: no implican dirección.
            sentido = -1 if (num == 4 or e.delta > 0) else 1
            # En macOS cada gesto del trackpad produce muchos eventos pequeños.
            self.c.yview_scroll((1 if sys.platform == "darwin" else 2) * sentido, "units")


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
