import numpy as np
import pytest

from src import banco
from src.galeria import Galeria
from src.modelos.base import Deteccao, ModeloRostos
from src.reconhecimento import (INCERTO, NOVO, PENDENTE, PEQUENO, RECONHECIDO,
                                Limiares, Reconhecedor)
from src.relogio import RelogioSimulado
from tests.test_galeria import DIM, perto, vetor

CFG = {
    "largura_minima_rosto_px": 80,
    "cadastro_automatico": True,
    "confirmacao_quadros": {"necessarios": 3, "janela": 5},
    "limiar_reconhece": 0.45,
    "limiar_novo": 0.30,
    "limiares": {"falso": {"reconhece": 0.40, "novo": 0.25}},
}


class ModeloFalso(ModeloRostos):
    """Devolve rostos pré-programados por quadro: o 'quadro' é uma lista de (largura, embedding)."""

    nome = "falso"
    dimensao = DIM

    def detectar(self, quadro):
        return [Deteccao((0, 0, w, w), 0.99, bruto=e) for w, e in quadro]

    def embedding(self, quadro, det):
        return det.bruto


@pytest.fixture
def rec():
    relogio = RelogioSimulado()
    galeria = Galeria(banco.conectar(":memory:"), "falso", DIM, relogio)
    return Reconhecedor(ModeloFalso(), galeria, relogio, CFG)


def passo(rec, *rostos, largura=120):
    rec.relogio.avancar(segundos=0.25)  # 4 quadros por segundo
    return rec.processar([(largura, r) for r in rostos])


def test_limiares_por_modelo_tem_prioridade():
    assert Limiares.do_config(CFG, "falso") == Limiares(0.40, 0.25)
    assert Limiares.do_config(CFG, "sface") == Limiares(0.45, 0.30)


def test_rosto_novo_so_vira_id_depois_de_tres_quadros(rec):
    pessoa = vetor(1)
    faixas = [passo(rec, perto(pessoa, 0.2, s))[0] for s in range(3)]
    assert [f.faixa for f in faixas] == [PENDENTE, PENDENTE, NOVO]
    assert faixas[2].rotulo == "desconhecido_001"
    assert rec.galeria.total_pessoas() == 1


def test_mesma_pessoa_depois_e_reconhecida_e_nao_cria_id_novo(rec):
    pessoa = vetor(1)
    for s in range(3):
        passo(rec, perto(pessoa, 0.2, s))
    for s in range(10, 20):
        r = passo(rec, perto(pessoa, 0.4, s))[0]
        assert r.faixa == RECONHECIDO and r.rotulo == "desconhecido_001"
    assert rec.galeria.total_pessoas() == 1


def test_duas_pessoas_recebem_ids_diferentes(rec):
    a, b = vetor(1), vetor(2)
    for s in range(3):
        passo(rec, perto(a, 0.2, s), perto(b, 0.2, s + 50))
    assert rec.galeria.total_pessoas() == 2
    rotulos = {r.rotulo for r in passo(rec, a, b)}
    assert rotulos == {"desconhecido_001", "desconhecido_002"}


def test_quadro_solto_nao_cria_pessoa(rec):
    passo(rec, vetor(1))
    for _ in range(5):
        passo(rec)  # sumiu
    passo(rec, vetor(1))
    assert rec.galeria.total_pessoas() == 0


def test_candidato_expira_com_o_tempo(rec):
    passo(rec, vetor(1))
    passo(rec, vetor(1))
    rec.relogio.avancar(minutos=1)
    assert passo(rec, vetor(1))[0].faixa == PENDENTE
    assert rec.galeria.total_pessoas() == 0


def test_rosto_pequeno_e_ignorado(rec):
    for _ in range(5):
        assert passo(rec, vetor(1), largura=40)[0].faixa == PEQUENO
    assert rec.galeria.total_pessoas() == 0


def test_faixa_incerta_nao_cria_nem_reconhece(rec):
    a = vetor(1)
    rec.galeria.criar_desconhecido(a)
    # vetor com similaridade ~0.35 com a: entre limiar_novo (0.25) e limiar_reconhece (0.40)
    outro = vetor(7)
    outro = outro - (outro @ a) * a
    outro /= np.linalg.norm(outro)
    meio = 0.35 * a + np.sqrt(1 - 0.35**2) * outro
    for _ in range(5):
        r = passo(rec, meio)[0]
        assert r.faixa == INCERTO and r.similaridade == pytest.approx(0.35, abs=1e-3)
    assert rec.galeria.total_pessoas() == 1


def test_sem_cadastro_automatico_nao_cria_ninguem():
    relogio = RelogioSimulado()
    galeria = Galeria(banco.conectar(":memory:"), "falso", DIM, relogio)
    rec = Reconhecedor(ModeloFalso(), galeria, relogio, {**CFG, "cadastro_automatico": False})
    for _ in range(5):
        passo(rec, vetor(1))
    assert galeria.total_pessoas() == 0
