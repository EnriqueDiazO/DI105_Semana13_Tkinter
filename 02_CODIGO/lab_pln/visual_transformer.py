"""Despiece interactivo pre-LN y evidencia del checkpoint existente."""
import tkinter as tk
from tkinter import ttk

from . import casos_guia as cg
from .componentes import LienzoDesplazable, Malla, borrar, cifra, combo, enlaces, productos, vector, ver
from .visual_atencion import matricial, visor


class Bloque:
    PASOS = ("Embedding", "Posición", "LayerNorm 1", "Atención multi-head", "Residual 1",
             "LayerNorm 2", "FFN · afín", "GELU", "FFN · proyección", "Residual 2",
             "LayerNorm final", "Proyección de vocabulario", "Softmax y pérdida", "LayerNorm · caso 6")

    def __init__(self, parent, app):
        self.app = app
        sc = LienzoDesplazable(parent)
        sc.pack(fill="both", expand=True)
        f = sc.interior
        ver(f, "Del vector al siguiente token  |  Modo matemático", fuerte=True)
        ver(f, "Bloque pre-LN de la Guía, con una cabeza y ancho 2 para calcular a mano. MiniGPT repite el bloque dos "
               "veces, con 3 cabezas de ancho 8. El Transformer original era encoder–decoder y usaba post-LN.")
        self.bar = tk.Canvas(f, width=930, height=46, background="#f3f5fd", highlightthickness=0)
        self.bar.pack(anchor="w", pady=(0,7))
        bar = ttk.Frame(f)
        bar.pack(anchor="w", pady=(0,5))
        self.p = tk.StringVar(value=self.PASOS[0])
        combo(bar,self.p,self.PASOS,self.mostrar,width=25)
        ttk.Button(bar,text="← Anterior",command=lambda: self.mov(-1)).pack(side="left",padx=3)
        ttk.Button(bar,text="Siguiente →",command=lambda: self.mov(1)).pack(side="left",padx=3)
        ttk.Button(bar,text="Dos cabezas completas",command=lambda: app.ir_atencion(3)).pack(side="left",padx=11)
        ctrl=ttk.Frame(f)
        ctrl.pack(anchor="w")
        self.inputs=[]
        for titulo in ("Editar E", "Editar P"):
            ttk.Label(ctrl,text=titulo + "  ").pack(side="left")
            # El punto y coma separa las dos filas en el editor de una línea.
            var=tk.StringVar()
            ttk.Entry(ctrl,textvariable=var,width=16).pack(side="left",padx=(0,7))
            self.inputs.append(var)
        ttk.Button(ctrl,text="Recalcular",command=self.calcular).pack(side="left",padx=3)
        ttk.Button(ctrl,text="Valores de la guía",command=self.cargar).pack(side="left",padx=3)
        self.error=tk.StringVar()
        ttk.Label(f,textvariable=self.error, foreground="#a12d28").pack(anchor="w")
        self.body=ttk.Frame(f)
        self.body.pack(fill="x")
        enlaces(f,app,"Guía S13 · §§5.3–5.5 y 6.2 · casos 6–7", video="04",
                notebook="03_mini_gpt",codigo="02_CODIGO/lab_pln/transformer.py")
        self.cargar()

    def cargar(self):
        self.inputs[0].set("1 0; 0 1")
        self.inputs[1].set("0 .5; .25 0")
        self.calcular()

    def calcular(self):
        try:
            self.b=cg.bloque(*(matricial(w.get().replace(";","\n")) for w in self.inputs))
        except (ValueError, RuntimeError, AssertionError) as e:
            self.error.set(str(e))
            return False
        self.error.set("")
        self.mostrar()
        return True

    def mov(self, dx):
        i=self.PASOS.index(self.p.get())
        self.p.set(self.PASOS[max(0,min(len(self.PASOS)-1,i+dx))])
        self.mostrar()

    def mostrar(self):
        b=self.b
        j=self.PASOS.index(self.p.get())
        self.bar.delete("all")
        nodos=[("IDs → E + P",0), ("LN → atención",2), ("Suma → LN",4),
               ("FFN → suma",6), ("LN final",10), ("Logits → p",11)]
        activo=max(i for i, (_, ini) in enumerate(nodos) if j >= ini)
        for i,(t,k) in enumerate(nodos):
            x=152*i+5
            on=i==activo
            for item in (
                self.bar.create_rectangle(x,7,x+128,37,fill="#423cae" if on else "#e5e6fb",
                                          outline="#7b77cf"),
                self.bar.create_text(x+64,22,text=t,fill="white" if on else "#27335a")):
                self.bar.tag_bind(item,"<Button-1>",lambda _, k=k: (self.p.set(self.PASOS[k]),self.mostrar()))
            if i+1 < len(nodos):
                self.bar.create_line(x+128,22,x+149,22,fill="#676fa7",arrow="last")
        borrar(self.body)
        f=self.body
        self.det=None
        if j in (2,5,10,13):
            t=cg.posicion_residual()["LN"] if j==13 else b[{2:"LN1",5:"LN2",10:"LNf"}[j]]
            ver(f, self.p.get()+r" · $\mu$ y $\sigma^2$ por fila, $y = \gamma \odot \dfrac{x - \mu}{\sqrt{\sigma^2 + \varepsilon}} + \beta$", fuerte=True)
            if j==13:
                ver(f, "Guía §5.3. Una fila de cuatro características después de sumar posición y rama residual. "
                       "Aquí γ y β no son neutros. Selecciona una coordenada para ver sus efectos.")
            else:
                ver(f, "Compara características de un mismo token. Selecciona una salida para reconstruir su normalización.")
            p=ttk.Frame(f)
            p.pack(anchor="w")
            Malla(p,"entrada",t["entrada"])
            Malla(p,"μ",t["mu"])
            Malla(p,"σ²",t["var"])
            Malla(p,"salida",t["salida"],comando=lambda r,c: self.det.configure(
                text=(f"Fila {r+1}: {vector(t['entrada'][r])} · μ = {cifra(t['mu'][r,0])}"
                      f" · σ² = {cifra(t['var'][r,0])} · ε = {t['eps']:g}\n"
                      f"({cifra(t['entrada'][r,c])} − {cifra(t['mu'][r,0])}) / {cifra(t['sd'][r,0])}"
                      f" = {cifra(t['estandar'][r,c])} · γ = {cifra(t['gamma'][c])}, "
                      f"β = {cifra(t['beta'][c])} → {cifra(t['salida'][r,c])}")))
            self.det=ver(f,"Selecciona una celda de la salida.")
            return

        at=b["at"]
        tabla={
            0: (r"$E[i] = \mathrm{tabla}[\mathrm{ID}_i]$", "Cada fila recupera un vector. La tabla de tokens y la de posiciones son distintas.",
                (("E",b["E"]),)),
            1: (r"$X = E + P$", "P depende de la posición, no del ID del token. Observa la suma coordenada a coordenada.",
                (("E",b["E"]),("P",b["pos"]),("X",b["X"]))),
            3: (r"$Q,K,V = \mathrm{LN}_1(X)\,W + b \quad\cdot\quad A = \mathrm{softmax}(S + M) \quad\cdot\quad Z = A V$",
                "Una cabeza en este ejemplo. MiniGPT concatena tres antes de proyectar. Recorre las dos cabezas del caso 4 para ver esa mezcla.",
                (("Q",at["Q"]),("K",at["K"]),("V",at["V"]),("A",at["A"]),("Z",at["Z"]))),
            4: (r"$U = X + (Z W_O + b_O)$", "Se suma la rama de atención a X, no a su versión normalizada.",
                (("X",b["X"]),("rama",b["rama"]),("U",b["U"]))),
            6: (r"$H = \mathrm{LN}_2(U)\,W_1 + b_1$","La misma primera capa se aplica a cada posición por separado.",
                (("LN₂",b["LN2"]["salida"]),("W₁",b["W1"]),("b₁",b["b1"]),("H",b["H"]))),
            7: (r"$G = \mathrm{GELU}(H) = H\,\Phi(H)$", "Φ es la distribución acumulada normal estándar. Cada entrada se activa por separado.",
                (("H",b["H"]),("G",b["G"]))),
            8: (r"$F = G\,W_2 + b_2$", "La segunda capa devuelve el ancho de la entrada. No se mezclan posiciones.",
                (("G",b["G"]),("W₂",b["W2"]),("b₂",b["b2"]),("F",b["F"]))),
            9: (r"$Y = U + F$","El segundo residual conserva U y añade la contribución de la FFN.",
                (("U",b["U"]),("F",b["F"]),("Y",b["Y"]))),
            11: (r"$\ell = \mathrm{LN}_f(Y)\,W_{\mathrm{vocab}} + b_{\mathrm{vocab}}$","Cada posición pasa del espacio interno a cuatro logits. No son probabilidades.",
                 (("LNf",b["LNf"]["salida"]),("W_vocab",b["W_vocab"]),("b_vocab",b["b_vocab"]),("ℓ",b["logits"]))),
            12: (r"$p = \mathrm{softmax}_{\mathrm{vocab}}(\ell) \quad\cdot\quad L = -\log p[y]$",
                 "Columnas PAD, BOS, «la», EOS. Los dos objetivos son «la» y EOS. Un tercer objetivo PAD se ignora.",
                 (("ℓ",b["logits"]),("p",b["p"]))),
        }
        fo,nota,datos=tabla[j]
        ver(f,fo,fuerte=True)
        ver(f,nota)
        p=ttk.Frame(f)
        p.pack(anchor="w")
        for index,(k,m) in enumerate(datos):
            Malla(p,k,m,ancho=7,comando=(lambda r,c: self.celda(j,r,c)) if index==len(datos)-1 else None)
        self.det=ver(f,"")
        self.celda(j,0,0)

    def celda(self, j, r, c):
        if self.det is None:
            return
        b=self.b
        if j in (1,4,9):
            g,h,o={1:("E","pos","X"),4:("X","rama","U"),9:("U","F","Y")}[j]
            msg=f"Celda ({r+1}, {c+1}): {cifra(b[g][r,c])} + {cifra(b[h][r,c])} = {cifra(b[o][r,c])}"
        elif j in (6,8,11):
            a,w,bs,s={6:(b["LN2"]["salida"],b["W1"],b["b1"],b["H"]),
                      8:(b["G"],b["W2"],b["b2"],b["F"]),
                      11:(b["LNf"]["salida"],b["W_vocab"],b["b_vocab"],b["logits"])}[j]
            msg=(f"Celda ({r+1}, {c+1}): {productos(a[r],w[:,c])}"
                 f" · Agrega el sesgo {cifra(bs[0,c])} → {cifra(s[r,c])}.")
        elif j==3:
            t=b["at"]
            msg=f"Z[{r+1},{c+1}] = "+productos(t["A"][r],t["V"][:,c])
        elif j==7:
            from math import erf, sqrt
            x=float(b["H"][r,c])
            msg=f"Φ({cifra(x)}) = {cifra((1+erf(x/sqrt(2)))/2)}   →   GELU = {cifra(b['G'][r,c])}"
        elif j==12:
            l=b["logits"][r]
            s=(l-l.max()).exp()
            y=int(b["objetivos"][r])
            msg=(f"Fila {r+1}: máx ℓ = {cifra(l.max())}, exp = {vector(s)}, D = {cifra(s.sum())}. "
                 f"p[{c+1}] = {cifra(s[c]/s.sum())}.\n"
                 f"Objetivo de la fila: ID {y} → −log {cifra(b['p'][r,y])} = {cifra(b['perdida'][r])}. "
                 f"Media de sólo las dos filas válidas = {cifra(b['media'])}.")
        else:
            msg="Las etiquetas sobre las matrices indican el ancho y el número de posiciones."
        self.det.configure(text=msg)


