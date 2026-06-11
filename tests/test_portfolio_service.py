import pytest
import pandas as pd

from src.models.ativos import Acao
from src.services import cache_service, proventos_service, yfinance_client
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


def test_tickers_pendentes_ignoram_cache_antigo_para_ativo_usd(monkeypatch):
    valores_cache = {
        "yfinance_preco_AAPL": 303.85,
        "yfinance_preco_BRL=X": 5.19,
    }
    monkeypatch.setattr(cache_service, "obter_valor", lambda chave: valores_cache.get(chave))

    apple = {
        "nome": "AAPL",
        "ticker": "AAPL",
        "tipo": "Acao",
        "quantidade": 1.0,
        "preco_compra": 314.0,
        "valor_investido": 1664.20,
        "valor_pago": 1664.20,
        "operacao_usd": True,
        "status": "Ativo",
    }

    tickers_yf, tickers_kraken = PortfolioService.extrair_tickers_pendentes([apple], {})

    assert tickers_yf == ["BRL=X", "AAPL"]
    assert tickers_kraken == []


def test_buscar_precos_pendentes_atualiza_mesmo_com_cache_antigo(monkeypatch):
    valores_cache = {
        "yfinance_preco_AAPL": 303.85,
        "yfinance_preco_BRL=X": 5.19,
    }
    monkeypatch.setattr(cache_service, "obter_valor", lambda chave: valores_cache.get(chave))

    chamadas = []

    def buscar_precos(tickers):
        chamadas.append(tickers)
        return {"BRL=X": 5.20, "AAPL": 289.92}

    monkeypatch.setattr("src.services.portfolio_service.buscar_precos_multiplos", buscar_precos)

    apple = {
        "nome": "AAPL",
        "ticker": "AAPL",
        "tipo": "Acao",
        "quantidade": 1.0,
        "preco_compra": 314.0,
        "valor_investido": 1664.20,
        "valor_pago": 1664.20,
        "operacao_usd": True,
        "status": "Ativo",
    }

    precos = PortfolioService.buscar_precos_pendentes([apple], {})

    assert chamadas == [["BRL=X", "AAPL"]]
    assert precos["AAPL"] == pytest.approx(289.92)
    assert precos["BRL=X"] == pytest.approx(5.20)


def test_buscar_precos_pendentes_forcado_nao_preserva_preco_antigo_da_sessao(monkeypatch):
    def buscar_precos(tickers):
        assert tickers == ["BRL=X", "AAPL"]
        return {"BRL=X": 5.20, "AAPL": 289.92}

    monkeypatch.setattr("src.services.portfolio_service.buscar_precos_multiplos", buscar_precos)

    apple = {
        "nome": "AAPL",
        "ticker": "AAPL",
        "tipo": "Acao",
        "quantidade": 1.0,
        "preco_compra": 314.0,
        "valor_investido": 1664.20,
        "valor_pago": 1664.20,
        "operacao_usd": True,
        "status": "Ativo",
    }

    precos = PortfolioService.buscar_precos_pendentes(
        [apple],
        {"BRL=X": 5.1921000480651855, "AAPL": 303.85009765625},
        forcar=True,
    )

    assert precos["AAPL"] == pytest.approx(289.92)
    assert precos["BRL=X"] == pytest.approx(5.20)
    assert precos["AAPL"] != pytest.approx(303.85009765625)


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


def test_ticker_fracionario_b3_com_sufixo_sa_normaliza_para_lote_padrao():
    assert yfinance_client.normalizar_ticker_cotacao("MGLU3F.SA") == "MGLU3.SA"


def test_preco_historico_sugerido_usa_fechamento_da_data(monkeypatch):
    def historico(ticker, inicio, fim):
        assert ticker == "PETR4.SA"
        assert inicio == "2024-01-06"
        assert fim == "2024-01-13"
        return pd.DataFrame(
            {"Close": [38.5, 39.1]},
            index=pd.to_datetime(["2024-01-08", "2024-01-09"]),
        )

    monkeypatch.setattr(yfinance_client, "buscar_ohlc", historico)

    assert PortfolioService.obter_preco_historico("PETR4", "06/01/2024") == pytest.approx(38.5)


