"""@file src/services/proventos_service.py
Processamento de proventos e rendimentos distribuídos aos ativos.

Extrai e processa dividendos/proventos via yfinance.
Calcula Dividend Yield atualizado para Acao e FII.

Funções principais:
    buscar_proventos(ticker)           → DataFrame com histórico de proventos
    calcular_dy_12m(ticker, preco)     → DY dos últimos 12 meses em decimal
    calcular_dy_posicao(ativo)         → DY e proventos totais da posição do usuário
    resumo_proventos(ticker)           → dict completo para exibição no Streamlit
"""
 
from __future__ import annotations
 
import time
import socket
from datetime import datetime, timedelta
from typing import Optional
 
import pandas as pd
 
try:
    import yfinance as yf
except ModuleNotFoundError:
    yf = None
 
from src.services.cache_service import salvar_valor, obter_valor, obter_entrada_completa
 
_MAX_RETRIES = 3
_RETRY_DELAY = 2.0
 
 
# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------
 
def _normalizar_ticker(ticker: str) -> str:
    ticker = ticker.upper().strip()
    if "." in ticker or "-" in ticker:
        return ticker
    if len(ticker) >= 5 and ticker[-1].isdigit():
        return f"{ticker}.SA"
    return ticker
 
 
def _yf_disponivel() -> bool:
    if yf is None:
        print("[proventos] yfinance não instalado.")
        return False
    return True
 
 
def _e_rate_limit(e: Exception) -> bool:
    msg = str(e).lower()
    return "429" in msg or "rate limit" in msg or "too many requests" in msg
 
 
def _e_falha_dns(e: Exception) -> bool:
    msg = str(e).lower()
    return (isinstance(e, socket.gaierror)
            or "gaierror" in msg
            or "name or service not known" in msg)
 
 
# ---------------------------------------------------------------------------
# Funções principais
# ---------------------------------------------------------------------------
 
def buscar_proventos(ticker: str) -> Optional[pd.DataFrame]:
    """Retorna histórico completo de proventos (dividendos + JCP) do ativo.
 
    O yfinance retorna proventos via Ticker.dividends — uma Series
    indexada por data com o valor pago por cota/ação.
 
    Args:
        ticker: código do ativo (ex: 'HGLG11', 'PETR4', 'PETR4.SA').
 
    Returns:
        DataFrame com colunas ['data', 'valor'] ordenado do mais recente
        para o mais antigo, ou None em caso de falha.
 
    Examples:
        >>> df = buscar_proventos("HGLG11")
        >>> df.columns.tolist()
        ['data', 'valor']
    """
    if not _yf_disponivel():
        return None
 
    ticker_norm = _normalizar_ticker(ticker)
    delay = _RETRY_DELAY
 
    for tentativa in range(1, _MAX_RETRIES + 1):
        try:
            ativo = yf.Ticker(ticker_norm)
            divs  = ativo.dividends  # pd.Series indexado por datetime
 
            if divs is None or divs.empty:
                print(f"[proventos] Sem proventos encontrados para '{ticker_norm}'.")
                return pd.DataFrame(columns=["data", "valor"])
 
            # Remove timezone do índice
            if hasattr(divs.index, "tz") and divs.index.tz is not None:
                divs.index = divs.index.tz_localize(None)
 
            df = divs.reset_index()
            df.columns = ["data", "valor"]
            df["valor"] = df["valor"].astype("float64").round(4)
            df = df.sort_values("data", ascending=False).reset_index(drop=True)
            return df
 
        except (ValueError, KeyError, TypeError, OSError) as e:
            if _e_rate_limit(e):
                print(f"[proventos] Rate limit '{ticker_norm}'. Aguardando {delay}s "
                      f"(tentativa {tentativa}/{_MAX_RETRIES}).")
                time.sleep(delay)
                delay *= 2
                continue
            if _e_falha_dns(e):
                print(f"[proventos] Falha de DNS '{ticker_norm}'.")
                break
            print(f"[proventos] Erro '{ticker_norm}' (tentativa {tentativa}/{_MAX_RETRIES}): "
                  f"{type(e).__name__}: {e}")
 
        if tentativa < _MAX_RETRIES:
            time.sleep(delay)
            delay *= 2
 
    return None
 
 
