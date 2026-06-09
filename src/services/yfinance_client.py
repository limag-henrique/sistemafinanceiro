"""
src/services/yfinance_client.py
 
Módulo de acesso ao Yahoo Finance com defesa de rede completa:
    - Retry automático com backoff exponencial (até 3 tentativas)
    - Rate limit (HTTP 429 / "Too Many Requests") identificado e aguardado
    - Falha de DNS identificada separadamente
    - Fallback: cache local → None
"""
 
try:
    import yfinance as yf
except ModuleNotFoundError:
    yf = None
 
import socket
import time
import pandas as pd
import requests
from typing import Optional
 
from src.services.cache_service import salvar_valor, obter_valor, obter_entrada_completa
 
_MAX_RETRIES = 3
_RETRY_DELAY = 2.0  # segundos (dobra a cada tentativa)
 
 
def _normalizar_ticker(ticker: str) -> str:
    if '%' in ticker or '(' in ticker or ' ' in ticker:
        return 'INVALIDO_NAO_BUSCAR'
    ticker = ticker.upper().strip()
    import re
    if "." not in ticker and "-" not in ticker:
        match = re.match(r"^([A-Z]{4}[0-9]{1,2})F$", ticker)
        if match:
            ticker = match.group(1)
            
    if "." in ticker or "-" in ticker:
        return ticker
    if len(ticker) >= 4 and ticker[-1].isdigit():
        return f"{ticker}.SA"
    return ticker


def normalizar_ticker_cotacao(ticker: str) -> str:
    """Retorna o ticker no mesmo formato usado como chave de cotacao/cache."""
    return _normalizar_ticker(ticker)
 
 
def _limpar_indice(df: pd.DataFrame) -> pd.DataFrame:
    if hasattr(df.index, "tz") and df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    df.index.name = "data"
    return df
 
 
def _yfinance_disponivel() -> bool:
    if yf is None:
        print("[yfinance] Biblioteca não instalada.")
        return False
    return True
 
 
def _e_rate_limit(e: Exception) -> bool:
    msg = str(e).lower()
    return "429" in msg or "rate limit" in msg or "too many requests" in msg
 
 
def _e_falha_dns(e: Exception) -> bool:
    msg = str(e).lower()
    return (isinstance(e, socket.gaierror)
            or "gaierror" in msg
            or "name or service not known" in msg
            or "nodename nor servname" in msg)
 
 
# ---------------------------------------------------------------------------
# Funções principais
# ---------------------------------------------------------------------------
 
def buscar_preco_atual(ticker: str) -> Optional[float]:
    """@brief Retorna o preço mais recente de um ativo.

    @param ticker Ticker do ativo a consultar.
    @return Preço atual em ponto flutuante, ou None quando indisponível.
    """
    """Retorna preço mais recente. Retry em rate limit. Fallback: cache → None."""
    if not _yfinance_disponivel():
        return None
 
    ticker_norm = _normalizar_ticker(ticker)
    if ticker_norm == 'INVALIDO_NAO_BUSCAR':
        return None
    chave       = f"yfinance_preco_{ticker_norm}"
    delay       = _RETRY_DELAY
 
    for tentativa in range(1, _MAX_RETRIES + 1):
        try:
            preco = yf.Ticker(ticker_norm).fast_info.last_price
            if preco is None:
                raise ValueError(f"Preço None para '{ticker_norm}'")
            preco = float(preco)
            salvar_valor(chave, preco)
            return preco
 
        except ValueError as e:
            print(f"[yfinance] Dado inválido '{ticker_norm}': {e}")
            break
 
        except (ValueError, KeyError, TypeError, IOError, RuntimeError) as e:
            if _e_rate_limit(e):
                print(f"[yfinance] Rate limit '{ticker_norm}'. Aguardando {delay}s "
                      f"(tentativa {tentativa}/{_MAX_RETRIES}).")
                time.sleep(delay)
                delay *= 2
                continue
            if _e_falha_dns(e):
                print(f"[yfinance] Falha de DNS para '{ticker_norm}'.")
                break
            print(f"[yfinance] Erro '{ticker_norm}' (tentativa {tentativa}/{_MAX_RETRIES}): "
                  f"{type(e).__name__}: {e}")
 
        if tentativa < _MAX_RETRIES:
            time.sleep(delay)
            delay *= 2
 
    valor_cache = obter_valor(chave)
    if valor_cache is not None:
        entrada = obter_entrada_completa(chave)
        atualizado = entrada.get('atualizado_em') if entrada else 'desconhecido'
        print(f"[yfinance] Cache '{ticker_norm}': {valor_cache} "
              f"(salvo em {atualizado})")
        return float(valor_cache)
    return None
 
 
