import pytest

from src.services.ir_service import calcular_apuracao_mensal


def _venda(
    nome,
    tipo,
    data_venda,
    quantidade,
    preco_venda,
    lucro,
    *,
    preco_compra=10.0,
    taxas_venda=0.0,
    irrf_retido=0.0,
    day_trade=False,
):
    return {
        "nome": nome,
        "ticker": nome,
        "tipo": tipo,
        "status": "Vendido",
        "data_compra": "2026-01-01",
        "data_venda": data_venda,
        "quantidade": quantidade,
        "preco_compra": preco_compra,
        "preco_venda": preco_venda,
        "taxas_venda": taxas_venda,
        "lucro_prejuizo": lucro,
        "irrf_retido": irrf_retido,
        "day_trade": day_trade,
    }


def test_acoes_ate_20_mil_sao_isentas_no_mes():
    apuracao = calcular_apuracao_mensal([
        _venda("PETR4", "Ação", "2026-06-10", 100, 100.0, 2500.0)
    ])

    mes = apuracao["meses"][0]

    assert mes["vendas_acoes_isencao"] == pytest.approx(10000.0)
    assert mes["resultado_acoes_isencao"] == pytest.approx(2500.0)
    assert mes["imposto_bolsa"] == pytest.approx(0.0)
    assert mes["valor_darf_6015"] == pytest.approx(0.0)
    assert "Isento" in apuracao["detalhes_por_indice"][0]["status"]


def test_etf_nao_usa_limite_de_isencao_de_acoes():
    apuracao = calcular_apuracao_mensal([
        _venda("BOVA11", "ETF", "2026-06-10", 100, 100.0, 2500.0)
    ])

    mes = apuracao["meses"][0]

    assert mes["vendas_acoes_isencao"] == pytest.approx(0.0)
    assert mes["imposto_bolsa"] == pytest.approx(375.0)
    assert mes["valor_darf_6015"] == pytest.approx(375.0)


def test_irrf_retido_abate_darf_de_renda_variavel():
    apuracao = calcular_apuracao_mensal([
        _venda("BOVA11", "ETF", "2026-06-10", 100, 100.0, 1000.0, irrf_retido=5.0)
    ])

    mes = apuracao["meses"][0]

    assert mes["imposto_bolsa"] == pytest.approx(145.0)
    assert mes["valor_darf_6015"] == pytest.approx(145.0)
    assert apuracao["detalhes_por_indice"][0]["valor_devido"] == pytest.approx(145.0)


def test_prejuizo_comum_compensa_lucro_de_mes_posterior():
    apuracao = calcular_apuracao_mensal([
        _venda("BOVA11", "ETF", "2026-01-10", 100, 100.0, -1000.0),
        _venda("IVVB11", "ETF", "2026-02-10", 100, 100.0, 2000.0),
    ])

    janeiro, fevereiro = apuracao["meses"]

    assert janeiro["prejuizo_acumulado_comum"] == pytest.approx(-1000.0)
    assert janeiro["valor_darf_6015"] == pytest.approx(0.0)
    assert fevereiro["imposto_bolsa"] == pytest.approx(150.0)
    assert fevereiro["valor_darf_6015"] == pytest.approx(150.0)


def test_darf_menor_que_10_reais_acumula_para_mes_seguinte():
    apuracao = calcular_apuracao_mensal([
        _venda("BOVA11", "ETF", "2026-01-10", 10, 100.0, 50.0),
        _venda("IVVB11", "ETF", "2026-02-10", 10, 100.0, 50.0),
    ])

    janeiro, fevereiro = apuracao["meses"]

    assert janeiro["imposto_bolsa"] == pytest.approx(7.5)
    assert janeiro["valor_darf_6015"] == pytest.approx(0.0)
    assert janeiro["saldo_menor_10_bolsa"] == pytest.approx(7.5)
    assert fevereiro["valor_darf_6015"] == pytest.approx(15.0)


def test_cripto_acima_de_35_mil_usa_darf_4600():
    apuracao = calcular_apuracao_mensal([
        _venda("BTC-USD", "Criptomoeda", "2026-06-10", 1, 40000.0, 10000.0)
    ])

    mes = apuracao["meses"][0]

    assert mes["vendas_cripto"] == pytest.approx(40000.0)
    assert mes["imposto_cripto"] == pytest.approx(1500.0)
    assert mes["valor_darf_4600"] == pytest.approx(1500.0)
