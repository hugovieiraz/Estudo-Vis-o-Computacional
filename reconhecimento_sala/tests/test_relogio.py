from datetime import datetime

import pytest

from src.relogio import Relogio, RelogioSimulado, criar_relogio


def test_relogio_simulado_comeca_na_data_dada_e_fica_parado():
    r = RelogioSimulado(datetime(2026, 11, 12, 9, 0))
    assert r.agora() == datetime(2026, 11, 12, 9, 0)
    assert r.agora() == r.agora()


def test_avancar_dias_horas_e_minutos():
    r = RelogioSimulado(datetime(2026, 11, 12, 9, 0))
    r.avancar(dias=15)
    assert r.agora() == datetime(2026, 11, 27, 9, 0)
    r.avancar(horas=2, minutos=30)
    assert r.agora() == datetime(2026, 11, 27, 11, 30)


def test_relogio_simulado_nao_volta_no_tempo():
    r = RelogioSimulado()
    with pytest.raises(ValueError):
        r.avancar(dias=-1)


def test_criar_relogio_pelo_config():
    assert isinstance(criar_relogio({"modo": "real"}), Relogio)
    assert not criar_relogio(None).simulado
    r = criar_relogio({"modo": "simulado", "data_inicial_simulada": "2026-12-01T07:00:00"})
    assert r.simulado and r.agora() == datetime(2026, 12, 1, 7, 0)
