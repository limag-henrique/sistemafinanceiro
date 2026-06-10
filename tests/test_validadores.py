import pytest

from src.exceptions import ValidacaoError
from src.models.despesa import Despesa
from src.models.receita import Receita
from src.services.ui_helpers import formatar_moeda_br, parse_moeda_br
from src.services.validadores import normalizar_data, valor_positivo, ticker_valido


def test_normalizar_data_aceita_formatos_principais():
    assert normalizar_data("18/05/2026") == "2026-05-18"
    assert normalizar_data("2026-05-18") == "2026-05-18"


def test_valor_positivo_rejeita_negativo():
    with pytest.raises(ValidacaoError):
        valor_positivo(-1)


def test_mascara_moeda_formata_e_parseia_padrao_br():
    assert formatar_moeda_br(1234.5) == "1.234,50"
    assert parse_moeda_br("1.234,50") == 1234.5


def test_mascara_moeda_trata_digitos_como_centavos():
    assert parse_moeda_br("1234") == 12.34


def test_ticker_valido_rejeita_caracteres_invalidos():
    with pytest.raises(ValidacaoError):
        ticker_valido("PETR4;DROP")


def test_categoria_aluguel_eh_preservada_em_receita_e_despesa():
    receita = Receita("Aluguel recebido", 1200, "01/06/2026", "Aluguel")
    despesa = Despesa("Aluguel", 900, "01/06/2026", "Aluguel")

    assert receita.to_dict()["categoria"] == "aluguel"
    assert despesa.to_dict()["categoria"] == "aluguel"


def test_receita_rejeita_categoria_invalida():
    with pytest.raises(ValidacaoError):
        Receita("Entrada", 100, "01/06/2026", "categoria inexistente")
