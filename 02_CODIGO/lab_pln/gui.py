"""Interfaz Tk/ttk del laboratorio. Las tareas no escriben widgets."""
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
import os
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser

from .componentes import LienzoDesplazable, enlaces, ver
from .exportacion import exportar
from .inferencia import (Cancelado, EJEMPLOS, GPT_ENTRENADO, MODELOS,
                         demo_original, didactica, ejecutar)
from .ayuda import ayuda
from .responsivo import activar as activar_responsivo, pestanas
from .rutas import RAIZ

AZUL, AZUL_OSCURO, TINTA = "#4b4dff", "#302ab1", "#101b33"
FONDO, BORDE, MUTED = "#f3f5fd", "#d8ddec", "#4d5871"
VERDE, NARANJA, BLANCO = "#2e7d32", "#e0a143", "#ffffff"
SANS = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"
MONO = "Consolas" if sys.platform == "win32" else "DejaVu Sans Mono"
MODO_MANUAL = "Ejemplo numérico didáctico"
MODO_ORIGINAL = "Prototipo S13 · sin entrenar"
MODO_FORWARD = "Último MiniGPT ejecutado"
LAVANDA, LAVANDA_CLARA = "#e1e5f7", "#eef0fb"  # estados de paso y pulsado
AYUDA = {
    "Clasificación temática": "Una frase → biología o astronomía. Las dos clases son forzadas.",
    "Similitud léxica": "Una palabra → cinco vecinos. Dos palabras → su coseno. Sólo vocabulario conocido.",
    "Predicción Word2Vec": "CBOW: dos vecinos → centro. Skip-gram: un centro → vecinos. No continúa la frase.",
    "Siguiente token y generación": "Un prefijo → candidatos del primer paso y continuación voraz local.",
}
VIDEOS = [
    ("01", "Aplicaciones de PLN"), ("02", "De recurrencia a atención"),
    ("03", "Atención paso a paso"), ("04", "Del mecanismo al Transformer"),
    ("05", "Un pequeño modelo tipo GPT"),
    ("06", "Laboratorio interactivo de autoatención y Transformers"),
    ("07", "Redes densas · de la neurona a la regresión"),
    ("08", "Convolucionales · de las ventanas a los dígitos"),
    ("09", "Inicio, material y ruta de estudio"),
]


def _rellenar(widget, texto):
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    widget.insert("1.0", texto)
    widget.configure(state="disabled")


def _abrir(ruta):
    if not ruta.exists():
        raise FileNotFoundError(f"No encuentro {ruta.name}. Comprueba que descargaste el repositorio completo.")
    if sys.platform == "win32":
        os.startfile(ruta)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(ruta)])
    else:
        subprocess.Popen(["xdg-open", str(ruta)])


