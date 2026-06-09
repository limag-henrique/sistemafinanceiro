from __future__ import annotations

import pandas as pd

from src.services import inteligencia


def test_sugestoes_descorrelacionadas_usam_justificativas_por_faixa(monkeypatch):
    class RetornosFake:
        empty = False

        def __init__(self, matriz_corr):
            self._matriz_corr = matriz_corr

        def corr(self):
            return self._matriz_corr

    tickers = ["ATUAL", "IVVB11", "GOLD11", "BOVA11"]
    matriz = pd.DataFrame(
        [
            [1.0, -0.5, 0.2, 0.7],
            [-0.5, 1.0, 0.0, 0.0],
            [0.2, 0.0, 1.0, 0.0],
            [0.7, 0.0, 0.0, 1.0],
        ],
        index=tickers,
        columns=tickers,
    )

    monkeypatch.setattr(inteligencia, "ATIVOS_DIVERSIFICACAO", ["IVVB11", "GOLD11", "BOVA11"])
    monkeypatch.setattr(inteligencia, "preparar_dados_retornos", lambda tickers_atuais, periodo="1y": RetornosFake(matriz))

    sugestoes = inteligencia.sugerir_ativos_descorrelacionados(["ATUAL"])
    justificativas = {s["ativo"]: s["justificativa"] for s in sugestoes}

    assert "Forte correlação negativa" in justificativas["IVVB11"]
    assert "Baixa correlação" in justificativas["GOLD11"]
    assert "Correlação alta" in justificativas["BOVA11"]
    assert len(set(justificativas.values())) == 3
