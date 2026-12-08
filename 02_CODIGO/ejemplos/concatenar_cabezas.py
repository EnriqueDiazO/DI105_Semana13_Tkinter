import torch

# Tensor de formas, no pesos ni atencion aprendida.
n, cabezas, pasos, d_v = 1, 3, 3, 8
z = torch.arange(n * cabezas * pasos * d_v)
z = z.reshape(n, cabezas, pasos, d_v)
concat = z.transpose(1, 2).reshape(n, pasos, cabezas * d_v)
assert concat.shape == (1, 3, 24)
assert torch.equal(concat[0, 1, 8:16], z[0, 1, 1])
print("Cabezas:", tuple(z.shape), "| Unificadas:", tuple(concat.shape))