class Laboratorio:
    def __init__(self, root):
        self.root = root
        self.cola = Queue()
        self.evento = None
        self.trabajador = None
        self.destino = None
        self.salida = None
        self.inspeccion = None
        self.gpt = None
        self.tick_id = None
        self.cerrado = False
        self._estilo()
        activar_responsivo(root)
        root.title("Laboratorio Interactivo de Arquitecturas de Redes Neuronales Profundas — DI105")
        root.geometry("1220x835")
        root.minsize(870, 620)
        root.configure(bg=FONDO)
        root.protocol("WM_DELETE_WINDOW", self.cerrar)

        cab = tk.Frame(root, bg=TINTA, padx=20, pady=9)
        cab.pack(fill="x")
        tk.Label(cab, text="DI105  /  COCID  /  ARQUITECTURAS DEL CURSO", font=(SANS, 10, "bold"),
                 fg="#a9adff", bg=TINTA).pack(anchor="w")
        tk.Label(cab, text="Laboratorio Interactivo de Redes Neuronales Profundas",
                 font=(SANS, 19, "bold"), fg=BLANCO, bg=TINTA).pack(anchor="w")
        tk.Label(cab, text="Modo matemático y modo aplicado  ·  Trabaja con el cálculo y los modelos del curso",
                 font=(SANS, 11), fg="#dde1fb", bg=TINTA).pack(anchor="w", pady=(3, 0))

        self.secciones = ttk.Notebook(root)
        self.secciones.pack(fill="both", expand=True, padx=12, pady=(8, 0))
        self.paginas = {}
        self.vistas = {}
        for nombre in ("Inicio", "Redes densas", "Convolucionales", "Recurrentes", "PLN",
                       "Atención", "Transformers", "Generación", "Material"):
            f = ttk.Frame(self.secciones, padding=(3, 3))
            self.secciones.add(f, text=nombre)
            self.paginas[nombre] = f

        pestanas(self.secciones)
        self.tabs = ttk.Notebook(self.paginas["PLN"])
        self.tabs.pack(fill="both", expand=True)
        pestanas(self.tabs)
        self.apps, self.rep, self.contexto, self.lab, self.via = [
            self._pestana(n) for n in ("Aplicaciones de PLN", "Tokenización y embeddings", "CBOW / Skip-gram",
                                       "Trazas del prototipo y MiniGPT", "Recorrido original")]
        self.estudio = LienzoDesplazable(self.paginas["Material"])
        self.estudio.pack(fill="both", expand=True)
        self.estudio = self.estudio.interior
        self._aplicaciones()
        self._representaciones()
        self._contexto()
        self._atencion()
        self._recorrido()
        self._material()
        self._inicio()
        for nombre in ("Atención", "Transformers", "Generación", "Redes densas", "Convolucionales", "Recurrentes"):
            f = self.paginas[nombre]
            self._opcional(self.secciones, f, lambda nombre=nombre, f=f: self._montar(nombre, f))

        pie = ttk.Frame(root, padding=(20, 7))
        pie.pack(side="bottom", fill="x", before=self.secciones)
        self.estado = tk.StringVar(value="Listo · CPU local · No se entrena ni se descarga al abrir")
        ttk.Label(pie, textvariable=self.estado, foreground=MUTED).pack(side="left")
        # La barra sólo se muestra mientras hay un cálculo en curso.
        self.barra = ttk.Progressbar(pie, mode="indeterminate", length=100)
        self.tick_id = root.after(35, self._consultar)
        self._cambiar_tarea()
        self.cargar_ejemplo()
        self.cargar_manual()

    def _montar(self, nombre, f):
        if nombre == "Atención":
            from .visual_atencion import montar_atencion
            return montar_atencion(f, self)
        if nombre in ("Transformers", "Generación"):
            from .visual_transformer import Bloque, MiniGPT
            return (Bloque if nombre == "Transformers" else MiniGPT)(f, self)
        from .visual_historico import montar_historico
        return montar_historico(f, self, nombre)

    def _opcional(self, notebook, pagina, montar):
        key = str(pagina)
        def entrar(evento=None):
            if notebook.select() != key or key in self.vistas:
                return
            try:
                self.vistas[key] = montar()
            except Exception as exc:
                # Sólo se aísla la pantalla con problemas. Las demás siguen activas.
                for hijo in pagina.winfo_children():
                    hijo.destroy()
                ver(pagina, f"No se pudo preparar esta vista · {type(exc).__name__}: {exc}", fuerte=True)
                ttk.Button(pagina,text="Volver a intentar", command=reintentar).pack(anchor="w")
                self.vistas[key] = exc
        def reintentar():
            for hijo in pagina.winfo_children():
                hijo.destroy()
            self.vistas.pop(key,None)
            entrar()
        notebook.bind("<<NotebookTabChanged>>", entrar, add="+")
        if notebook.select()==key:
            notebook.after_idle(entrar)

    def ir_atencion(self, index=0):
        self.secciones.select(self.paginas["Atención"])
        def ir():
            if hasattr(self,"at_tabs"):
                self.at_tabs.select(index)
        self.root.after_idle(ir)

    def ir_aplicacion(self, tarea, texto=None, modelo=None):
        self.secciones.select(self.paginas["PLN"])
        self.tabs.select(self.apps)
        self.tarea.set(tarea)
        self._cambiar_tarea()
        if modelo is not None:
            self.modelo.set(modelo)
            self._opciones()
        if texto is None:
            self.cargar_ejemplo()
        else:
            self.entrada.delete("1.0","end")
            self.entrada.insert("1.0",texto)

    def _inicio(self):
        f = self.paginas["Inicio"]
        panel=ttk.Frame(f,padding=(18,10))
        panel.pack(anchor="nw")
        ver(panel,"Elige qué operación quieres explicar",fuerte=True)
        ver(panel,"En modo matemático cambia un número y sigue sus operaciones. En modo aplicado abre un "
                  "checkpoint de la semana en que se entrenó. Los pesos sólo se cargan al ejecutar.")
        for nom, texto in (
            ("Redes densas","De la neurona al gradiente de una red pequeña."),
            ("Convolucionales","Ventanas, filtros, pooling y predicciones de LeNet o AlexNet Mini."),
            ("Recurrentes","Estado, memoria y pronósticos con LSTM y GRU."),
            ("PLN","Clasifica texto, inspecciona la representación y predice contextos."),
            ("Atención","Edita matrices y sigue Q, K, V, puntuaciones, pesos y mezcla."),
            ("Transformers","Recorre el bloque pre-LN hasta la pérdida."),
            ("Generación","Inspecciona el MiniGPT de la Semana 13 con sus pesos reales."),
            ("Material","Guía, videos, cuadernos y ruta de estudio.")):
            row=ttk.Frame(panel)
            row.pack(fill="x",pady=2)
            ttk.Button(row,text=nom,width=18,command=lambda nom=nom: self.secciones.select(
                self.paginas[nom])).pack(side="left",padx=(0,9))
            ttk.Label(row,text=texto).pack(side="left")
        ttk.Button(panel,text="Inventario de semanas 1 a 13",command=lambda: self._recurso(
            "02_INVENTARIO_ARQUITECTURAS.svg")).pack(anchor="w",pady=(7,0))

    def _contexto(self):
        f=self.contexto
        ver(f,"Word2Vec · dos direcciones de predicción",fuerte=True)
        ver(f,"CBOW agrega los vectores vecinos y puntúa un centro. Skip-gram toma el vector de un centro y "
              "puntúa posibles vecinos. Las dos tareas reutilizan las tablas aprendidas en la Semana 12.")
        for modelo in MODELOS["Predicción Word2Vec"]:
            ttk.Button(f,text=modelo,command=lambda modelo=modelo: self.ir_aplicacion(
                "Predicción Word2Vec",modelo=modelo)).pack(anchor="w",pady=5)
        enlaces(f,self,"Guía S13 · §2.3",video="01",notebook="01_aplicaciones",
                codigo="02_CODIGO/lab_pln/inferencia.py")

    def _estilo(self):
        e = ttk.Style(self.root)
        e.theme_use("clam")
        e.configure(".", background=FONDO, foreground=TINTA, font=(SANS, 11))
        e.configure("TNotebook", background=FONDO, borderwidth=0)
        e.configure("TNotebook.Tab", padding=(10, 7), background="#e7eaf7", foreground=MUTED,
                    bordercolor=BORDE, lightcolor="#e7eaf7")
        # Pestaña activa: blanca, con texto azul y filo superior de acento; las demás se aclaran al pasar.
        e.map("TNotebook.Tab",
              background=[("selected", BLANCO), ("active", LAVANDA_CLARA)],
              foreground=[("selected", AZUL_OSCURO), ("active", TINTA)],
              lightcolor=[("selected", AZUL)],
              expand=[("selected", (1, 2, 1, 0))])
        plano = {"bordercolor": BORDE, "lightcolor": BLANCO, "darkcolor": BLANCO, "focuscolor": AZUL}
        e.configure("TButton", padding=(8, 5), background=BLANCO, **plano)
        e.map("TButton",
              background=[("disabled", FONDO), ("pressed", LAVANDA), ("active", LAVANDA_CLARA)],
              foreground=[("disabled", "#9aa1b5")],
              bordercolor=[("focus", AZUL), ("active", "#b9c0e0")],
              lightcolor=[("pressed", LAVANDA), ("active", LAVANDA_CLARA)],
              darkcolor=[("pressed", LAVANDA), ("active", LAVANDA_CLARA)])
        e.configure("Accent.TButton", background=AZUL_OSCURO, foreground=BLANCO,
                    bordercolor=AZUL_OSCURO, lightcolor=AZUL_OSCURO, darkcolor=AZUL_OSCURO,
                    focuscolor=BLANCO)
        e.map("Accent.TButton",
              background=[("disabled", "#9098bc"), ("pressed", AZUL_OSCURO), ("active", AZUL)],
              foreground=[("disabled", "#eef0fb")],
              bordercolor=[("active", AZUL)],
              lightcolor=[("active", AZUL)], darkcolor=[("active", AZUL)])
        campo = {"fieldbackground": BLANCO, "background": BLANCO, "bordercolor": BORDE,
                 "lightcolor": BLANCO, "darkcolor": BLANCO, "arrowcolor": AZUL_OSCURO,
                 "selectbackground": LAVANDA, "selectforeground": TINTA, "padding": (6, 3)}
        for estilo in ("TCombobox", "TSpinbox", "TEntry"):
            e.configure(estilo, **campo)
            e.map(estilo, fieldbackground=[("readonly", BLANCO)], bordercolor=[("focus", AZUL)],
                  lightcolor=[("focus", AZUL)], background=[("active", LAVANDA_CLARA)])
        self.root.option_add("*TCombobox*Listbox.background", BLANCO)
        self.root.option_add("*TCombobox*Listbox.selectBackground", LAVANDA)
        self.root.option_add("*TCombobox*Listbox.selectForeground", TINTA)
        e.configure("Horizontal.TProgressbar", troughcolor=FONDO, background=AZUL,
                    bordercolor=FONDO, lightcolor=AZUL, darkcolor=AZUL, thickness=6)
        e.configure("Hint.TLabel", foreground=MUTED, font=(SANS, 10))
        e.configure("Treeview", rowheight=28, background=BLANCO, fieldbackground=BLANCO)
        e.configure("Treeview.Heading", background="#e7eaf7", font=(SANS, 10, "bold"))
        e.configure("Section.TLabel", font=(SANS, 15, "bold"), foreground=AZUL_OSCURO)

    def _pestana(self, nombre):
        f = ttk.Frame(self.tabs, padding=(14, 12))
        self.tabs.add(f, text=nombre)
        return f

    @staticmethod
    def _texto(parent, filas, mono=False):
        wrap = ttk.Frame(parent)
        wrap.pack(fill="both", expand=True)
        t = tk.Text(wrap, height=filas, wrap="word", padx=10, pady=7,
                    font=(MONO if mono else SANS, 11), fg=TINTA, bg=BLANCO,
                    highlightthickness=1, highlightbackground=BORDE, highlightcolor=AZUL, relief="flat")
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)
        return t

    @staticmethod
    def _combo(parent, var, valores, width, callback):
        w = ttk.Combobox(parent, textvariable=var, values=valores, width=width, state="readonly")
        # Sin el texto resaltado que deja la selección en un combo de sólo lectura.
        w.bind("<<ComboboxSelected>>", lambda _e: (w.selection_clear(), callback()))
        return w

    def _aplicaciones(self):
        f = self.apps
        ttk.Label(f, text="01  ·  Ejecuta una tarea con tu texto", style="Section.TLabel").pack(anchor="w")
        linea = ttk.Frame(f)
        linea.pack(fill="x", pady=(8, 4))
        self.tarea = tk.StringVar(value=next(iter(MODELOS)))
        self.modelo = tk.StringVar()
        ayuda(self._combo(linea, self.tarea, list(MODELOS), 30, self._cambiar_tarea),
              "Qué quieres que haga el modelo con tu texto.").pack(side="left")
        self.sel_modelo = ayuda(self._combo(linea, self.modelo, (), 28, self._opciones),
                                "Pesos ya entrenados que se cargan al ejecutar. No se entrena nada.")
        self.sel_modelo.pack(side="left", padx=9)
        self.extra = ttk.Frame(linea)
        ttk.Label(self.extra, text="Máx. nuevos").pack(side="left", padx=(0, 5))
        self.pasos = tk.IntVar(value=6)
        ayuda(ttk.Spinbox(self.extra, from_=1, to=12, width=4, textvariable=self.pasos),
              "Tokens nuevos como máximo (1 a 12). La generación se detiene antes si sale <EOS>.").pack(side="left")
        self.ayuda = tk.StringVar()
        ttk.Label(f, textvariable=self.ayuda, wraplength=790, foreground=MUTED).pack(anchor="w")
        self.entrada = tk.Text(f, height=3, wrap="word", padx=10, pady=7,
                              font=(SANS, 13), bg=BLANCO, fg=TINTA,
                              highlightthickness=1, highlightbackground=BORDE, highlightcolor=AZUL,
                              relief="flat", undo=True, insertbackground=AZUL_OSCURO)
        self.entrada.pack(fill="x", pady=7)
        # Ctrl+Enter (⌘+Enter en macOS) ejecuta y Esc cancela, sin salir del cuadro de texto.
        tecla = "Command" if sys.platform == "darwin" else "Control"
        self.entrada.bind(f"<{tecla}-Return>", lambda _e: (self.iniciar(), "break")[1])
        self.entrada.bind("<Escape>", lambda _e: self.cancelar())
        cmds = ttk.Frame(f)
        cmds.pack(fill="x", pady=(0, 8))
        ayuda(ttk.Button(cmds, text="Cargar ejemplo", command=self.cargar_ejemplo),
              "Escribe el ejemplo de la guía para la tarea y el modelo elegidos.").pack(side="left")
        self.boton_ejecutar = ttk.Button(cmds, text="Ejecutar", command=self.iniciar, style="Accent.TButton")
        ayuda(self.boton_ejecutar, "Calcula en la CPU con los pesos locales.").pack(side="left", padx=6)
        self.boton_cancelar = ttk.Button(cmds, text="Cancelar", command=self.cancelar, state="disabled")
        ayuda(self.boton_cancelar, "Detiene el cálculo al terminar el paso actual; "
                                   "el resultado anterior se conserva.").pack(side="left")
        ayuda(ttk.Button(cmds, text="Limpiar", command=self.limpiar),
              "Borra la entrada y el resultado.").pack(side="left", padx=6)
        ttk.Label(cmds, text=("⌘" if sys.platform == "darwin" else "Ctrl") + "+Enter ejecuta · Esc cancela",
                  style="Hint.TLabel").pack(side="left", padx=(4, 0))
        ayuda(ttk.Button(cmds, text="Exportar JSON", command=self._dialogo_exportar),
              "Guarda el último resultado, con su procedencia, en un archivo JSON UTF-8.").pack(side="right")
        ayuda(ttk.Button(cmds, text="Ver código y procedencia", command=self.procedencia),
              "Checkpoint, SHA-256, código y cuaderno que produjeron el resultado.").pack(side="right", padx=6)
        enlaces(f,self,"Guía S13 · cap. 2 y §§6.1, 6.5",video="01",notebook="01_aplicaciones",
                codigo="02_CODIGO/lab_pln/inferencia.py")
        self.resultados = self._texto(f, 11)
        _rellenar(self.resultados, "La salida, su procedencia y el significado de cada puntuación aparecerán aquí.")

    def _cambiar_tarea(self):
        opciones = MODELOS[self.tarea.get()]
        self.sel_modelo.configure(values=opciones)
        preferido = "LSTM · conjunta" if "LSTM · conjunta" in opciones else opciones[0]
        self.modelo.set(preferido)
        self._opciones()

    def _opciones(self):
        explicacion = AYUDA[self.tarea.get()]
        if self.tarea.get() == "Predicción Word2Vec":
            explicacion += f" Activo: {self.modelo.get()}."
        self.ayuda.set(explicacion)
        if self.tarea.get().startswith("Siguiente"):
            self.extra.pack(side="left")
        else:
            self.extra.pack_forget()

    def cargar_ejemplo(self):
        e = EJEMPLOS[self.tarea.get()]
        self.entrada.delete("1.0", "end")
        self.entrada.insert("1.0", e[self.modelo.get()] if isinstance(e, dict) else e)

    def iniciar(self):
        if self.trabajador is not None:
            return False
        tarea, modelo, texto = self.tarea.get(), self.modelo.get(), self.entrada.get("1.0", "end-1c")
        try:
            pasos = self.pasos.get() if tarea.startswith("Siguiente") else 1
        except tk.TclError:
            self.estado.set("Máx. nuevos debe ser un entero de 1 a 12.")
            return False
        return self._trabajo(lambda ev, cb: ejecutar(tarea, texto, modelo, pasos, ev, cb), "app")

    def _trabajo(self, funcion, destino):
        if self.trabajador is not None or self.cerrado:
            return False
        evento = self.evento = Event()
        self.estado.set("Preparando cálculo…")
        self.boton_ejecutar.state(["disabled"])
        self.boton_cancelar.state(["!disabled"])
        self.barra.pack(side="right")
        self.barra.start(12)
        self.destino = destino
        self.trabajador = Thread(target=self._worker, args=(self.cola, funcion, evento), daemon=True)
        self.trabajador.start()
        return True

    @staticmethod
    def _worker(cola, funcion, evento):
        try:
            resultado = funcion(evento, lambda msg: cola.put(("progreso", msg)))
            cola.put(("fin", resultado))
        except Cancelado:
            cola.put(("cancelado", None))
        except (ValueError, OSError, RuntimeError, AssertionError) as e:
            cola.put(("error", f"{type(e).__name__} · {e}"))
        except Exception as e:
            cola.put(("error", f"Error inesperado ({type(e).__name__}): {e}"))

    def _consultar(self):
        if self.cerrado:
            return
        try:
            while True:
                tipo, contenido = self.cola.get_nowait()
                if tipo == "progreso":
                    if not self.evento.is_set():
                        self.estado.set(contenido)
                    continue
                cancelado = self.evento.is_set() or tipo == "cancelado"
                destino = self.destino
                self.destino = None
                self.trabajador = self.evento = None
                self.barra.stop()
                self.barra.pack_forget()
                self.boton_ejecutar.state(["!disabled"])
                self.boton_cancelar.state(["disabled"])
                if cancelado:
                    if self.inspeccion is not None:
                        self.modo_at.set(self.modo_actual)
                    self.estado.set("Cancelado. El resultado anterior no cambió.")
                elif tipo == "error":
                    if self.inspeccion is not None:
                        self.modo_at.set(self.modo_actual)
                    self.estado.set("No se obtuvo un resultado nuevo.")
                    self._error(contenido)
                else:
                    resultado = contenido
                    if destino == "app":
                        self._mostrar(resultado)
                    elif callable(destino):
                        try:
                            destino(resultado)
                        except Exception as e:
                            self._error(f"{type(e).__name__}: {e}")
                    else:
                        self._poner_traza(resultado)
                    self.estado.set("Resultado disponible · CPU local")
        except Empty:
            self.tick_id = self.root.after(35, self._consultar)

    def _error(self, texto):
        messagebox.showerror("No se pudo completar el cálculo", texto, parent=self.root)

    def cancelar(self):
        if self.evento:
            self.evento.set()
            self.estado.set("Cancelando al terminar el paso actual…")

    def cerrar(self):
        self.cerrado = True
        self.cancelar()
        self.barra.stop()
        self.destino = None
        if self.tick_id is not None:
            self.root.after_cancel(self.tick_id)
        self.root.destroy()

    def limpiar(self):
        self.cancelar()
        self.salida = None
        self.gpt = None
        self.entrada.delete("1.0", "end")
        _rellenar(self.resultados, "Entrada limpiada. Escribe una frase o carga un ejemplo.")
        self._actualizar_rep()
        if self.modo_at.get() == MODO_FORWARD:
            self.modo_at.set(MODO_MANUAL)
            self.cargar_manual()

    def _mostrar(self, r):
        self.salida = r
        m, e = r["meta"], r["representacion"]
        res = [
            f"{r['tarea']}   /   {m['estado'].upper()}",
            f"Modelo: {m['modelo']} · {m['dispositivo']}",
            f"Entrada usada: {len(e['tokens'])} unidades  |  Desconocidas: {len(e['desconocidos'])}"
            f"  |  Descartadas: {e['descartados']} (por la {e['recorte']})",
            f"Origen: {m['procedencia']}", "",
        ]
        if "clase" in r:
            res += ["RESULTADO   " + r["clase"].upper(), ""]
        if "generados" in r:
            generado = " ".join(r["generados"]) or "(ninguna palabra)"
            res += ["CONTINUACIÓN   " + generado, "Parada: " + ("<EOS>" if r["eos"] else "límite"),
                    "Primer paso: PLN → Trazas del prototipo y MiniGPT.", ""]
            self.gpt = r
            self.modo_at.set(MODO_FORWARD)
            self._poner_traza(r["atencion"] | {"meta": r["meta"]})
        primera = len(res) + 1
        # Las masas softmax (0–1) se acompañan de una barra; los cosenos pueden ser negativos y no.
        barras = all(0 <= p["valor"] <= 1 for p in r["salida"]) and r["tarea"] != "Similitud léxica"
        ancho = max(len(p["token"]) for p in r["salida"])
        for p in r["salida"]:
            barra = "█" * round(20 * p["valor"]) + "░" * (20 - round(20 * p["valor"])) + "  " if barras else ""
            res.append(f"• {p['token']:<{ancho}}   {barra}{p['valor']:.4f}" +
                       (f"  (logit {p['logit']:.4f})" if "logit" in p else ""))
        res.extend(["", r["unidad"], r["limite"]])
        _rellenar(self.resultados, "\n".join(res))
        self.resultados.tag_configure("dato", font=(MONO, 11))
        self.resultados.tag_configure("barra", foreground=AZUL)
        self.resultados.tag_configure("mayor", foreground=AZUL_OSCURO, font=(MONO, 11, "bold"))
        mayor = max(range(len(r["salida"])), key=lambda i: r["salida"][i]["valor"])
        for i in range(len(r["salida"])):
            linea = primera + i
            self.resultados.tag_add("mayor" if i == mayor else "dato", f"{linea}.0", f"{linea}.end")
            if barras:
                inicio = 2 + ancho + 3
                self.resultados.tag_add("barra", f"{linea}.{inicio}", f"{linea}.{inicio + 20}")
        self.resultados.tag_configure("encabezado", foreground=AZUL_OSCURO, font=(SANS, 13, "bold"))
        self.resultados.tag_add("encabezado", "1.0", "1.end")
        if "clase" in r or "generados" in r:
            self.resultados.tag_add("encabezado", "6.0", "6.end")
        self._actualizar_rep()

    def _representaciones(self):
        f = self.rep
        ttk.Label(f, text="02  ·  De la cadena a un tensor", style="Section.TLabel").pack(anchor="w")
        self.formas = tk.StringVar(value="Ejecuta una tarea en Aplicaciones para inspeccionar sus entradas reales.")
        ttk.Label(f, textvariable=self.formas, wraplength=800).pack(anchor="w", pady=8)
        cont = ttk.Frame(f)
        cont.pack(fill="both", expand=True)
        cols = ("pos", "token", "id", "estado")
        self.tabla = ttk.Treeview(cont, columns=cols, show="headings", height=7, selectmode="browse")
        for c, t, a in zip(cols, ("Posición", "Token antes de indexar", "ID", "Vocabulario"), (95, 280, 80, 190)):
            self.tabla.heading(c, text=t)
            self.tabla.column(c, width=a, anchor="w")
        sc = ttk.Scrollbar(cont, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        self.tabla.pack(side="left", expand=True, fill="both")
        self.tabla.bind("<<TreeviewSelect>>", lambda _e: self._vector())
        ttk.Label(f, text="Selecciona una fila para ver las coordenadas y, si existe, su vector posicional.").pack(
            anchor="w", pady=6)
        enlaces(f,self,"Guía S13 · §§1.1–1.2",video="01",notebook="01_aplicaciones",
                codigo="02_CODIGO/lab_pln/texto.py")
        self.vector = self._texto(f, 5, mono=True)
        _rellenar(self.vector, "El ID selecciona una fila de la tabla. No mide distancia semántica.")

    def _actualizar_rep(self):
        self.tabla.delete(*self.tabla.get_children())
        if self.salida is None:
            self.formas.set("Ejecuta una tarea en Aplicaciones.")
            _rellenar(self.vector, "No hay representación activa.")
            return
        r = self.salida["representacion"]
        self.formas.set(f"IDs (1, {len(r['ids'])})  →  embeddings (1, {len(r['ids'])}, {r['d']})   |   "
                        f"Vocabulario: {r['vocabulario']} entradas   ·   {r['tipo_posicion']}")
        for p, t, i in zip(r["posiciones"], r["tokens"], r["ids"]):
            self.tabla.insert("", "end", iid=str(p), values=(p, t, i, "<UNK>" if t in r["desconocidos"] else "conocido"))
        self.tabla.selection_set("0")
        self._vector()

    def _vector(self):
        if not self.salida or not self.tabla.selection():
            return
        i = int(self.tabla.selection()[0])
        r = self.salida["representacion"]
        lines = [f"Fila E[id={r['ids'][i]}] de «{r['tokens'][i]}» (d={r['d']})",
                 "  ".join(f"{x:+.3f}" for x in r["embedding"][i])]
        if "posicional" in r:
            for k, nombre in [("posicional", "Posición P"), ("entrada_bloque", "Entrada E + P")]:
                lines += ["", f"{nombre}[{i}]", "  ".join(f"{x:+.3f}" for x in r[k][i])]
        _rellenar(self.vector, "\n".join(lines))

    def _atencion(self):
        f = self.lab
        ttk.Label(f, text="03  ·  ¿Qué claves puede leer una consulta?", style="Section.TLabel").pack(anchor="w")
        linea = ttk.Frame(f)
        linea.pack(fill="x", pady=(8, 4))
        self.modo_at = tk.StringVar(value=MODO_MANUAL)
        self._combo(linea, self.modo_at, (MODO_MANUAL, MODO_ORIGINAL, MODO_FORWARD), 31,
                    self._modo_traza).pack(side="left")
        self.mascara = tk.StringVar(value="Sin máscara")
        self.sel_mascara = self._combo(linea, self.mascara, ("Sin máscara", "Causal"), 13, self.cargar_manual)
        self.sel_mascara.pack(side="left", padx=7)
        for alias, name, width in [("capa", "Capa", 4), ("cab", "Cabeza", 4), ("consulta", "Consulta", 17)]:
            var = tk.StringVar()
            ttk.Label(linea, text=name).pack(side="left", padx=(9, 3))
            w = self._combo(linea, var, (), width, self._dibujar)
            w.pack(side="left")
            setattr(self, alias, var)
            setattr(self, "sel_" + alias, w)
        self.etiqueta_at = tk.StringVar()
        ttk.Label(f, textvariable=self.etiqueta_at, foreground=VERDE, wraplength=810).pack(anchor="w")
        enlaces(f,self,"Guía S13 · §§4.1–4.4, 5.5 y 6.4",video="06")
        cuerpo = ttk.Panedwindow(f, orient="horizontal")
        cuerpo.pack(fill="both", expand=True, pady=6)
        mapa = ttk.Frame(cuerpo)
        detalle = ttk.Frame(cuerpo)
        cuerpo.add(mapa, weight=3)
        cuerpo.add(detalle, weight=2)
        self.canvas = tk.Canvas(mapa, bg=BLANCO, highlightthickness=1, highlightbackground=BORDE,
                                width=515, height=370)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._dibujar())
        self.canvas.bind("<Button-1>", self._clic_mapa)
        self.area = None
        ctrl = ttk.Frame(detalle)
        ctrl.pack(fill="x", pady=(0, 5))
        self.matriz = tk.StringVar(value="A")
        ttk.Label(ctrl, text="Matriz").pack(side="left", padx=(4, 5))
        self.sel_matriz = self._combo(ctrl, self.matriz, (), 7, self._dibujar)
        self.sel_matriz.pack(side="left")
        ttk.Button(ctrl, text="Exportar traza", command=self._dialogo_exportar).pack(side="right")
        self.detalle = self._texto(detalle, 10, mono=True)
        ttk.Label(f, text="Filas = consultas · columnas = claves · gris con × = bloqueada · azul claro = peso pequeño. "
                          "Un peso no demuestra causalidad.", foreground=MUTED, wraplength=850).pack(anchor="w")

    def _modo_traza(self):
        modo = self.modo_at.get()
        if modo == MODO_MANUAL:
            self.cargar_manual()
        elif modo == MODO_ORIGINAL:
            if not self._trabajo(lambda _ev, _cb: demo_original(), "at"):
                self.estado.set("Espera a que termine el cálculo activo.")
                self.modo_at.set(self.modo_actual)
        elif self.gpt:
            self._poner_traza(self.gpt["atencion"] | {"meta": self.gpt["meta"]})
        else:
            self.estado.set("Ejecuta MiniGPT en Aplicaciones para inspeccionar su último forward.")
            self.modo_at.set(MODO_MANUAL)
            self.cargar_manual()

    def cargar_manual(self):
        if self.modo_at.get() == MODO_MANUAL:
            self._poner_traza(didactica(self.mascara.get() == "Causal"))

    def _poner_traza(self, a):
        self.inspeccion = a
        self.modo_actual = self.modo_at.get()
        m = a["meta"]
        self.etiqueta_at.set(f"{m['estado']}  ·  {m['modelo']}  ·  {m.get('mascara', 'Sin máscara')}  ·  "
                            + a.get("alcance", "CPU local"))
        self.sel_mascara.configure(state="readonly" if self.modo_at.get() == MODO_MANUAL else "disabled")
        for w, v, valores in (
            (self.sel_capa, self.capa, [str(i+1) for i in range(len(a["capas"]))]),
            (self.sel_cab, self.cab, [str(i+1) for i in range(len(a["capas"][0]))]),
            (self.sel_consulta, self.consulta, [f"{i} · {t}" for i, t in enumerate(a["tokens"])]),
        ):
            w.configure(values=valores)
            v.set(valores[0])
        self._dibujar()

    def _seleccion(self):
        try:
            return int(self.capa.get()) - 1, int(self.cab.get()) - 1, int(self.consulta.get().split(" · ")[0])
        except ValueError:
            return 0, 0, 0

    def _clic_mapa(self, e):
        if self.area is None:
            return
        x, y, celda, n = self.area
        i = int((e.y-y)//celda)
        if x <= e.x <= x+n*celda and 0 <= i < n:
            self.sel_consulta.current(i)
            self._dibujar()

    def _dibujar(self):
        if self.inspeccion is None:
            return
        d = self.inspeccion
        l, h, fila = self._seleccion()
        t = d["capas"][l][h]
        tokens = d["tokens"]
        posibilidades = [k for k in ("A", "X", "W_Q", "W_K", "W_V", "Q", "K", "V", "S", "M", "Z")
                         if k in t or k in d]
        self.sel_matriz.configure(values=posibilidades)
        if self.matriz.get() not in posibilidades:
            self.matriz.set("A")
        matriz = self.matriz.get()
        tabla = t.get(matriz, d.get(matriz))
        sumatoria = sum(t["A"][fila])
        leyenda = [
            f"Capa {l+1} · cabeza {h+1}",
            f"Consulta {fila}: «{tokens[fila]}»",
            f"Suma de pesos permitidos: {sumatoria:.6f}",
            "", f"{matriz}  ({len(tabla)}, {len(tabla[0])})",
        ]
        for i, row in enumerate(tabla):
            leyenda.append(f"{i:>2}   " + "  ".join("    −∞" if x is None else f"{x:6.3f}" for x in row))
        if len(posibilidades) == 1:
            leyenda += ["", "PyTorch expone A por cabeza en esta ruta.", "Q/K/V no se muestran para el prototipo."]
        _rellenar(self.detalle, "\n".join(leyenda))
        c = self.canvas
        c.delete("all")
        self.area = None
        w, ht, n = c.winfo_width(), c.winfo_height(), len(tokens)
        ancho = min((w-125)/n, (ht-102)/n, 91)
        if ancho < 5:
            return
        x0 = max(80, (w-n*ancho)/2 + 16)
        y0 = 63
        self.area = (x0, y0, ancho, n)
        c.create_text(w/2, 16, text="Claves →", font=(SANS, 11, "bold"), fill=AZUL_OSCURO)
        c.create_text(9, 55, text="Consultas ↓", anchor="w", fill=AZUL_OSCURO)
        for i, rotulo in enumerate(tokens):
            tag = rotulo if len(rotulo) <= 10 else rotulo[:9] + "…"
            c.create_text(x0-6, y0+(i+.5)*ancho, text=tag, anchor="e",
                          fill=AZUL_OSCURO if i == fila else MUTED, font=(SANS, 9 if n > 6 else 11))
            c.create_text(x0+(i+.5)*ancho, y0-5, text=tag, angle=45 if n > 5 else 0, anchor="s",
                          fill=MUTED, font=(SANS, 8 if n > 6 else 10))
        for i, row in enumerate(t["A"]):
            for j, v in enumerate(row):
                x, y = x0 + j*ancho, y0 + i*ancho
                ok = t["permitida"][i][j]
                color = self._color(v) if ok else "#d5d8e1"
                c.create_rectangle(x, y, x+ancho, y+ancho, fill=color, outline=BLANCO)
                if not ok or n <= 8 and ancho > 24:
                    c.create_text(x+ancho/2, y+ancho/2, text=f"{v:.2f}" if ok else "×",
                                  fill=BLANCO if ok and v > .61 else TINTA,
                                  font=(SANS, 9 if n > 6 else 11))
        c.create_rectangle(x0, y0+fila*ancho, x0+n*ancho, y0+(fila+1)*ancho,
                           outline=NARANJA, width=3)
        gx, gy = x0, y0+n*ancho+9
        for i in range(50):
            c.create_rectangle(gx+3*i, gy, gx+3*(i+1), gy+9, fill=self._color(i/49), width=0)
        c.create_text(gx, gy+19, text="0", anchor="w", fill=MUTED)
        c.create_text(gx+150, gy+19, text="1", anchor="e", fill=MUTED)
        c.create_text(gx+170, gy+7, text="Peso A", anchor="w", fill=MUTED)

    @staticmethod
    def _color(v):
        rgb = [round(a + (b-a)*v) for a, b in zip((235, 237, 255), (45, 40, 172))]
        return "#%02x%02x%02x" % tuple(rgb)

    def _recorrido(self):
        f = self.via
        ttk.Label(f, text="04  ·  El Transformer causal del laboratorio", style="Section.TLabel").pack(anchor="w")
        enlaces(f,self,"Guía S13 · §§5.1–5.5", video="04", notebook="03_mini_gpt",
                codigo="02_CODIGO/lab_pln/transformer.py")
        zona = self._texto(f, 14)
        _rellenar(zona, """ENTRADA  →  [N, T] IDs → [N, T, 24] vectores
Texto segmentado como en S12. El modelo suma una tabla de posición aprendida a los vectores de tokens.

BLOQUE  × 2  →  [N, T, 24]
Pre-normalización → proyecciones Q, K y V → 3 cabezas de anchura 8.
Cada cabeza produce A [N, 3, T, T] en conjunto y Z [N, 3, T, 8].
Concatenar y proyectar → sumar al camino residual.
Pre-normalizar → red por posición 24 → 48 → 24 → sumar al segundo residual.

SALIDA  →  [N, T, V]
Normalización final y cabeza lineal. Cada fila puntúa el próximo token.
Generación: un token nuevo amplía el prefijo. El próximo paso depende de esa elección.

CONTRASTE
Una RNN propaga un estado: hₜ depende de hₜ₋₁. Una cabeza causal permite a cada posición leer etiquetas de posición anteriores en un solo bloque. La selección de información es diferente; la exactitud depende de la tarea. El laboratorio no presenta estos modelos como rivales en una misma evaluación.

VARIANTES
• Encoder–decoder original: encoder sin causalidad y decoder causal con atención cruzada a la fuente.
• Encoder-only: sólo representación contextual de la entrada, habitualmente bidireccional.
• Decoder-only de este laboratorio: sólo bloques causales, sin atención cruzada.
• Prototipo original S13: bloque parcial tipo encoder, sin posiciones ni red por posición.""")
        ttk.Button(f, text="Localizar el forward", command=lambda: self._recurso(
            "02_CODIGO/lab_pln/transformer.py")).pack(anchor="w", pady=7)

    def _material(self):
        f = self.estudio
        ttk.Label(f, text="05  ·  Estudia y repite la demostración", style="Section.TLabel").pack(anchor="w")
        ttk.Label(f, text="Los cuadernos se ejecutan con JupyterLab. Los videos abren en el reproductor del sistema.",
                  foreground=MUTED).pack(anchor="w", pady=6)
        inicial = ttk.Frame(f)
        inicial.pack(fill="x", pady=3)
        for label, ruta in [
            ("Guía principal", "00_NOTAS/DI105_Semana_13_Guia_Principal.pdf"),
            ("Ruta de estudio", "00_EMPIEZA_AQUI.svg"),
            ("Referencias", "08_FUENTES/REFERENCIAS.md"),
        ]:
            ayuda(ttk.Button(inicial, text=label, command=lambda r=ruta: self._recurso(r)),
                  "Abre " + ruta).pack(side="left", padx=(0, 7))
        for (nom, path) in [("01 · Aplicaciones", "01_aplicaciones"), ("02 · Atención", "02_atencion"),
                            ("03 · MiniGPT", "03_mini_gpt")]:
            ttk.Button(inicial, text="Notebook " + nom, command=lambda p=path: self._recurso(
                f"01_NOTEBOOKS/{p}.ipynb")).pack(side="left", padx=(0, 7))
        extra=ttk.Frame(f)
        extra.pack(fill="x",pady=4)
        for titulo,ruta in [
            ("Cuaderno · arquitecturas","01_NOTEBOOKS/04_arquitecturas.ipynb"),
            ("Inventario histórico","02_INVENTARIO_ARQUITECTURAS.svg"),
            ("Guía por escena","01_COBERTURA_GUIA_VIDEOS.svg"),
        ]:
            ayuda(ttk.Button(extra,text=titulo,command=lambda r=ruta:self._recurso(r)),
                  "Abre "+ruta).pack(side="left",padx=(0,7))
        for numero, tema in VIDEOS:
            fila = ttk.Frame(f)
            fila.pack(fill="x", pady=4)
            ttk.Label(fila, text=f"{numero}   {tema}", width=55, wraplength=420,
                      justify="left").pack(side="left")
            for nom, basename in (("Video", "video_final.mp4"), ("Notas", "notas.pdf"), ("Subtítulos", "subtitulos.srt")):
                ruta = f"05_VIDEOS/{numero}/{basename}"
                ayuda(ttk.Button(fila, text=nom, command=lambda r=ruta: self._recurso(r)),
                      "Abre " + ruta).pack(side="left", padx=3)
        ttk.Button(f, text="Foro · Ventajas de la atención frente a RNN",
                   command=lambda: self._recurso("FORO.md")).pack(anchor="w", pady=6)
        ttk.Button(f, text="Artículo original (web)",
                   command=lambda: webbrowser.open("https://arxiv.org/abs/1706.03762")).pack(anchor="w")

    def _recurso(self, ruta):
        try:
            _abrir(RAIZ / ruta)
        except OSError as e:
            self._error(str(e))

    def procedencia(self):
        r = self.salida
        if r is None:
            texto = "Ejecuta una tarea para conocer el modelo y código del resultado."
        else:
            m, tarea = r["meta"], r["tarea"]
            if tarea == "Clasificación temática":
                actual, nb = "historico.py: clasificar", "01_aplicaciones.ipynb · clase-real"
            elif tarea.startswith("Siguiente"):
                actual, nb = "inferencia.py: generar / transformer.py: MiniGPT", "03_mini_gpt.ipynb · generar"
            else:
                actual, nb = "historico.py: word2vec", "01_aplicaciones.ipynb · coseno-real / contexto-real"
            texto = (f"{m['estado']} · {m['modelo']}\n\nOrigen: {m['procedencia']}\n"
                     f"Adaptación S13: 02_CODIGO/lab_pln/{actual}\nCuaderno: 01_NOTEBOOKS/{nb}\n"
                     "Notas: 00_NOTAS/DI105_Semana_13_Guia_Principal.pdf\n"
                     f"Checkpoint: {m.get('checkpoint') or 'sin pesos entrenados'}\n"
                     f"SHA-256: {m.get('sha256') or 'no aplica'}")
        messagebox.showinfo("Ver código y procedencia", texto, parent=self.root)

    def _dialogo_exportar(self):
        atencion = self.tabs.select() == str(self.lab)
        r = self.inspeccion if atencion else self.salida
        if r is None:
            self._error("Ejecuta primero una demostración.")
            return
        nombre = filedialog.asksaveasfilename(parent=self.root, defaultextension=".json",
                                             filetypes=[("JSON UTF-8", "*.json")],
                                             initialfile="traza-atencion.json" if atencion else "resultado-pln.json")
        if nombre:
            try:
                self.exportar_a(Path(nombre), atencion)
                self.estado.set(f"Exportado · {Path(nombre).name}")
            except (ValueError, OSError) as e:
                self._error(str(e))

    def exportar_a(self, nombre, atencion=False):
        sel = dict(zip(("capa_base_0", "cabeza_base_0", "consulta_base_0"), self._seleccion()))
        datos = ({"traza": self.inspeccion, "inferencia_asociada": self.gpt if self.modo_at.get() == MODO_FORWARD else None}
                 if atencion else self.salida)
        exportar(nombre, datos, sel if atencion else None)


def main():
    import torch
    torch.set_num_threads(1)
    root = tk.Tk()
    Laboratorio(root)
    root.mainloop()
