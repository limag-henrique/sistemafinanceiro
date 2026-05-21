"""
src/services/yfinance_client.py

Módulo de acesso ao Yahoo Finance.
Serve como camada de dados para as subclasses de Ativo:
  - buscar_preco_atual()   -> usado em preco_atual()
  - buscar_historico_datas() -> usado em historico_precos(inicio, fim)
  - buscar_info()          -> usado em get_nome(), get_tipo()
  - buscar_precos_multiplos() -> usado pelo Portfolio para atualizar tudo de uma vez
"""

import yfinance as yf
import pandas as pd
from typing import Optional


# ---------------------------------------------------------------------------
# Helper interno
# ---------------------------------------------------------------------------

def _normalizar_ticker(ticker: str) -> str:
    """Adiciona sufixo .SA para tickers da B3 que não o tenham.

    Regra: 5+ caracteres terminando em dígito = ticker B3.
    Tickers com '.' ou '-' já têm sufixo explícito (ex: PETR4.SA, BTC-USD).

    Examples:
        >>> _normalizar_ticker("PETR4")
        'PETR4.SA'
        >>> _normalizar_ticker("PETR4.SA")
        'PETR4.SA'
        >>> _normalizar_ticker("AAPL")
        'AAPL'
        >>> _normalizar_ticker("BTC-USD")
        'BTC-USD'
    """
    ticker = ticker.upper().strip()
    if "." in ticker or "-" in ticker:
        return ticker
    if len(ticker) >= 5 and ticker[-1].isdigit():
        return f"{ticker}.SA"
    return ticker


# ---------------------------------------------------------------------------
# Funções principais — mapeadas ao contrato de Ativo
# ---------------------------------------------------------------------------

def buscar_preco_atual(ticker: str) -> Optional[float]:
    """Retorna o preço mais recente do ativo.

    Serve para implementar Ativo.preco_atual().

    Args:
        ticker: código do ativo (ex: 'PETR4', 'PETR4.SA', 'AAPL').

    Returns:
        Preço como float, ou None se a requisição falhar.

    Examples:
        >>> buscar_preco_atual("PETR4")
        34.52
    """
    ticker_norm = _normalizar_ticker(ticker)
    try:
        ativo = yf.Ticker(ticker_norm)
        preco = ativo.fast_info.last_price
        if preco is None:
            raise ValueError("Preço retornado como None")
        return float(preco)
    except Exception as e:
        print(f"[yfinance] Erro ao buscar preço de '{ticker_norm}': {e}")
        return None


def buscar_historico_datas(
    ticker: str,
    inicio: str,
    fim: str,
) -> list[dict]:
    """Retorna histórico de preços entre duas datas.

    Serve para implementar Ativo.historico_precos(inicio, fim).
    O retorno segue exatamente o formato esperado pelo contrato:
    lista de dicts com chaves 'data' e 'fechamento'.

    Args:
        ticker: código do ativo.
        inicio: data inicial no formato 'AAAA-MM-DD'.
        fim:    data final no formato 'AAAA-MM-DD'.

    Returns:
        Lista de dicts [{'data': 'AAAA-MM-DD', 'fechamento': float}, ...].
        Retorna lista vazia em caso de falha.

    Examples:
        >>> buscar_historico_datas("PETR4", "2024-01-01", "2024-01-10")
        [{'data': '2024-01-02', 'fechamento': 36.10}, ...]
    """
    ticker_norm = _normalizar_ticker(ticker)
    try:
        ativo = yf.Ticker(ticker_norm)
        hist = ativo.history(start=inicio, end=fim, interval="1d")
        if hist.empty:
            raise ValueError("Histórico vazio para o período solicitado")
        resultado = [
            {
                "data": data.strftime("%Y-%m-%d"),
                "fechamento": round(float(fechamento), 2),
            }
            for data, fechamento in zip(hist.index, hist["Close"])
        ]
        return resultado
    except Exception as e:
        print(f"[yfinance] Erro ao buscar histórico de '{ticker_norm}': {e}")
        return []


def buscar_historico_periodo(
    ticker: str,
    periodo: str = "1y",
    intervalo: str = "1d",
) -> Optional[pd.DataFrame]:
    """Retorna histórico de preços como DataFrame (uso interno e otimização).

    Útil para retorno_estimado() e cálculos de Markowitz — onde é mais
    conveniente trabalhar com DataFrame do que com list[dict].

    Args:
        ticker:    código do ativo.
        periodo:   '1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y', 'max'.
        intervalo: '1d', '1wk', '1mo'.

    Returns:
        DataFrame com colunas [Open, High, Low, Close, Volume], ou None.
    """
    ticker_norm = _normalizar_ticker(ticker)
    try:
        ativo = yf.Ticker(ticker_norm)
        hist = ativo.history(period=periodo, interval=intervalo)
        if hist.empty:
            raise ValueError("Histórico vazio")
        return hist[["Open", "High", "Low", "Close", "Volume"]]
    except Exception as e:
        print(f"[yfinance] Erro ao buscar histórico de '{ticker_norm}': {e}")
        return None


