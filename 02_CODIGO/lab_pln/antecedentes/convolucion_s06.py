"""Correlacion cruzada 2D, calculada ventana por ventana."""
import numpy as np

imagen = np.array([[1, 2, 0, 1],
                   [3, 1, 2, 0],
                   [0, 1, 3, 2],
                   [2, 0, 1, 4]], dtype=int)
filtro = np.array([[1, 0], [0, -1]], dtype=int)
alto = imagen.shape[0] - filtro.shape[0] + 1
ancho = imagen.shape[1] - filtro.shape[1] + 1
salida = np.zeros((alto, ancho), dtype=int)

for fila in range(alto):
    for columna in range(ancho):
        ventana = imagen[fila:fila + 2, columna:columna + 2]
        salida[fila, columna] = np.sum(ventana * filtro)

print("Entrada:", imagen.shape, "Filtro:", filtro.shape, "Salida:", salida.shape)
print(salida)
assert salida.tolist() == [[0, 0, 0], [2, -2, 0], [0, 0, -1]]
