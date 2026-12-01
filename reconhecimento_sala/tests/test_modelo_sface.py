"""Teste de fumaça do YuNet + SFace. Pula se os modelos não foram baixados."""
from pathlib import Path

import numpy as np
import pytest

from src.config import carregar_config
from src.modelos import ARQUIVOS_SFACE, criar_modelo_rostos
from src.modelos.base import Deteccao

PASTA = Path(carregar_config()["caminhos"]["modelos"])
pytestmark = pytest.mark.skipif(
    not all((PASTA / f).is_file() for f in ARQUIVOS_SFACE.values()),
    reason="modelos não baixados (rode python ferramentas/baixar_modelos.py)",
)


@pytest.fixture(scope="module")
def modelo():
    return criar_modelo_rostos({"modelo": "sface"}, PASTA)


def test_dimensao_do_sface_e_128(modelo):
    assert modelo.nome == "sface" and modelo.dimensao == 128


def test_imagem_sem_rosto_nao_detecta_nada(modelo):
    assert modelo.detectar(np.zeros((480, 640, 3), dtype=np.uint8)) == []


def test_embedding_tem_norma_1(modelo):
    imagem = np.random.default_rng(0).integers(0, 255, (480, 640, 3), dtype=np.uint8)
    # pontos de um rosto fictício no formato do YuNet (caixa, 5 pontos, confiança)
    bruto = np.array([200, 150, 160, 200, 250, 220, 330, 220, 290, 270, 255, 310, 325, 310, 0.99],
                     dtype=np.float32)
    v = modelo.embedding(imagem, Deteccao((200, 150, 160, 200), 0.99, bruto))
    assert v.shape == (128,) and v.dtype == np.float32
    assert np.linalg.norm(v) == pytest.approx(1.0, abs=1e-5)


def test_modelo_desconhecido_da_erro_claro():
    with pytest.raises(ValueError, match="desconhecido"):
        criar_modelo_rostos({"modelo": "inexistente"}, PASTA)
