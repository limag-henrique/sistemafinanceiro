"""
src/services/yfinance_client.py  (com cache offline)
 
Diferença em relação à versão anterior:
    - buscar_preco_atual() salva no cache após sucesso
    - Em caso de falha, tenta cache antes de retornar None
"""
 
try:
    import yfinance as yf
except ModuleNotFoundError:
    yf = None
 
import pandas as pd
import requests
from typing import Optional
 
from src.services.cache_service import salvar_valor, obter_valor, obter_entrada_completa
 
 
def _normalizar_ticker(ticker: str) -> str:
    ticker = ticker.upper().strip()
    if "." in ticker or "-" in ticker:
        return ticker
    if len(ticker) >= 5 and ticker[-1].isdigit():
        return f"{ticker}.SA"
    return ticker
 
 
def _limpar_indice(df: pd.DataFrame) -> pd.DataFrame:
    if hasattr(df.index, "tz") and df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    df.index.name = "data"
    return df
 
 
def _yfinance_disponivel() -> bool:
    if yf is None:
        print("[yfinance] Biblioteca yfinance não instalada.")
        return False
    return True
 
 
# ---------------------------------------------------------------------------
# Funções principais
# ---------------------------------------------------------------------------
 
def buscar_preco_atual(ticker: str) -> Optional[float]:
    """Retorna o preço mais recente. Fallback: cache → None."""
    if not _yfinance_disponivel():
        return None
 
    ticker_norm = _normalizar_ticker(ticker)
    chave = f"yfinance_preco_{ticker_norm}"
 
    try:
        ativo = yf.Ticker(ticker_norm)
        preco = ativo.fast_info.last_price
 
        if preco is None:
            raise ValueError(f"Preço None para '{ticker_norm}'")
 
        preco = float(preco)
        salvar_valor(chave, preco)  # salva no cache após sucesso
        return preco
 
    except ValueError as e:
        print(f"[yfinance] Dado inválido para '{ticker_norm}': {e}")
    except Exception as e:
        print(f"[yfinance] Erro ao buscar preço de '{ticker_norm}': {type(e).__name__}: {e}")
 
    # Fallback: cache
    valor_cache = obter_valor(chave)
    if valor_cache is not None:
        entrada = obter_entrada_completa(chave)
        print(f"[yfinance] Usando cache para '{ticker_norm}': {valor_cache} (salvo em {entrada.get('atualizado_em')})")
        return float(valor_cache)
 
    return None
 
 
def buscar_ohlc(
    ticker: str,
    inicio: Optional[str] = None,
    fim: Optional[str] = None,
    periodo: Optional[str] = "1y",
    intervalo: str = "1d",
) -> Optional[pd.DataFrame]:
    """Retorna histórico OHLCV. Sem cache (dados grandes — usa buscar_preco_atual como proxy)."""
    if not _yfinance_disponivel():
        return None
 
    ticker_norm = _normalizar_ticker(ticker)
    try:
        ativo = yf.Ticker(ticker_norm)
        hist = ativo.history(start=inicio, end=fim, interval=intervalo) if inicio and fim \
               else ativo.history(period=periodo, interval=intervalo)
 
        if hist is None or hist.empty:
            raise ValueError(f"Histórico vazio para '{ticker_norm}'")
 
        colunas_ausentes = {"Open", "High", "Low", "Close", "Volume"} - set(hist.columns)
        if colunas_ausentes:
            raise ValueError(f"Colunas ausentes: {colunas_ausentes}")
 
        df = hist[["Open", "High", "Low", "Close", "Volume"]].copy()
        df = df.astype({"Open": "float64", "High": "float64", "Low": "float64",
                        "Close": "float64", "Volume": "float64"})
        return _limpar_indice(df)
 
    except ValueError as e:
        print(f"[yfinance] Dado inválido para '{ticker_norm}': {e}")
    except Exception as e:
        print(f"[yfinance] Erro ao buscar OHLC de '{ticker_norm}': {type(e).__name__}: {e}")
 
    return None
 
 
def buscar_historico_datas(ticker: str, inicio: str, fim: str) -> list[dict]:
    df = buscar_ohlc(ticker, inicio=inicio, fim=fim)
    if df is None:
        return []
    try:
        return [
            {"data": d.strftime("%Y-%m-%d"), "fechamento": round(float(c), 2)}
            for d, c in zip(df.index, df["Close"])
        ]
    except Exception as e:
        print(f"[yfinance] Erro ao converter histórico: {e}")
        return []
 
 
