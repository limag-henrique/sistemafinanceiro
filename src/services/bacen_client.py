"""@file src/services/bacen_client.py
Consulta de rendimento e taxas de renda fixa através do Banco Central.
"""

"""
src/services/bacen_client.py
 
Cliente BCB para cálculos de renda fixa e exibição no Streamlit.
Usa @st.cache_data para cache em memória (evita chamadas repetidas na sessão).
 
Diferença do taxa_service.py:
    - Este módulo serve a UI (Streamlit) e cálculos de RendaFixa
    - taxa_service.py serve o Markowitz e cofrinhos, com cache offline em disco
"""
 
import socket
import time
 
import requests
import streamlit as st
from datetime import datetime, date
from typing import Optional
 
from src.services.cache_service import salvar_valor, obter_valor, obter_entrada_completa
 
_TIMEOUT     = 5
_MAX_RETRIES = 3
_RETRY_DELAY = 2.0
 
 
def _get_com_retry(url: str) -> Optional[requests.Response]:
    """Executa GET com retry, rate limit e detecção de DNS.
 
    Returns:
        Response com status 200, ou None em caso de falha definitiva.
    """
    delay    = _RETRY_DELAY
    response = None
 
    for tentativa in range(1, _MAX_RETRIES + 1):
        try:
            response = requests.get(url, timeout=_TIMEOUT)
 
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", delay))
                print(f"[bacen_client] Rate limit. Aguardando {retry_after}s "
                      f"(tentativa {tentativa}/{_MAX_RETRIES}).")
                time.sleep(retry_after)
                delay *= 2
                continue
 
            response.raise_for_status()
            return response
 
        except requests.exceptions.Timeout:
            print(f"[bacen_client] Timeout (tentativa {tentativa}/{_MAX_RETRIES}).")
 
        except requests.exceptions.ConnectionError as e:
            msg = str(e).lower()
            if isinstance(e.args[0], socket.gaierror) or "gaierror" in msg:
                print("[bacen_client] Falha de DNS — host não resolvido.")
                return None  # DNS falhou: retry não vai ajudar
            print(f"[bacen_client] Sem conexão (tentativa {tentativa}/{_MAX_RETRIES}).")
 
        except requests.exceptions.HTTPError as e:
            print(f"[bacen_client] HTTP {response.status_code if response else '?'}: {e}.")
            return None  # 4xx fixo: retry não vai ajudar
 
        except requests.exceptions.JSONDecodeError:
            print("[bacen_client] Resposta não é JSON válido.")
            return None
 
        except (ValueError, KeyError, TypeError, OSError) as e:
            import traceback
            print(f"[bacen_client] Erro inesperado: {type(e).__name__}: {e}.")
            traceback.print_exc()
            return None
 
        finally:
            # Fecha a conexão antes de tentar novamente
            if response is not None and tentativa < _MAX_RETRIES:
                response.close()
                response = None
 
        if tentativa < _MAX_RETRIES:
            time.sleep(delay)
            delay *= 2
 
    return None
 
 
@st.cache_data(ttl=3600)
def buscar_taxa_cdi() -> float:
    """@brief Busca a taxa CDI/Selic anualizada atualizada do Banco Central.

    @return Taxa CDI anual em decimal.
    """
    """Busca a taxa CDI/Selic anualizada atualizada do Banco Central (em decimal).
 
    Série 4389 — Taxa Selic anualizada base 252 (proxy do CDI).
    Cache Streamlit: 1 hora (ttl=3600).
    Fallback: cache em disco → 10.5% hardcoded.
 
    Returns:
        Taxa CDI anual em decimal (ex: 0.1075).
    """
    chave = "bacen_4389"
    url   = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.4389/dados/ultimos/1?formato=json"
 
    response = _get_com_retry(url)
    if response is not None:
        try:
            dados = response.json()
            if dados and len(dados) > 0:
                taxa = float(dados[0]["valor"]) / 100.0
                salvar_valor(chave, taxa)
                return taxa
        except (ValueError, KeyError, TypeError) as e:
            import traceback
            print(f"[bacen_client] Erro ao parsear CDI: {e}")
            traceback.print_exc()
        finally:
            response.close()
 
    # Fallback: cache em disco
    valor_cache = obter_valor(chave)
    if valor_cache is not None:
        entrada = obter_entrada_completa(chave)
        atualizado = entrada.get('atualizado_em') if entrada else 'desconhecido'
        print(f"[bacen_client] Cache CDI: {valor_cache} (salvo em {atualizado})")
        return float(valor_cache)
 
    return 0.105  # fallback hardcoded
 
 