def calcular_dy_12m(ticker: str, preco_atual: Optional[float] = None) -> dict:
    """Calcula o Dividend Yield dos últimos 12 meses.
 
    DY = (soma dos proventos nos últimos 12 meses) / preco_atual
 
    Args:
        ticker:      código do ativo.
        preco_atual: preço atual em reais. Se None, busca via yfinance.
 
    Returns:
        Dict com:
            dy_12m        (float) — DY anual em decimal (ex: 0.0875 = 8.75%)
            proventos_12m (float) — soma dos proventos nos últimos 12 meses
            num_pagamentos (int)  — quantidade de pagamentos no período
            ultimo_provento (float) — valor do último provento pago
            ultima_data    (str)  — data do último provento 'AAAA-MM-DD'
            preco_base     (float) — preço usado no cálculo
            do_cache       (bool) — True se veio do cache
 
    Examples:
        >>> calcular_dy_12m("HGLG11")
        {'dy_12m': 0.0875, 'proventos_12m': 15.05, ...}
    """
    ticker_norm = _normalizar_ticker(ticker)
    chave_cache = f"proventos_dy_{ticker_norm}"
    resultado_vazio = {
        "dy_12m": 0.0, "proventos_12m": 0.0, "num_pagamentos": 0,
        "ultimo_provento": 0.0, "ultima_data": None,
        "preco_base": preco_atual or 0.0, "do_cache": False,
    }
 
    # Busca preço se não fornecido
    if preco_atual is None or preco_atual <= 0:
        from src.services.yfinance_client import buscar_preco_atual
        preco_atual = buscar_preco_atual(ticker_norm) or 0.0
 
    if preco_atual <= 0:
        print(f"[proventos] Preço inválido para DY de '{ticker_norm}'.")
        return resultado_vazio
 
    df = buscar_proventos(ticker_norm)
 
    if df is None:
        # Fallback: cache
        valor_cache = obter_valor(chave_cache)
        if valor_cache is not None:
            entrada = obter_entrada_completa(chave_cache)
            atualizado = entrada.get('atualizado_em') if entrada else 'desconhecido'
            print(f"[proventos] Cache DY '{ticker_norm}': {valor_cache} "
                  f"(salvo em {atualizado})")
            resultado_vazio.update({"dy_12m": float(valor_cache), "do_cache": True})
        return resultado_vazio
 
    if df.empty:
        return resultado_vazio
 
    # Filtra últimos 12 meses
    corte = datetime.now() - timedelta(days=365)
    df_12m = df[df["data"] >= corte]
 
    proventos_12m  = float(df_12m["valor"].sum())
    num_pagamentos = len(df_12m)
    dy_12m         = proventos_12m / preco_atual if preco_atual > 0 else 0.0
 
    ultimo_provento = float(df.iloc[0]["valor"]) if not df.empty else 0.0
    ultima_data     = df.iloc[0]["data"].strftime("%Y-%m-%d") if not df.empty else None
 
    # Salva DY no cache
    salvar_valor(chave_cache, round(dy_12m, 6))
 
    return {
        "dy_12m":          round(dy_12m, 6),
        "proventos_12m":   round(proventos_12m, 4),
        "num_pagamentos":  num_pagamentos,
        "ultimo_provento": round(ultimo_provento, 4),
        "ultima_data":     ultima_data,
        "preco_base":      round(preco_atual, 2),
        "do_cache":        False,
    }
 
 
