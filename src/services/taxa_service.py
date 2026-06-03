"""
src/services/taxa_service.py
 
Cliente HTTP para o SGS (Sistema Gerenciador de Séries Temporais) do BCB.
Fornece Selic, CDI e IPCA atuais para uso no markowitz.py e cofrinhos.
 
Séries utilizadas:
    432  — Meta Selic      (% a.a.)  → já vem anual
    12   — CDI overnight   (% a.a.)  → já vem anual
    433  — IPCA acumulado  (% a.m.)  → convertido para a.a. via juros compostos
 
Formato da resposta BCB:
    [{"data": "DD/MM/AAAA", "valor": "10.50"}]
    - "data"  : string no formato DD/MM/AAAA
    - "valor" : string numérica em percentual (ex: "10.50" = 10,50%)
"""
 
import requests
from datetime import datetime
from typing import Optional
 
_BASE_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados/ultimos/1?formato=json"
_TIMEOUT = 5  # segundos
 
 
# ---------------------------------------------------------------------------
# Parsing e normalização
# ---------------------------------------------------------------------------
 
def _parsear_registro(registro: dict) -> tuple[Optional[datetime], float]:
    """Faz o parsing de um registro bruto da API do BCB.
 
    Normaliza:
        - "data"  → objeto datetime (DD/MM/AAAA → datetime)
        - "valor" → float (string percentual → número)
 
    Args:
        registro: dict com chaves "data" e "valor" vindos da API.
 
    Returns:
        Tupla (data, valor) onde data pode ser None se inválida.
 
    Examples:
        >>> _parsear_registro({"data": "02/06/2025", "valor": "10.50"})
        (datetime(2025, 6, 2), 10.50)
        >>> _parsear_registro({"data": "01/05/2025", "valor": "-0.14"})
        (datetime(2025, 5, 1), -0.14)
    """
    data_str = registro.get("data", "")
    try:
        data = datetime.strptime(data_str, "%d/%m/%Y")
    except (ValueError, TypeError):
        print(f"[taxa_service] Data inválida recebida: '{data_str}'")
        data = None
 
    valor_str = str(registro.get("valor", "0")).replace(",", ".")
    try:
        valor = float(valor_str)
        if not (-100.0 <= valor <= 1000.0):  # sanidade: taxa absurda indica dado corrompido
            raise ValueError(f"Valor fora do intervalo esperado: {valor}")
    except (ValueError, TypeError) as e:
        print(f"[taxa_service] Valor inválido recebido '{valor_str}': {e}")
        valor = 0.0
 
    return data, valor
 
 
def _buscar_serie(serie: int, fallback: float) -> tuple[Optional[datetime], float]:
    """Busca o valor mais recente de uma série do SGS/BCB.
 
    Trata separadamente cada tipo de falha possível:
        - Timeout          → rede lenta ou BCB indisponível
        - ConnectionError  → sem internet
        - HTTPError        → BCB retornou 4xx/5xx
        - JSONDecodeError  → resposta não é JSON válido
        - ValueError       → JSON veio mas no formato errado
 
    Args:
        serie:    número da série no SGS.
        fallback: valor percentual retornado em caso de qualquer falha.
 
    Returns:
        Tupla (data_referencia, valor_percentual).
        Em caso de falha, retorna (None, fallback).
    """
    url = _BASE_URL.format(serie=serie)
    response = None
    try:
        response = requests.get(url, timeout=_TIMEOUT)
        response.raise_for_status()
 
        dados = response.json()
 
        if not isinstance(dados, list) or len(dados) == 0:
            raise ValueError(f"Formato inesperado na série {serie}: {dados}")
 
        return _parsear_registro(dados[0])
 
    except requests.exceptions.Timeout:
        print(f"[taxa_service] Timeout ao buscar série {serie} (>{_TIMEOUT}s). Usando fallback.")
    except requests.exceptions.ConnectionError:
        print(f"[taxa_service] Sem conexão ao buscar série {serie}. Usando fallback.")
    except requests.exceptions.HTTPError as e:
        print(f"[taxa_service] Erro HTTP {response.status_code} na série {serie}: {e}. Usando fallback.")
    except requests.exceptions.JSONDecodeError:
        print(f"[taxa_service] Resposta não é JSON válido na série {serie}. Usando fallback.")
    except ValueError as e:
        print(f"[taxa_service] Dado inválido na série {serie}: {e}. Usando fallback.")
    except Exception as e:
        print(f"[taxa_service] Erro inesperado na série {serie}: {type(e).__name__}: {e}. Usando fallback.")
    finally:
        # Garante que a sessão de resposta seja fechada mesmo em caso de erro
        if response is not None:
            response.close()
 
    return None, fallback
 
 
