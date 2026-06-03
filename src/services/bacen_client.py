"""
src/services/bacen_client.py
"""
import requests
from datetime import datetime, date

import streamlit as st

@st.cache_data(ttl=3600)
def buscar_taxa_cdi() -> float:
    """Busca a taxa CDI anualizada atualizada do Banco Central (em decimal)."""
    try:
        # Série 4389 = Taxa de juros - Selic anualizada base 252. Pode ser usada como CDI base.
        url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.4389/dados/ultimos/1?formato=json"
        resp = requests.get(url, timeout=3)
        if resp.status_code == 200:
            dados = resp.json()
            if dados and len(dados) > 0:
                # O Bacen retorna em porcentagem (ex: 10.50 para 10.5%)
                return float(dados[0]['valor']) / 100.0
    except Exception as e:
        print(f"[bacen_client] Erro ao buscar CDI no Bacen: {e}")
        
    return 0.105 # Fallback (10.5%)

@st.cache_data(ttl=86400)
def buscar_taxa_ipca() -> float:
    """Busca a taxa IPCA acumulada dos últimos 12 meses."""
    try:
        # Série 433 = Índice nacional de preços ao consumidor-amplo (IPCA) (mensal)
        url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados/ultimos/12?formato=json"
        resp = requests.get(url, timeout=3)
        if resp.status_code == 200:
            dados = resp.json()
            if dados and len(dados) > 0:
                acumulado = 1.0
                for item in dados:
                    acumulado *= (1 + float(item['valor'])/100.0)
                return acumulado - 1.0
    except Exception as e:
        print(f"[bacen_client] Erro ao buscar IPCA no Bacen: {e}")
        
    return 0.045 # Fallback (4.5%)

def calcular_rendimento_renda_fixa(data_compra_str: str, taxa_anual: float, valor_investido: float, percentual_cdi: float = 0.0) -> float:
    """
    Calcula o valor atual aproximado de um investimento de renda fixa.
    
    Args:
        data_compra_str: 'DD/MM/YYYY' ou 'YYYY-MM-DD'
        taxa_anual: taxa em decimal (ex: 0.10 para 10%), ignorado se percentual_cdi > 0
        valor_investido: valor inicial em reais
        percentual_cdi: % do CDI do ativo (ex: 110 para 110% do CDI)
    """
    if valor_investido <= 0:
        return 0.0
        
    try:
        if "-" in data_compra_str:
            dt_compra = datetime.strptime(data_compra_str, "%Y-%m-%d").date()
        else:
            dt_compra = datetime.strptime(data_compra_str, "%d/%m/%Y").date()
    except Exception:
        dt_compra = date.today()
        
    hoje = date.today()
    dias_corridos = (hoje - dt_compra).days
    
    if dias_corridos <= 0:
        return valor_investido
        
    anos_passados = dias_corridos / 365.25
    
    taxa_efetiva = taxa_anual
    if percentual_cdi > 0:
        # Busca o CDI atual e aplica o percentual do título
        cdi_atual = buscar_taxa_cdi()
        taxa_efetiva = cdi_atual * (percentual_cdi / 100.0)
    
    # Fórmula juros compostos: Valor = Investimento * (1 + taxa)^tempo
    valor_atual = valor_investido * ((1 + taxa_efetiva) ** anos_passados)
    return valor_atual
