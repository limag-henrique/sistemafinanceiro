"""
src/services/taxa_service.py  (com cache offline)
 
Diferença em relação à versão anterior:
    - _buscar_serie() salva no cache toda vez que a API responde com sucesso
    - Em caso de falha, tenta o cache antes de usar o fallback hardcoded
    - obter_taxas() indica se o dado veio da API ou do cache
"""
 
import requests
from datetime import datetime
from typing import Optional
 
from src.services.cache_service import salvar_valor, obter_valor, obter_entrada_completa
 
_BASE_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados/ultimos/1?formato=json"
_TIMEOUT = 5
 
_CHAVE_CACHE = {
    432: "bcb_432",  # Selic
    12:  "bcb_12",   # CDI
    433: "bcb_433",  # IPCA
}
 
 
# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------
 
def _parsear_registro(registro: dict) -> tuple[Optional[datetime], float]:
    data_str = registro.get("data", "")
    try:
        data = datetime.strptime(data_str, "%d/%m/%Y")
    except (ValueError, TypeError):
        print(f"[taxa_service] Data inválida recebida: '{data_str}'")
        data = None
 
    valor_str = str(registro.get("valor", "0")).replace(",", ".")
    try:
        valor = float(valor_str)
        if not (-100.0 <= valor <= 1000.0):
            raise ValueError(f"Valor fora do intervalo esperado: {valor}")
    except (ValueError, TypeError) as e:
        print(f"[taxa_service] Valor inválido '{valor_str}': {e}")
        valor = 0.0
 
    return data, valor
 
 
# ---------------------------------------------------------------------------
# Busca com cache
# ---------------------------------------------------------------------------
 
def _buscar_serie(serie: int, fallback: float) -> tuple[Optional[datetime], float, bool]:
    """Busca série do BCB com fallback em cache local.
 
    Returns:
        Tupla (data_referencia, valor_percentual, veio_do_cache).
        veio_do_cache=True indica que o dado é do cache, não da API ao vivo.
    """
    url = _BASE_URL.format(serie=serie)
    chave = _CHAVE_CACHE.get(serie, f"bcb_{serie}")
    response = None
    try:
        response = requests.get(url, timeout=_TIMEOUT)
        response.raise_for_status()
 
        dados = response.json()
        if not isinstance(dados, list) or len(dados) == 0:
            raise ValueError(f"Formato inesperado na série {serie}: {dados}")
 
        data, valor = _parsear_registro(dados[0])
 
        # Salva no cache após sucesso
        data_ref_str = data.strftime("%d/%m/%Y") if data else None
        salvar_valor(chave, valor, data_referencia=data_ref_str)
 
        return data, valor, False  # False = veio da API ao vivo
 
    except requests.exceptions.Timeout:
        print(f"[taxa_service] Timeout na série {serie}.")
    except requests.exceptions.ConnectionError:
        print(f"[taxa_service] Sem conexão na série {serie}.")
    except requests.exceptions.HTTPError as e:
        status = response.status_code if response is not None else "?"
        print(f"[taxa_service] HTTP {status} na série {serie}: {e}.")
    except requests.exceptions.JSONDecodeError:
        print(f"[taxa_service] JSON inválido na série {serie}.")
    except ValueError as e:
        print(f"[taxa_service] Dado inválido na série {serie}: {e}.")
    except Exception as e:
        print(f"[taxa_service] Erro inesperado na série {serie}: {type(e).__name__}: {e}.")
    finally:
        if response is not None:
            response.close()
 
    # Tenta cache antes do fallback hardcoded
    valor_cache = obter_valor(chave)
    if valor_cache is not None:
        entrada = obter_entrada_completa(chave)
        print(f"[taxa_service] Usando cache para série {serie}: {valor_cache} (salvo em {entrada.get('atualizado_em')})")
        return None, float(valor_cache), True  # True = veio do cache
 
    print(f"[taxa_service] Sem cache para série {serie}. Usando fallback hardcoded: {fallback}")
    return None, fallback, True
 
 
# ---------------------------------------------------------------------------
# Funções públicas
# ---------------------------------------------------------------------------
 
def obter_taxa_selic_cdi() -> float:
    """Retorna a Meta Selic anual em decimal. Fallback: cache → 0.10."""
    _, taxa_pct, _ = _buscar_serie(serie=432, fallback=10.0)
    return taxa_pct / 100.0
 
 
def obter_cdi() -> float:
    """Retorna o CDI anual em decimal. Fallback: cache → 0.10."""
    _, taxa_pct, _ = _buscar_serie(serie=12, fallback=10.0)
    return taxa_pct / 100.0
 
 
def obter_ipca() -> float:
    """Retorna o IPCA anualizado em decimal. Fallback: cache → 0.045."""
    _, taxa_mensal_pct, _ = _buscar_serie(serie=433, fallback=0.375)
    taxa_mensal = taxa_mensal_pct / 100.0
    return (1 + taxa_mensal) ** 12 - 1
 
 
def obter_taxas() -> dict:
    """Retorna Selic, CDI e IPCA com data de referência e flag de cache.
 
    Returns:
        {
            'selic': 0.1075,
            'cdi':   0.1065,
            'ipca':  0.0450,
            'datas': {'selic': datetime|None, 'cdi': datetime|None, 'ipca': datetime|None},
            'do_cache': {'selic': False, 'cdi': False, 'ipca': True},
        }
        do_cache=True significa que o valor veio do cache offline, não da API ao vivo.
    """
    data_selic, selic_pct,   cache_selic = _buscar_serie(serie=432, fallback=10.0)
    data_cdi,   cdi_pct,     cache_cdi   = _buscar_serie(serie=12,  fallback=10.0)
    data_ipca,  ipca_pct_am, cache_ipca  = _buscar_serie(serie=433, fallback=0.375)
 
    ipca_anual = (1 + ipca_pct_am / 100.0) ** 12 - 1
 
    return {
        "selic":    selic_pct / 100.0,
        "cdi":      cdi_pct   / 100.0,
        "ipca":     ipca_anual,
        "datas":    {"selic": data_selic, "cdi": data_cdi, "ipca": data_ipca},
        "do_cache": {"selic": cache_selic, "cdi": cache_cdi, "ipca": cache_ipca},
    }
 
 
# ---------------------------------------------------------------------------
# Teste rápido
# ---------------------------------------------------------------------------
 
if __name__ == "__main__":
    taxas = obter_taxas()
    for nome in ["selic", "cdi", "ipca"]:
        origem = "cache" if taxas["do_cache"][nome] else "API"
        print(f"{nome.upper():5}: {taxas[nome]:.2%}  [{origem}]  (ref: {taxas['datas'][nome]})")
 