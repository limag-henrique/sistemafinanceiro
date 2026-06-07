"""
src/services/cache_service.py
 
Cache local em JSON para o último valor conhecido de cada endpoint de API.
Usado como fallback offline por yfinance_client.py e taxa_service.py.
 
Estrutura do arquivo de cache (src/data/cache_api.json):
{
    "bcb_selic": {
        "valor": 10.75,
        "data_referencia": "02/06/2025",
        "atualizado_em": "2025-06-02T14:30:00"
    },
    "yfinance_preco_PETR4.SA": {
        "valor": 34.52,
        "atualizado_em": "2025-06-02T14:31:00"
    }
}
 
Cada chave identifica unicamente um endpoint + parâmetro.
Convenção de chaves:
    bcb_{serie}              — séries do BCB  (ex: bcb_432, bcb_12, bcb_433)
    yfinance_preco_{ticker}  — preço atual    (ex: yfinance_preco_PETR4.SA)
    yfinance_ohlc_{ticker}   — não cacheado   (DataFrames grandes → arquivos separados)
"""
 
import json
import os
from datetime import datetime
from typing import Any, Optional
 
_CAMINHO_CACHE = "src/data/cache_api.json"
 
 
# ---------------------------------------------------------------------------
# Leitura e escrita do arquivo
# ---------------------------------------------------------------------------
 
def _carregar_cache() -> dict:
    """Lê o arquivo de cache do disco.
 
    Returns:
        Dict com todo o cache, ou {} se o arquivo não existir ou estiver corrompido.
    """
    if not os.path.exists(_CAMINHO_CACHE):
        return {}
    try:
        with open(_CAMINHO_CACHE, "r", encoding="utf-8") as f:
            dados = json.load(f)
            if not isinstance(dados, dict):
                raise ValueError("Cache corrompido: não é um objeto JSON.")
            return dados
    except (json.JSONDecodeError, ValueError) as e:
        print(f"[cache] Arquivo de cache corrompido, ignorando: {e}")
        return {}
    except OSError as e:
        print(f"[cache] Erro ao ler cache: {e}")
        return {}
 
 
def _salvar_cache(cache: dict) -> None:
    """Salva o dict de cache no disco.
 
    Args:
        cache: dict completo a ser salvo.
    """
    try:
        os.makedirs(os.path.dirname(_CAMINHO_CACHE), exist_ok=True)
        with open(_CAMINHO_CACHE, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=4, ensure_ascii=False)
    except OSError as e:
        print(f"[cache] Erro ao salvar cache: {e}")
 
 
# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------
 
def salvar_valor(chave: str, valor: Any, data_referencia: Optional[str] = None) -> None:
    """@brief Salva o último valor conhecido de um endpoint no cache.

    @param chave Identificador único do endpoint.
    @param valor Valor a ser armazenado.
    @param data_referencia Data de referência opcional do valor.
    @return None.
    """
    """Salva o último valor conhecido de um endpoint no cache.
 
    Chamado sempre que uma requisição à API for bem-sucedida.
 
    Args:
        chave:           identificador único do endpoint (ex: 'bcb_432', 'yfinance_preco_PETR4.SA').
        valor:           valor a ser cacheado (float, int, str).
        data_referencia: data de referência do dado (ex: '02/06/2025'), opcional.
 
    Examples:
        >>> salvar_valor("bcb_432", 10.75, data_referencia="02/06/2025")
        >>> salvar_valor("yfinance_preco_PETR4.SA", 34.52)
    """
    cache = _carregar_cache()
    entrada = {
        "valor":        valor,
        "atualizado_em": datetime.now().isoformat(timespec="seconds"),
    }
    if data_referencia:
        entrada["data_referencia"] = data_referencia
    cache[chave] = entrada
    _salvar_cache(cache)
 
 
def obter_valor(chave: str) -> Optional[Any]:
    """@brief Retorna o último valor conhecido de um endpoint.

    @param chave Identificador único do endpoint.
    @return Valor cacheado, ou None se não existir.
    """
    """Retorna o último valor conhecido de um endpoint, ou None se não houver cache.
 
    Chamado quando a requisição à API falha, como fallback offline.
 
    Args:
        chave: identificador único do endpoint.
 
    Returns:
        Valor cacheado, ou None se a chave não existir no cache.
 
    Examples:
        >>> obter_valor("bcb_432")
        10.75
        >>> obter_valor("chave_inexistente")
        None
    """
    cache = _carregar_cache()
    entrada = cache.get(chave)
    if entrada is None:
        return None
    return entrada.get("valor")
 
 
def obter_entrada_completa(chave: str) -> Optional[dict]:
    """@brief Retorna a entrada completa do cache com metadados.

    @param chave Identificador único do endpoint.
    @return Dicionário com valor e metadados, ou None.
    """
    """Retorna a entrada completa do cache (valor + metadados).
 
    Útil para exibir no Streamlit quando os dados forem do cache:
    "Selic 10.75% — dado do cache (02/06/2025)"
 
    Args:
        chave: identificador único do endpoint.
 
    Returns:
        Dict com 'valor', 'atualizado_em' e opcionalmente 'data_referencia',
        ou None se a chave não existir.
 
    Examples:
        >>> obter_entrada_completa("bcb_432")
        {'valor': 10.75, 'atualizado_em': '2025-06-02T14:30:00', 'data_referencia': '02/06/2025'}
    """
    cache = _carregar_cache()
    return cache.get(chave)
 
 
def limpar_cache() -> None:
    """@brief Remove todo o cache local.

    @return None.
    """
    """Remove todo o cache. Útil para testes e reset manual.
 
    Examples:
        >>> limpar_cache()
    """
    _salvar_cache({})
    print("[cache] Cache limpo com sucesso.")
 
 
# ---------------------------------------------------------------------------
# Teste rápido — python src/services/cache_service.py
# ---------------------------------------------------------------------------
 
if __name__ == "__main__":
    print("=== Salvando valores ===")
    salvar_valor("bcb_432", 10.75, data_referencia="02/06/2025")
    salvar_valor("bcb_12",  10.65, data_referencia="02/06/2025")
    salvar_valor("bcb_433",  0.38, data_referencia="01/05/2025")
    salvar_valor("yfinance_preco_PETR4.SA", 34.52)
    salvar_valor("yfinance_preco_HGLG11.SA", 172.10)
 
    print("\n=== Lendo valores ===")
    for chave in ["bcb_432", "bcb_12", "bcb_433", "yfinance_preco_PETR4.SA", "chave_inexistente"]:
        print(f"  {chave:35} -> {obter_valor(chave)}")
 
    print("\n=== Entrada completa (bcb_432) ===")
    print(f"  {obter_entrada_completa('bcb_432')}")
 
    print("\n=== Conteúdo do arquivo gerado ===")
    with open(_CAMINHO_CACHE, "r") as f:
        print(f.read())
 