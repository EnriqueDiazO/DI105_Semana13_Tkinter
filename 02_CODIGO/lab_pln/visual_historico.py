"""Laboratorios matemáticos y aplicados de las semanas 1–11, sin reentrenar."""
import tkinter as tk
from tkinter import ttk

import numpy as np

from . import historico_ops as h
from .componentes import (LienzoDesplazable, Malla, borrar, cifra, combo, enlaces,
                          productos, vector, ver)
from .visual_atencion import matricial

NOTAS = {i:f"00_NOTAS/historico/DI105_Semana_{i:02d}_"+{1:"Notas",2:"Notas",3:"Notas_Avanzadas"}.get(
    i,"Guia_Principal")+".pdf" for i in (1,2,3,6,7,10,11)}
CODE="02_CODIGO/lab_pln/historico_ops.py"


class Ficha:
    def __init__(self,parent,app,titulo,sec,i,*,video="02",codigo=CODE,extra=None):
        sc=LienzoDesplazable(parent)
        sc.pack(fill="both",expand=True)
        self.app=app
        self.f=sc.interior
        ver(self.f,titulo,fuerte=True)
        if extra:
            ver(self.f,extra)
        self.b=ttk.Frame(self.f)
        self.b.pack(anchor="w",pady=(0,5))
        self.body=ttk.Frame(self.f)
        self.body.pack(fill="x")
        self.msg=ver(self.f,"")
        enlaces(self.f,app,sec,notas=NOTAS[i],video=video,codigo=codigo,notebook="04_arquitecturas",
                video_titulo=f"Video S13 · puente {video}")

    def campo(self,n,v,w=9,f=None):
        ttk.Label(f or self.b,text=n+" ").pack(side="left")
        t=tk.StringVar(value=v)
        ttk.Entry(f or self.b,textvariable=t,width=w).pack(side="left",padx=(0,7))
        return t

    def boton(self,t,cb,f=None):
        ttk.Button(f or self.b,text=t,command=cb).pack(side="left",padx=(0,5))

    def ejecutar(self,cb):
        try:
            self.msg.configure(text="")
            cb()
        except (ValueError,RuntimeError,IndexError,ArithmeticError) as e:
            self.msg.configure(text=f"Entrada no válida · {e} · Se conserva el cálculo anterior.")

    def limpiar(self):
        borrar(self.body)
        return self.body


def nums(var,n=None):
    x=np.array([float(v) for v in var.get().split()],dtype=float)
    if not 1<=len(x)<=12 or (n is not None and len(x)!=n) or not np.isfinite(x).all() or max(abs(x))>1e6:
        raise ValueError(f"Escribe {n or 'de 1 a 12'} valores finitos separados por espacios (|valor| ≤ 10⁶).")
    return x


def num(var):
    return float(nums(var,1)[0])


def grafo(parent,capas,*,w=600):
    """Los valores leídos del cálculo alimentan los nodos; las aristas indican flujo."""
    cv=tk.Canvas(parent,width=w,height=132,background="#f3f5fd",highlightthickness=0)
    cv.pack(anchor="w",pady=(0,5))
    k=len(capas)
    coords=[[(38+(w-76)*i/max(1,k-1),26+30*j+max(0,3-len(items))*15)
             for j in range(len(items))] for i,(_,items) in enumerate(capas)]
    for esq,dir_ in zip(coords,coords[1:]):
        for x,y in esq:
            for a,b in dir_:
                cv.create_line(x+22,y,a-22,b,fill="#a2abd2",arrow="last")
    for (tit,items),gr in zip(capas,coords,strict=True):
        cv.create_text(gr[0][0],118,text=tit,fill="#263451",font=("TkDefaultFont",9,"bold"))
        for (x,y),v in zip(gr,items,strict=True):
            cv.create_oval(x-25,y-12,x+25,y+12,fill="#dce4fb",outline="#8b8dc2")
            cv.create_text(x,y,text=cifra(v,4),fill="#203966")
    return cv


