"""Teste da Etapa 0: a estrutura existe, os módulos importam e o config.yaml é válido."""

import importlib
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parent.parent

MODULOS = [
    "src.captura", "src.reconhecimento", "src.galeria", "src.presenca",
    "src.alertas", "src.lotacao", "src.banco", "src.relogio", "src.config",
    "src.modelos.base", "src.modelos.yunet_sface", "src.modelos.insightface_buffalo",
    "src.modelos.yolox",
    "ferramentas.cadastrar_fotos", "ferramentas.calibrar",
    "ferramentas.gerar_sinteticos", "ferramentas.gerenciar",
]


@pytest.mark.parametrize("nome", MODULOS)
def test_modulo_importa_e_tem_docstring(nome):
    modulo = importlib.import_module(nome)
    assert modulo.__doc__, f"{nome} precisa de docstring explicando seu papel"


def test_config_tem_secoes_e_limiares_por_modelo():
    config = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    for secao in ["cameras", "reconhecimento", "presenca", "alertas", "lotacao", "privacidade", "relogio"]:
        assert secao in config
    rec = config["reconhecimento"]
    assert rec["modelo"] in rec["limiares"]
    for limiares in rec["limiares"].values():
        assert limiares["novo"] < limiares["reconhece"] <= limiares["atualiza"] < limiares["redundante"]
