"""Interface trocável dos modelos de IA.

O resto do código só fala com estas interfaces; o modelo usado é escolhido no
config.yaml. Padrão com licença comercial: YuNet + SFace (rostos) e YOLOX (pessoas).
Para rostos, chame ``criar_modelo_rostos(config_reconhecimento, pasta_modelos)``.
"""
from __future__ import annotations

from pathlib import Path

from .base import Deteccao, ModeloRostos, normalizar

ARQUIVOS_SFACE = {
    "detector": "face_detection_yunet_2023mar.onnx",
    "reconhecedor": "face_recognition_sface_2021dec.onnx",
}


def criar_modelo_rostos(config_reconhecimento: dict, pasta_modelos: str | Path = "modelos_baixados") -> ModeloRostos:
    nome = config_reconhecimento.get("modelo", "sface")
    pasta = Path(pasta_modelos)
    if nome == "sface":
        from .yunet_sface import ModeloSFace

        return ModeloSFace(
            pasta / ARQUIVOS_SFACE["detector"],
            pasta / ARQUIVOS_SFACE["reconhecedor"],
            confianca_minima=float(config_reconhecimento.get("confianca_deteccao", 0.8)),
        )
    if nome == "buffalo_l":
        raise NotImplementedError(
            "buffalo_l (InsightFace, só pesquisa) ainda não foi implementado; use modelo: sface."
        )
    raise ValueError(f"Modelo de rosto desconhecido no config.yaml: {nome!r}")


__all__ = ["Deteccao", "ModeloRostos", "normalizar", "criar_modelo_rostos", "ARQUIVOS_SFACE"]