class Neurona(Ficha):
    def __init__(self,parent,app):
        super().__init__(parent,app,"Neurona y perceptrón  |  Modo matemático",
                         "Notas S1 · §§1.2.1, 1.3 y 1.7",1,video="07",
                         extra="Escalón para la decisión del perceptrón; compara con la salida continua de sigmoide, tanh o ReLU.")
        self.x=self.campo("x","1 2",13)
        self.w=self.campo("w",".5 -.25",14)
        self.b0=self.campo("sesgo",".1",6)
        self.tipo=tk.StringVar(value="Sigmoide")
        combo(self.b,self.tipo,("Escalón","Sigmoide","tanh","ReLU"),self.actualizar,width=10)
        self.boton("Calcular",self.actualizar)
        self.actualizar()

    def actualizar(self):
        self.ejecutar(self._calcular)

    def _calcular(self):
        x,w,b=nums(self.x,2),nums(self.w,2),num(self.b0)
        z,a=h.neurona(x,w,b,self.tipo.get())
        f=self.limpiar()
        ver(f,"z = x · w + b   →   a = φ(z)",fuerte=True)
        ver(f,f"Producto: {productos(x,w)}. Con b = {cifra(b)}, z = {cifra(z)}. {self.tipo.get()}(z) = {cifra(a)}.")
        grafo(f,[("Entradas",x),("Preactivación",[z]),("Salida",[a])])


class Densa(Ficha):
    def __init__(self,parent,app):
        super().__init__(parent,app,"Red 3 → 2 → 1 y regla de la cadena  |  Modo matemático",
                         "Notas S2 §1.5 · Notas avanzadas S3 §§1.2.6–1.2.8",3,video="07",
                         extra="Caso del curso. Cambia una entrada, el primer peso, el objetivo o la tasa; cada gradiente pertenece al mismo forward.")
        self.x=self.campo("x","1 2 -1",10)
        self.y=self.campo("objetivo","1",5)
        self.w=self.campo("W₁[1,1]",".5",6)
        self.eta=self.campo("η",".1",5)
        self.tipo=tk.StringVar(value="Forward")
        combo(self.b,self.tipo,("Forward","Backpropagation"),self.actualizar,width=17)
        self.boton("Calcular",self.actualizar)
        self.boton("Notas S2",lambda:app._recurso(NOTAS[2]))
        self.actualizar()

    def actualizar(self):
        self.ejecutar(self._calcular)

    def _calcular(self):
        r=h.densa(nums(self.x,3),num(self.y),num(self.eta),num(self.w))
        p=r["params"]
        f=self.limpiar()
        if self.tipo.get()=="Forward":
            ver(f,r"$Z_1 = X W_1 + b_1 \;\rightarrow\; A_1 = \mathrm{ReLU}(Z_1) \;\rightarrow\; Z_2 = A_1 W_2 + b_2 \;\rightarrow\; P = \sigma(Z_2)$",fuerte=True)
            grafo(f,[("X",r["X"][0]),("Z₁ preact.",r["Z1"][0]),("A₁ ReLU",r["A1"][0]),
                     ("Z₂ logit",r["Z2"][0]),("P",r["P"][0])])
            g=ttk.Frame(f)
            g.pack(anchor="w")
            for k in ("W1","b1","W2","b2"):
                Malla(g,k,p[k])
            ver(f,"Primera neurona oculta: "+productos(r["X"][0],p["W1"][:,0])+f" + {cifra(p['b1'][0])} → {cifra(r['Z1'][0,0])}.")
        else:
            ver(f,r"$\delta_2 = p - y;\;\; \delta_1 = (\delta_2 W_2^{\top}) \odot \mathbf{1}(Z_1 > 0) \;\rightarrow\; \nabla W_1 = x^{\top}\delta_1$ y $\nabla W_2 = A_1^{\top}\delta_2$",fuerte=True)
            ver(f,f"BCE = {cifra(r['perdida'])}   ·   δ₂ = {cifra(r['d2'][0,0])}   ·   δ₁ = {vector(r['d1'][0])}.")
            for datos,titulo in ((r["grad"],"Gradientes"),(r["despues"],"Tras una actualización de práctica")):
                f1=ttk.Frame(f)
                f1.pack(anchor="w")
                for k,m in datos.items():
                    Malla(f1,titulo+" · "+k,m,ancho=7)
            ver(f,"θ nueva = θ anterior − η ∇θ. La demostración no guarda ni reentrena ningún modelo.")


