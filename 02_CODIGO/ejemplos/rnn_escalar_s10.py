from math import tanh

# Valores del ejemplo escalar de la Semana 10.
x = [1.0, 0.5, -0.5]
w_xh, w_hh, b = 0.8, 0.5, 0.1
h = 0.0
for t, entrada in enumerate(x, start=1):
    h = tanh(w_xh * entrada + w_hh * h + b)
    print(t, round(h, 6))
assert len(x) == 3
