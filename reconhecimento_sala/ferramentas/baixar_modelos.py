"""Baixa os modelos YuNet e SFace do OpenCV Zoo para a pasta ``caminhos.modelos`` do config.yaml.

Uso: python ferramentas/baixar_modelos.py
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # permite importar src/

BASE = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models"
MODELOS = {
    "face_detection_yunet_2023mar.onnx": (
        f"{BASE}/face_detection_yunet/face_detection_yunet_2023mar.onnx",
        "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    ),
    "face_recognition_sface_2021dec.onnx": (
        f"{BASE}/face_recognition_sface/face_recognition_sface_2021dec.onnx",
        "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
    ),
}


def sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def main(pasta: str | None = None) -> int:
    if pasta is None:
        from src.config import carregar_config  # noqa: E402

        pasta = carregar_config()["caminhos"]["modelos"]
    destino = Path(pasta)
    destino.mkdir(parents=True, exist_ok=True)
    for nome, (url, hash_esperado) in MODELOS.items():
        arquivo = destino / nome
        if arquivo.exists() and sha256(arquivo) == hash_esperado:
            print(f"ok (já existe): {arquivo}")
            continue
        print(f"baixando {nome}...")
        urllib.request.urlretrieve(url, arquivo)
        if sha256(arquivo) != hash_esperado:
            arquivo.unlink()
            print(f"ERRO: hash diferente em {nome}; arquivo apagado.")
            return 1
        print(f"ok: {arquivo}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
