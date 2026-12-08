"""Ejemplos portables. Usa el mismo núcleo que la aplicación y los notebooks."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab_pln.inferencia import GPT_ENTRENADO, ejecutar

casos = [
    ("Clasificación temática", "el telescopio observa la órbita", "LSTM · conjunta"),
    ("Similitud léxica", "célula estrella", "CBOW"),
    ("Predicción Word2Vec", "la recibe", "CBOW"),
    ("Siguiente token y generación", "la célula", GPT_ENTRENADO),
]
for tarea, texto, modelo in casos:
    r = ejecutar(tarea, texto, modelo)
    print(tarea, " | ", r["salida"][0 if "clase" not in r else 1])
    if "generados" in r:
        print("Continuación:", " ".join(r["generados"]), "| EOS:", r["eos"])