# ---------------------------------------------------------------------------
# Funções públicas
# ---------------------------------------------------------------------------
 
def obter_taxa_selic_cdi() -> float:
    """Retorna a Meta Selic anual em decimal (ex: 0.1075 = 10.75% a.a.).
 
    Série SGS 432 — Meta para a taxa Selic.
    A API já retorna o valor em % a.a., só divide por 100.
    Usada como taxa livre de risco no markowitz.py.
 
    Returns:
        Taxa Selic anual em decimal, ou 0.10 em caso de falha.
    """
    _, taxa_pct = _buscar_serie(serie=432, fallback=10.0)
    return taxa_pct / 100.0
 
 
def obter_cdi() -> float:
    """Retorna o CDI anual em decimal (ex: 0.1065 = 10.65% a.a.).
 
    Série SGS 12 — CDI overnight acumulado.
    A API já retorna em % a.a. — apenas divide por 100.
 
    Returns:
        CDI anual em decimal, ou 0.10 em caso de falha.
    """
    _, taxa_pct = _buscar_serie(serie=12, fallback=10.0)
    return taxa_pct / 100.0
 
 
def obter_ipca() -> float:
    """Retorna o IPCA anualizado em decimal (ex: 0.0450 = 4.50% a.a.).
 
    Série SGS 433 — IPCA variação mensal (% a.m.).
    Conversão mensal → anual: (1 + taxa_mensal)^12 - 1
    Trata corretamente deflação (valores negativos).
 
    Returns:
        IPCA anual em decimal, ou 0.045 em caso de falha.
    """
    _, taxa_mensal_pct = _buscar_serie(serie=433, fallback=0.375)
    taxa_mensal = taxa_mensal_pct / 100.0
    taxa_anual = (1 + taxa_mensal) ** 12 - 1
    return taxa_anual
 
 
def obter_taxas() -> dict:
    """Retorna Selic, CDI e IPCA com data de referência.
 
    Returns:
        Dict com taxas anuais em decimal e datas de referência:
        {
            'selic': 0.1075,
            'cdi':   0.1065,
            'ipca':  0.0450,
            'datas': {
                'selic': datetime(2025, 6, 2),
                'cdi':   datetime(2025, 6, 2),
                'ipca':  datetime(2025, 5, 1),
            }
        }
    """
    data_selic, selic_pct   = _buscar_serie(serie=432, fallback=10.0)
    data_cdi,   cdi_pct     = _buscar_serie(serie=12,  fallback=10.0)
    data_ipca,  ipca_pct_am = _buscar_serie(serie=433, fallback=0.375)
 
    ipca_anual = (1 + ipca_pct_am / 100.0) ** 12 - 1
 
    return {
        "selic": selic_pct / 100.0,
        "cdi":   cdi_pct   / 100.0,
        "ipca":  ipca_anual,
        "datas": {
            "selic": data_selic,
            "cdi":   data_cdi,
            "ipca":  data_ipca,
        },
    }
 
 
# ---------------------------------------------------------------------------
# Teste rápido — python src/services/taxa_service.py
# ---------------------------------------------------------------------------
 
if __name__ == "__main__":
    taxas = obter_taxas()
    print(f"Selic : {taxas['selic']:.2%}  (ref: {taxas['datas']['selic']})")
    print(f"CDI   : {taxas['cdi']:.2%}  (ref: {taxas['datas']['cdi']})")
    print(f"IPCA  : {taxas['ipca']:.2%}  (ref: {taxas['datas']['ipca']})")
 