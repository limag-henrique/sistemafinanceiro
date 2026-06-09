"""@file src/services/inteligencia.py
Análise de carteira e sugestões geradas com apoio de IA e estatística.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import requests

from src.services.markowitz import preparar_dados_retornos

def analisar_ativos_com_mistral(portfolio: list, api_key: str, pesos_otimos: dict = None) -> str:
    """Usa a API do Mistral para gerar uma análise da carteira de investimentos."""
    if not api_key:
        return "Por favor, forneça uma chave de API (API Key) do Mistral."

    endpoint = "https://api.mistral.ai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    # Preparar dados para o prompt
    ativos_str = "\n".join(
        [f"- {inv.get('nome', 'Desconhecido')}: Qtd {inv.get('quantidade', 0)}, Valor Atual: R$ {inv.get('valor_atual', 0):.2f}, Retorno: {inv.get('rendimento', 0):.2f}%" 
         for inv in portfolio if inv.get('valor_atual', 0) > 0]
    )
    
    if not ativos_str:
         return "Sua carteira está vazia ou os ativos não possuem valor atual."

    prompt = (
        f"Você é um especialista financeiro e consultor de investimentos experiente. "
        f"Analise a seguinte carteira de investimentos de um cliente e forneça "
        f"insights, pontos fortes, pontos fracos, análise de risco e sugestões de rebalanceamento ou diversificação.\n\n"
        f"Carteira:\n{ativos_str}\n"
    )

    if pesos_otimos:
        pesos_str = "\n".join([f"- {ativo}: {peso*100:.1f}%" for ativo, peso in pesos_otimos.items() if peso > 0.01])
        prompt += f"\nAlocação Ideal (Markowitz):\n{pesos_str}\n"

    prompt += "\nForneça a análise em português do Brasil de forma clara, objetiva e estruturada em tópicos curtos e diretos."

    payload = {
        "model": "mistral-large-latest",
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }

    try:
        response = requests.post(endpoint, headers=headers, json=payload)
        response.raise_for_status()
        dados = response.json()
        return dados["choices"][0]["message"]["content"]
    except (requests.exceptions.RequestException, ValueError, KeyError) as e:
        return f"Erro ao acessar a API do Mistral: {e}"

ATIVOS_DIVERSIFICACAO = ["IVVB11", "GOLD11", "BOVA11", "SMAL11", "WRLD11", "USDBRL=X"]


def calcular_matriz_correlacao(tickers: list[str], periodo: str = "1y") -> pd.DataFrame | None:
    """Calcula correlação de Pearson para os ativos informados."""
    df_retornos = preparar_dados_retornos(tickers, periodo)
    if df_retornos is None or df_retornos.empty:
        return None
    return df_retornos.corr()


def sugerir_ativos_descorrelacionados(tickers_atuais: list[str], periodo: str = "1y") -> list[dict]:
    """Sugere ativos com menor correlação média em relação à carteira atual."""
    if not tickers_atuais:
        return []

    todos_tickers = list(dict.fromkeys(tickers_atuais + ATIVOS_DIVERSIFICACAO))
    df_retornos = preparar_dados_retornos(todos_tickers, periodo)
    if df_retornos is None or df_retornos.empty:
        return []

    matriz_corr = df_retornos.corr()
    colunas = list(matriz_corr.columns)

    atuais_validos = [c for c in colunas if c.replace(".SA", "") in tickers_atuais or c in tickers_atuais]
    if not atuais_validos:
        return []

    sugestoes = []
    for ativo_div in ATIVOS_DIVERSIFICACAO:
        candidatos_coluna = [c for c in colunas if c == ativo_div or c.replace(".SA", "") == ativo_div]
        if not candidatos_coluna:
            continue
        coluna_div = candidatos_coluna[0]
        if coluna_div in atuais_validos:
            continue

        correlacoes = [matriz_corr.loc[coluna_div, c] for c in atuais_validos if c in matriz_corr.columns]
        correlacoes = [float(c) for c in correlacoes if pd.notna(c)]
        if correlacoes:
            media_corr = float(np.mean(correlacoes))
            if media_corr < -0.3:
                just_mat = "Forte correlação negativa. Excelente proteção contra quedas da carteira."
            elif media_corr < 0:
                just_mat = "Correlação negativa. Boa opção de proteção (hedge) em quedas pontuais."
            elif media_corr < 0.3:
                just_mat = "Baixa correlação ou descorrelacionado. Ajuda a diluir o risco de forma eficiente."
            elif media_corr < 0.6:
                just_mat = "Correlação moderada. Diversificação parcial."
            else:
                just_mat = "Correlação alta. Baixo potencial de diversificação."
                
            justificativas = {
                "IVVB11": "ETF global — exposição ao S&P 500, proteção cambial",
                "GOLD11": "Ouro — proteção contra inflação e crises",
                "BOVA11": "ETF Bovespa — exposição diversificada a ações locais",
                "SMAL11": "Small Caps — potencial de crescimento em mercado de alta",
                "WRLD11": "Ações globais — diversificação global",
                "USDBRL=X": "Dólar — proteção cambial contra risco-Brasil"
            }
            
            just_ativo = justificativas.get(ativo_div, "")
            just_final = f"{just_ativo} ({just_mat})" if just_ativo else just_mat
                
            sugestoes.append({
                "ativo": ativo_div,
                "correlacao_media": media_corr,
                "justificativa": just_final,
            })

    sugestoes.sort(key=lambda x: float(str(x.get("correlacao_media", 0))))
    return sugestoes


def gerar_projecao_crescimento(
    valor_inicial: float,
    retorno_esperado_anual: float,
    risco_anual: float,
    anos: int = 5,
    aporte_anual: float = 0.0,
) -> pd.DataFrame:
    """Gera projeções de patrimônio em cenários esperado, otimista e pessimista."""
    dados_projecao = []
    patrimonio_base = valor_inicial
    patrimonio_otimista = valor_inicial
    patrimonio_pessimista = valor_inicial

    dados_projecao.append({
        "Ano": 0,
        "Cenário Esperado": patrimonio_base,
        "Cenário Otimista": patrimonio_otimista,
        "Cenário Pessimista": patrimonio_pessimista,
    })

    for ano in range(1, anos + 1):
        patrimonio_base = (patrimonio_base * (1 + retorno_esperado_anual)) + aporte_anual
        patrimonio_otimista = (patrimonio_otimista * (1 + retorno_esperado_anual + risco_anual)) + aporte_anual
        patrimonio_pessimista = (patrimonio_pessimista * (1 + retorno_esperado_anual - risco_anual)) + aporte_anual
        patrimonio_pessimista = max(0, patrimonio_pessimista)

        dados_projecao.append({
            "Ano": ano,
            "Cenário Esperado": float(patrimonio_base),
            "Cenário Otimista": float(patrimonio_otimista),
            "Cenário Pessimista": float(patrimonio_pessimista),
        })

    return pd.DataFrame(dados_projecao)