class Pechuga(Ficha):
    def __init__(self,parent,app):
        super().__init__(parent,app,"Predicción de precio · MLP de ocho neuronas S2  |  Modo aplicado",
                         "Notas S2 · §1.4 y práctica 01 MLP de pechuga",2,video="07",
                         extra="Pesos y escaladores exportados del JOBLIB original. La aplicación usa sólo NumPy. Regresión sobre este dataset histórico.")
        self.fecha=self.campo("Fecha ISO","2023-01-01",12)
        self.boton("Ejecutar modelo",self.cargar)

    def cargar(self):
        fecha=self.fecha.get()
        return self.app._trabajo(lambda ev,cb:h.pechuga(fecha),self.mostrar)

    def mostrar(self,r):
        dias,x,z,a,yn,y,sha=r
        f=self.limpiar()
        ver(f,f"{dias} días desde la fecha base → fecha escalada {cifra(x)} → predicción escalada {cifra(yn)}",fuerte=True)
        g=ttk.Frame(f)
        g.pack(anchor="w")
        Malla(g,"Preactivaciones",z)
        Malla(g,"Activaciones sigmoide",a)
        ver(f,f"Salida tras invertir el escalado de y = {y:.4f} en unidades del CSV. Estado original: {sha[:16]}…")


class Ventana(Ficha):
    def __init__(self,parent,app):
        super().__init__(parent,app,"Ventanas de convolución y pooling  |  Modo matemático",
                         "Guía S6 caps. 2–4 · Guía S7 §§2.1–2.4",6,video="08",
                         extra="Selecciona una celda de salida para ver su ventana. Correlación comparte el filtro sin invertirlo.")
        self.m=tk.StringVar(value="Correlación")
        combo(self.b,self.m,("Correlación","Máximo","Promedio"),self.caso,width=14)
        self.s=self.campo("Paso","1",3)
        self.p=self.campo("Relleno","0",3)
        self.relleno=self.b.winfo_children()[-1]
        self.boton("Recalcular",self.actualizar)
        self.boton("Ejemplo de la semana",self.caso)
        self.boton("Notas de pooling S7",lambda:app._recurso(NOTAS[7]))
        self.textos=ttk.Frame(self.f)
        self.textos.pack(anchor="w",before=self.body)
        self.ed={}
        for k,ancho in (("Imagen",18),("Filtro o forma del pooling",22)):
            l=ttk.LabelFrame(self.textos,text=k,padding=4)
            l.pack(side="left",padx=(0,6),anchor="n")
            w=tk.Text(l,width=ancho,height=4,wrap="none")
            w.pack()
            self.ed[k]=w
        self.caso()

    def caso(self):
        correlacion=self.m.get()=="Correlación"
        self.s.set("1" if correlacion else "2")
        self.p.set("0")
        self.relleno.state(["!disabled" if correlacion else "disabled"])
        for w,rs in zip(self.ed.values(),(h.IMAGEN if correlacion else h.POOL,h.FILTRO)):
            w.delete("1.0","end")
            w.insert("1.0","\n".join(" ".join(map(str,r)) for r in rs))
        self.actualizar()

    def actualizar(self):
        self.ejecutar(self._calcular)

    def _calcular(self):
        x,k=(matricial(w.get("1.0","end")) for w in self.ed.values())
        paso=int(self.s.get())
        p=int(self.p.get())
        modo=self.m.get()
        self.res=h.conv(x,k,paso,p,modo)
        self.stride, self.modo_resultado=paso,modo
        a,f,y,_=self.res
        p=self.limpiar()
        g=ttk.Frame(p)
        g.pack(anchor="w")
        self.im=Malla(g,"Entrada con borde" if modo=="Correlación" else "Entrada",a,ancho=5)
        Malla(g,"Filtro" if modo=="Correlación" else "Forma de ventana",f,ancho=5)
        self.out=Malla(g,"Mapa de salida",y,comando=self.sel,ancho=5)
        self.det=ver(p,"")
        self.sel(0,0)

    def sel(self,i,j):
        x,f,y,cortes=self.res
        self.out.marcar(celda=(i,j))
        for (r,c),(w,bg) in self.im.cells.items():
            if i*self.stride<=r<i*self.stride+f.shape[0] and j*self.stride<=c<j*self.stride+f.shape[1]:
                bg="#a9d2f6"
            w.configure(bg=bg,highlightbackground=bg)
        v=cortes[i,j].ravel()
        op=self.modo_resultado
        txt=(productos(v,f.ravel()) if op=="Correlación" else
             (f"máx{vector(v)} = {cifra(y[i,j])}" if op=="Máximo" else
              f"Suma {cifra(v.sum())} / {len(v)} = {cifra(y[i,j])}"))
        self.det.configure(text=f"Salida ({i+1}, {j+1}) · {txt}")