class MiniGPT:
    def __init__(self,parent,app):
        self.app=app
        sc=LienzoDesplazable(parent)
        sc.pack(fill="both",expand=True)
        f=sc.interior
        ver(f,"MiniGPT · Inspección del checkpoint entrenado S13-v1  |  Modo aplicado",fuerte=True)
        ver(f,"Gradientes desactivados y CPU local. Las matrices de capa/cabeza y los logits salen de la misma pasada.")
        b=ttk.Frame(f)
        b.pack(anchor="w",pady=(0,5))
        self.texto=tk.StringVar(value="la célula")
        ttk.Entry(b,textvariable=self.texto,width=26).pack(side="left",padx=(0,7))
        ttk.Button(b,text="Inspeccionar prefijo",command=self.cargar).pack(side="left",padx=(0,7))
        ttk.Button(b,text="Generar en PLN",command=lambda: app.ir_aplicacion("Siguiente token y generación",
                                                                           self.texto.get())).pack(side="left",padx=2)
        ttk.Button(b,text="Cancelar",command=app.cancelar).pack(side="left",padx=5)
        self.aviso=ver(f,"El checkpoint se carga al pulsar «Inspeccionar prefijo».")
        b=ttk.Frame(f)
        b.pack(anchor="w")
        self.capa,self.cab,self.fila=[tk.IntVar(value=x) for x in (1,1,1)]
        self.tipo=tk.StringVar(value="A y conexiones")
        self.panel=tk.IntVar(value=1)
        for nom,var,opc in (("Capa",self.capa,(1,2)),("Cabeza",self.cab,(1,2,3)),("Consulta",self.fila,(1,))):
            ttk.Label(b,text=nom+" ").pack(side="left")
            w=combo(b,var,opc,self.refrescar,width=3)
            if var==self.fila:
                self.sel=w
        combo(b,self.tipo,("A y conexiones","S y máscara","Q, K, V","Salida Z",
                           "Proyección Q","Productos q·k","Mezcla AV","Logits y candidatos"),
              self.refrescar,width=19)
        ttk.Label(b,text="Panel 8 columnas ").pack(side="left")
        self.sel_panel=combo(b,self.panel,(1,2,3),self.refrescar,width=3)
        self.sel_panel.state(["disabled"])
        self.body=ttk.Frame(f)
        self.body.pack(fill="x",pady=(4,0))
        enlaces(f,app,"Guía S13 · §§6.4–6.5 · caso 8",video="05",notebook="03_mini_gpt",
                codigo="02_CODIGO/lab_pln/traza_guia.py")
        self.r=None

    def cargar(self):
        from .traza_guia import inspeccionar
        texto=self.texto.get()
        if not texto.strip():
            self.aviso.configure(text="Escribe un prefijo para inspeccionar.")
            return False
        if len(texto)>10000:
            self.aviso.configure(text="Limita el texto a 10 000 caracteres.")
            return False
        iniciado=self.app._trabajo(lambda ev, progreso: inspeccionar(texto),self.mostrar)
        # El pie global informa preparación, cancelación y error. El aviso
        # local conserva los metadatos de la última traza válida.
        return iniciado

    def mostrar(self,r):
        self.r=r
        self.sel.configure(values=tuple(range(1,len(r["ids"])+1)))
        self.fila.set(len(r["ids"]))
        self.aviso.configure(text=f"{r['revision']} · {r['parametros']} parámetros · cabezas de ancho 8"
                            +f" · IDs {r['ids']} · SHA-256 {r['sha256'][:16]}…")
        self.refrescar()

    def refrescar(self):
        self.sel_panel.configure(state="readonly" if self.r is not None and self.tipo.get()=="Proyección Q"
                                 else "disabled")
        if self.r is None:
            return
        from .traza_guia import reconstruir
        borrar(self.body)
        f,r=self.body,self.r
        self.l = t = reconstruir(r,self.capa.get()-1,self.cab.get()-1,self.fila.get()-1)
        labels=r["tokens"]
        i=t["i"]
        tipo=self.tipo.get()
        n=len(labels)
        ini=min(max(0,i-2),max(0,n-5))
        ids=slice(ini,ini+5)
        names=[f"{j+1}·{labels[j]}" for j in range(ini,min(n,ini+5))]
        ver(f,f"Consulta {i+1} · {labels[i]}   |   Q, K, V: {n} × 8   A: {n} × {n}   Z: {n} × 8",fuerte=True)
        if tipo=="A y conexiones":
            visor(f,{**t,"permitida":t["M"]==0},labels,"A",i,
                  elegir=lambda x,_:(self.fila.set(x+1),self.refrescar()))
            ver(f,f"A[{i+1}, :] = {vector(t['A'][i])}  ·  ΣA = {cifra(t['A'][i].sum())}")
        elif tipo=="Logits y candidatos":
            ver(f,"Distribución del último token del prefijo, independiente de la cabeza que se esté mostrando.")
            panel=ttk.Frame(f)
            panel.pack(anchor="w")
            tabla=ttk.Treeview(panel,columns=("token","logit","p"),height=12,show="headings")
            for k,s in (("token","Token"),("logit","Logit sin filtrar"),("p","Probabilidad tras filtro")):
                tabla.heading(k,text=s)
            for j in sorted(r["vocabulario"],key=lambda j:float(r["p"][j]),reverse=True):
                tabla.insert("","end",values=(r["vocabulario"][j],cifra(r["logits"][j]),cifra(r["p"][j])))
            barra=ttk.Scrollbar(panel,orient="vertical",command=tabla.yview)
            tabla.configure(yscrollcommand=barra.set)
            tabla.pack(side="left")
            barra.pack(side="right",fill="y")
        else:
            fila=ttk.Frame(f)
            fila.pack(anchor="w")
            if tipo=="S y máscara":
                ver(f,"Ventana de hasta cinco consultas y claves alrededor de la consulta elegida. La causalidad sólo cambia L = S + M.")
                Malla(fila,"S",t["S"][ids,ids],tags=names)
                Malla(fila,"M",t["M"][ids,ids],tags=names)
                ver(f,"S de la consulta (todas las claves) = "+vector(t["S"][i]))
            elif tipo=="Q, K, V":
                ver(f,"Filas y rasgos de esta cabeza tomados del forward. Cambia la consulta para desplazar la ventana.")
                for k in ("Q","K","V"):
                    Malla(fila,k,t[k][ids],tags=names,ancho=7)
            elif tipo=="Salida Z":
                Malla(fila,"Z",t["Z"][ids],tags=names)
            elif tipo=="Proyección Q":
                start=(self.panel.get()-1)*8
                sub=slice(start,start+8)
                ver(f,f"W_Q del checkpoint: 8 × 24 (peso almacenado por fila de salida). Panel {start+1}–{start+8}.")
                Malla(fila,"LN₁(X)",t["entrada_norm"][sub])
                fila2=ttk.Frame(f)
                fila2.pack(anchor="w")
                self.peso=Malla(fila2,"W_Q",t["q_pesos"][:,sub],comando=self.proyeccion)
                Malla(fila2,"bias Q",t["q_sesgos"][:,None])
                self.det=ver(f,"Selecciona un peso para reconstruir su consulta.")
                self.proyeccion(0,0)
            elif tipo in ("Productos q·k","Mezcla AV"):
                products=t["productos_s" if tipo.startswith("Prod") else "mezcla"]
                Malla(fila,"términos",products[ids],tags=names)
                if tipo.startswith("Prod"):
                    ver(f,"Suma por fila ÷ √8 para cada clave: "+vector(products.sum(-1)/8**.5))
                else:
                    ver(f,"Suma por columna: "+vector(products.sum(0)))

    def proyeccion(self,j,k):
        t=self.l
        self.peso.marcar(celda=(j,k),fila=j)
        p=(self.panel.get()-1)*8+k
        a=t["productos_q"][j].reshape(3,8).sum(-1)
        self.det.configure(text=(f"Característica {j+1} · término {p+1}: {cifra(t['q_pesos'][j,p])} × "
                                 f"{cifra(t['entrada_norm'][p])} = {cifra(t['productos_q'][j,p])}.\n"
                                 f"Tres subtotales de 8 términos: {vector(a)} + sesgo "
                                 f"{cifra(t['q_sesgos'][j])} → Q = {cifra(t['Q'][t['i'],j])}."))
