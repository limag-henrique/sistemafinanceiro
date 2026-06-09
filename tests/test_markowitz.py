from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.services import markowitz


def test_calcular_retorno_esperado_ajustado_prefere_momento_recente():
    dias = 70
    df_retornos = pd.DataFrame(
        {
            "AMD": np.array([-0.010] * 60 + [0.020] * 10),
            "SNDK": np.array([0.020] * 60 + [-0.030] * 10),
        }
    )

    retornos = markowitz.calcular_retorno_esperado_ajustado(
        df_retornos,
        janela_recente=10,
        peso_recente=0.75,
    )

    assert len(df_retornos) == dias
    assert retornos["AMD"] > retornos["SNDK"]


def test_otimizar_portfolio_prefere_ativo_com_melhor_momento_recente(monkeypatch):
    df_retornos = pd.DataFrame(
        {
            "AMD": np.array([-0.010] * 60 + [0.020] * 10),
            "SNDK": np.array([0.020] * 60 + [-0.030] * 10),
        }
    )

    monkeypatch.setattr(markowitz, "preparar_dados_retornos", lambda tickers, periodo="1y": df_retornos)

    resultado = markowitz.otimizar_portfolio(
        ["AMD", "SNDK"],
        taxa_livre_risco=0.0,
        janela_recente=10,
        peso_recente=0.75,
    )

    assert resultado["pesos"]["AMD"] > resultado["pesos"]["SNDK"]


def test_preparar_dados_retornos_ignora_candle_do_dia_atual(monkeypatch):
    hoje = pd.Timestamp.today().normalize()
    df_precos = pd.DataFrame(
        {
            "AMD": [100.0, 101.0, 130.0],
            "SNDK": [50.0, 49.0, 20.0],
        },
        index=[hoje - pd.Timedelta(days=2), hoje - pd.Timedelta(days=1), hoje],
    )

    monkeypatch.setattr(
        markowitz,
        "buscar_fechamentos_multiplos",
        lambda tickers, periodo="1y", intervalo="1d": df_precos,
    )

    retornos = markowitz.preparar_dados_retornos(["AMD", "SNDK"])

    assert list(retornos.index) == [hoje - pd.Timedelta(days=1)]
    assert retornos.iloc[0]["AMD"] == pytest.approx(0.01)
    assert retornos.iloc[0]["SNDK"] == pytest.approx(-0.02)


def test_otimizar_portfolio_nao_aloca_em_retorno_esperado_negativo(monkeypatch):
    padrao_positivo = np.array([0.001, 0.003, -0.0005, 0.002] * 25)
    padrao_negativo = np.array([-0.0005, -0.0006, -0.0004, -0.0005] * 25)
    df_retornos = pd.DataFrame({"NEG": padrao_negativo, "POS": padrao_positivo})

    monkeypatch.setattr(markowitz, "preparar_dados_retornos", lambda tickers, periodo="1y": df_retornos)

    resultado = markowitz.otimizar_portfolio(["NEG", "POS"], taxa_livre_risco=0.0)

    assert resultado["pesos"]["NEG"] == pytest.approx(0.0)
    assert resultado["pesos"]["POS"] == pytest.approx(1.0)
    assert resultado["retorno_esperado"] > 0


def test_otimizar_portfolio_com_todos_retornos_negativos_escolhe_melhor_retorno(monkeypatch):
    df_retornos = pd.DataFrame(
        {
            "PIOR": np.array([-0.003, -0.004, -0.002] * 30),
            "MENOS_RUIM": np.array([-0.0005, -0.0004, -0.0006] * 30),
        }
    )

    monkeypatch.setattr(markowitz, "preparar_dados_retornos", lambda tickers, periodo="1y": df_retornos)

    resultado = markowitz.otimizar_portfolio(["PIOR", "MENOS_RUIM"], taxa_livre_risco=0.0)

    assert resultado["pesos"]["PIOR"] == pytest.approx(0.0)
    assert resultado["pesos"]["MENOS_RUIM"] == pytest.approx(1.0)
