"""Adaptaciones con argumentos editables y recarga de modelos históricos del curso."""
import csv
from datetime import date
from functools import lru_cache
import json
from math import tanh

import numpy as np
import torch
from torch import nn

from .antecedentes.calculos_numpy import cargar_caso, forward, retropropagacion, actualizar, sigmoide
from .antecedentes.manual_s10 import SCALAR_X, SCALAR_H0, SCALAR_W_XH, SCALAR_W_HH, SCALAR_B
from .rutas import RAIZ, huella

IMAGEN = [[1,2,0,1],[3,1,2,0],[0,1,3,2],[2,0,1,4]]
FILTRO = [[1,0],[0,-1]]
POOL = [[1,5,2,0],[2,4,3,7],[0,6,8,1],[9,3,2,5]]
S11 = RAIZ / "02_CODIGO/consulta_historica/S11"


def neurona(x,w,b,modo):
    z=float(x@w+b)
    valores={"Escalón":float(z>=0),"Sigmoide":float(sigmoide(z)),
             "tanh":tanh(z),"ReLU":max(0,z)}
    return z,valores[modo]


def densa(x=None, y=None, eta=.1, w=None):
    X,Y,params=cargar_caso(RAIZ/"03_DATOS/S03")
    if x is not None:
        X,Y=np.asarray(x,dtype=float)[None,:],np.asarray([[y]], dtype=float)
    if w is not None:
        params["W1"][0,0]=w
    res=forward(X,params)
    loss,g=retropropagacion(X,Y,params)
    despues=actualizar(params,g,eta)
    d2=(res["P"]-Y)/len(X)
    d1=(d2@params["W2"].T)*(res["Z1"]>0)
    return dict(res, X=X, Y=Y, params=params, perdida=loss, grad=g, despues=despues, d2=d2, d1=d1)


def conv(x,filtro,paso=1,relleno=0,modo="Correlación"):
    if not 1<=paso<=4 or not 0<=relleno<=2:
        raise ValueError("Elige paso de 1 a 4 y relleno de 0 a 2.")
    x=np.asarray(x,dtype=float)
    f=np.asarray(filtro,dtype=float)
    if modo!="Correlación" and len(f)!=f.shape[1]:
        raise ValueError("Para pooling escribe una ventana cuadrada en la caja Filtro.")
    x=np.pad(x,relleno) if modo=="Correlación" else x
    if min(x.shape-np.array(f.shape))<0:
        raise ValueError("No cabe la ventana. Reduce el filtro o aumenta el relleno en correlación.")
    py=(x.shape[0]-f.shape[0])//paso+1
    px=(x.shape[1]-f.shape[1])//paso+1
    y=np.empty((py,px))
    cortes={}
    for i in range(py):
        for j in range(px):
            v=x[i*paso:i*paso+f.shape[0],j*paso:j*paso+f.shape[1]]
            cortes[i,j]=v
            y[i,j]={"Correlación":float((v*f).sum()),"Máximo":float(v.max()),"Promedio":float(v.mean())}[modo]
    return x,f,y,cortes


def rnn(xs=SCALAR_X,wx=SCALAR_W_XH,wh=SCALAR_W_HH,b=SCALAR_B,h=SCALAR_H0):
    pasos=[]
    for x in xs:
        a=wx*x+wh*h+b
        pasos.append((x,h,a,tanh(a)))
        h=pasos[-1][-1]
    return np.asarray(pasos)


def compuertas(tipo,x,h,c):
    """Adaptación escalar S13 con las ecuaciones de nn.LSTM/GRU de S11."""
    s=lambda a:float(sigmoide(a))
    if tipo=="LSTM":
        i,f,g,o=(.8*x+.2*h+.1,.3*x+.6*h,-.5*x+.9*h,.4*x-.2*h-.1)
        i_,f_,g_,o_=s(i),s(f),tanh(g),s(o)
        cnew=f_*c+i_*g_
        op=[("Entrada","σ(.8x + .2h + .1)",i,i_),("Olvido","σ(.3x + .6h)",f,f_),
            ("Candidato","tanh(−.5x + .9h)",g,g_),("Salida","σ(.4x − .2h − .1)",o,o_),
            ("Celda","f × c previa + i × g",f_*c+i_*g_,cnew),
            ("Oculto","o × tanh(c nueva)",o_*tanh(cnew),o_*tanh(cnew))]
        return op
    r,z=.8*x+.2*h+.1,.3*x+.6*h
    r_,z_=s(r),s(z)
    na=-.5*x+r_*(.9*h+.1)
    n_=tanh(na)
    hnew=z_*h+(1-z_)*n_
    return [("Reinicio","σ(.8x + .2h + .1)",r,r_),("Actualización","σ(.3x + .6h)",z,z_),
            ("Candidato","tanh(−.5x + r × (.9h + .1))",na,n_),
            ("Oculto","z × h previo + (1 − z) × n",hnew,hnew)]


