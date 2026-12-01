"""Detecção + embedding + busca na galeria, quadro a quadro.

Faixas de similaridade (limiares por modelo, no config.yaml):

* ``>= limiar_reconhece`` → **reconhecido** (mostra o ID)
* entre ``limiar_novo`` e ``limiar_reconhece`` → **incerto** (não faz nada)
* ``< limiar_novo`` → candidato a pessoa **nova**

Um candidato só vira ``desconhecido_NNN`` depois de aparecer em
``confirmacao_quadros.necessarios`` quadros analisados seguidos (com tolerância
de ``janela``), para não criar IDs a partir de um quadro borrado ou de lado.
O embedding salvo é a média dos quadros confirmados.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np

from .galeria import Galeria
from .modelos.base import ModeloRostos, normalizar
from .relogio import Relogio

RECONHECIDO = "reconhecido"
INCERTO = "incerto"
NOVO = "novo"          # acabou de virar desconhecido_NNN
PENDENTE = "pendente"  # candidato a novo, ainda confirmando
PEQUENO = "pequeno"    # rosto pequeno demais, ignorado


@dataclass(frozen=True)
class Limiares:
    reconhece: float
    novo: float

    @classmethod
    def do_config(cls, cfg: dict, modelo: str) -> "Limiares":
        """Usa ``reconhecimento.limiares.<modelo>`` se existir; senão os valores gerais."""
        especificos = (cfg.get("limiares") or {}).get(modelo) or {}

        def valor(chave: str, padrao: float) -> float:
            return float(especificos.get(chave, cfg.get(f"limiar_{chave}", padrao)))

        limiares = cls(reconhece=valor("reconhece", 0.45), novo=valor("novo", 0.30))
        if limiares.novo > limiares.reconhece:
            raise ValueError("limiar_novo precisa ser menor ou igual a limiar_reconhece.")
        return limiares


@dataclass
class ResultadoRosto:
    caixa: tuple[int, int, int, int]
    faixa: str
    similaridade: float | None = None
    rotulo: str | None = None


@dataclass
class _Candidato:
    embeddings: list[np.ndarray] = field(default_factory=list)
    vistos: int = 0
    falhas: int = 0
    visto_em: datetime | None = None

    @property
    def media(self) -> np.ndarray:
        return normalizar(np.mean(self.embeddings, axis=0))


class ConfirmadorNovos:
    """Junta embeddings de um rosto desconhecido até confirmá-lo em vários quadros."""

    def __init__(self, limiar_mesmo: float, necessarios: int = 3, janela: int = 5,
                 validade: timedelta = timedelta(seconds=3)):
        self.limiar_mesmo = limiar_mesmo
        self.necessarios = max(1, int(necessarios))
        self.falhas_toleradas = max(0, int(janela) - self.necessarios)
        self.validade = validade
        self.candidatos: list[_Candidato] = []
        self._vistos_no_quadro: set[int] = set()

    def observar(self, embedding: np.ndarray, agora: datetime) -> np.ndarray | None:
        """Registra uma observação. Devolve o embedding médio quando confirmar."""
        self._expirar(agora)
        candidato = self._mais_parecido(embedding)
        if candidato is None:
            candidato = _Candidato()
            self.candidatos.append(candidato)
        candidato.embeddings.append(embedding)
        candidato.vistos += 1
        candidato.visto_em = agora
        self._vistos_no_quadro.add(id(candidato))
        if candidato.vistos >= self.necessarios:
            self.candidatos.remove(candidato)
            return candidato.media
        return None

    def fim_do_quadro(self) -> None:
        """Conta uma falha para candidatos que não apareceram neste quadro analisado."""
        for c in list(self.candidatos):
            if id(c) not in self._vistos_no_quadro:
                c.falhas += 1
                if c.falhas > self.falhas_toleradas:
                    self.candidatos.remove(c)
        self._vistos_no_quadro = set()

    def _mais_parecido(self, embedding: np.ndarray) -> _Candidato | None:
        melhor, melhor_sim = None, self.limiar_mesmo
        for c in self.candidatos:
            sim = float(c.media @ embedding)
            if sim >= melhor_sim:
                melhor, melhor_sim = c, sim
        return melhor

    def _expirar(self, agora: datetime) -> None:
        self.candidatos = [c for c in self.candidatos if c.visto_em and agora - c.visto_em <= self.validade]


class Reconhecedor:
    def __init__(self, modelo: ModeloRostos, galeria: Galeria, relogio: Relogio, cfg: dict):
        self.modelo = modelo
        self.galeria = galeria
        self.relogio = relogio
        self.limiares = Limiares.do_config(cfg, modelo.nome)
        self.largura_minima = int(cfg.get("largura_minima_rosto_px", 80))
        self.cadastro_automatico = bool(cfg.get("cadastro_automatico", True))
        conf = cfg.get("confirmacao_quadros") or {}
        self.confirmador = ConfirmadorNovos(
            limiar_mesmo=self.limiares.reconhece,
            necessarios=conf.get("necessarios", 3),
            janela=conf.get("janela", 5),
        )

    def processar(self, quadro: np.ndarray) -> list[ResultadoRosto]:
        resultados = []
        for det in self.modelo.detectar(quadro):
            if det.largura < self.largura_minima:
                resultados.append(ResultadoRosto(det.caixa, PEQUENO))
                continue
            resultados.append(self.classificar(det.caixa, self.modelo.embedding(quadro, det)))
        self.confirmador.fim_do_quadro()
        return resultados

    def classificar(self, caixa, embedding: np.ndarray) -> ResultadoRosto:
        """Decide a faixa de um embedding (separado de ``processar`` para testar sem câmera)."""
        achado = self.galeria.buscar(embedding)
        sim = None if achado is None else achado.similaridade
        if achado is not None and sim >= self.limiares.reconhece:
            return ResultadoRosto(caixa, RECONHECIDO, sim, achado.rotulo)
        if achado is not None and sim >= self.limiares.novo:
            return ResultadoRosto(caixa, INCERTO, sim, None)
        if not self.cadastro_automatico:
            return ResultadoRosto(caixa, INCERTO, sim, None)
        confirmado = self.confirmador.observar(normalizar(embedding), self.relogio.agora())
        if confirmado is None:
            return ResultadoRosto(caixa, PENDENTE, sim, None)
        novo = self.galeria.criar_desconhecido(confirmado)
        return ResultadoRosto(caixa, NOVO, sim, novo.codigo)
