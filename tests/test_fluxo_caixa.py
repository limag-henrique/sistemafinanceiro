import pytest

from src.exceptions import DominioError
from src.models.fluxo_caixa import GerenciadorFinanceiro
from src.models.despesa import Despesa
from src.models.receita import Receita


def test_fluxo_caixa_usa_receita_despesa_polimorficamente():
    fluxo = GerenciadorFinanceiro([
        Receita("Salário", 1000, "01/06/2026", "trabalho"),
        Despesa("Mercado", 250, "2026-06-02", "alimentacao"),
    ])
    assert fluxo.calcular_balanco() == 750
    assert fluxo.saldo_disponivel_aporte() == 150
    assert fluxo.calcular_balanco_mensal(6, 2026) == 750


def test_fluxo_rejeita_objeto_fora_do_contrato():
    fluxo = GerenciadorFinanceiro()
    with pytest.raises(DominioError):
        fluxo.adicionar({"valor": 10})