@lru_cache(maxsize=1)
def _mlp():
    p=RAIZ/"06_RESULTADOS/S02/mlp_8_neuronas.npz"
    with np.load(p,allow_pickle=False) as d:
        return {k:d[k] for k in d.files}


def pechuga(fecha):
    p=_mlp()
    dia=(date.fromisoformat(fecha)-date.fromisoformat(str(p["inicio"]))).days
    x=(dia-p["mx"])/p["sx"]
    z=x[:,None] @ p["w1"]+p["b1"]
    a=sigmoide(z)
    yn=a@p["w2"]+p["b2"]
    return dia,float(x.item()),z,a,float(yn.item()),float((yn*p["sy"]+p["my"]).item()),str(p["sha256"])


@lru_cache(maxsize=1)
def _digitos():
    d=RAIZ/"03_DATOS/S07/digits_full.npz"
    h=huella(d)
    meta=json.loads(d.with_name("digits_full_metadata.json").read_text(encoding="utf-8"))
    if h!=meta["sha256"]:
        raise ValueError("El dataset de dígitos no coincide con su huella.")
    with np.load(d,allow_pickle=False) as npz:
        return npz["images"],npz["target"],npz["sample_id"],h


@lru_cache(maxsize=2)
def _cnn(clase):
    from .antecedentes.modelos_semana7 import LeNetModernoDigits, AlexNetMiniDigits
    c,n={"LeNet":(LeNetModernoDigits,"lenet_moderno_digits.pt"),
         "AlexNet Mini":(AlexNetMiniDigits,"alexnet_mini_digits.pt")}[clase]
    p=RAIZ/"06_RESULTADOS/S07"/n
    estado=torch.load(p,map_location="cpu",weights_only=True)
    if estado["architecture"]!=c.__name__ or estado["dataset_sha256"]!=_digitos()[3]:
        raise ValueError("El checkpoint no coincide con su clase o su dataset.")
    m=c()
    m.load_state_dict(estado["state_dict"],strict=True)
    return m.eval(),huella(p)


@torch.inference_mode()
def digito(clase,i):
    from .antecedentes.modelos_semana7 import trazar_formas
    images,y,ids,_=_digitos()
    if not 0<=i<len(y):
        raise ValueError(f"Elige un índice de 0 a {len(y)-1}.")
    m,h=_cnn(clase)
    x=torch.from_numpy(images[i].astype(np.float32)/16)[None,None]
    x=nn.functional.interpolate(x,size=(32,32),mode="bilinear",align_corners=False)
    out=m(x)
    mapa=m.features[0](x)[0,0].numpy()
    return {"imagen":images[i], "y":int(y[i]), "id":int(ids[i]), "pred":int(out.argmax()),
            "logits":out[0].numpy(), "formas":trazar_formas(m,x), "mapa":mapa, "sha":h}


@lru_cache(maxsize=1)
def _serie():
    c=json.loads((S11/"04_MODELOS/configuracion.json").read_text(encoding="utf-8"))
    with (S11/"03_DATOS/air_quality_uci.csv").open(encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    return c,rows


class Pronosticador(nn.Module):
    """Misma clase afín-recurrente de predecir_guardado.py, sin código de nivel superior."""
    def __init__(self, tipo, unidades):
        super().__init__()
        self.recurrente=(nn.LSTM if tipo=="LSTM" else nn.GRU)(1,unidades,batch_first=True)
        self.salida=nn.Linear(unidades,1)

    def forward(self,x):
        seq,_=self.recurrente(x)
        return self.salida(seq[:,-1,:])


@lru_cache(maxsize=2)
def _rnn(tipo):
    c,_=_serie()
    p=S11/f"04_MODELOS/{tipo.lower()}_state_dict.pt"
    m=Pronosticador(tipo,c["unidades_ocultas"])
    m.load_state_dict(torch.load(p,map_location="cpu",weights_only=True),strict=True)
    return m.eval(),huella(p)


@torch.inference_mode()
def temperatura(tipo,t):
    if tipo not in ("LSTM","GRU"):
        raise ValueError("Elige LSTM o GRU.")
    c,rows=_serie()
    n=c["ventana"]
    if not n<=t<len(rows):
        raise ValueError(f"El objetivo debe estar entre {n} y {len(rows)-1}.")
    m,sha=_rnn(tipo)
    raw=np.array([float(row["temperature_c"]) for row in rows[t-n:t]])
    media,desv=c["media_train"],c["desv_train"]
    x=torch.tensor((raw-media)/desv,dtype=torch.float32).reshape(1,n,1)
    pred=float(m(x).item()*desv+media)
    return {"x":raw,"x_norm":x[0,:,0].numpy(),"pred":pred,"y":float(rows[t]["temperature_c"]),
            "fecha":rows[t].get("timestamp",str(t)), "sha":sha, "cortes":c["cortes_objetivo"]}