def buscar_ohlc(
    ticker: str,
    inicio: Optional[str] = None,
    fim: Optional[str] = None,
    periodo: Optional[str] = "1y",
    intervalo: str = "1d",
) -> Optional[pd.DataFrame]:
    """@brief Retorna o histórico OHLCV de um ativo.

    @param ticker Ticker do ativo.
    @param inicio Data inicial opcional.
    @param fim Data final opcional.
    @param periodo Período de histórico quando não houver datas explícitas.
    @param intervalo Intervalo de candlestick.
    @return DataFrame com colunas OHLCV, ou None quando indisponível.
    """
    """Retorna histórico OHLCV. Retry em rate limit. Sem cache (dados grandes)."""
    if not _yfinance_disponivel():
        return None
 
    ticker_norm = _normalizar_ticker(ticker)
    if ticker_norm == 'INVALIDO_NAO_BUSCAR':
        return None
    delay       = _RETRY_DELAY
 
    for tentativa in range(1, _MAX_RETRIES + 1):
        try:
            ativo = yf.Ticker(ticker_norm)
            hist  = (ativo.history(start=inicio, end=fim, interval=intervalo)
                     if inicio and fim
                     else ativo.history(period=periodo, interval=intervalo))
 
            if hist is None or hist.empty:
                raise ValueError(f"Histórico vazio para '{ticker_norm}'")
 
            ausentes = {"Open", "High", "Low", "Close", "Volume"} - set(hist.columns)
            if ausentes:
                raise ValueError(f"Colunas ausentes: {ausentes}")
 
            df = hist[["Open", "High", "Low", "Close", "Volume"]].copy()
            df = df.astype({c: "float64" for c in df.columns})
            return _limpar_indice(df)
 
        except ValueError as e:
            print(f"[yfinance] Dado inválido OHLC '{ticker_norm}': {e}")
            break
 
        except (ValueError, KeyError, TypeError, IOError, RuntimeError) as e:
            if _e_rate_limit(e):
                print(f"[yfinance] Rate limit OHLC '{ticker_norm}'. Aguardando {delay}s "
                      f"(tentativa {tentativa}/{_MAX_RETRIES}).")
                time.sleep(delay)
                delay *= 2
                continue
            if _e_falha_dns(e):
                print(f"[yfinance] Falha de DNS OHLC '{ticker_norm}'.")
                break
            print(f"[yfinance] Erro OHLC '{ticker_norm}' (tentativa {tentativa}/{_MAX_RETRIES}): "
                  f"{type(e).__name__}: {e}")
 
        if tentativa < _MAX_RETRIES:
            time.sleep(delay)
            delay *= 2
 
    return None
 
 
def buscar_historico_datas(ticker: str, inicio: str, fim: str) -> list[dict]:
    """@brief Retorna o histórico de fechamentos em formato de lista de dicionários.

    @param ticker Ticker do ativo.
    @param inicio Data inicial do intervalo.
    @param fim Data final do intervalo.
    @return Lista com datas e fechamento diário.
    """
    df = buscar_ohlc(ticker, inicio=inicio, fim=fim)
    if df is None:
        return []
    try:
        return [
            {"data": d.strftime("%Y-%m-%d"), "fechamento": round(float(c), 2)}
            for d, c in zip(df.index, df["Close"])
        ]
    except (ValueError, KeyError, TypeError) as e:
        import traceback
        print(f"[yfinance] Erro ao converter histórico: {e}")
        traceback.print_exc()
        return []
 
 
def buscar_fechamentos_multiplos(
    tickers: list[str],
    periodo: str = "1y",
    intervalo: str = "1d",
) -> Optional[pd.DataFrame]:
    """@brief Busca fechamentos de múltiplos tickers em lote.

    @param tickers Lista de tickers a consultar.
    @param periodo Período de histórico.
    @param intervalo Intervalo dos candles.
    @return DataFrame com os fechamentos, ou None quando indisponível.
    """
    if not _yfinance_disponivel() or not tickers:
        return None
 
    normalizados = [t for t in [_normalizar_ticker(tick) for tick in tickers] if t != 'INVALIDO_NAO_BUSCAR']
    if not normalizados:
        return None
    delay        = _RETRY_DELAY
 
    for tentativa in range(1, _MAX_RETRIES + 1):
        try:
            dados = yf.download(tickers=normalizados, period=periodo,
                                interval=intervalo, auto_adjust=True, progress=False)
            if dados is None or dados.empty:
                raise ValueError("Download vazio")
 
            fechamentos = (dados["Close"] if isinstance(dados.columns, pd.MultiIndex)
                           else dados[["Close"]].rename(columns={"Close": normalizados[0]}))
            return _limpar_indice(fechamentos.astype("float64"))
 
        except ValueError as e:
            print(f"[yfinance] Dado inválido lote: {e}")
            break
 
        except (ValueError, KeyError, TypeError, IOError, RuntimeError) as e:
            if _e_rate_limit(e):
                print(f"[yfinance] Rate limit lote. Aguardando {delay}s "
                      f"(tentativa {tentativa}/{_MAX_RETRIES}).")
                time.sleep(delay)
                delay *= 2
                continue
            if _e_falha_dns(e):
                print(f"[yfinance] Falha de DNS no download em lote.")
                break
            print(f"[yfinance] Erro lote (tentativa {tentativa}/{_MAX_RETRIES}): "
                  f"{type(e).__name__}: {e}")
 
        if tentativa < _MAX_RETRIES:
            time.sleep(delay)
            delay *= 2
 
    return None
 
 