def buscar_fechamentos_multiplos(
    tickers: list[str],
    periodo: str = "1y",
    intervalo: str = "1d",
) -> Optional[pd.DataFrame]:
    if not _yfinance_disponivel():
        return None
    if not tickers:
        return None
 
    normalizados = [_normalizar_ticker(t) for t in tickers]
    try:
        dados = yf.download(tickers=normalizados, period=periodo,
                            interval=intervalo, auto_adjust=True, progress=False)
 
        if dados is None or dados.empty:
            raise ValueError("Download vazio")
 
        fechamentos = (dados["Close"] if isinstance(dados.columns, pd.MultiIndex)
                       else dados[["Close"]].rename(columns={"Close": normalizados[0]}))
 
        return _limpar_indice(fechamentos.astype("float64"))
 
    except KeyError as e:
        print(f"[yfinance] Coluna ausente no lote: {e}")
    except ValueError as e:
        print(f"[yfinance] Dado inválido no lote: {e}")
    except Exception as e:
        print(f"[yfinance] Erro no download em lote: {type(e).__name__}: {e}")
 
    return None
 
 
def buscar_precos_multiplos(tickers: list[str]) -> dict[str, Optional[float]]:
    """Busca em lote. Por ticker que falhar, tenta cache individualmente."""
    df = buscar_fechamentos_multiplos(tickers, periodo="2d")
    if df is None:
        return {_normalizar_ticker(t): buscar_preco_atual(t) for t in tickers}
 
    resultado: dict[str, Optional[float]] = {}
    ultima_linha = df.iloc[-1]
    for ticker in tickers:
        ticker_norm = _normalizar_ticker(ticker)
        try:
            preco = float(ultima_linha[ticker_norm])
            if pd.notna(preco):
                salvar_valor(f"yfinance_preco_{ticker_norm}", preco)
                resultado[ticker_norm] = preco
            else:
                resultado[ticker_norm] = obter_valor(f"yfinance_preco_{ticker_norm}")
        except (KeyError, TypeError, ValueError):
            resultado[ticker_norm] = buscar_preco_atual(ticker_norm)
 
    return resultado
 
 
def buscar_info(ticker: str) -> Optional[dict]:
    if not _yfinance_disponivel():
        return None
 
    ticker_norm = _normalizar_ticker(ticker)
    try:
        ativo = yf.Ticker(ticker_norm)
        info = ativo.info
 
        if not info or not isinstance(info, dict):
            raise ValueError(f"Info vazia para '{ticker_norm}'")
 
        quote_type = info.get("quoteType", "").upper()
        tipo_mapeado = {"EQUITY": "acao", "ETF": "fii", "MUTUALFUND": "fii"}.get(
            quote_type, quote_type.lower())
 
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
        print(f"[yfinance] Erro ao buscar info de '{ticker_norm}': {type(e).__name__}: {e}")
 
    return None
 
 
def buscar_ativos_por_nome(query: str, filtro: str = "todos") -> list[dict]:
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={query}"
    response = None
    try:
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
        response.raise_for_status()
        data = response.json()
 
        if not isinstance(data, dict) or "quotes" not in data:
            raise ValueError(f"Formato inesperado: {list(data.keys())}")
 
        resultados = []
        for quote in data.get("quotes", []):
            if quote.get("quoteType") not in ["EQUITY", "ETF", "MUTUALFUND",
                                               "INDEX", "CURRENCY", "CRYPTOCURRENCY"]:
                continue
            symbol    = quote.get("symbol", "")
            exch_disp = quote.get("exchDisp", "")
 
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
                "typeDisp":  quote.get("typeDisp", "Ativo"),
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
        print(f"[yfinance] HTTP {status} na busca por '{query}': {e}")
    except requests.exceptions.JSONDecodeError:
        print(f"[yfinance] JSON inválido na busca por '{query}'.")
    except ValueError as e:
        print(f"[yfinance] Formato inesperado na busca por '{query}': {e}")
    except Exception as e:
        print(f"[yfinance] Erro inesperado na busca por '{query}': {type(e).__name__}: {e}")
    finally:
        if response is not None:
            response.close()
 
    return []
 