def test_preco_historico_sugerido_nao_cai_para_cache_atual(monkeypatch):
    monkeypatch.setattr(yfinance_client, "buscar_ohlc", lambda ticker, inicio, fim: pd.DataFrame())
    monkeypatch.setattr(cache_service, "obter_valor", lambda chave: 99.9)

    assert PortfolioService.obter_preco_historico("PETR4", "2024-01-06") is None


def test_valor_ativo_vinculado_busca_cotacao_pendente(monkeypatch):
    def buscar_precos(investimentos, precos_existentes=None, forcar=False):
        precos = dict(precos_existentes or {})
        precos["PETR4.SA"] = 41.22
        return precos

    monkeypatch.setattr(PortfolioService, "buscar_precos_pendentes", staticmethod(buscar_precos))

    assert PortfolioService.calcular_valor_ativo_vinculado("PETR4.SA", [_petr4()], {}) == pytest.approx(41220.0)


def test_calcular_proventos_recebidos_de_fii_desde_a_compra(monkeypatch):
    df = pd.DataFrame(
        {
            "data": pd.to_datetime(["2024-03-15", "2023-12-20"]),
            "valor": [1.25, 1.10],
        }
    )
    monkeypatch.setattr(proventos_service, "buscar_proventos", lambda ticker: df)

    investimento = {
        "nome": "HGLG11",
        "ticker": "HGLG11",
        "tipo": "FII",
        "quantidade": 10,
        "preco_compra": 160.0,
        "valor_investido": 1600.0,
        "data_compra": "2024-01-10",
    }

    assert PortfolioService.calcular_proventos_recebidos(investimento) == pytest.approx(12.5)


def test_calcular_proventos_recebidos_ignora_aportes_nan(monkeypatch):
    df = pd.DataFrame(
        {
            "data": pd.to_datetime(["2024-03-15"]),
            "valor": [1.25],
        }
    )
    monkeypatch.setattr(proventos_service, "buscar_proventos", lambda ticker: df)

    investimento = {
        "nome": "HGLG11",
        "ticker": "HGLG11",
        "tipo": "FII",
        "quantidade": 10,
        "preco_compra": 160.0,
        "valor_investido": 1600.0,
        "data_compra": "2024-01-10",
        "aportes": float("nan"),
    }

    assert PortfolioService.calcular_proventos_recebidos(investimento) == pytest.approx(12.5)


def test_calcular_proventos_recebidos_respeita_datas_dos_aportes(monkeypatch):
    df = pd.DataFrame(
        {
            "data": pd.to_datetime(["2024-02-15", "2024-04-15"]),
            "valor": [1.0, 2.0],
        }
    )
    monkeypatch.setattr(proventos_service, "buscar_proventos", lambda ticker: df)

    investimento = {
        "nome": "HGLG11",
        "ticker": "HGLG11",
        "tipo": "FII",
        "quantidade": 8,
        "preco_compra": 160.0,
        "valor_investido": 1280.0,
        "data_compra": "2024-01-10",
        "aportes": [
            {"data": "2024-01-10", "quantidade": 5, "valor": 800.0},
            {"data": "2024-03-10", "quantidade": 3, "valor": 480.0},
        ],
    }

    assert PortfolioService.calcular_proventos_recebidos(investimento) == pytest.approx(21.0)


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


def test_rendimento_percentual_usa_lucro_sobre_valor_pago_em_reais():
    valor_pago = 2209.7000122070312
    valor_atual = 2458.7887669873307
    lucro = valor_atual - valor_pago

    rendimento = PortfolioService.calcular_rendimento_percentual(lucro, valor_pago)

    assert rendimento == pytest.approx(11.27251452252614)


def test_lucro_e_rendimento_percentual_usam_valor_atual_menos_valor_pago():
    valor_pago = 2855.45
    valor_atual = 4131.000137329102

    lucro = PortfolioService.calcular_lucro_prejuizo(valor_atual, valor_pago)
    rendimento = PortfolioService.calcular_rendimento_percentual(lucro, valor_pago)

    assert lucro == pytest.approx(1275.5501373291018)
    assert rendimento == pytest.approx(44.67072220942765)


def test_rendimento_percentual_retorna_zero_para_base_invalida():
    assert PortfolioService.calcular_rendimento_percentual(100.0, 0.0) == 0.0
    assert PortfolioService.calcular_rendimento_percentual(100.0, float("nan")) == 0.0
