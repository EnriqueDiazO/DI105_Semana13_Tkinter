"""Autoatención, máscaras, atención cruzada y cabezas sobre el núcleo de S13."""
from math import isfinite
import tkinter as tk
from tkinter import ttk

from . import casos_guia as cg
from .componentes import (LienzoDesplazable, Malla, MONO, borrar, cifra, combo, enlaces,
                          productos, vector, ver)

ETAPAS = {"S": "S · puntuaciones escaladas", "M": "M · máscara aditiva",
          "L": "L · S + M", "E": "E · exp(L − máximo)", "D": "D · suma por fila",
          "A": "A · distribución", "Z": "Z · mezcla de valores"}
CASO = "la célula recibe"


def matricial(texto):
    try:
        filas = [[float(x) for x in s.split()] for s in texto.strip().splitlines() if s.strip()]
    except ValueError as e:
        raise ValueError("Escribe números con punto decimal y separados por espacios.") from e
    if not filas or not filas[0] or any(len(f) != len(filas[0]) for f in filas):
        raise ValueError("Cada matriz debe tener filas no vacías del mismo ancho.")
    if len(filas) > 8 or len(filas[0]) > 8:
        raise ValueError("El editor didáctico admite hasta 8 filas y 8 columnas por matriz.")
    if any(not isfinite(v) for f in filas for v in f):
        raise ValueError("No se admiten NaN ni infinitos en las entradas.")
    return filas


def visor(parent, trace, tokens, titulo="A", i=0, *, claves=None, valores=True, elegir=None):
    """Figura inmutable por actualización, con celda seleccionable y ejes nombrados."""
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    from matplotlib.patches import Rectangle
    import numpy as np

    claves = claves or tokens
    m = trace[titulo].detach().cpu().numpy()
    fig = Figure(figsize=(7.9, 2.9), dpi=100, layout="constrained", facecolor="#f3f5fd")
    ax, con = fig.subplots(1, 2, gridspec_kw={"width_ratios": [1.25, 1]})
    cmap = "Purples" if titulo == "A" else "coolwarm"
    import matplotlib
    c = matplotlib.colormaps[cmap].with_extremes(bad="#d6dae3")
    visible = np.ma.masked_invalid(m)
    if titulo in {"A", "S"}:
        visible = np.ma.masked_where(~trace["permitida"].cpu().numpy(), visible)
    kw = {"vmin": 0, "vmax": 1} if titulo == "A" else {}
    img = ax.imshow(visible, aspect="auto", cmap=c, **kw)
    if img:
        fig.colorbar(img, ax=ax, fraction=.042, pad=.03, label="peso" if titulo == "A" else "puntuación")
    ax.set_xticks(range(len(claves)), claves, rotation=32, ha="right", fontsize=8)
    ax.set_yticks(range(len(tokens)), tokens, fontsize=8)
    ax.set_xlabel("Claves · gris = bloqueada", fontsize=8)
    ax.set_ylabel("Consultas", fontsize=8)
    ax.set_title("A · pesos normalizados" if titulo == "A" else "S · puntuación escalada", fontsize=10)
    n, d = visible.shape
    ax.add_patch(Rectangle((-.5, i-.5), d, 1, fill=False, color="#e19213", lw=1.5))
    if n*d <= 36:
        for u in range(n):
            for j in range(d):
                v = m[u,j]
                ax.text(j, u, "×" if visible.mask is not np.ma.nomask and visible.mask[u,j] else f"{v:.2f}",
                        ha="center", va="center", fontsize=8, color="#192440" if v < .55 or titulo != "A" else "white")

    weights = trace["A"][i].detach().cpu().tolist()
    con.axis("off")
    con.set_xlim(0, 1)
    con.set_ylim(-.5, len(weights)-.5)
    yy = (len(weights)-1)/2
    con.text(0.03, yy, tokens[i], va="center", fontsize=9, color="#1c4c91")
    for j, (word, w) in enumerate(zip(claves, weights, strict=True)):
        y = len(weights)-1-j
        if w > 0:
            con.plot([.25, .65], [yy, y], lw=.6+6*w, alpha=.42+.5*w,
                     solid_capstyle="round", color="#6540b8", zorder=2)
        else:
            con.plot([.25, .65], [yy, y], lw=.6, ls=":", color="#aab1c1", zorder=1)
        con.text(.69, y, f"{word}  {w:.3f}", fontsize=8, va="center")
    con.set_title("Consulta → claves · ancho = peso de A", fontsize=10)
    if valores:
        fig.supxlabel(f"Z de {tokens[i]}  =  {vector(trace['Z'][i])}", fontsize=8)
    cv = FigureCanvasTkAgg(fig, master=parent)
    cv.draw()
    cv.get_tk_widget().pack(anchor="w", fill="x")
    if elegir:
        def click(e):
            if e.inaxes is ax and e.xdata is not None and e.ydata is not None:
                f, col = round(e.ydata), round(e.xdata)
                if 0 <= f < len(tokens) and 0 <= col < len(claves):
                    elegir(f, col)
        cv.mpl_connect("button_press_event", click)
    return cv


