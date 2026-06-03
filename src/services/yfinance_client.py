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
    """Adiciona sufixo .SA para tickers da B3 que não o tenham."""
    ticker = ticker.upper().strip()
    if "." in ticker or "-" in ticker:
        return ticker
    if len(ticker) >= 5 and ticker[-1].isdigit():
        return f"{ticker}.SA"
    return ticker
 
 
def _limpar_indice(df: pd.DataFrame) -> pd.DataFrame:
    """Remove timezone do índice e garante tipo datetime."""
    if hasattr(df.index, "tz") and df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    df.index.name = "data"
    return df
 
 
def _yfinance_disponivel() -> bool:
    """Verifica se yfinance está instalado e disponível."""
    if yf is None:
        print("[yfinance] Biblioteca yfinance não instalada.")
        return False
    return True
 
 
# ---------------------------------------------------------------------------
# Funções principais
# ---------------------------------------------------------------------------
 
def buscar_preco_atual(ticker: str) -> Optional[float]:
    """Retorna o preço mais recente do ativo.
 
    Trata separadamente:
        - yfinance não instalado
        - Ticker inválido / não encontrado
        - Preço retornado como None
        - Qualquer erro inesperado da biblioteca
 
    Args:
        ticker: código do ativo (ex: 'PETR4', 'PETR4.SA', 'AAPL').
 
    Returns:
        Preço como float, ou None em caso de qualquer falha.
    """
    if not _yfinance_disponivel():
        return None
 
    ticker_norm = _normalizar_ticker(ticker)
    try:
        ativo = yf.Ticker(ticker_norm)
        preco = ativo.fast_info.last_price
 
        if preco is None:
            raise ValueError(f"Preço retornado como None para '{ticker_norm}'")
 
        return float(preco)
 
    except ValueError as e:
        print(f"[yfinance] Dado inválido para '{ticker_norm}': {e}")
    except Exception as e:
        print(f"[yfinance] Erro inesperado ao buscar preço de '{ticker_norm}': {type(e).__name__}: {e}")
 
    return None
 
 
def buscar_ohlc(
    ticker: str,
    inicio: Optional[str] = None,
    fim: Optional[str] = None,
    periodo: Optional[str] = "1y",
    intervalo: str = "1d",
) -> Optional[pd.DataFrame]:
    """Retorna histórico OHLCV como DataFrame padronizado.
 
    Trata separadamente:
        - yfinance não instalado
        - Parâmetros de data inválidos
        - Histórico vazio (ticker válido mas sem dados no período)
        - Colunas ausentes no retorno do yfinance
        - Erros inesperados
 
    Args:
        ticker:    código do ativo.
        inicio:    data inicial 'AAAA-MM-DD' (opcional).
        fim:       data final   'AAAA-MM-DD' (opcional).
        periodo:   '1d','5d','1mo','3mo','6mo','1y','2y','5y','max'.
        intervalo: '1d','1wk','1mo'.
 
    Returns:
        DataFrame com colunas [Open, High, Low, Close, Volume], ou None.
    """
    if not _yfinance_disponivel():
        return None
 
    ticker_norm = _normalizar_ticker(ticker)
    try:
        ativo = yf.Ticker(ticker_norm)
 
        if inicio and fim:
            hist = ativo.history(start=inicio, end=fim, interval=intervalo)
        else:
            hist = ativo.history(period=periodo, interval=intervalo)
 
        if hist is None or hist.empty:
            raise ValueError(f"Histórico vazio para '{ticker_norm}' no período solicitado")
 
        colunas_necessarias = {"Open", "High", "Low", "Close", "Volume"}
        colunas_ausentes = colunas_necessarias - set(hist.columns)
        if colunas_ausentes:
            raise ValueError(f"Colunas ausentes no retorno: {colunas_ausentes}")
 
        df = hist[["Open", "High", "Low", "Close", "Volume"]].copy()
        df = df.astype({
            "Open":   "float64",
            "High":   "float64",
            "Low":    "float64",
            "Close":  "float64",
            "Volume": "float64",
        })
        df = _limpar_indice(df)
        return df
 
    except ValueError as e:
        print(f"[yfinance] Dado inválido para '{ticker_norm}': {e}")
    except Exception as e:
        print(f"[yfinance] Erro inesperado ao buscar OHLC de '{ticker_norm}': {type(e).__name__}: {e}")
 
    return None
 
 
