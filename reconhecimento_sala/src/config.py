"""Leitura do config.yaml.

Carrega e valida os parâmetros do projeto; nenhum caminho ou valor fixo no código.
"""
from __future__ import annotations

from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
CAMINHOS_PADRAO = {
    "banco": "dados/banco.db",
    "fotos_rostos": "dados/rostos",
    "modelos": "modelos_baixados",
    "logs": "dados/logs",
}


def carregar_config(caminho: str | Path | None = None) -> dict:
    """Lê o config.yaml. Caminhos relativos passam a ser relativos à pasta do projeto."""
    arquivo = Path(caminho) if caminho else RAIZ / "config.yaml"
    config = yaml.safe_load(arquivo.read_text(encoding="utf-8")) or {}
    caminhos = {**CAMINHOS_PADRAO, **(config.get("caminhos") or {})}
    config["caminhos"] = {
        chave: str(valor if Path(valor).is_absolute() else RAIZ / valor) for chave, valor in caminhos.items()
    }
    config.setdefault("reconhecimento", {})
    return config


def camera_de_identificacao(config: dict) -> dict:
    """A câmera com papel 'identificacao' (entrada); padrão: webcam 0."""
    for camera in config.get("cameras") or []:
        if camera.get("papel") == "identificacao":
            return camera
    return {"nome": "entrada", "papel": "identificacao", "fonte": 0}
