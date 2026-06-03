import pytest

from src.exceptions import ValidacaoError
from src.services.validadores import normalizar_data, valor_positivo, ticker_valido


def test_normalizar_data_aceita_formatos_principais():
    assert normalizar_data("18/05/2026") == "2026-05-18"
    assert normalizar_data("2026-05-18") == "2026-05-18"


def test_valor_positivo_rejeita_negativo():
    with pytest.raises(ValidacaoError):
        valor_positivo(-1)


def test_ticker_valido_rejeita_caracteres_invalidos():
    with pytest.raises(ValidacaoError):
        ticker_valido("PETR4;DROP")