class Etapas:
    def __init__(self, parent, app, modo="propia"):
        self.modo, self.app = modo, app
        self.sc = LienzoDesplazable(parent)
        self.sc.pack(fill="both", expand=True)
        self.f = f = self.sc.interior
        self.idx = 0
        self._reloj = None
        self._espera = None
        self.seleccion = (1, 0)
        self.tr = None
        self.ciclo = False
        self.mask = tk.StringVar(value="Libre")
        self.tipo = tk.StringVar(value="Ejemplo de la guía")
        self.cabeza = tk.StringVar(value="Cabeza 1")
        self.grafica = tk.StringVar(value="A")
        self.vel = tk.IntVar(value=1050)
        titulo, sec = {"propia": ("Autoatención paso a paso", "Guía S13 · §§4.1–4.6 · casos 1, 3 y 9"),
                       "cruzada": ("Atención cruzada", "Guía S13 · §5.2 · caso 5"),
                       "cabezas": ("Dos cabezas de atención y su proyección", "Guía S13 · §5.1 · caso 4")}[modo]
        ver(f, titulo + "  |  Modo matemático", fuerte=True)
        
        barra = ttk.Frame(f)
        barra.pack(anchor="w", pady=(0, 4))
        for nom, cb in [("Cargar ejemplo de la guía", self.cargar), ("Calcular todo", self.calcular),
                        ("Paso anterior", lambda: self.saltar(-1)), ("Paso siguiente", lambda: self.saltar(1)),
                        ("Reproducir", self.play), ("Pausar", self.pause), ("Restablecer", self.reset)]:
            ttk.Button(barra, text=nom, command=cb).pack(side="left", padx=(0,4))
        ops = ttk.Frame(f)
        ops.pack(anchor="w", pady=(0, 3))
        ttk.Label(ops, text="Intervalo por paso (ms) ").pack(side="left")
        ttk.Scale(ops, from_=350, to=2400, variable=self.vel, length=105).pack(side="left", padx=(0, 8))
        self.ve = tk.StringVar()
        ttk.Label(ops, textvariable=self.ve, width=5).pack(side="left", padx=(0, 10))
        self.vel.trace_add("write", lambda *_: self.ve.set(str(self.vel.get())))
        self.vel.set(1050)
        self.editores = {}
        self.nombre_tokens = tk.StringVar(value=CASO)
        if modo == "propia":
            combo(ops, self.mask, ("Libre", "Causal"), self.calcular, width=9)
            combo(ops, self.tipo, ("Ejemplo de la guía", "Proyecciones distintas"), self.cargar, width=20)
            self.base = tk.BooleanVar(value=True)
            ttk.Checkbutton(ops, text="Escalar por √d_k", variable=self.base,
                            command=self.calcular).pack(side="left")
            self.expand = tk.BooleanVar(value=False)
            ttk.Checkbutton(ops, text="Editar entradas", command=self._alternar,
                            variable=self.expand).pack(side="left", padx=6)
        elif modo == "cabezas":
            combo(ops, self.cabeza, ("Cabeza 1", "Cabeza 2"), self.calcular, width=11)
            ver(f, "X → cabeza 1 y cabeza 2 → [Z₁ | Z₂] → W_O → O. La selección cambia sólo la cabeza que se inspecciona.")
        else:
            ver(f, "Dos consultas de destino y tres claves/valores de la fuente. Los ejes no tienen la misma longitud.")
        self.entrada_pos = ttk.Frame(f)
        self.entradas = ttk.Frame(self.entrada_pos)
        self.entrada_pos.pack(fill="x")
        if modo == "propia":
            for nombre in ("X", "W_Q", "W_K", "W_V"):
                cap = ttk.LabelFrame(self.entradas, text=nombre, padding=3)
                cap.pack(side="left", anchor="n", padx=(0,5))
                w = tk.Text(cap, height=3, width=14, font=(MONO,10), undo=True, wrap="none")
                w.pack()
                w.bind("<KeyRelease>", self.edicion)
                w.bind("<<Paste>>", self.edicion)
                self.editores[nombre] = w
            cap = ttk.LabelFrame(self.entradas, text="Etiquetas de fila", padding=3)
            cap.pack(side="left", anchor="n")
            ttk.Entry(cap, textvariable=self.nombre_tokens, width=22).pack()
            self.nombre_tokens.trace_add("write", self.edicion)
        self.error = tk.StringVar()
        ttk.Label(f, textvariable=self.error, foreground="#a12d28", padding=(0,1)).pack(anchor="w")
        self.botones_pasos = ttk.Frame(f)
        self.botones_pasos.pack(anchor="w")
        self.construccion = ttk.Frame(f)
        self.construccion.pack(anchor="w", fill="x", pady=(5, 0))
        self.plots = ttk.Frame(f)
        self.plots.pack(anchor="w", fill="x")
        enlaces(f, app, sec, video="06" if modo != "propia" else "03")
        self.sc.bind("<Destroy>", self._limpiar)
        self.cargar()

    def _alternar(self):
        if self.expand.get():
            self.entradas.pack(anchor="w", pady=(1,3))
        else:
            self.entradas.pack_forget()

    def _limpiar(self, e):
        if e.widget == self.sc:
            self.pause()
            if self._espera is not None:
                self.sc.after_cancel(self._espera)

    def edicion(self, *_):
        self.pause()
        if self._espera is not None:
            self.sc.after_cancel(self._espera)
        self._espera = self.sc.after(350, self._actualizar)

    def _actualizar(self):
        self._espera = None
        self.calcular()

    def cargar(self):
        self.pause()
        if self.modo == "propia":
            t = cg.historica() if self.tipo.get() == "Ejemplo de la guía" else cg.proyecciones_distintas()
            for k, w in self.editores.items():
                w.delete("1.0", "end")
                w.insert("1.0", "\n".join(" ".join(cifra(x) for x in row) for row in t[k]))
            self.nombre_tokens.set(CASO)
        self.calcular()

    def reset(self):
        self.idx, self.seleccion = 0, (1,0)
        self.mask.set("Libre")
        self.tipo.set("Ejemplo de la guía")
        self.cabeza.set("Cabeza 1")
        self.grafica.set("A")
        if self.modo == "propia":
            self.base.set(True)
        self.cargar()

    def calcular(self):
        if self._espera is not None:
            self.sc.after_cancel(self._espera)
            self._espera = None
        try:
            if self.modo == "propia":
                a = {k: matricial(w.get("1.0","end")) for k,w in self.editores.items()}
                t = cg.self_attention(*a.values(), causal=self.mask.get()=="Causal", escalada=self.base.get())
                labels = self.nombre_tokens.get().split()
                self.queries = self.keys = labels if len(labels) == len(a["X"]) else [f"t{i+1}" for i in range(len(a["X"]))]
            elif self.modo == "cabezas":
                self.multi = cg.dos_cabezas()
                t = self.multi["cabezas"][int(self.cabeza.get()[-1])-1]
                self.queries = self.keys = CASO.split()
            else:
                t = cg.cruzada()
                self.queries = ["destino 1", "destino 2"]
                self.keys = CASO.split()
        except (ValueError, AssertionError, RuntimeError) as e:
            self.error.set(f"Entrada no válida · {e} · Se conserva el último cálculo.")
            return False
        self.error.set("")
        self.tr = t
        if self.modo == "cruzada":
            ts = {**t, "X": t["X_d"]}
            pasos = cg.pasos(ts)
            for j in range(3):
                k, _, _, out, op, _ = pasos[j]
                x = "X_d" if j == 0 else "X_f"
                w = "W_"+k
                pasos[j] = (k, f"{k} = {x} {w}", ((x,t[x]),(w,t[w])),out,op,
                             "La consulta sale del destino." if j==0 else "La clave o valor sale de la fuente.")
            self.etapas = pasos
        else:
            self.etapas = cg.pasos(t)
        if self.modo == "cabezas":
            m = self.multi
            self.etapas += [
                ("C", r"$C = [\,Z_1 \mid Z_2\,]$", (("Z₁",m["cabezas"][0]["Z"]), ("Z₂",m["cabezas"][1]["Z"])),
                 m["C"], "unir", "Cada fila conserva las dos salidas, una a continuación de la otra."),
                ("O", r"$O = C\,W_O$", (("C",m["C"]),("W_O",m["W_O"])),m["O"], "producto",
                 "W_O mezcla características de ambas cabezas, no tokens adicionales.")]
        self.idx = min(self.idx, len(self.etapas)-1)
        self.dibujar()
        return True

    def ir(self, i):
        self.idx = max(0, min(i, len(self.etapas)-1))
        self.dibujar()

    def saltar(self, delta):
        self.pause()
        self.ir(self.idx + delta)

    def play(self):
        if self._reloj is None and self.tr is not None:
            if self.idx == len(self.etapas)-1:
                self.ir(0)
            self.ciclo = True
            self._reloj = self.sc.after(self.vel.get(), self._tick)

    def _tick(self):
        self._reloj = None
        if self.ciclo and self.idx < len(self.etapas)-1:
            self.ir(self.idx+1)
            if self.idx < len(self.etapas)-1:
                self._reloj = self.sc.after(self.vel.get(), self._tick)
            else:
                self.ciclo = False

    def pause(self):
        self.ciclo = False
        if self._reloj is not None:
            self.sc.after_cancel(self._reloj)
            self._reloj = None

    def dibujar(self):
        borrar(self.botones_pasos)
        borrar(self.construccion)
        borrar(self.plots)
        for j,p in enumerate(self.etapas):
            ttk.Button(self.botones_pasos, text=f"{j+1} · {p[0]}" + ("  ◀" if j==self.idx else ""),
                       command=lambda j=j: (self.pause(),self.ir(j))).pack(side="left", padx=(0,3))
        nombre, formula, entradas, resultado, op, frase = self.etapas[self.idx]
        if nombre == "S" and self.tr["escala"] == 1.0 and self.tr["Q"].shape[1] != 1:
            formula = r"$S = P$ (sin escalado en este contraste)"
        ver(self.construccion, f"{self.idx+1} de {len(self.etapas)}  ·  {formula}", fuerte=True)
        ver(self.construccion, frase)
        fila = ttk.Frame(self.construccion)
        fila.pack(anchor="w")
        self.ims = [Malla(fila, k, m, ancho=7) for k,m in entradas]
        etiquetas = self.queries if resultado.shape[0] == len(self.queries) else self.keys
        columnas = self.keys if nombre in {"P","S","A"} else None
        self.out = Malla(fila, nombre, resultado, tags=etiquetas, coltags=columnas, comando=self.sel, ancho=7)
        self.detalle = ver(self.construccion, "", ancho=980)
        self.sel(min(self.seleccion[0], resultado.shape[0]-1), min(self.seleccion[1], resultado.shape[1]-1))

    def sel(self, i, j):
        self.seleccion = (i,j)
        nombre, _, ent, result, op, _ = self.etapas[self.idx]
        self.out.marcar(celda=(i,j))
        if op == "producto":
            izq, der = self.ims
            izq.marcar(fila=i)
            der.marcar(columna=j)
            texto = productos(ent[0][1][i], ent[1][1][:,j])
        elif op == "escala":
            self.ims[0].marcar(celda=(i,j))
            texto = f"{cifra(self.tr['P'][i,j])} / {cifra(self.tr['escala'])} = {cifra(result[i,j])}"
        elif op == "softmax":
            for m in self.ims:
                m.marcar(fila=i)
            t = self.tr
            nota = "La clave está permitida." if t["permitida"][i,j] else "La máscara bloquea esta clave: e^(−∞) = 0."
            texto = (f"{nota}   L = {vector(t['L'][i])}   ·   máx L = {cifra(t['max'][i,0])}\n"
                     f"E = exp(L − máx L) = {vector(t['E'][i])}   ·   D = {cifra(t['D'][i,0])}\n"
                     f"{cifra(t['E'][i,j])} / {cifra(t['D'][i,0])} = {cifra(result[i,j])}"
                     f"   ·   Suma de la fila A = {cifra(result[i].sum())}")
        else:
            d = ent[0][1].shape[-1]
            idx, col = (0,j) if j < d else (1,j-d)
            for k, im in enumerate(self.ims):
                im.marcar(celda=(i,col) if k == idx else None)
            texto = f"Se copia la coordenada {col+1} de Z{idx+1} en la columna {j+1} de C: {cifra(result[i,j])}"
        self.detalle.configure(text=f"{nombre}[{i+1}, {j+1}]  ·  {texto}")
        if self.idx >= 3 and nombre in {"P","S","A","Z","C","O"}:
            borrar(self.plots)
            bar = ttk.Frame(self.plots)
            bar.pack(anchor="w")
            ttk.Label(bar, text="Visualización  ").pack(side="left")
            combo(bar, self.grafica, ("A", "S"), lambda: self.sel(i,j), width=4)
            ttk.Label(bar, text="·  Azul = fila   Naranja = columna   Morado = salida.").pack(side="left")
            visor(self.plots, self.tr, self.queries, self.grafica.get(), min(i,len(self.queries)-1),
                  claves=self.keys, elegir=lambda x,y: self.sel(x, min(y,result.shape[1]-1)))