class Digitos(Ficha):
    def __init__(self,parent,app):
        super().__init__(parent,app,"LeNet moderna y AlexNet Mini con dígitos S7  |  Modo aplicado",
                         "Guía S7 · capítulos 4 y 5",7,video="08",
                         codigo="02_CODIGO/lab_pln/antecedentes/modelos_semana7.py",
                         extra="Los modelos del curso operan sobre dígitos 8 × 8, normalizados y ampliados a 32 × 32. No son pesos de ImageNet.")
        self.modelo=tk.StringVar(value="LeNet")
        combo(self.b,self.modelo,("LeNet","AlexNet Mini"),lambda:None,width=15)
        self.i=self.campo("Índice","0",6)
        self.boton("Ejecutar modelo",self.cargar)

    def cargar(self):
        try:
            i=int(self.i.get())
        except ValueError:
            self.msg.configure(text="El índice debe ser un entero no negativo.")
            return False
        modelo=self.modelo.get()
        return self.app._trabajo(lambda ev,cb:h.digito(modelo,i),self.mostrar)

    def mostrar(self,r):
        f=self.limpiar()
        ver(f,f"ID {r['id']} · clase real {r['y']} · predicción {r['pred']} · estado {r['sha'][:16]}…",fuerte=True)
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        fig=Figure(figsize=(7.8,2.55),dpi=100,layout="constrained")
        ax,fa,ba=fig.subplots(1,3)
        ax.imshow(r["imagen"],cmap="gray",vmin=0,vmax=16)
        ax.set_title("Imagen 8 × 8")
        a=fa.imshow(r["mapa"],cmap="coolwarm")
        fa.set_title("Primera convolución · mapa 0")
        fig.colorbar(a,ax=fa,fraction=.046)
        ba.bar(range(10),r["logits"],color="#514ab0")
        ba.set_xticks(range(10))
        ba.set_title("Logits por dígito")
        for p in (ax,fa):
            p.set_xticks([])
            p.set_yticks([])
        cv=FigureCanvasTkAgg(fig,master=f)
        cv.draw()
        cv.get_tk_widget().pack(anchor="w")
        ver(f,"   ".join(f"{k}: {tuple(s[1:])}" for k,s in r["formas"]),ancho=940)


class Estados(Ficha):
    def __init__(self,parent,app,tipo):
        self.tipo=tipo
        s="Guía S10 · §2.3 Ejemplo didáctico: tres pasos escalares" if tipo=="RNN" else "Guía S11 · "+(
            "§2 Estado oculto y LSTM" if tipo=="LSTM" else "§3 GRU y contraste de compuertas")
        super().__init__(parent,app,tipo+"  |  Modo matemático",s,10 if tipo=="RNN" else 11,
                         extra=("Ejemplo escalar original S10. El estado de un paso es entrada del siguiente."
                                if tipo=="RNN" else "Adaptación escalar de la celda de S11, no utiliza pesos del checkpoint."))
        if tipo=="RNN":
            self.x=self.campo("Serie x","1 .5 -.5",16)
            self.w=self.campo("wₓ",".8",5)
            self.wh=self.campo("wₕ",".5",5)
            self.bias=self.campo("b",".1",5)
            self.h0=self.campo("h inicial","0",5)
        else:
            self.x=self.campo("x","1",6)
            self.h0=self.campo("h previo",".25",6)
            self.c0=self.campo("c previo",".5",6) if tipo=="LSTM" else None
        self.boton("Calcular",self.actualizar)
        self.actualizar()

    def actualizar(self):
        self.ejecutar(self._calcular)

    def _calcular(self):
        if self.tipo=="RNN":
            wx,wh,b=num(self.w),num(self.wh),num(self.bias)
            r=h.rnn(nums(self.x),wx,wh,b,num(self.h0))
            f=self.limpiar()
            ver(f,r"$a_t = w_x x_t + w_h h_{t-1} + b \quad\cdot\quad h_t = \tanh(a_t)$",fuerte=True)
            grafo(f,[(f"h{j+1}",[row[-1]]) for j,row in enumerate(r)],w=max(550,72*len(r)))
            p=ttk.Frame(f)
            p.pack(anchor="w")
            def elige(i,_):
                x,h0,a,v=r[i]
                m.marcar(fila=i)
                txt.configure(text=f"Paso {i+1}: {cifra(wx)} × {cifra(x)} + {cifra(wh)} × {cifra(h0)} + {cifra(b)}"
                                   f" = {cifra(a)} → tanh = {cifra(v)}")
            m=Malla(p,"Traza",r,coltags=("xₜ","h previo","aₜ","hₜ"),comando=elige)
            txt=ver(f,"")
            elige(0,0)
        else:
            x,h0,c=num(self.x),num(self.h0),num(self.c0) if self.c0 is not None else 0.
            r=h.compuertas(self.tipo,x,h0,c)
            f=self.limpiar()
            ver(f,"Selecciona la compuerta o la mezcla que quieres recalcular.",fuerte=True)
            p=ttk.Frame(f)
            p.pack(anchor="w")
            def elige(j):
                nom,formula,a,b=r[j]
                lab.configure(text=f"{nom} · {formula}\nx = {cifra(x)}   h previo = {cifra(h0)}"
                                   +(f"   c previa = {cifra(c)}" if self.tipo=="LSTM" else "")
                                   +f"   →   argumento o suma = {cifra(a)}   ·   salida = {cifra(b)}")
                m.marcar(fila=j)
            for j,(nom,_,_,__) in enumerate(r):
                self.boton(nom,lambda j=j: elige(j),p)
            p=ttk.Frame(f)
            p.pack(anchor="w",pady=6)
            m=Malla(p,"Compuertas",np.array([(a,b) for _,__,a,b in r]),
                    tags=[a for a,*_ in r],coltags=("Argumento","Salida"),comando=lambda i,_:elige(i))
            lab=ver(f,"")
            elige(0)


