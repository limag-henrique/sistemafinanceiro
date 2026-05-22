import pandas as pd
import numpy as np
import scipy.optimize as sco

# Importa a função que já existe para buscar o histórico de preços
from src.services.yfinance_client import buscar_historico_periodo

def preparar_dados_retornos(tickers: list[str], periodo: str = "1y") -> pd.DataFrame:
    df_precos = pd.DataFrame()
    
    for ticker in tickers:
        df = buscar_historico_periodo(ticker, periodo=periodo, intervalo="1d")
        if df is not None and not df.empty:
            df_precos[ticker] = df["Close"]
            
    if df_precos.empty:
        return None
        
    df_precos = df_precos.ffill().dropna()
    
    # Calcula os retornos diários usando pct_change (Variação Percentual)
    df_retornos = df_precos.pct_change().dropna()
    
    return df_retornos

def calcular_estatisticas(df_retornos: pd.DataFrame):
    dias_uteis = 252
    
    retornos_medios_anuais = df_retornos.mean() * dias_uteis
    
    matriz_covariancia = df_retornos.cov() * dias_uteis
    
    return retornos_medios_anuais, matriz_covariancia

def otimizar_portfolio(tickers: list[str], taxa_livre_risco: float = 0.10) -> dict:

    df_retornos = preparar_dados_retornos(tickers)
    if df_retornos is None or df_retornos.empty:
        raise ValueError("Não foi possível obter dados para realizar a otimização.")
        
    tickers_validos = df_retornos.columns.tolist()
    num_ativos = len(tickers_validos)
    
    if num_ativos < 2:
        return {
            "pesos": {tickers_validos[0]: 1.0} if num_ativos == 1 else {},
            "retorno_esperado": 0.0,
            "risco_esperado": 0.0,
            "sharpe_ratio": 0.0
        }

    retornos_medios, matriz_cov = calcular_estatisticas(df_retornos)
    
    def calcular_performance_portfolio(pesos, retornos_medios, matriz_cov):
        retorno_port = np.sum(retornos_medios * pesos)
        
        risco_port = np.sqrt(np.dot(pesos.T, np.dot(matriz_cov, pesos)))
        return retorno_port, risco_port
        
    def funcao_minimizacao_sharpe(pesos, retornos_medios, matriz_cov, risk_free_rate):
        retorno_port, risco_port = calcular_performance_portfolio(pesos, retornos_medios, matriz_cov)
        sharpe_ratio = (retorno_port - risk_free_rate) / risco_port
        return -sharpe_ratio
        
    restricoes = ({"type": "eq", "fun": lambda x: np.sum(x) - 1.0})
    
    limites = tuple((0.0, 1.0) for _ in range(num_ativos))
    
    pesos_iniciais = num_ativos * [1.0 / num_ativos]
    
    resultado_otimizacao = sco.minimize(
        funcao_minimizacao_sharpe, 
        pesos_iniciais, 
        args=(retornos_medios, matriz_cov, taxa_livre_risco),
        method="SLSQP", 
        bounds=limites, 
        constraints=restricoes
    )
    
    if not resultado_otimizacao.success:
        raise Exception("A otimização matemática falhou: " + resultado_otimizacao.message)
        
    pesos_ideais = resultado_otimizacao.x
    
    retorno_esperado, risco_esperado = calcular_performance_portfolio(pesos_ideais, retornos_medios, matriz_cov)
    sharpe_esperado = (retorno_esperado - taxa_livre_risco) / risco_esperado
    
    alocacao = {ticker: float(peso) for ticker, peso in zip(tickers_validos, pesos_ideais)}
    
    return {
        "pesos": alocacao,
        "retorno_esperado": float(retorno_esperado),
        "risco_esperado": float(risco_esperado),
        "sharpe_ratio": float(sharpe_esperado)
    }