@st.cache_data(ttl=86400)
def buscar_taxa_ipca() -> float:
    """@brief Busca o IPCA acumulado dos últimos 12 meses.

    @return IPCA acumulado em decimal.
    """
    """Busca o IPCA acumulado dos últimos 12 meses (em decimal).
 
    Série 433 — IPCA variação mensal. Acumula 12 meses com juros compostos.
    Cache Streamlit: 24 horas (ttl=86400).
    Fallback: cache em disco → 4.5% hardcoded.
 
    Returns:
        IPCA acumulado 12 meses em decimal (ex: 0.0466).
    """
    chave = "bacen_ipca_12m"
    url   = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados/ultimos/12?formato=json"
 
    response = _get_com_retry(url)
    if response is not None:
        try:
            dados = response.json()
            if dados and len(dados) > 0:
                acumulado = 1.0
                for item in dados:
                    acumulado *= (1 + float(item["valor"]) / 100.0)
                taxa = acumulado - 1.0
                salvar_valor(chave, taxa)
                return taxa
        except (ValueError, KeyError, TypeError) as e:
            import traceback
            print(f"[bacen_client] Erro ao parsear IPCA: {e}")
            traceback.print_exc()
        finally:
            response.close()
 
    # Fallback: cache em disco
    valor_cache = obter_valor(chave)
    if valor_cache is not None:
        entrada = obter_entrada_completa(chave)
        atualizado = entrada.get('atualizado_em') if entrada else 'desconhecido'
        print(f"[bacen_client] Cache IPCA: {valor_cache} (salvo em {atualizado})")
        return float(valor_cache)
 
    return 0.045  # fallback hardcoded
 
 
def calcular_rendimento_renda_fixa(
    data_compra_str: str,
    taxa_anual: float,
    valor_investido: float,
    percentual_cdi: float = 0.0,
) -> float:
    """@brief Calcula o valor atual aproximado de um investimento de renda fixa.

    @param data_compra_str Data da compra no formato DD/MM/YYYY ou YYYY-MM-DD.
    @param taxa_anual Taxa anual em decimal.
    @param valor_investido Valor inicial investido em reais.
    @param percentual_cdi Percentual do CDI aplicado ao investimento.
    @return Valor atual estimado em reais.
    """
    """Calcula o valor atual aproximado de um investimento de renda fixa.
 
    Args:
        data_compra_str: data no formato 'DD/MM/YYYY' ou 'YYYY-MM-DD'.
        taxa_anual:      taxa em decimal (ex: 0.10 para 10%). Ignorado se percentual_cdi > 0.
        valor_investido: valor inicial em reais.
        percentual_cdi:  % do CDI do ativo (ex: 110.0 para 110% do CDI).
 
    Returns:
        Valor atual estimado em reais, ou 0.0 se valor_investido <= 0.
    """
    if valor_investido <= 0:
        return 0.0
 
    try:
        fmt = "%Y-%m-%d" if "-" in data_compra_str else "%d/%m/%Y"
        dt_compra = datetime.strptime(data_compra_str, fmt).date()
    except (ValueError, TypeError):
        print(f"[bacen_client] Data inválida '{data_compra_str}'. Usando hoje.")
        dt_compra = date.today()
 
    dias_corridos = (date.today() - dt_compra).days
    if dias_corridos <= 0:
        return valor_investido
 
    anos_passados = dias_corridos / 365.25
 
    if percentual_cdi > 0:
        cdi_atual    = buscar_taxa_cdi()
        taxa_efetiva = cdi_atual * (percentual_cdi / 100.0)
    else:
        taxa_efetiva = taxa_anual
 
    return valor_investido * ((1 + taxa_efetiva) ** anos_passados)
 