"""Contratos (interfaces) dos modelos de rosto.

O resto do sistema (galeria, reconhecimento, presença) só conversa com
``ModeloRostos``. Para trocar SFace por outro modelo, basta criar outra
implementação e registrá-la em ``src/modelos/__init__.py``. Cada modelo informa
a dimensão do embedding (128 no SFace, 512 no ArcFace); trocar de modelo exige
recadastrar os templates, e a galeria avisa (``ModeloIncompativel``).
O contrato do detector de pessoas (YOLOX) entra na Etapa 4.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Deteccao:
    """Um rosto encontrado num quadro."""

    caixa: tuple[int, int, int, int]  # x, y, largura, altura (pixels)
    confianca: float
    # Dados brutos do detector (ex.: os 15 valores do YuNet), usados pelo
    # próprio modelo para alinhar o rosto antes de gerar o embedding.
    bruto: np.ndarray | None = field(default=None, repr=False)

    @property
    def largura(self) -> int:
        return self.caixa[2]


class ModeloRostos(ABC):
    """Detecção + embedding de rostos."""

    nome: str = "base"
    dimensao: int = 0  # tamanho do embedding (SFace = 128, ArcFace = 512)

    @abstractmethod
    def detectar(self, imagem: np.ndarray) -> list[Deteccao]:
        """Encontra rostos numa imagem BGR."""

    @abstractmethod
    def embedding(self, imagem: np.ndarray, deteccao: Deteccao) -> np.ndarray:
        """Vetor float32 de tamanho ``dimensao`` e norma 1 para o rosto detectado."""


def normalizar(vetor: np.ndarray) -> np.ndarray:
    """Converte para float32 e deixa com norma 1 (cosseno vira produto escalar)."""
    v = np.asarray(vetor, dtype=np.float32).ravel()
    n = float(np.linalg.norm(v))
    return v / n if n > 0 else v
