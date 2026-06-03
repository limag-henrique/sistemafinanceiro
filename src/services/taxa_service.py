"""
src/services/taxa_service.py
 
Cliente HTTP para o SGS (Sistema Gerenciador de Séries Temporais) do BCB.
Fornece Selic, CDI e IPCA atuais para uso no markowitz.py e cofrinhos.
 
Séries utilizadas:
    432  — Meta Selic (% a.a.)
    12   — CDI acumulado no mês (% a.m.) → convertido para a.a.
    433  — IPCA acumulado no mês (% a.m.) → convertido para a.a.
"""
 
import requests
 
_BASE_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados/ultimos/1?formato=json"
_TIMEOUT = 5  # segundos
 
 
def _buscar_serie(serie: int, fallback: float) -> float:
    """Busca o valor mais recente de uma série do SGS/BCB.
 
    Args:
        serie:    número da série no SGS.
        fallback: valor retornado em caso de falha.
 
    Returns:
        Valor mais recente da série como float, ou fallback.
    """
    try:
        url = _BASE_URL.format(serie=serie)
        response = requests.get(url, timeout=_TIMEOUT)
        response.raise_for_status()
        dados = response.json()
        if dados:
            return float(dados[0]["valor"])
        return fallback
    except Exception as e:
        print(f"[taxa_service] Erro ao buscar série {serie}: {e}")
        return fallback
 
 
def obter_taxa_selic_cdi() -> float:
    """Retorna a Meta Selic anual em decimal (ex: 0.1075 = 10.75% a.a.).
 
    Série SGS 432 — Meta para a taxa Selic.
    Usada como taxa livre de risco no markowitz.py.
 
    Returns:
        Taxa Selic anual em decimal, ou 0.10 em caso de falha.
 
    Examples:
        >>> obter_taxa_selic_cdi()
        0.1075
    """
    taxa_percentual = _buscar_serie(serie=432, fallback=10.0)
    return taxa_percentual / 100.0
 
 
def obter_cdi() -> float:
    """Retorna o CDI mensal acumulado, convertido para taxa anual em decimal.
 
    Série SGS 12 — CDI acumulado no mês (% a.m.).
    Conversão: (1 + taxa_mensal)^12 - 1
 
    Returns:
        CDI anual em decimal (ex: 0.1065), ou 0.10 em caso de falha.
 
    Examples:
        >>> obter_cdi()
        0.1065
    """
    taxa_mensal_pct = _buscar_serie(serie=12, fallback=0.8333)
    taxa_mensal = taxa_mensal_pct / 100.0
    taxa_anual = (1 + taxa_mensal) ** 12 - 1
    return taxa_anual
 
 
def obter_ipca() -> float:
    """Retorna o IPCA mensal acumulado, convertido para taxa anual em decimal.
 
    Série SGS 433 — IPCA acumulado no mês (% a.m.).
    Conversão: (1 + taxa_mensal)^12 - 1
 
    Returns:
        IPCA anual em decimal (ex: 0.0450), ou 0.045 em caso de falha.
 
    Examples:
        >>> obter_ipca()
        0.0450
    """
    taxa_mensal_pct = _buscar_serie(serie=433, fallback=0.375)
    taxa_mensal = taxa_mensal_pct / 100.0
    taxa_anual = (1 + taxa_mensal) ** 12 - 1
    return taxa_anual
 
 
def obter_taxas() -> dict:
    """Retorna Selic, CDI e IPCA de uma vez.
 
    Útil para o Streamlit exibir as taxas no dashboard e para
    os cofrinhos calcularem rendimento real (acima da inflação).
 
    Returns:
        Dict com as três taxas anuais em decimal:
            {
                'selic': 0.1075,
                'cdi':   0.1065,
                'ipca':  0.0450,
            }
 
    Examples:
        >>> taxas = obter_taxas()
        >>> taxas['selic']
        0.1075
    """
    return {
        "selic": obter_taxa_selic_cdi(),
        "cdi":   obter_cdi(),
        "ipca":  obter_ipca(),
    }
 
 
# ---------------------------------------------------------------------------
# Teste rápido — python src/services/taxa_service.py
# ---------------------------------------------------------------------------
 
if __name__ == "__main__":
    taxas = obter_taxas()
    print(f"Selic: {taxas['selic']:.2%}")
    print(f"CDI:   {taxas['cdi']:.2%}")
    print(f"IPCA:  {taxas['ipca']:.2%}")
 