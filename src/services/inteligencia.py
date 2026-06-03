from __future__ import annotations

import numpy as np
import pandas as pd

from src.services.markowitz import preparar_dados_retornos

ATIVOS_DIVERSIFICACAO = ["IVVB11", "GOLD11", "BOVA11", "SMAL11", "WRLD11", "USDBRL=X"]


def calcular_matriz_correlacao(tickers: list[str], periodo: str = "1y") -> pd.DataFrame | None:
    """Calcula correlação de Pearson para os ativos informados."""
    df_retornos = preparar_dados_retornos(tickers, periodo)
    if df_retornos is None or df_retornos.empty:
        return None
    return df_retornos.corr()


def sugerir_ativos_descorrelacionados(tickers_atuais: list[str], periodo: str = "1y") -> list[dict]:
    """Sugere ativos com menor correlação média em relação à carteira atual."""
    if not tickers_atuais:
        return []

    todos_tickers = list(dict.fromkeys(tickers_atuais + ATIVOS_DIVERSIFICACAO))
    df_retornos = preparar_dados_retornos(todos_tickers, periodo)
    if df_retornos is None or df_retornos.empty:
        return []

    matriz_corr = df_retornos.corr()
    colunas = list(matriz_corr.columns)

    atuais_validos = [c for c in colunas if c.replace(".SA", "") in tickers_atuais or c in tickers_atuais]
    if not atuais_validos:
        return []

    sugestoes = []
    for ativo_div in ATIVOS_DIVERSIFICACAO:
        candidatos_coluna = [c for c in colunas if c == ativo_div or c.replace(".SA", "") == ativo_div]
        if not candidatos_coluna:
            continue
        coluna_div = candidatos_coluna[0]
        if coluna_div in atuais_validos:
            continue

        correlacoes = [matriz_corr.loc[coluna_div, c] for c in atuais_validos if c in matriz_corr.columns]
        correlacoes = [float(c) for c in correlacoes if pd.notna(c)]
        if correlacoes:
            media_corr = float(np.mean(correlacoes))
            sugestoes.append({
                "ativo": ativo_div,
                "correlacao_media": media_corr,
                "justificativa": "menor correlação média com a carteira atual",
            })

    sugestoes.sort(key=lambda x: x["correlacao_media"])
    return sugestoes


def gerar_projecao_crescimento(
    valor_inicial: float,
    retorno_esperado_anual: float,
    risco_anual: float,
    anos: int = 5,
    aporte_anual: float = 0.0,
) -> pd.DataFrame:
    """Gera projeções de patrimônio em cenários esperado, otimista e pessimista."""
    dados_projecao = []
    patrimonio_base = valor_inicial
    patrimonio_otimista = valor_inicial
    patrimonio_pessimista = valor_inicial

    dados_projecao.append({
        "Ano": 0,
        "Cenário Esperado": patrimonio_base,
        "Cenário Otimista": patrimonio_otimista,
        "Cenário Pessimista": patrimonio_pessimista,
    })

    for ano in range(1, anos + 1):
        patrimonio_base = (patrimonio_base * (1 + retorno_esperado_anual)) + aporte_anual
        patrimonio_otimista = (patrimonio_otimista * (1 + retorno_esperado_anual + risco_anual)) + aporte_anual
        patrimonio_pessimista = (patrimonio_pessimista * (1 + retorno_esperado_anual - risco_anual)) + aporte_anual
        patrimonio_pessimista = max(0, patrimonio_pessimista)

        dados_projecao.append({
            "Ano": ano,
            "Cenário Esperado": float(patrimonio_base),
            "Cenário Otimista": float(patrimonio_otimista),
            "Cenário Pessimista": float(patrimonio_pessimista),
        })

    return pd.DataFrame(dados_projecao)
