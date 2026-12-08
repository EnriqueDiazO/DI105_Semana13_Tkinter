"""LeNet moderna y dos representaciones delimitadas de AlexNet para DI105 S07."""
from __future__ import annotations

import torch
from torch import nn


class LeNetModernoDigits(nn.Module):
    """Adaptación didáctica, no reproducción literal de LeNet-5 (1998)."""

    def __init__(self) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 6, 5), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(6, 16, 5), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(16, 120, 5), nn.ReLU(),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(), nn.Linear(120, 84), nn.ReLU(), nn.Linear(84, 10)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(x))


class AlexNetRasgosReferencia(nn.Module):
    """Bloques convolucionales tipo AlexNet para trazado de formas con 227².

    No tiene clasificador entrenado ni reproduce la distribución original en
    dos GPU. La entrada de 227² hace enteras las formas 55→27→13→6 de esta
    reconstrucción moderna; el artículo original habla de recortes 224².
    """

    def __init__(self) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 96, 11, stride=4), nn.ReLU(),
            nn.MaxPool2d(3, stride=2),
            nn.Conv2d(96, 256, 5, padding=2, groups=2), nn.ReLU(),
            nn.MaxPool2d(3, stride=2),
            nn.Conv2d(256, 384, 3, padding=1), nn.ReLU(),
            nn.Conv2d(384, 384, 3, padding=1, groups=2), nn.ReLU(),
            nn.Conv2d(384, 256, 3, padding=1, groups=2), nn.ReLU(),
            nn.MaxPool2d(3, stride=2),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.features(x)


class AlexNetMiniDigits(nn.Module):
    """Adaptación CPU con cinco convoluciones, ReLU y pooling solapado.

    Está reducida para imágenes locales 32² y 10 clases. Omite la LRN
    histórica; no se le atribuyen pesos ni métricas de ImageNet.
    """

    def __init__(self) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 16, 5, padding=2), nn.ReLU(),
            nn.MaxPool2d(3, stride=2),
            nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(),
            nn.MaxPool2d(3, stride=2),
            nn.Conv2d(32, 48, 3, padding=1), nn.ReLU(),
            nn.Conv2d(48, 48, 3, padding=1, groups=2), nn.ReLU(),
            nn.Conv2d(48, 32, 3, padding=1, groups=2), nn.ReLU(),
            nn.MaxPool2d(3, stride=2),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(), nn.Linear(32 * 3 * 3, 64), nn.ReLU(),
            nn.Dropout(0.30), nn.Linear(64, 10),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(x))


def contar_parametros(modelo: nn.Module) -> int:
    return sum(p.numel() for p in modelo.parameters())


def trazar_formas(modelo: nn.Module, x: torch.Tensor) -> list[tuple[str, tuple[int, ...]]]:
    """Usa hooks temporales; siempre los retira al concluir."""
    formas: list[tuple[str, tuple[int, ...]]] = []
    handles = []
    for nombre, capa in modelo.named_modules():
        if len(list(capa.children())) == 0:
            handles.append(capa.register_forward_hook(
                lambda _m, _i, out, n=nombre: formas.append((n, tuple(out.shape)))
            ))
    estaba_entrenando = modelo.training
    try:
        modelo.eval()
        with torch.no_grad():
            modelo(x)
    finally:
        for handle in handles:
            handle.remove()
        modelo.train(estaba_entrenando)
    return formas