def buscar_precos_multiplos(tickers: list[str]) -> dict[str, Optional[float]]:
    """@brief Retorna preços atuais para múltiplos tickers.

    @param tickers Lista de tickers a consultar.
    @return Dicionário com os preços encontrados.
    """
    df = buscar_fechamentos_multiplos(tickers, periodo="2d")
    if df is None:
        return {_normalizar_ticker(t): buscar_preco_atual(t) for t in tickers}
 
    resultado: dict[str, Optional[float]] = {}
    ultima_linha = df.iloc[-1]
    for ticker in tickers:
        ticker_norm = _normalizar_ticker(ticker)
        if ticker_norm == 'INVALIDO_NAO_BUSCAR':
            continue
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
    """@brief Busca metadados resumidos de um ativo.

    @param ticker Ticker do ativo.
    @return Dicionário com nome, tipo, setor, moeda e preço atual, ou None.
    """
    if not _yfinance_disponivel():
        return None
 
    ticker_norm = _normalizar_ticker(ticker)
    if ticker_norm == 'INVALIDO_NAO_BUSCAR':
        return None
    delay       = _RETRY_DELAY
 
    for tentativa in range(1, _MAX_RETRIES + 1):
        try:
            info = yf.Ticker(ticker_norm).info
            if not info or not isinstance(info, dict):
                raise ValueError(f"Info vazia para '{ticker_norm}'")
 
            quote_type   = info.get("quoteType", "").upper()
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
            print(f"[yfinance] Info inválida '{ticker_norm}': {e}")
            break
 
        except (ValueError, KeyError, TypeError, IOError, RuntimeError) as e:
            if _e_rate_limit(e):
                print(f"[yfinance] Rate limit info '{ticker_norm}'. Aguardando {delay}s.")
                time.sleep(delay)
                delay *= 2
                continue
            if _e_falha_dns(e):
                print(f"[yfinance] Falha de DNS info '{ticker_norm}'.")
                break
            print(f"[yfinance] Erro info '{ticker_norm}': {type(e).__name__}: {e}")
            break
 
        if tentativa < _MAX_RETRIES:
            time.sleep(delay)
            delay *= 2
 
    return None
 
 
def buscar_ativos_por_nome(query: str, filtro: str = "todos") -> list[dict]:
    """@brief Busca ativos por nome ou símbolo no serviço Yahoo Finance.

    @param query Termo de busca.
    @param filtro Filtro de categoria de ativos.
    @return Lista de resultados encontrados.
    """
    url      = f"https://query2.finance.yahoo.com/v1/finance/search?q={query}"
    headers  = {"User-Agent": "Mozilla/5.0"}
    delay    = _RETRY_DELAY
    response = None
 
    for tentativa in range(1, _MAX_RETRIES + 1):
        try:
            response = requests.get(url, headers=headers, timeout=5)
 
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", delay))
                print(f"[yfinance] Rate limit busca '{query}'. Aguardando {retry_after}s "
                      f"(tentativa {tentativa}/{_MAX_RETRIES}).")
                time.sleep(retry_after)
                delay *= 2
                continue
 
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
 
                if filtro == "real"   and categoria not in ("B3", "Criptomoeda"):
                    continue
                if filtro == "dolar"  and categoria not in ("Internacional", "Criptomoeda"):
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
            print(f"[yfinance] Timeout busca '{query}' (tentativa {tentativa}/{_MAX_RETRIES}).")
        except requests.exceptions.ConnectionError as e:
            if _e_falha_dns(e):
                print(f"[yfinance] Falha de DNS busca '{query}'.")
                break
            print(f"[yfinance] Sem conexão busca '{query}'.")
        except requests.exceptions.HTTPError as e:
            status = response.status_code if response is not None else "?"
            print(f"[yfinance] HTTP {status} busca '{query}': {e}.")
            break
        except requests.exceptions.JSONDecodeError:
            print(f"[yfinance] JSON inválido busca '{query}'.")
            break
        except ValueError as e:
            print(f"[yfinance] Formato inesperado busca '{query}': {e}.")
            break
        except (KeyError, TypeError) as e:
            import traceback
            print(f"[yfinance] Erro inesperado busca '{query}': {type(e).__name__}: {e}.")
            traceback.print_exc()
            break
        finally:
            if response is not None:
                response.close()
                response = None
 
        if tentativa < _MAX_RETRIES:
            time.sleep(delay)
            delay *= 2
 
    return []
 
 
if __name__ == "__main__":
    print("=== buscar_preco_atual ===")
    for t in ["PETR4", "HGLG11", "AAPL", "INVALIDO999"]:
        print(f"  {t:15} -> {buscar_preco_atual(t)}")
 
