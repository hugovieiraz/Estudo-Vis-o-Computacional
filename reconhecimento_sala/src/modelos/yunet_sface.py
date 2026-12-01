"""Modelo padrão: YuNet (detecção, MIT) + SFace (reconhecimento, Apache-2.0).

Os dois vêm do OpenCV Zoo e rodam em CPU com ``cv2.FaceDetectorYN`` e
``cv2.FaceRecognizerSF``. Baixe os arquivos .onnx com
``python ferramentas/baixar_modelos.py`` (vão para ``caminhos.modelos``).
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from .base import Deteccao, ModeloRostos, normalizar


class ModeloSFace(ModeloRostos):
    nome = "sface"
    dimensao = 128

    def __init__(self, caminho_detector: str | Path, caminho_reconhecedor: str | Path,
                 confianca_minima: float = 0.8):
        for caminho in (caminho_detector, caminho_reconhecedor):
            if not Path(caminho).is_file():
                raise FileNotFoundError(
                    f"Modelo não encontrado: {caminho}. Rode: python ferramentas/baixar_modelos.py"
                )
        self._detector = cv2.FaceDetectorYN.create(
            str(caminho_detector), "", (320, 320), confianca_minima, 0.3, 5000
        )
        self._reconhecedor = cv2.FaceRecognizerSF.create(str(caminho_reconhecedor), "")
        self._tamanho = (0, 0)

    def detectar(self, imagem: np.ndarray) -> list[Deteccao]:
        altura, largura = imagem.shape[:2]
        if (largura, altura) != self._tamanho:
            self._detector.setInputSize((largura, altura))
            self._tamanho = (largura, altura)
        _, faces = self._detector.detect(imagem)
        if faces is None:
            return []
        deteccoes = []
        for f in faces:
            x, y, w, h = (int(round(v)) for v in f[:4])
            deteccoes.append(Deteccao(caixa=(x, y, w, h), confianca=float(f[14]), bruto=f.copy()))
        return deteccoes

    def embedding(self, imagem: np.ndarray, deteccao: Deteccao) -> np.ndarray:
        if deteccao.bruto is None:
            raise ValueError("A detecção precisa dos pontos do YuNet para alinhar o rosto.")
        alinhado = self._reconhecedor.alignCrop(imagem, deteccao.bruto)
        return normalizar(self._reconhecedor.feature(alinhado))
