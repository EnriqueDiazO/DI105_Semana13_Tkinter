from math import exp, isclose

# Logits archivados de la demostracion con LSTM, no pesos nuevos.
clases = ["biologia", "astronomia"]
logits = [-0.5583130121231079, 0.43424928188323975]
exponenciales = [exp(s - max(logits)) for s in logits]
p = [v / sum(exponenciales) for v in exponenciales]
i = max(range(len(clases)), key=p.__getitem__)
assert isclose(sum(p), 1.0) and i == 1
print(clases[i], [round(x, 4) for x in p])
