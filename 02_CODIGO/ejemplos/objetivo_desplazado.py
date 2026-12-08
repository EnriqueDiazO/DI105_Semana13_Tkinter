# Primera frase del corpus de entrenamiento del curso.
frase = "la c\u00e9lula recibe energ\u00eda"
unidades = ["BOS"] + frase.split() + ["EOS"]
x, y = unidades[:-1], unidades[1:]
assert y[-1] == "EOS" and x[0] == "BOS"
assert len(x) == len(y) == 5
for entrada, objetivo in zip(x, y):
    print(entrada, "->", objetivo)