class Mascaras:
    def __init__(self, parent, app):
        sc = LienzoDesplazable(parent)
        sc.pack(fill="both", expand=True)
        f = sc.interior
        self.ts = cg.cuatro_mascaras()
        ver(f, "Cuatro máscaras sobre la misma frase  |  Modo matemático", fuerte=True)
        ver(f, "La última posición es PAD. Bloquear su clave no elimina su fila de consulta; en la pérdida se ignoran destinos PAD.")
        bar=ttk.Frame(f)
        bar.pack(anchor="w", pady=4)
        self.var=tk.StringVar(value=ETAPAS["A"])
        self.i=tk.IntVar(value=2)
        combo(bar,self.var,tuple(ETAPAS.values()),self.refrescar,width=25)
        ttk.Label(bar,text="Consulta  ").pack(side="left")
        combo(bar,self.i,(1,2,3,4),self.refrescar,width=3)
        self.contenido=ttk.Frame(f)
        self.contenido.pack(fill="x")
        enlaces(f,app,"Guía S13 · §4.4 · caso 2", video="06")
        self.refrescar()

    def refrescar(self):
        borrar(self.contenido)
        etapa=next(k for k,v in ETAPAS.items() if v==self.var.get())
        i=self.i.get()-1
        labels=CASO.split()+["PAD"]
        for idx,(k,tr) in enumerate(self.ts.items()):
            g=ttk.LabelFrame(self.contenido, text=k, padding=6)
            g.grid(row=idx//2,column=idx%2,sticky="nw",padx=(0,10),pady=(0,6))
            fv=ttk.Frame(g)
            fv.pack(anchor="w")
            m=Malla(fv, etapa, tr[etapa], tags=labels, coltags=labels if etapa not in {"D","Z"} else None,
                    comando=lambda f,_: (self.i.set(f+1), self.refrescar()), ancho=6)
            m.marcar(fila=i)
            bloqueadas=[l for l,ok in zip(labels,tr["permitida"][i]) if not ok]
            ver(g,"Bloqueadas en esta fila: " + (", ".join(bloqueadas) or "ninguna"),ancho=370)
            ver(g,f"D = {cifra(tr['D'][i,0])}   ·   ΣA = {cifra(tr['A'][i].sum())}   ·   Z = {vector(tr['Z'][i])}",ancho=370)


def montar_atencion(parent, app):
    tabs = ttk.Notebook(parent)
    tabs.pack(fill="both", expand=True)
    app.at_tabs=tabs
    for nombre, clase, args in [
        ("Autoatención paso a paso", Etapas, ("propia",)), ("Máscaras", Mascaras, ()),
        ("Atención cruzada", Etapas, ("cruzada",)), ("Multi-Head Attention", Etapas, ("cabezas",))]:
        f=ttk.Frame(tabs)
        tabs.add(f,text=nombre)
        app._opcional(tabs, f, lambda f=f, clase=clase, args=args: clase(f,app,*args))
