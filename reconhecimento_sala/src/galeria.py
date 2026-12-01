"""Galeria de rostos: templates por pessoa e busca por similaridade.

Na Etapa 1 a galeria é simples: cada pessoa nova recebe um código
``desconhecido_001``, ``desconhecido_002``... e um template. A nota de uma
pessoa é o MÁXIMO da similaridade de cosseno com os templates dela.
As regras de atualização de templates (F4) entram na Etapa 2.
"""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

import numpy as np

from . import banco
from .modelos.base import normalizar
from .relogio import Relogio

PREFIXO_DESCONHECIDO = "desconhecido_"
_PADRAO_CODIGO = re.compile(rf"^{PREFIXO_DESCONHECIDO}(\d+)$")


class ModeloIncompativel(RuntimeError):
    """A galeria foi criada com outro modelo/dimensão: é preciso recadastrar."""


@dataclass(frozen=True)
class Resultado:
    pessoa_id: int
    codigo: str
    nome: str | None
    similaridade: float

    @property
    def rotulo(self) -> str:
        return self.nome or self.codigo


class Galeria:
    def __init__(self, conexao: sqlite3.Connection, modelo: str, dimensao: int, relogio: Relogio):
        self.conexao = conexao
        self.modelo = modelo
        self.dimensao = int(dimensao)
        self.relogio = relogio
        self._verificar_modelo()
        self._cache: tuple[np.ndarray, np.ndarray] | None = None

    # ------------------------------------------------------------------ modelo
    def _verificar_modelo(self) -> None:
        """Garante que todos os templates foram gerados pelo modelo atual.

        Embeddings de modelos diferentes não são comparáveis (nem a dimensão
        bate: SFace = 128, ArcFace = 512). Se o modelo mudou, avisamos que é
        preciso recadastrar em vez de comparar lixo.
        """
        modelo_salvo = banco.ler_meta(self.conexao, "modelo_rostos")
        dimensao_salva = banco.ler_meta(self.conexao, "dimensao_embedding")
        tem_templates = self.conexao.execute("SELECT 1 FROM templates LIMIT 1").fetchone() is not None
        if tem_templates and modelo_salvo is not None and (
            modelo_salvo != self.modelo or int(dimensao_salva) != self.dimensao
        ):
            raise ModeloIncompativel(
                f"A galeria foi criada com o modelo {modelo_salvo} (embedding de {dimensao_salva}), "
                f"mas o config.yaml pede {self.modelo} ({self.dimensao}). Trocar de modelo exige "
                "recadastrar os templates: volte o modelo no config.yaml ou use outro banco."
            )
        banco.gravar_meta(self.conexao, "modelo_rostos", self.modelo)
        banco.gravar_meta(self.conexao, "dimensao_embedding", str(self.dimensao))

    # ------------------------------------------------------------------- busca
    def _matriz(self) -> tuple[np.ndarray, np.ndarray]:
        if self._cache is None:
            linhas = self.conexao.execute(
                "SELECT pessoa_id, embedding FROM templates WHERE modelo = ? ORDER BY id",
                (self.modelo,),
            ).fetchall()
            if linhas:
                ids = np.array([l["pessoa_id"] for l in linhas], dtype=np.int64)
                matriz = np.stack([np.frombuffer(l["embedding"], dtype=np.float32) for l in linhas])
            else:
                ids = np.empty(0, dtype=np.int64)
                matriz = np.empty((0, self.dimensao), dtype=np.float32)
            self._cache = (ids, matriz)
        return self._cache

    def buscar(self, embedding: np.ndarray) -> Resultado | None:
        """Pessoa mais parecida (máximo por pessoa) ou None se a galeria está vazia."""
        vetor = self._conferir(embedding)
        ids, matriz = self._matriz()
        if len(ids) == 0:
            return None
        sims = matriz @ vetor  # cosseno, pois tudo tem norma 1
        melhor = int(np.argmax(sims))
        pessoa_id = int(ids[melhor])
        linha = self.conexao.execute(
            "SELECT codigo, nome FROM pessoas WHERE id = ?", (pessoa_id,)
        ).fetchone()
        return Resultado(pessoa_id, linha["codigo"], linha["nome"], float(sims[melhor]))

    # ---------------------------------------------------------------- escrita
    def proximo_codigo(self) -> str:
        maior = 0
        for (codigo,) in self.conexao.execute(
            "SELECT codigo FROM pessoas WHERE codigo LIKE ?", (PREFIXO_DESCONHECIDO + "%",)
        ):
            m = _PADRAO_CODIGO.match(codigo)
            if m:
                maior = max(maior, int(m.group(1)))
        return f"{PREFIXO_DESCONHECIDO}{maior + 1:03d}"

    def criar_desconhecido(self, embedding: np.ndarray, origem: str = "automatico") -> Resultado:
        vetor = self._conferir(embedding)
        agora = self.relogio.agora().isoformat(timespec="seconds")
        codigo = self.proximo_codigo()
        cursor = self.conexao.execute(
            "INSERT INTO pessoas (codigo, criado_em) VALUES (?, ?)", (codigo, agora)
        )
        pessoa_id = int(cursor.lastrowid)
        self._inserir_template(pessoa_id, vetor, origem, agora)
        self.conexao.commit()
        return Resultado(pessoa_id, codigo, None, 1.0)

    def adicionar_template(self, pessoa_id: int, embedding: np.ndarray, origem: str,
                           ancora: bool = False) -> None:
        vetor = self._conferir(embedding)
        agora = self.relogio.agora().isoformat(timespec="seconds")
        self._inserir_template(pessoa_id, vetor, origem, agora, ancora)
        self.conexao.commit()

    def _inserir_template(self, pessoa_id: int, vetor: np.ndarray, origem: str, agora: str,
                          ancora: bool = False) -> None:
        self.conexao.execute(
            "INSERT INTO templates (pessoa_id, embedding, dimensao, modelo, ancora, origem, criado_em) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (pessoa_id, vetor.tobytes(), self.dimensao, self.modelo, int(ancora), origem, agora),
        )
        self._cache = None

    def total_pessoas(self) -> int:
        return int(self.conexao.execute("SELECT COUNT(*) FROM pessoas").fetchone()[0])

    def _conferir(self, embedding: np.ndarray) -> np.ndarray:
        vetor = normalizar(embedding)
        if vetor.shape[0] != self.dimensao:
            raise ValueError(
                f"Embedding com {vetor.shape[0]} posições, mas o modelo {self.modelo} usa {self.dimensao}."
            )
        return vetor