class Temperatura(Ficha):
    def __init__(self,parent,app):
        super().__init__(parent,app,"Pronóstico horario · LSTM y GRU S11  |  Modo aplicado",
                         "Guía S11 · §§1 y 4, experimento de pronóstico",11,
                         codigo="02_CODIGO/consulta_historica/S11/02_CODIGO/predecir_guardado.py",
                         extra="Ventanas de 12 horas, normalizadas con los parámetros de entrenamiento S11. Los pesos y cortes no cambian.")
        self.tipo=tk.StringVar(value="LSTM")
        combo(self.b,self.tipo,("LSTM","GRU"),lambda:None,width=7)
        self.idx=self.campo("Índice del objetivo","1511",7)
        self.boton("Ejecutar modelo",self.cargar)

    def cargar(self):
        t=self.tipo.get()
        try:
            j=int(self.idx.get())
        except ValueError:
            self.msg.configure(text="El índice debe ser un entero.")
            return False
        return self.app._trabajo(lambda ev,cb:h.temperatura(t,j),self.mostrar)

    def mostrar(self,r):
        f=self.limpiar()
        ver(f,f"{r['fecha']} · pronóstico {r['pred']:.5f} °C · observado {r['y']:.2f} °C · persistencia {r['x'][-1]:.2f} °C",fuerte=True)
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        fig=Figure(figsize=(7.5,2.5),dpi=100,layout="constrained")
        ax=fig.subplots()
        ax.plot(range(-12,0),r["x"],"o-",label="ventana")
        ax.scatter([0],[r["pred"]],marker="^",label="pronóstico")
        ax.scatter([0],[r["y"]],marker="s",label="observado")
        ax.set(xlabel="Horas respecto al objetivo",ylabel="°C")
        ax.legend()
        cv=FigureCanvasTkAgg(fig,master=f)
        cv.draw()
        cv.get_tk_widget().pack(anchor="w")
        ver(f,"Ventana estandarizada = "+vector(r["x_norm"])+f" · Estado {r['sha'][:16]}…")


def montar_historico(parent,app,nombre):
    perfiles={
        "Redes densas":[("Neurona / Perceptrón",Neurona,()),("MLP / Forward / Backprop",Densa,()),("MLP de pechuga",Pechuga,())],
        "Convolucionales":[("Convolución y pooling",Ventana,()),("LeNet y AlexNet Mini",Digitos,())],
        "Recurrentes":[(t,Estados,(t,)) for t in ("RNN","LSTM","GRU")]+[("Pronóstico horario",Temperatura,())],
    }
    root=ttk.Notebook(parent)
    root.pack(fill="both",expand=True)
    for tit,cls,args in perfiles[nombre]:
        p=ttk.Frame(root)
        root.add(p,text=tit)
        app._opcional(root,p,lambda cls=cls,p=p,args=args:cls(p,app,*args))
    return root