def calcular_dy_posicao(ativo) -> dict:
    """Calcula proventos e DY considerando a posição do usuário (quantidade de cotas).
 
    Útil para exibir no portfolio: quanto o usuário recebeu no total
    e quanto recebe por mês em média.
 
    Args:
        ativo: instância de Acao ou FII (precisa de .ticker, .quantidade, .data_compra).
 
    Returns:
        Dict com:
            dy_12m           (float) — DY anual em decimal
            proventos_12m    (float) — soma dos proventos por cota (12 meses)
            proventos_posicao (float) — proventos_12m × quantidade
            media_mensal     (float) — proventos_posicao / 12
            total_recebido   (float) — total recebido desde a data de compra
            num_pagamentos   (int)   — pagamentos desde a compra
    """
    ticker    = getattr(ativo, "ticker", None)
    quantidade = getattr(ativo, "quantidade", 0)
    data_compra_str = getattr(ativo, "data_compra", None)
 
    if not ticker or quantidade <= 0:
        return {}
 
    preco = ativo.preco_atual() if hasattr(ativo, "preco_atual") else None
    dy_info = calcular_dy_12m(ticker, preco_atual=preco)
 
    df = buscar_proventos(ticker)
    total_recebido  = 0.0
    pagamentos_pos  = 0
 
    if df is not None and not df.empty and data_compra_str:
        try:
            fmt = "%Y-%m-%d" if "-" in data_compra_str else "%d/%m/%Y"
            dt_compra = datetime.strptime(data_compra_str, fmt)
            df_pos = df[df["data"] >= dt_compra]
            total_recebido = float(df_pos["valor"].sum()) * quantidade
            pagamentos_pos = len(df_pos)
        except (ValueError, TypeError) as e:
            print(f"[proventos] Erro ao filtrar por data de compra: {e}")
 
    proventos_posicao = dy_info["proventos_12m"] * quantidade
    media_mensal      = proventos_posicao / 12
 
    return {
        "dy_12m":            dy_info["dy_12m"],
        "proventos_12m":     dy_info["proventos_12m"],
        "proventos_posicao": round(proventos_posicao, 2),
        "media_mensal":      round(media_mensal, 2),
        "total_recebido":    round(total_recebido, 2),
        "num_pagamentos":    pagamentos_pos,
        "ultimo_provento":   dy_info["ultimo_provento"],
        "ultima_data":       dy_info["ultima_data"],
        "do_cache":          dy_info["do_cache"],
    }
 
 
def resumo_proventos(ticker: str, quantidade: float = 1.0) -> dict:
    """Retorna resumo completo de proventos para exibição no Streamlit.
 
    Args:
        ticker:     código do ativo.
        quantidade: quantidade de cotas/ações na posição.
 
    Returns:
        Dict com todos os campos de calcular_dy_12m + histórico completo
        como lista de dicts [{'data': 'AAAA-MM-DD', 'valor': float}].
    """
    from src.services.yfinance_client import buscar_preco_atual
    ticker_norm = _normalizar_ticker(ticker)
    preco       = buscar_preco_atual(ticker_norm) or 0.0
    dy_info     = calcular_dy_12m(ticker_norm, preco_atual=preco)
    df          = buscar_proventos(ticker_norm)
 
    historico = []
    if df is not None and not df.empty:
        historico = [
            {"data": row["data"].strftime("%Y-%m-%d"), "valor": row["valor"]}
            for _, row in df.iterrows()
        ]
 
    return {
        **dy_info,
        "ticker":            ticker_norm,
        "quantidade":        quantidade,
        "proventos_posicao": round(dy_info["proventos_12m"] * quantidade, 2),
        "media_mensal":      round(dy_info["proventos_12m"] * quantidade / 12, 2),
        "historico":         historico,
    }
 
 
# ---------------------------------------------------------------------------
# Teste rápido — python src/services/proventos_service.py
# ---------------------------------------------------------------------------
 
if __name__ == "__main__":
    tickers_teste = ["HGLG11", "PETR4", "AAPL"]
 
    for t in tickers_teste:
        print(f"\n=== {t} ===")
        dy = calcular_dy_12m(t)
        print(f"  DY 12m:          {dy['dy_12m']:.2%}")
        print(f"  Proventos 12m:   R$ {dy['proventos_12m']:.4f} por cota")
        print(f"  Nº pagamentos:   {dy['num_pagamentos']}")
        print(f"  Último provento: R$ {dy['ultimo_provento']:.4f} em {dy['ultima_data']}")
        print(f"  Preço base:      R$ {dy['preco_base']:.2f}")
        print(f"  Do cache:        {dy['do_cache']}")
 