import numpy as np
import pytest

from src import banco
from src.galeria import Galeria, ModeloIncompativel
from src.relogio import RelogioSimulado

DIM = 128


def vetor(semente: int) -> np.ndarray:
    v = np.random.default_rng(semente).standard_normal(DIM).astype(np.float32)
    return v / np.linalg.norm(v)


def perto(v: np.ndarray, ruido: float, semente: int = 99) -> np.ndarray:
    r = np.random.default_rng(semente).standard_normal(DIM).astype(np.float32)
    w = v + ruido * r / np.linalg.norm(r)
    return w / np.linalg.norm(w)


@pytest.fixture
def galeria():
    return Galeria(banco.conectar(":memory:"), "sface", DIM, RelogioSimulado())


def test_galeria_vazia_nao_acha_ninguem(galeria):
    assert galeria.buscar(vetor(1)) is None


def test_codigos_sequenciais_com_tres_digitos(galeria):
    codigos = [galeria.criar_desconhecido(vetor(i)).codigo for i in range(3)]
    assert codigos == ["desconhecido_001", "desconhecido_002", "desconhecido_003"]


def test_codigo_continua_depois_do_maior_existente(galeria):
    for i in range(3):
        galeria.criar_desconhecido(vetor(i))
    galeria.conexao.execute("DELETE FROM pessoas WHERE codigo = 'desconhecido_002'")
    assert galeria.proximo_codigo() == "desconhecido_004"


def test_busca_acha_a_pessoa_certa(galeria):
    a = galeria.criar_desconhecido(vetor(1))
    galeria.criar_desconhecido(vetor(2))
    achado = galeria.buscar(perto(vetor(1), 0.3))
    assert achado.pessoa_id == a.pessoa_id
    assert achado.codigo == "desconhecido_001"
    assert achado.similaridade > 0.9


def test_nota_da_pessoa_e_o_maximo_entre_os_templates(galeria):
    a = galeria.criar_desconhecido(vetor(1))
    galeria.adicionar_template(a.pessoa_id, vetor(5), origem="teste")
    achado = galeria.buscar(vetor(5))
    assert achado.pessoa_id == a.pessoa_id
    assert achado.similaridade == pytest.approx(1.0, abs=1e-5)


def test_embedding_e_salvo_como_float32_com_dimensao_do_modelo(galeria):
    galeria.criar_desconhecido(vetor(1) * 7)  # é normalizado antes de salvar
    linha = galeria.conexao.execute("SELECT embedding, dimensao, modelo FROM templates").fetchone()
    salvo = np.frombuffer(linha["embedding"], dtype=np.float32)
    assert linha["dimensao"] == DIM and salvo.shape == (DIM,)
    assert linha["modelo"] == "sface"
    assert np.linalg.norm(salvo) == pytest.approx(1.0, abs=1e-5)


def test_recusa_embedding_de_outra_dimensao(galeria):
    with pytest.raises(ValueError):
        galeria.buscar(np.ones(512, dtype=np.float32))


def test_avisa_quando_o_modelo_muda_e_ja_ha_templates():
    conexao = banco.conectar(":memory:")
    Galeria(conexao, "sface", 128, RelogioSimulado()).criar_desconhecido(vetor(1))
    with pytest.raises(ModeloIncompativel, match="recadastrar"):
        Galeria(conexao, "buffalo_l", 512, RelogioSimulado())


def test_trocar_modelo_com_galeria_vazia_e_permitido():
    conexao = banco.conectar(":memory:")
    Galeria(conexao, "sface", 128, RelogioSimulado())
    g = Galeria(conexao, "buffalo_l", 512, RelogioSimulado())
    assert banco.ler_meta(conexao, "dimensao_embedding") == "512"
    assert g.dimensao == 512


def test_migracao_idempotente_e_dados_persistem(tmp_path):
    caminho = tmp_path / "dados" / "banco.db"
    g = Galeria(banco.conectar(caminho), "sface", DIM, RelogioSimulado())
    g.criar_desconhecido(vetor(1))
    g.conexao.close()
    g2 = Galeria(banco.conectar(caminho), "sface", DIM, RelogioSimulado())
    assert g2.total_pessoas() == 1
    assert g2.buscar(vetor(1)).codigo == "desconhecido_001"


def test_criado_em_usa_o_relogio(galeria):
    galeria.relogio.avancar(dias=3)
    galeria.criar_desconhecido(vetor(1))
    criado = galeria.conexao.execute("SELECT criado_em FROM pessoas").fetchone()[0]
    assert criado == galeria.relogio.agora().isoformat(timespec="seconds")
