"""Recarga los dos checkpoints de la Semana 11 y verifica una predicción sin entrenar."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
config = json.loads((ROOT / "04_MODELOS/configuracion.json").read_text(encoding="utf-8"))
assert config["columnas_entrada"] == ["temperature_c"]
assert config["horizonte"] == 1
with (ROOT / "03_DATOS/air_quality_uci.csv").open(encoding="utf-8") as handle:
    serie = [float(row["temperature_c"]) for row in csv.DictReader(handle)]
with (ROOT / "06_RESULTADOS/predicciones_prueba.csv").open(encoding="utf-8") as handle:
    primera = next(csv.DictReader(handle))
t = config["cortes_objetivo"][1]
ventana = [(v - config["media_train"]) / config["desv_train"] for v in serie[t-config["ventana"]:t]]
x = torch.tensor(ventana, dtype=torch.float32).reshape(1, config["ventana"], 1)

class Pronosticador(nn.Module):
    def __init__(self, tipo: str, unidades: int):
        super().__init__()
        self.recurrente = (nn.LSTM if tipo == "LSTM" else nn.GRU)(1, unidades, batch_first=True)
        self.salida = nn.Linear(unidades, 1)

    def forward(self, entrada: torch.Tensor) -> torch.Tensor:
        secuencia, _ = self.recurrente(entrada)
        return self.salida(secuencia[:, -1, :])

for tipo in ("LSTM", "GRU"):
    modelo = Pronosticador(tipo, config["unidades_ocultas"])
    modelo.load_state_dict(torch.load(ROOT / "04_MODELOS" / f"{tipo.lower()}_state_dict.pt", map_location="cpu", weights_only=True))
    modelo.eval()
    with torch.no_grad():
        prediccion = float(modelo(x).item() * config["desv_train"] + config["media_train"])
    esperado = float(primera[f"{tipo}_C"])
    assert abs(prediccion - esperado) <= 1e-5, (tipo, prediccion, esperado)
    print(tipo, primera["timestamp"], f"{prediccion:.6f} °C", "recarga verificada")