def buscar_info(ticker: str) -> Optional[dict]:
    """Retorna metadados do ativo para popular get_nome() e get_tipo().

    Serve para implementar Ativo.get_nome() e auxiliar get_tipo()
    nas subclasses Acao, FII e RendaFixa.

    Args:
        ticker: código do ativo.

    Returns:
        Dict com campos padronizados, ou None em caso de falha.
        Campos retornados:
            ticker       (str)   — ticker normalizado
            nome         (str)   — nome completo do ativo
            tipo         (str)   — 'acao', 'fii' ou tipo bruto do yfinance
            setor        (str)   — setor econômico (N/A se indisponível)
            moeda        (str)   — moeda de negociação
            preco_atual  (float) — preço mais recente
            variacao_dia (float) — variação percentual no dia
            dividend_yield (float) — DY anual (útil para FIIs)
            p_vp         (float) — preço/valor patrimonial (útil para FIIs)
    """
    ticker_norm = _normalizar_ticker(ticker)
    try:
        ativo = yf.Ticker(ticker_norm)
        info = ativo.info
        if not info:
            raise ValueError("Info vazia")

        # Mapeia quoteType do yfinance para os tipos do contrato
        quote_type = info.get("quoteType", "").upper()
        tipo_mapeado = {
            "EQUITY": "acao",
            "ETF":    "fii",    # FIIs aparecem como ETF no yfinance
            "MUTUALFUND": "fii",
        }.get(quote_type, quote_type.lower())

        return {
            "ticker":         ticker_norm,
            "nome":           info.get("longName") or info.get("shortName", ticker_norm),
            "tipo":           tipo_mapeado,
            "setor":          info.get("sector", "N/A"),
            "moeda":          info.get("currency", "BRL"),
            "preco_atual":    info.get("currentPrice") or info.get("regularMarketPrice"),
            "variacao_dia":   info.get("regularMarketChangePercent"),
            "dividend_yield": info.get("dividendYield"),
            "p_vp":           info.get("priceToBook"),
        }
    except Exception as e:
        print(f"[yfinance] Erro ao buscar info de '{ticker_norm}': {e}")
        return None


def buscar_precos_multiplos(tickers: list[str]) -> dict[str, Optional[float]]:
    """Busca preço atual de vários tickers em uma única requisição.

    Mais eficiente que chamar buscar_preco_atual() em loop.
    Usado pelo Portfolio para atualizar toda a carteira de uma vez.

    Args:
        tickers: lista de tickers (ex: ['PETR4', 'HGLG11', 'AAPL']).

    Returns:
        Dict mapeando ticker normalizado -> preço (ou None se falhou).

    Examples:
        >>> buscar_precos_multiplos(["PETR4", "HGLG11"])
        {'PETR4.SA': 34.52, 'HGLG11.SA': 172.10}
    """
    normalizados = {t: _normalizar_ticker(t) for t in tickers}
    simbolos = list(normalizados.values())

    try:
        dados = yf.download(
            tickers=simbolos,
            period="2d",
            interval="1d",
            auto_adjust=True,
            progress=False,
        )
        fechamentos = (
            dados["Close"].iloc[-1]
            if isinstance(dados.columns, pd.MultiIndex)
            else dados["Close"]
        )
        resultado: dict[str, Optional[float]] = {}
        for _, ticker_norm in normalizados.items():
            try:
                preco = float(fechamentos[ticker_norm])
                resultado[ticker_norm] = preco if pd.notna(preco) else None
            except (KeyError, TypeError):
                resultado[ticker_norm] = None
        return resultado

    except Exception as e:
        print(f"[yfinance] Erro no download em lote: {e}")
        # Fallback individual
        return {_normalizar_ticker(t): buscar_preco_atual(t) for t in tickers}


# ---------------------------------------------------------------------------
# Teste rápido — python src/services/yfinance_client.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    tickers_teste = ["PETR4", "HGLG11", "AAPL", "BTC-USD"]

    print("=== buscar_preco_atual ===")
    for t in tickers_teste:
        preco = buscar_preco_atual(t)
        print(f"  {t:12} -> {preco}")

    print("\n=== buscar_historico_datas (PETR4, jan/2024) ===")
    hist = buscar_historico_datas("PETR4", "2024-01-01", "2024-01-15")
    for row in hist:
        print(f"  {row}")

    print("\n=== buscar_precos_multiplos ===")
    resultado = buscar_precos_multiplos(tickers_teste)
    for ticker, preco in resultado.items():
        print(f"  {ticker:15} -> {preco}")

    print("\n=== buscar_info (HGLG11) ===")
    info = buscar_info("HGLG11")
    if info:
        for k, v in info.items():
            print(f"  {k:20} = {v}")
