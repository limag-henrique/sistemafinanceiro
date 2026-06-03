import pandas as pd
import numpy as np
from src.services.markowitz import preparar_dados_retornos

# Lista de ativos comuns usados para diversificação (descorrelação)
ATIVOS_DIVERSIFICACAO = ["IVVB11", "GOLD11", "BUSD11", "BOVA11", "SMAL11", "WRLD11", "USDBRL=X"]

def calcular_matriz_correlacao(tickers: list[str], periodo: str = "1y") -> pd.DataFrame:
    """
    Calcula a matriz de correlação de Pearson para os ativos informados.
    """
    df_retornos = preparar_dados_retornos(tickers, periodo)
    if df_retornos is None or df_retornos.empty:
        return None
    return df_retornos.corr()

def sugerir_ativos_descorrelacionados(tickers_atuais: list[str], periodo: str = "1y") -> list[dict]:
    """
    Compara a correlação dos ativos da carteira atual com um conjunto de ativos de diversificação.
    Retorna uma lista ordenada com os ativos que apresentam a menor correlação média (mais descorrelacionados).
    """
    if not tickers_atuais:
        return []
        
    todos_tickers = list(set(tickers_atuais + ATIVOS_DIVERSIFICACAO))
    df_retornos = preparar_dados_retornos(todos_tickers, periodo)
    
    if df_retornos is None or df_retornos.empty:
        return []
        
    matriz_corr = df_retornos.corr()
    
    sugestoes = []
    
    # Avalia apenas os ativos que conseguimos baixar os dados e que são de diversificação
    ativos_div_validos = [t for t in ATIVOS_DIVERSIFICACAO if t in matriz_corr.columns or f"{t}.SA" in matriz_corr.columns]
    ativos_atuais_validos = [t for t in tickers_atuais if t in matriz_corr.columns or f"{t}.SA" in matriz_corr.columns]
    
    if not ativos_atuais_validos:
        return []
        
    for ativo_div in ativos_div_validos:
        coluna_div = ativo_div if ativo_div in matriz_corr.columns else f"{ativo_div}.SA"
        
        # Ignora se o ativo de diversificação já está na carteira
        if ativo_div in tickers_atuais:
            continue
            
        correlacoes = []
        for ativo_atual in ativos_atuais_validos:
            coluna_atual = ativo_atual if ativo_atual in matriz_corr.columns else f"{ativo_atual}.SA"
            correlacoes.append(matriz_corr.loc[coluna_div, coluna_atual])
            
        if correlacoes:
            media_corr = np.mean(correlacoes)
            sugestoes.append({
                "ativo": ativo_div,
                "correlacao_media": float(media_corr)
            })
            
    # Ordena para mostrar primeiro as menores correlações (mais negativas ou próximas de zero)
    sugestoes.sort(key=lambda x: x["correlacao_media"])
    
    return sugestoes

def gerar_projecao_crescimento(valor_inicial: float, retorno_esperado_anual: float, risco_anual: float, anos: int = 5, aporte_anual: float = 0.0) -> pd.DataFrame:
    """
    Gera projeções de crescimento baseadas em estatísticas históricas.
    Cria três cenários:
    - Esperado: valor inicial projetado com a taxa de retorno esperado.
    - Otimista: cenário de +1 desvio padrão (+ risco).
    - Pessimista: cenário de -1 desvio padrão (- risco).
    """
    dados_projecao = []
    
    patrimonio_base = valor_inicial
    patrimonio_otimista = valor_inicial
    patrimonio_pessimista = valor_inicial
    
    dados_projecao.append({
        "Ano": 0,
        "Cenário Esperado": patrimonio_base,
        "Cenário Otimista": patrimonio_otimista,
        "Cenário Pessimista": patrimonio_pessimista
    })
    
    for ano in range(1, anos + 1):
        patrimonio_base = (patrimonio_base * (1 + retorno_esperado_anual)) + aporte_anual
        patrimonio_otimista = (patrimonio_otimista * (1 + retorno_esperado_anual + risco_anual)) + aporte_anual
        patrimonio_pessimista = (patrimonio_pessimista * (1 + retorno_esperado_anual - risco_anual)) + aporte_anual
        
        # Limita o limite inferior a zero
        patrimonio_pessimista = max(0, patrimonio_pessimista)
        
        dados_projecao.append({
            "Ano": ano,
            "Cenário Esperado": float(patrimonio_base),
            "Cenário Otimista": float(patrimonio_otimista),
            "Cenário Pessimista": float(patrimonio_pessimista)
        })
        
    return pd.DataFrame(dados_projecao)