def buscar_historico_datas(ticker: str, inicio: str, fim: str) -> list[dict]:
    """Retorna histórico de fechamento entre duas datas como list[dict].
 
    Serve para implementar Ativo.historico_precos(inicio, fim).
 
    Args:
        ticker: código do ativo.
        inicio: data inicial 'AAAA-MM-DD'.
        fim:    data final   'AAAA-MM-DD'.
 
    Returns:
        Lista de dicts [{'data': 'AAAA-MM-DD', 'fechamento': float}].
        Retorna lista vazia em caso de falha.
    """
    df = buscar_ohlc(ticker, inicio=inicio, fim=fim)
    if df is None:
        return []
    try:
        return [
            {"data": data.strftime("%Y-%m-%d"), "fechamento": round(float(close), 2)}
            for data, close in zip(df.index, df["Close"])
        ]
    except Exception as e:
        print(f"[yfinance] Erro ao converter histórico para list[dict]: {e}")
        return []
 
 
def buscar_fechamentos_multiplos(
    tickers: list[str],
    periodo: str = "1y",
    intervalo: str = "1d",
) -> Optional[pd.DataFrame]:
    """Retorna fechamentos de vários tickers num único DataFrame.
 
    Trata separadamente:
        - yfinance não instalado
        - Lista de tickers vazia
        - Download retorna vazio
        - MultiIndex ausente com múltiplos tickers
 
    Args:
        tickers:   lista de tickers.
        periodo:   janela de tempo.
        intervalo: granularidade.
 
    Returns:
        DataFrame com uma coluna por ticker, ou None em caso de falha.
    """
    if not _yfinance_disponivel():
        return None
 
    if not tickers:
        print("[yfinance] Lista de tickers vazia.")
        return None
 
    normalizados = [_normalizar_ticker(t) for t in tickers]
    try:
        dados = yf.download(
            tickers=normalizados,
            period=periodo,
            interval=intervalo,
            auto_adjust=True,
            progress=False,
        )
 
        if dados is None or dados.empty:
            raise ValueError("Download retornou DataFrame vazio")
 
        fechamentos = (
            dados["Close"]
            if isinstance(dados.columns, pd.MultiIndex)
            else dados[["Close"]].rename(columns={"Close": normalizados[0]})
        )
 
        fechamentos = fechamentos.astype("float64")
        fechamentos = _limpar_indice(fechamentos)
        return fechamentos
 
    except KeyError as e:
        print(f"[yfinance] Coluna ausente no download em lote: {e}")
    except ValueError as e:
        print(f"[yfinance] Dado inválido no download em lote: {e}")
    except Exception as e:
        print(f"[yfinance] Erro inesperado no download em lote: {type(e).__name__}: {e}")
 
    return None
 
 
def buscar_precos_multiplos(tickers: list[str]) -> dict[str, Optional[float]]:
    """Busca preço atual de vários tickers de uma vez.
 
    Tenta download em lote primeiro; cai para busca individual se falhar.
 
    Args:
        tickers: lista de tickers.
 
    Returns:
        Dict mapeando ticker normalizado -> preço (ou None se falhou).
    """
    df = buscar_fechamentos_multiplos(tickers, periodo="2d")
    if df is None:
        print("[yfinance] Fallback: buscando preços individualmente.")
        return {_normalizar_ticker(t): buscar_preco_atual(t) for t in tickers}
 
    resultado: dict[str, Optional[float]] = {}
    ultima_linha = df.iloc[-1]
    for ticker in tickers:
        ticker_norm = _normalizar_ticker(ticker)
        try:
            preco = float(ultima_linha[ticker_norm])
            resultado[ticker_norm] = preco if pd.notna(preco) else None
        except (KeyError, TypeError, ValueError):
            print(f"[yfinance] Preço ausente para '{ticker_norm}' no lote. Buscando individualmente.")
            resultado[ticker_norm] = buscar_preco_atual(ticker_norm)
 
    return resultado
 
 
def buscar_info(ticker: str) -> Optional[dict]:
    """Retorna metadados do ativo para popular get_nome() e get_tipo().
 
    Trata separadamente:
        - yfinance não instalado
        - Info vazia ou None
        - Campos ausentes no dict retornado
 
    Args:
        ticker: código do ativo.
 
    Returns:
        Dict com campos padronizados, ou None em caso de falha.
    """
    if not _yfinance_disponivel():
        return None
 
    ticker_norm = _normalizar_ticker(ticker)
    try:
        ativo = yf.Ticker(ticker_norm)
        info = ativo.info
 
        if not info or not isinstance(info, dict):
            raise ValueError(f"Info vazia ou inválida para '{ticker_norm}'")
 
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
 
    except ValueError as e:
        print(f"[yfinance] Dado inválido para '{ticker_norm}': {e}")
    except Exception as e:
        print(f"[yfinance] Erro inesperado ao buscar info de '{ticker_norm}': {type(e).__name__}: {e}")
 
    return None
 
 
