from __future__ import annotations

import numpy as np
import pandas as pd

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