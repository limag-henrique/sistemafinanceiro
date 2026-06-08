"""@file src/services/kraken_client.py
Cliente para consulta de preços de criptomoedas via Kraken.
"""

"""
src/services/kraken_client.py
"""
import asyncio
import json
import websockets

async def _fetch_kraken_prices_ws(tickers: list[str]) -> dict[str, float]:
    """Conecta no WS v2 da Kraken, inscreve e pega o primeiro preço."""
    if not tickers:
        return {}
        
    url = "wss://ws.kraken.com/v2"
    resultados: dict[str, float] = {}
    
    # Formata os tickers para o padrão Kraken (adicionando /USD se não tiver)
    simbolos_kraken = []
    mapa_simbolos = {}
    
    for t in tickers:
        # Substitui - por / para adequar ao padrão da Kraken (ex: BTC-USD -> BTC/USD)
        simbolo = t.upper().replace("-", "/")
        if "/" not in simbolo:
            simbolo = f"{simbolo}/USD"
        simbolos_kraken.append(simbolo)
        mapa_simbolos[simbolo] = t # para mapear de volta ao original
        
    try:
        async with websockets.connect(url) as ws:
            # Enviar request de subscription
            req = {
                "method": "subscribe",
                "params": {
                    "channel": "ticker",
                    "symbol": simbolos_kraken
                }
            }
            await ws.send(json.dumps(req))
            
            # Aguardar respostas
            # Vamos esperar receber dados para todos os tickers solicitados ou um timeout.
            # Timeout curto para não travar o Streamlit (ex: 3 segundos).
            async def get_messages():
                while len(resultados) < len(tickers):
                    msg = await ws.recv()
                    dados = json.loads(msg)
                    
                    if dados.get("channel") == "ticker" and "data" in dados:
                        for item in dados["data"]:
                            symbol = item.get("symbol")
                            last = item.get("last")
                            if symbol and last is not None:
                                ticker_original = mapa_simbolos.get(symbol, symbol)
                                resultados[ticker_original] = float(last)
            
            try:
                await asyncio.wait_for(get_messages(), timeout=3.0)
            except asyncio.TimeoutError:
                pass # Pega o que conseguiu e segue
                
            # Tenta desinscrever e fechar educadamente
            try:
                unsub_req = {
                    "method": "unsubscribe",
                    "params": {
                        "channel": "ticker",
                        "symbol": simbolos_kraken
                    }
                }
                await ws.send(json.dumps(unsub_req))
            except Exception:
                pass
            
    except (websockets.exceptions.WebSocketException, OSError, ValueError, KeyError, TypeError) as e:
        print(f"[kraken_client] Erro no WebSocket: {e}")
        
    return resultados

def buscar_precos_kraken(tickers: list[str]) -> dict[str, float]:
    """
    Função síncrona wrapper para chamar o WS de dentro do Streamlit.
    Retorna dicionário {ticker_original: preco}.
    """
    if not tickers:
        return {}
        
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
    if loop.is_running():
        # Estamos dentro de uma thread que já tem um event loop rodando
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(asyncio.run, _fetch_kraken_prices_ws(tickers))
            return future.result()
    else:
        return loop.run_until_complete(_fetch_kraken_prices_ws(tickers))
