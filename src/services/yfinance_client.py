"""
src/services/yfinance_client.py

Módulo de acesso ao Yahoo Finance.
Serve como camada de dados para as subclasses de Ativo:
  - buscar_preco_atual()      -> Ativo.preco_atual()
  - buscar_historico_datas()  -> Ativo.historico_precos(inicio, fim)  [list[dict]]
  - buscar_ohlc()             -> histórico OHLCV como DataFrame padronizado
  - buscar_info()             -> Ativo.get_nome() / get_tipo()
  - buscar_precos_multiplos() -> Portfolio (atualiza carteira toda de uma vez)
"""

try:
    import yfinance as yf
except ModuleNotFoundError:
    yf = None

import pandas as pd
import requests
from typing import Optional


# ---------------------------------------------------------------------------
# Helpers internos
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


def _limpar_indice(df: pd.DataFrame) -> pd.DataFrame:
    """Remove timezone do índice e garante tipo datetime.

    O yfinance retorna o índice com tz (America/Sao_Paulo ou UTC).
    Isso quebra comparações de data e concatenações entre tickers.
    Esta função padroniza para DatetimeIndex sem tz.

    Args:
        df: DataFrame com índice datetime (possivelmente tz-aware).

    Returns:
        Mesmo DataFrame com índice tz-naive (sem fuso horário).
    """
    if hasattr(df.index, "tz") and df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    df.index.name = "data"
    return df


# ---------------------------------------------------------------------------
# Funções principais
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
    if yf is None:
        print("[yfinance] Biblioteca yfinance não instalada. Usando fallback.")
        return None
    try:
        ativo = yf.Ticker(ticker_norm)
        preco = ativo.fast_info.last_price
        if preco is None:
            raise ValueError("Preço retornado como None")
        return float(preco)
    except Exception as e:
        print(f"[yfinance] Erro ao buscar preço de '{ticker_norm}': {e}")
        return None


def buscar_ohlc(
    ticker: str,
    inicio: Optional[str] = None,
    fim: Optional[str] = None,
    periodo: Optional[str] = "1y",
    intervalo: str = "1d",
) -> Optional[pd.DataFrame]:
    """Retorna histórico OHLCV como DataFrame padronizado.

    Função central de histórico — usada por retorno_estimado(),
    otimização de Markowitz e gráficos do Streamlit.

    Aceita duas formas de especificar o período:
      - Por datas:   buscar_ohlc("PETR4", inicio="2024-01-01", fim="2024-12-31")
      - Por período: buscar_ohlc("PETR4", periodo="6mo")

    Se inicio/fim forem fornecidos, têm prioridade sobre periodo.

    Args:
        ticker:    código do ativo.
        inicio:    data inicial 'AAAA-MM-DD' (opcional).
        fim:       data final   'AAAA-MM-DD' (opcional).
        periodo:   '1d','5d','1mo','3mo','6mo','1y','2y','5y','max' (padrão '1y').
        intervalo: '1d','1wk','1mo' (padrão '1d').

    Returns:
        DataFrame com:
            índice  — DatetimeIndex sem timezone, nome 'data'
            colunas — Open, High, Low, Close, Volume  (todas float64)
        Retorna None em caso de falha.

    Examples:
        >>> df = buscar_ohlc("PETR4", inicio="2024-01-01", fim="2024-06-30")
        >>> df.columns.tolist()
        ['Open', 'High', 'Low', 'Close', 'Volume']
        >>> df.index.name
        'data'
    """
    ticker_norm = _normalizar_ticker(ticker)
    if yf is None:
        print("[yfinance] Biblioteca yfinance não instalada. Usando fallback.")
        return None
    try:
        ativo = yf.Ticker(ticker_norm)

        if inicio and fim:
            hist = ativo.history(start=inicio, end=fim, interval=intervalo)
        else:
            hist = ativo.history(period=periodo, interval=intervalo)

        if hist.empty:
            raise ValueError("Histórico vazio para o período solicitado")

        df = hist[["Open", "High", "Low", "Close", "Volume"]].copy()
        df = df.astype({
            "Open": "float64",
            "High": "float64",
            "Low":  "float64",
            "Close": "float64",
            "Volume": "float64",
        })
        df = _limpar_indice(df)
        return df

    except Exception as e:
        print(f"[yfinance] Erro ao buscar OHLC de '{ticker_norm}': {e}")
        return None


