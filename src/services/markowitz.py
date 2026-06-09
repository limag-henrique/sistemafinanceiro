"""@file src/services/markowitz.py
Implementação de otimização de carteira com base em Markowitz.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import scipy.optimize as sco

from src.contratos.estrategia import EstrategiaInvestimento
from src.exceptions import OtimizacaoError, ValidacaoError
from src.services.validadores import lista_nao_vazia, ticker_valido, valor_nao_negativo
from src.services.yfinance_client import buscar_fechamentos_multiplos

DIAS_UTEIS_ANO = 252


def preparar_dados_retornos(tickers: list[str], periodo: str = "1y") -> pd.DataFrame | None:
    """Busca preços em lote e calcula retornos diários alinhados por data."""
    tickers_validos = []
    for ticker in lista_nao_vazia(tickers, "tickers"):
        try:
            ticker_ok = ticker_valido(ticker)
            if ticker_ok not in tickers_validos:
                tickers_validos.append(ticker_ok)
        except ValidacaoError:
            continue

    if not tickers_validos:
        return None

    df_precos = buscar_fechamentos_multiplos(tickers_validos, periodo=periodo, intervalo="1d")
    
    if df_precos is None or df_precos.empty:
        from src.services.yfinance_client import buscar_ohlc
        series_precos = {}
        for t in tickers_validos:
            hist = buscar_ohlc(t, periodo=periodo, intervalo="1d")
            if hist is not None and not hist.empty:
                series_precos[t] = hist["Close"]
        if not series_precos:
            return None
        df_precos = pd.DataFrame(series_precos)

    # Remove colunas sem dados e alinha os fechamentos em uma única matriz.
    df_precos = df_precos.sort_index()
    if isinstance(df_precos.index, pd.DatetimeIndex):
        hoje = pd.Timestamp.today().normalize()
        df_precos = df_precos[df_precos.index.normalize() < hoje]

    colunas_ordenadas = [ticker for ticker in tickers_validos if ticker in df_precos.columns]
    colunas_extras = sorted(
        [coluna for coluna in df_precos.columns if coluna not in colunas_ordenadas],
        key=str,
    )
    df_precos = df_precos[colunas_ordenadas + colunas_extras]
    df_precos = df_precos.dropna(axis=1, how="all").ffill().dropna()
    if df_precos.empty or len(df_precos.columns) == 0:
        return None

    df_retornos = df_precos.pct_change().replace([np.inf, -np.inf], np.nan).dropna()
    if df_retornos.empty:
        return None
    return df_retornos


def calcular_matriz_covariancia(df_retornos: pd.DataFrame) -> pd.DataFrame:
    """Calcula matriz de covariância anualizada."""
    if df_retornos is None or df_retornos.empty:
        raise OtimizacaoError("Não há retornos suficientes para calcular a matriz de covariância.")
    return df_retornos.cov() * DIAS_UTEIS_ANO


def calcular_matriz_correlacao_retornos(df_retornos: pd.DataFrame) -> pd.DataFrame:
    """Calcula matriz de correlação entre ativos."""
    if df_retornos is None or df_retornos.empty:
        raise OtimizacaoError("Não há retornos suficientes para calcular a matriz de correlação.")
    return df_retornos.corr()


def calcular_retorno_esperado_ajustado(
    df_retornos: pd.DataFrame,
    janela_recente: int = 63,
    peso_recente: float = 0.65,
) -> pd.Series:
    """Calcula o retorno esperado combinando média histórica e momentum recente.

    A média de longo prazo continua sendo a base, mas o trecho mais recente da
    série recebe mais peso para evitar carteiras que insistem em ativos com
    sinal ruim no curto prazo.
    """
    if df_retornos is None or df_retornos.empty:
        raise OtimizacaoError("Não há retornos suficientes para calcular o retorno esperado.")

    janela_recente = max(1, int(janela_recente))
    peso_recente = float(np.clip(peso_recente, 0.0, 1.0))

    retornos_longos = df_retornos.mean() * DIAS_UTEIS_ANO
    df_recente = df_retornos.tail(janela_recente)
    if df_recente.empty or len(df_recente) < 2:
        return retornos_longos

    retornos_recentes = df_recente.mean() * DIAS_UTEIS_ANO
    return (1.0 - peso_recente) * retornos_longos + peso_recente * retornos_recentes


def calcular_estatisticas(
    df_retornos: pd.DataFrame,
    janela_recente: int = 63,
    peso_recente: float = 0.65,
):
    retornos_medios_anuais = calcular_retorno_esperado_ajustado(
        df_retornos,
        janela_recente=janela_recente,
        peso_recente=peso_recente,
    )
    matriz_covariancia = calcular_matriz_covariancia(df_retornos)
    return retornos_medios_anuais, matriz_covariancia


def calcular_performance_portfolio(pesos, retornos_medios, matriz_cov):
    pesos = np.array(pesos, dtype=float)
    retorno_port = float(np.sum(retornos_medios * pesos))
    variancia = float(np.dot(pesos.T, np.dot(matriz_cov, pesos)))
    risco_port = float(np.sqrt(max(0.0, variancia)))
    return retorno_port, risco_port


def _neg_sharpe(pesos, retornos_medios, matriz_cov, risk_free_rate):
    retorno_port, risco_port = calcular_performance_portfolio(pesos, retornos_medios, matriz_cov)
    if risco_port == 0:
        return 1e6
    sharpe_ratio = (retorno_port - risk_free_rate) / risco_port
    return -sharpe_ratio


def calcular_fronteira_eficiente(retornos_medios, matriz_cov, pontos: int = 25) -> list[dict]:
    """Calcula pontos da fronteira eficiente usando scipy.optimize."""
    num_ativos = len(retornos_medios)
    if num_ativos < 2:
        return []

    limites = tuple((0.0, 1.0) for _ in range(num_ativos))
    pesos_iniciais = np.array(num_ativos * [1.0 / num_ativos])
    retorno_min = float(np.min(retornos_medios))
    retorno_max = float(np.max(retornos_medios))
    if np.isclose(retorno_min, retorno_max):
        return []

    fronteira = []
    for retorno_alvo in np.linspace(retorno_min, retorno_max, pontos):
        restricoes = (
            {"type": "eq", "fun": lambda x: np.sum(x) - 1.0},
            {"type": "eq", "fun": lambda x, alvo=retorno_alvo: np.sum(retornos_medios * x) - alvo},
        )
        resultado = sco.minimize(
            lambda pesos: calcular_performance_portfolio(pesos, retornos_medios, matriz_cov)[1],
            pesos_iniciais,
            method="SLSQP",
            bounds=limites,
            constraints=restricoes,
        )
        if resultado.success:
            retorno, risco = calcular_performance_portfolio(resultado.x, retornos_medios, matriz_cov)
            fronteira.append({"retorno": float(retorno), "risco": float(risco)})
    return fronteira


def otimizar_portfolio(
    tickers: list[str],
    taxa_livre_risco: float = 0.10,
    periodo: str = "1y",
    janela_recente: int = 63,
    peso_recente: float = 0.65,
) -> dict:
    """Otimiza a carteira maximizando o índice de Sharpe.

    Retorna pesos, risco, retorno, Sharpe, matriz de covariância, matriz de
    correlação e pontos da fronteira eficiente. O retorno esperado combina o
    histórico completo com o comportamento mais recente, dando mais peso ao
    momentum de curto prazo.
    """
    taxa_livre_risco = valor_nao_negativo(taxa_livre_risco, "taxa livre de risco")
    df_retornos = preparar_dados_retornos(tickers, periodo=periodo)
    if df_retornos is None or df_retornos.empty:
        raise OtimizacaoError("Não foi possível obter dados suficientes para realizar a otimização.")

    tickers_validos = df_retornos.columns.tolist()
    num_ativos = len(tickers_validos)
    retornos_medios, matriz_cov = calcular_estatisticas(
        df_retornos,
        janela_recente=janela_recente,
        peso_recente=peso_recente,
    )
    retornos_medios = retornos_medios.reindex(tickers_validos)
    matriz_cov = matriz_cov.reindex(index=tickers_validos, columns=tickers_validos)
    matriz_corr = calcular_matriz_correlacao_retornos(df_retornos)

    if num_ativos < 2:
        retorno = float(retornos_medios.iloc[0]) if num_ativos == 1 else 0.0
        risco = float(np.sqrt(matriz_cov.iloc[0, 0])) if num_ativos == 1 else 0.0
        return {
            "pesos": {tickers_validos[0]: 1.0} if num_ativos == 1 else {},
            "retorno_esperado": retorno,
            "risco_esperado": risco,
            "sharpe_ratio": ((retorno - taxa_livre_risco) / risco) if risco > 0 else 0.0,
            "matriz_covariancia": matriz_cov,
            "matriz_correlacao": matriz_corr,
            "fronteira_eficiente": [],
        }

    if float(retornos_medios.max()) <= 0:
        melhor_ticker = str(retornos_medios.idxmax())
        pesos_ideais = np.array([1.0 if ticker == melhor_ticker else 0.0 for ticker in tickers_validos])
        retorno_esperado, risco_esperado = calcular_performance_portfolio(pesos_ideais, retornos_medios, matriz_cov)
        sharpe_esperado = (retorno_esperado - taxa_livre_risco) / risco_esperado if risco_esperado > 0 else 0.0
        return {
            "pesos": {ticker: float(peso) for ticker, peso in zip(tickers_validos, pesos_ideais)},
            "retorno_esperado": float(retorno_esperado),
            "risco_esperado": float(risco_esperado),
            "sharpe_ratio": float(sharpe_esperado),
            "matriz_covariancia": matriz_cov,
            "matriz_correlacao": matriz_corr,
            "fronteira_eficiente": calcular_fronteira_eficiente(retornos_medios, matriz_cov),
        }

    restricoes = ({"type": "eq", "fun": lambda x: np.sum(x) - 1.0},)
    ha_retorno_positivo = bool((retornos_medios > 0).any())
    limites = tuple(
        (0.0, 1.0) if (not ha_retorno_positivo or retorno > 0) else (0.0, 0.0)
        for retorno in retornos_medios
    )
    indices_permitidos = [idx for idx, limite in enumerate(limites) if limite[1] > 0]
    pesos_iniciais = np.zeros(num_ativos)
    pesos_iniciais[indices_permitidos] = 1.0 / len(indices_permitidos)

    pontos_iniciais = [pesos_iniciais]
    for idx in indices_permitidos:
        ponto = np.zeros(num_ativos)
        ponto[idx] = 1.0
        pontos_iniciais.append(ponto)

    resultados = []
    for ponto_inicial in pontos_iniciais:
        resultado = sco.minimize(
            _neg_sharpe,
            ponto_inicial,
            args=(retornos_medios, matriz_cov, taxa_livre_risco),
            method="SLSQP",
            bounds=limites,
            constraints=restricoes,
        )
        if resultado.success:
            resultados.append(resultado)

    if not resultados:
        raise OtimizacaoError("A otimizacao matematica falhou.")

    resultado_otimizacao = min(resultados, key=lambda resultado: float(resultado.fun))

    if not resultado_otimizacao.success:
        raise OtimizacaoError("A otimização matemática falhou: " + str(resultado_otimizacao.message))

    pesos_ideais = np.clip(resultado_otimizacao.x, 0, 1)
    pesos_ideais[np.isclose(pesos_ideais, 0.0, atol=1e-8)] = 0.0
    pesos_ideais = pesos_ideais / pesos_ideais.sum()

    retorno_esperado, risco_esperado = calcular_performance_portfolio(pesos_ideais, retornos_medios, matriz_cov)
    sharpe_esperado = (retorno_esperado - taxa_livre_risco) / risco_esperado if risco_esperado > 0 else 0.0
    alocacao = {ticker: float(peso) for ticker, peso in zip(tickers_validos, pesos_ideais)}

    return {
        "pesos": alocacao,
        "retorno_esperado": float(retorno_esperado),
        "risco_esperado": float(risco_esperado),
        "sharpe_ratio": float(sharpe_esperado),
        "matriz_covariancia": matriz_cov,
        "matriz_correlacao": matriz_corr,
        "fronteira_eficiente": calcular_fronteira_eficiente(retornos_medios, matriz_cov),
    }


class EstrategiaMarkowitz(EstrategiaInvestimento):
    """Implementação polimórfica de estratégia de investimento baseada em Markowitz."""

    def get_nome(self) -> str:
        return "Markowitz - máximo retorno ajustado ao risco"

    def recomendar_alocacao(self, ativos, capital: float) -> dict[str, float]:
        tickers = [ativo.get_ticker() for ativo in ativos]
        return otimizar_portfolio(tickers)["pesos"]

    def calcular_risco(self, ativos, pesos: dict[str, float]) -> float:
        tickers = [ativo.get_ticker() for ativo in ativos]
        resultado = otimizar_portfolio(tickers)
        pesos_ordenados = [pesos.get(t, resultado["pesos"].get(t, 0.0)) for t in resultado["matriz_covariancia"].columns]
        _, risco = calcular_performance_portfolio(
            pesos_ordenados,
            pd.Series(0, index=resultado["matriz_covariancia"].columns),
            resultado["matriz_covariancia"],
        )
        return risco

    def calcular_retorno_esperado(self, ativos, pesos: dict[str, float]) -> float:
        tickers = [ativo.get_ticker() for ativo in ativos]
        df_retornos = preparar_dados_retornos(tickers)
        if df_retornos is None or df_retornos.empty:
            raise OtimizacaoError("Não foi possível calcular retorno esperado.")
        retornos_medios, matriz_cov = calcular_estatisticas(df_retornos)
        pesos_ordenados = [pesos.get(t, 0.0) for t in retornos_medios.index]
        retorno, _ = calcular_performance_portfolio(pesos_ordenados, retornos_medios, matriz_cov)
        return retorno
