"""Schema SQLite e funções de acesso.

Etapa 1 cria só as tabelas necessárias para a galeria (pessoas, templates e
meta). A migração é idempotente: pode rodar toda vez que o programa abre.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pessoas (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo         TEXT NOT NULL UNIQUE,      -- desconhecido_001, ...
    nome           TEXT,                      -- preenchido na rotulagem (Etapa 3)
    criado_em      TEXT NOT NULL,
    ultima_entrada TEXT,
    ativo          INTEGER NOT NULL DEFAULT 1,
    sintetico      INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS templates (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    pessoa_id    INTEGER NOT NULL REFERENCES pessoas(id) ON DELETE CASCADE,
    embedding    BLOB NOT NULL,               -- float32, tamanho = dimensao
    dimensao     INTEGER NOT NULL,            -- 128 no SFace, 512 no ArcFace
    modelo       TEXT NOT NULL,
    ancora       INTEGER NOT NULL DEFAULT 0,  -- verificado por humano: nunca sai
    origem       TEXT NOT NULL,               -- automatico, cadastro, rotulagem...
    criado_em    TEXT NOT NULL,
    caminho_foto TEXT
);

CREATE INDEX IF NOT EXISTS idx_templates_pessoa ON templates(pessoa_id);
CREATE INDEX IF NOT EXISTS idx_pessoas_criado_em ON pessoas(criado_em);
CREATE INDEX IF NOT EXISTS idx_pessoas_ultima_entrada ON pessoas(ultima_entrada);
"""


def conectar(caminho: str | Path) -> sqlite3.Connection:
    """Abre o banco (criando a pasta se preciso), liga WAL e roda a migração.

    ``caminho`` pode ser ``":memory:"`` nos testes.
    """
    if str(caminho) != ":memory:":
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(str(caminho), check_same_thread=False)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.execute("PRAGMA journal_mode = WAL")  # o painel lê enquanto o serviço escreve
    migrar(conexao)
    return conexao


def migrar(conexao: sqlite3.Connection) -> None:
    conexao.executescript(SCHEMA)
    conexao.commit()


def ler_meta(conexao: sqlite3.Connection, chave: str) -> str | None:
    linha = conexao.execute("SELECT valor FROM meta WHERE chave = ?", (chave,)).fetchone()
    return None if linha is None else linha["valor"]


def gravar_meta(conexao: sqlite3.Connection, chave: str, valor: str) -> None:
    conexao.execute(
        "INSERT INTO meta (chave, valor) VALUES (?, ?) "
        "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor",
        (chave, valor),
    )
    conexao.commit()