def buscar_ativos_por_nome(query: str, filtro: str = "todos") -> list[dict]:
    """Busca ativos no Yahoo Finance (autocomplete).
 
    Trata separadamente:
        - Timeout da requisição
        - Sem conexão
        - Resposta HTTP com erro
        - JSON inválido
        - Formato inesperado no campo 'quotes'
 
    Args:
        query:  termo de busca (nome ou ticker).
        filtro: 'real' (B3), 'dolar' (internacionais/cripto), 'todos'.
 
    Returns:
        Lista de dicts com os resultados, ou lista vazia em caso de falha.
    """
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={query}"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = None
    try:
        response = requests.get(url, headers=headers, timeout=5)
        response.raise_for_status()
 
        data = response.json()
 
        if not isinstance(data, dict) or "quotes" not in data:
            raise ValueError(f"Formato inesperado na resposta de busca: {list(data.keys())}")
 
        resultados = []
        for quote in data.get("quotes", []):
            if quote.get("quoteType") not in ["EQUITY", "ETF", "MUTUALFUND", "INDEX", "CURRENCY", "CRYPTOCURRENCY"]:
                continue
 
            symbol     = quote.get("symbol", "")
            exch_disp  = quote.get("exchDisp", "")
            type_disp  = quote.get("typeDisp", "Ativo")
 
            if quote.get("quoteType") == "CRYPTOCURRENCY":
                categoria = "Criptomoeda"
            elif ("São Paulo" in exch_disp or "SAO" in exch_disp.upper()
                  or symbol.endswith(".SA") or "BVMF" in exch_disp.upper()):
                categoria = "B3"
            else:
                categoria = "Internacional"
 
            if filtro == "real" and categoria != "B3":
                continue
            if filtro == "dolar" and categoria not in ("Internacional", "Criptomoeda"):
                continue
 
            resultados.append({
                "symbol":    symbol,
                "shortname": quote.get("shortname", ""),
                "longname":  quote.get("longname", quote.get("shortname", "")),
                "typeDisp":  type_disp,
                "exchDisp":  exch_disp,
                "categoria": categoria,
            })
        return resultados
 
    except requests.exceptions.Timeout:
        print(f"[yfinance] Timeout na busca por '{query}'.")
    except requests.exceptions.ConnectionError:
        print(f"[yfinance] Sem conexão na busca por '{query}'.")
    except requests.exceptions.HTTPError as e:
        status = response.status_code if response is not None else "?"
        print(f"[yfinance] Erro HTTP {status} na busca por '{query}': {e}")
    except requests.exceptions.JSONDecodeError:
        print(f"[yfinance] Resposta não é JSON válido na busca por '{query}'.")
    except ValueError as e:
        print(f"[yfinance] Formato inesperado na busca por '{query}': {e}")
    except Exception as e:
        print(f"[yfinance] Erro inesperado na busca por '{query}': {type(e).__name__}: {e}")
    finally:
        if response is not None:
            response.close()
 
    return []
 
 
# ---------------------------------------------------------------------------
# Teste rápido — python src/services/yfinance_client.py
# ---------------------------------------------------------------------------
 
if __name__ == "__main__":
    print("=== buscar_preco_atual ===")
    for t in ["PETR4", "HGLG11", "AAPL", "TICKER_INVALIDO"]:
        print(f"  {t:20} -> {buscar_preco_atual(t)}")
 
    print("\n=== buscar_ohlc (PETR4, jan/2024) ===")
    df = buscar_ohlc("PETR4", inicio="2024-01-01", fim="2024-01-31")
    if df is not None:
        print(f"  shape: {df.shape} | tz: {df.index.tz} | dtypes: {df.dtypes.to_dict()}")
 
    print("\n=== buscar_historico_datas ===")
    for row in buscar_historico_datas("PETR4", "2024-01-01", "2024-01-05"):
        print(f"  {row}")
 
    print("\n=== buscar_precos_multiplos ===")
    for ticker, preco in buscar_precos_multiplos(["PETR4", "HGLG11", "AAPL"]).items():
        print(f"  {ticker:15} -> {preco}")
 