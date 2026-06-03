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
    # Parsing da data
    data_str = registro.get("data", "")
    try:
        data = datetime.strptime(data_str, "%d/%m/%Y")
    except ValueError:
        data = None
 
    # Parsing do valor — trata vírgula como separador decimal (pt-BR)
    valor_str = registro.get("valor", "0").replace(",", ".")
    try:
        valor = float(valor_str)
    except ValueError:
        valor = 0.0
 
    return data, valor
 
 
def _buscar_serie(serie: int, fallback: float) -> tuple[Optional[datetime], float]:
    """Busca o valor mais recente de uma série do SGS/BCB.
 
    Args:
        serie:    número da série no SGS.
        fallback: valor percentual retornado em caso de falha.
 
    Returns:
        Tupla (data_referencia, valor_percentual).
        Em caso de falha, retorna (None, fallback).
    """
    try:
        url = _BASE_URL.format(serie=serie)
        response = requests.get(url, timeout=_TIMEOUT)
        response.raise_for_status()
        dados = response.json()
 
        if not dados or not isinstance(dados, list):
            raise ValueError("Resposta vazia ou formato inesperado")
 
        return _parsear_registro(dados[0])
 
    except Exception as e:
        print(f"[taxa_service] Erro ao buscar série {serie}: {e}")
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
 
    Examples:
        >>> obter_taxa_selic_cdi()
        0.1075
    """
    _, taxa_pct = _buscar_serie(serie=432, fallback=10.0)
    return taxa_pct / 100.0
 
 
def obter_cdi() -> float:
    """Retorna o CDI anual em decimal (ex: 0.1065 = 10.65% a.a.).
 
    Série SGS 12 — CDI overnight acumulado.
    A API já retorna em % a.a. — apenas divide por 100.
    (Não aplica conversão mensal→anual: seria incorreto para essa série.)
 
    Returns:
        CDI anual em decimal, ou 0.10 em caso de falha.
 
    Examples:
        >>> obter_cdi()
        0.1065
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
 
    Examples:
        >>> obter_ipca()   # mês com 0.38% → ~4.66% a.a.
        0.0466
        >>> obter_ipca()   # deflação: -0.14% a.m. → -1.66% a.a.
        -0.0166
    """
    _, taxa_mensal_pct = _buscar_serie(serie=433, fallback=0.375)
    taxa_mensal = taxa_mensal_pct / 100.0
    taxa_anual = (1 + taxa_mensal) ** 12 - 1
    return taxa_anual
 
 
def obter_taxas() -> dict:
    """Retorna Selic, CDI e IPCA com data de referência.
 
    Útil para o Streamlit exibir as taxas no dashboard e para
    os cofrinhos calcularem rendimento real (acima da inflação).
 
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
 