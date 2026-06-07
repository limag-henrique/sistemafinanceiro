"""
src/services/taxa_service.py
 
Cliente HTTP para o SGS/BCB com defesa de rede completa:
    - Timeout por requisição
    - Retry automático com backoff exponencial (até 3 tentativas)
    - Rate limit (HTTP 429) com respeito ao Retry-After
    - Falha de DNS identificada separadamente
    - Fallback: cache local → valor hardcoded
"""
 
import socket
import time
import requests
from datetime import datetime
from typing import Optional
 
from src.services.cache_service import salvar_valor, obter_valor, obter_entrada_completa
 
_BASE_URL   = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados/ultimos/1?formato=json"
_TIMEOUT    = 5
_MAX_RETRIES = 3
_RETRY_DELAY = 2.0  # segundos (dobra a cada tentativa)
 
_CHAVE_CACHE = {432: "bcb_432", 12: "bcb_12", 433: "bcb_433"}
 
 
def _parsear_registro(registro: dict) -> tuple[Optional[datetime], float]:
    data_str = registro.get("data", "")
    try:
        data = datetime.strptime(data_str, "%d/%m/%Y")
    except (ValueError, TypeError):
        print(f"[taxa_service] Data inválida: '{data_str}'")
        data = None
 
    valor_str = str(registro.get("valor", "0")).replace(",", ".")
    try:
        valor = float(valor_str)
        if not (-100.0 <= valor <= 1000.0):
            raise ValueError(f"Valor fora do intervalo: {valor}")
    except (ValueError, TypeError) as e:
        print(f"[taxa_service] Valor inválido '{valor_str}': {e}")
        valor = 0.0
 
    return data, valor
 
 
def _buscar_serie(serie: int, fallback: float) -> tuple[Optional[datetime], float, bool]:
    """Busca série do BCB com retry, rate limit e fallback em cache.
 
    Returns:
        (data_referencia, valor_percentual, veio_do_cache)
    """
    url   = _BASE_URL.format(serie=serie)
    chave = _CHAVE_CACHE.get(serie, f"bcb_{serie}")
    delay = _RETRY_DELAY
 
    for tentativa in range(1, _MAX_RETRIES + 1):
        response = None
        try:
            response = requests.get(url, timeout=_TIMEOUT)
 
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", delay))
                print(f"[taxa_service] Rate limit série {serie}. Aguardando {retry_after}s "
                      f"(tentativa {tentativa}/{_MAX_RETRIES}).")
                time.sleep(retry_after)
                delay *= 2
                continue
 
            response.raise_for_status()
            dados = response.json()
 
            if not isinstance(dados, list) or len(dados) == 0:
                raise ValueError(f"Formato inesperado: {dados}")
 
            data, valor = _parsear_registro(dados[0])
            salvar_valor(chave, valor, data_referencia=data.strftime("%d/%m/%Y") if data else None)
            return data, valor, False
 
        except requests.exceptions.Timeout:
            print(f"[taxa_service] Timeout série {serie} (tentativa {tentativa}/{_MAX_RETRIES}).")
 
        except requests.exceptions.ConnectionError as e:
            if isinstance(e.args[0], socket.gaierror) or "gaierror" in str(e).lower():
                print(f"[taxa_service] Falha de DNS série {serie} — host não resolvido.")
            else:
                print(f"[taxa_service] Sem conexão série {serie}.")
 
        except requests.exceptions.HTTPError as e:
            status = response.status_code if response is not None else "?"
            print(f"[taxa_service] HTTP {status} série {serie}: {e}.")
            break  # 4xx fixo — retry não vai ajudar
 
        except requests.exceptions.JSONDecodeError:
            print(f"[taxa_service] JSON inválido série {serie}.")
            break
 
        except ValueError as e:
            print(f"[taxa_service] Dado inválido série {serie}: {e}.")
            break
 
        except (ValueError, KeyError, TypeError, OSError) as e:
            print(f"[taxa_service] Erro inesperado série {serie}: {type(e).__name__}: {e}.")
            break
 
        finally:
            if response is not None:
                response.close()
 
        if tentativa < _MAX_RETRIES:
            time.sleep(delay)
            delay *= 2
 
    # Fallback 1: cache local
    valor_cache = obter_valor(chave)
    if valor_cache is not None:
        entrada = obter_entrada_completa(chave)
        atualizado = entrada.get('atualizado_em') if entrada else 'desconhecido'
        print(f"[taxa_service] Cache para série {serie}: {valor_cache} "
              f"(salvo em {atualizado})")
        return None, float(valor_cache), True
 
    # Fallback 2: valor hardcoded
    print(f"[taxa_service] Sem cache série {serie}. Fallback hardcoded: {fallback}")
    return None, fallback, True
 
 
def obter_taxa_selic_cdi() -> float:
    """@brief Retorna a taxa Selic/CDI em decimal.

    @return Taxa Selic/CDI anualizada em decimal.
    """
    _, taxa_pct, _ = _buscar_serie(serie=432, fallback=10.0)
    return taxa_pct / 100.0
 
 
def obter_cdi() -> float:
    """@brief Retorna a taxa CDI em decimal.

    @return Taxa CDI anualizada em decimal.
    """
    _, taxa_pct, _ = _buscar_serie(serie=12, fallback=10.0)
    return taxa_pct / 100.0
 
 
def obter_ipca() -> float:
    """@brief Retorna o IPCA acumulado em 12 meses em decimal.

    @return Taxa IPCA acumulada em decimal.
    """
    _, taxa_mensal_pct, _ = _buscar_serie(serie=433, fallback=0.375)
    return (1 + taxa_mensal_pct / 100.0) ** 12 - 1
 
 
def obter_taxas() -> dict:
    """@brief Retorna as principais taxas econômicas em formato consolidado.

    @return Dicionário com selic, cdi, ipca, datas e origem do cache.
    """
    data_selic, selic_pct,   cache_selic = _buscar_serie(432, 10.0)
    data_cdi,   cdi_pct,     cache_cdi   = _buscar_serie(12,  10.0)
    data_ipca,  ipca_pct_am, cache_ipca  = _buscar_serie(433, 0.375)
 
    return {
        "selic":    selic_pct / 100.0,
        "cdi":      cdi_pct   / 100.0,
        "ipca":     (1 + ipca_pct_am / 100.0) ** 12 - 1,
        "datas":    {"selic": data_selic, "cdi": data_cdi, "ipca": data_ipca},
        "do_cache": {"selic": cache_selic, "cdi": cache_cdi, "ipca": cache_ipca},
    }
 
 
if __name__ == "__main__":
    taxas = obter_taxas()
    for nome in ["selic", "cdi", "ipca"]:
        origem = "cache" if taxas["do_cache"][nome] else "API"
        print(f"{nome.upper():5}: {taxas[nome]:.2%}  [{origem}]  ref: {taxas['datas'][nome]}")
 