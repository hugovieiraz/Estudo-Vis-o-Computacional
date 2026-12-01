"""Relógio do sistema: real ou simulado.

Todo o código usa ``relogio.agora()`` em vez de ``datetime.now()``. Assim os
testes e a demonstração do alerta de ausência podem avançar o tempo sem esperar.
"""
from __future__ import annotations

from datetime import datetime, timedelta


class Relogio:
    """Relógio real: devolve a hora do sistema."""

    simulado = False

    def agora(self) -> datetime:
        return datetime.now()


class RelogioSimulado(Relogio):
    """Relógio parado que só anda quando alguém manda (testes e demonstração)."""

    simulado = True

    def __init__(self, inicio: datetime | None = None):
        self._agora = inicio or datetime(2026, 1, 1, 8, 0, 0)

    def agora(self) -> datetime:
        return self._agora

    def avancar(self, *, dias: float = 0, horas: float = 0, minutos: float = 0, segundos: float = 0) -> datetime:
        delta = timedelta(days=dias, hours=horas, minutes=minutos, seconds=segundos)
        if delta < timedelta(0):
            raise ValueError("O relógio simulado não volta no tempo.")
        self._agora += delta
        return self._agora

    def definir(self, momento: datetime) -> None:
        self._agora = momento


def criar_relogio(config: dict | None) -> Relogio:
    """Cria o relógio a partir da seção ``relogio`` do config.yaml."""
    cfg = config or {}
    if cfg.get("modo", "real") == "simulado":
        inicial = cfg.get("data_inicial_simulada")
        if isinstance(inicial, str):
            inicial = datetime.fromisoformat(inicial)
        return RelogioSimulado(inicial)
    return Relogio()
