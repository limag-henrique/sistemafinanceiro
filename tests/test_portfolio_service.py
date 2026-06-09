import pytest

from src.models.ativos import Acao
from src.services import cache_service
from src.services.portfolio_service import PortfolioService


def _petr4():
    return {
        "nome": "PETR4.SA",
        "ticker": "PETR4.SA",
        "tipo": "Acao",
        "quantidade": 1000.0,
        "preco_compra": 70.0,
        "valor_investido": 70000.0,
        "operacao_usd": False,
        "is_custom": False,
        "status": "Ativo",
    }


def test_ticker_pendente_considera_preco_ausente_na_sessao(monkeypatch):
    monkeypatch.setattr(cache_service, "obter_valor", lambda chave: None)

    tickers_yf, tickers_kraken = PortfolioService.extrair_tickers_pendentes(
        [_petr4()], {"AMD": 491.70}
    )

    assert tickers_yf == ["PETR4.SA"]
    assert tickers_kraken == []


def test_renda_fixa_sem_ticker_nao_vira_ticker_nan(monkeypatch):
    monkeypatch.setattr(cache_service, "obter_valor", lambda chave: None)

    renda_fixa = {
        "nome": "CDB POS-FIXADO (% DO CDI)",
        "ticker": float("nan"),
        "tipo": "Renda Fixa",
        "quantidade": 1.0,
        "preco_compra": 600.0,
        "valor_investido": 600.0,
        "is_custom": False,
    }

    assert PortfolioService.extrair_tickers_pendentes([renda_fixa], {}) == ([], [])


def test_obter_preco_cotacao_usa_ticker_normalizado():
    investimento = _petr4()
    investimento["nome"] = "PETR4"
    investimento["ticker"] = "PETR4"

    assert PortfolioService.obter_preco_cotacao(investimento, {"PETR4.SA": 41.22}) == 41.22


def test_valor_ativo_vinculado_busca_cotacao_pendente(monkeypatch):
    def buscar_precos(investimentos, precos_existentes=None, forcar=False):
        precos = dict(precos_existentes or {})
        precos["PETR4.SA"] = 41.22
        return precos

    monkeypatch.setattr(PortfolioService, "buscar_precos_pendentes", staticmethod(buscar_precos))

    assert PortfolioService.calcular_valor_ativo_vinculado("PETR4.SA", [_petr4()], {}) == pytest.approx(41220.0)


def test_aporte_usd_preserva_preco_medio_em_dolar_e_valor_pago_em_reais():
    ativo = Acao(
        ticker="AMD",
        nome="AMD",
        quantidade=2.0,
        preco_compra=100.0,
        data_compra="01/06/2026",
        operacao_usd=True,
        valor_pago=1060.0,
    )

    ativo.adicionar_aporte(
        valor=100.0,
        data="02/06/2026",
        preco_unitario=200.0,
        quantidade=0.5,
        valor_pago_aporte=530.0,
    )

    assert ativo.quantidade == pytest.approx(2.5)
    assert ativo.preco_compra == pytest.approx(120.0)
    assert ativo.valor_pago == pytest.approx(1590.0)
    assert ativo.to_dict()["valor_investido"] == pytest.approx(1590.0)