def buscar_historico_datas(
    ticker: str,
    inicio: str,
    fim: str,
) -> list[dict]:
    """Retorna histórico de fechamento entre duas datas como list[dict].

    Serve para implementar Ativo.historico_precos(inicio, fim) —
    formato exigido pelo contrato da classe base.

    Internamente usa buscar_ohlc() para não duplicar lógica.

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
    df = buscar_ohlc(ticker, inicio=inicio, fim=fim)
    if df is None:
        return []
    return [
        {"data": data.strftime("%Y-%m-%d"), "fechamento": round(float(close), 2)}
        for data, close in zip(df.index, df["Close"])
    ]


def buscar_fechamentos_multiplos(
    tickers: list[str],
    periodo: str = "1y",
    intervalo: str = "1d",
) -> Optional[pd.DataFrame]:
    """Retorna série de fechamentos de vários tickers num único DataFrame.

    Essencial para otimização de carteira (Markowitz), onde é preciso
    ter os preços de todos os ativos alinhados pelo mesmo índice de datas.

    Args:
        tickers:   lista de tickers (ex: ['PETR4', 'HGLG11', 'AAPL']).
        periodo:   janela de tempo (padrão '1y').
        intervalo: granularidade (padrão '1d').

    Returns:
        DataFrame onde cada coluna é um ticker e cada linha é uma data.
        Índice: DatetimeIndex sem timezone, nome 'data'.
        Retorna None em caso de falha total.

    Examples:
        >>> df = buscar_fechamentos_multiplos(["PETR4", "HGLG11"])
        >>> df.columns.tolist()
        ['PETR4.SA', 'HGLG11.SA']
    """
    normalizados = [_normalizar_ticker(t) for t in tickers]
    if yf is None:
        print("[yfinance] Biblioteca yfinance não instalada. Download em lote indisponível.")
        return None
    try:
        dados = yf.download(
            tickers=normalizados,
            period=periodo,
            interval=intervalo,
            auto_adjust=True,
            progress=False,
        )
        if dados.empty:
            raise ValueError("Download retornou DataFrame vazio")

        # yf.download retorna MultiIndex quando há mais de 1 ticker
        fechamentos = (
            dados["Close"]
            if isinstance(dados.columns, pd.MultiIndex)
            else dados[["Close"]].rename(columns={"Close": normalizados[0]})
        )

        fechamentos = fechamentos.astype("float64")
        fechamentos = _limpar_indice(fechamentos)
        return fechamentos

    except Exception as e:
        print(f"[yfinance] Erro no download em lote: {e}")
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
    df = buscar_fechamentos_multiplos(tickers, periodo="2d")
    if df is None:
        # Fallback individual
        return {_normalizar_ticker(t): buscar_preco_atual(t) for t in tickers}

    resultado: dict[str, Optional[float]] = {}
    ultima_linha = df.iloc[-1]
    for ticker in tickers:
        ticker_norm = _normalizar_ticker(ticker)
        try:
            preco = float(ultima_linha[ticker_norm])
            resultado[ticker_norm] = preco if pd.notna(preco) else None
        except (KeyError, TypeError):
            resultado[ticker_norm] = None
    return resultado


def buscar_info(ticker: str) -> Optional[dict]:
    """Retorna metadados do ativo para popular get_nome() e get_tipo().

    Args:
        ticker: código do ativo.

    Returns:
        Dict com campos padronizados, ou None em caso de falha:
            ticker         (str)   — ticker normalizado
            nome           (str)   — nome completo
            tipo           (str)   — 'acao', 'fii' ou tipo bruto
            setor          (str)   — setor econômico
            moeda          (str)   — moeda de negociação
            preco_atual    (float) — preço mais recente
            variacao_dia   (float) — variação % no dia
            dividend_yield (float) — DY anual
            p_vp           (float) — preço/valor patrimonial
    """
    ticker_norm = _normalizar_ticker(ticker)
    if yf is None:
        print("[yfinance] Biblioteca yfinance não instalada. Usando fallback.")
        return None
    try:
        ativo = yf.Ticker(ticker_norm)
        info = ativo.info
        if not info:
            raise ValueError("Info vazia")

        quote_type = info.get("quoteType", "").upper()
        tipo_mapeado = {
            "EQUITY":     "acao",
            "ETF":        "fii",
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


def buscar_ativos_por_nome(query: str, filtro: str = "todos") -> list[dict]:
    """Busca ativos no Yahoo Finance (autocomplete/predição).
    
    Args:
        query: Termo de busca (nome ou ticker).
        filtro: Filtro de exchange — "real" (somente B3), "dolar" (somente internacionais/cripto), "todos".
        
    Returns:
        Lista de dicionários com os resultados correspondentes, cada um com campo 'categoria'.
    """
    try:
        url = f"https://query2.finance.yahoo.com/v1/finance/search?q={query}"
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=5)
        response.raise_for_status()
        data = response.json()
        
        resultados = []
        for quote in data.get("quotes", []):
            # Filtra apenas os tipos mais comuns (Ações, ETFs, FIIs, etc)
            if quote.get("quoteType") in ["EQUITY", "ETF", "MUTUALFUND", "INDEX", "CURRENCY", "CRYPTOCURRENCY"]:
                symbol = quote.get("symbol", "")
                exch_disp = quote.get("exchDisp", "")
                type_disp = quote.get("typeDisp", "Ativo")
                
                # Classificação por categoria
                if quote.get("quoteType") == "CRYPTOCURRENCY":
                    categoria = "Criptomoeda"
                elif ("São Paulo" in exch_disp or "SAO" in exch_disp.upper() 
                      or symbol.endswith(".SA")
                      or "BVMF" in exch_disp.upper()):
                    categoria = "B3"
                else:
                    categoria = "Internacional"
                
                # Aplicar filtro
                if filtro == "real" and categoria not in ("B3",):
                    continue
                elif filtro == "dolar" and categoria not in ("Internacional", "Criptomoeda"):
                    continue
                
                resultados.append({
                    "symbol": symbol,
                    "shortname": quote.get("shortname", ""),
                    "longname": quote.get("longname", quote.get("shortname", "")),
                    "typeDisp": type_disp,
                    "exchDisp": exch_disp,
                    "categoria": categoria,
                })
        return resultados
    except Exception as e:
        print(f"[yfinance] Erro ao buscar ativos para '{query}': {e}")
        return []


# ---------------------------------------------------------------------------
# Teste rápido — python src/services/yfinance_client.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=== buscar_preco_atual ===")
    for t in ["PETR4", "HGLG11", "AAPL"]:
        print(f"  {t:12} -> {buscar_preco_atual(t)}")

    print("\n=== buscar_ohlc (PETR4, jan/2024) ===")
    df = buscar_ohlc("PETR4", inicio="2024-01-01", fim="2024-01-31")
    if df is not None:
        print(f"  shape: {df.shape}")
        print(f"  dtypes:\n{df.dtypes}")
        print(f"  índice tz: {df.index.tz}")  # deve ser None
        print(df.tail(3))

    print("\n=== buscar_historico_datas (PETR4, jan/2024) ===")
    hist = buscar_historico_datas("PETR4", "2024-01-01", "2024-01-10")
    for row in hist:
        print(f"  {row}")

    print("\n=== buscar_fechamentos_multiplos ===")
    fechamentos = buscar_fechamentos_multiplos(["PETR4", "HGLG11"], periodo="5d")
    if fechamentos is not None:
        print(fechamentos)

    print("\n=== buscar_precos_multiplos ===")
    precos = buscar_precos_multiplos(["PETR4", "HGLG11", "AAPL"])
    for ticker, preco in precos.items():
        print(f"  {ticker:15} -> {preco}")
