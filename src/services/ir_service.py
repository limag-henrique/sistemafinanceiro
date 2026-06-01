def calcular_imposto_renda(ativo: dict, lucro: float, api_key: str = "") -> dict:
    """
    Simula uma API de verificação de Imposto de Renda.
    Verifica se a venda/posse do ativo está sujeita a imposto de renda e qual a alíquota aplicável.
    """
    if not api_key:
        return {
            "aplicavel": False,
            "status": "Chave de API ausente",
            "aliquota": 0.0,
            "valor_devido": 0.0
        }

    # Validação simples da API Key mockada
    if api_key != "IR-12345":
        return {
            "aplicavel": False,
            "status": "API Key Inválida",
            "aliquota": 0.0,
            "valor_devido": 0.0
        }

    tipo = ativo.get("tipo", "").lower()
    
    # Se não houve lucro, não há imposto sobre o ganho de capital
    if lucro <= 0:
        return {
            "aplicavel": False,
            "status": "Isento (Sem Lucro)",
            "aliquota": 0.0,
            "valor_devido": 0.0
        }

    if "criptomoeda" in tipo:
        # Simplificação: Abaixo de 35k em vendas é isento, acima tem 15% (Vamos assumir que precisa checar volume, mas simulamos direto)
        # Vamos usar um mock: para este MVP, lucro < 500 = isento (como simulação de volume < 35k)
        if lucro > 500:
            return {
                "aplicavel": True,
                "status": "Tributável (Cripto > Limite)",
                "aliquota": 15.0,
                "valor_devido": lucro * 0.15
            }
        else:
            return {
                "aplicavel": False,
                "status": "Isento (Cripto < R$ 35k)",
                "aliquota": 0.0,
                "valor_devido": 0.0
            }
            
    elif "ação" in tipo or "acao" in tipo:
        # Ações no exterior (Operação em Dólar) - Regra nova (Offshore): 15% direto sobre o lucro anual, sem isenção
        if ativo.get("operacao_usd", False):
            return {
                "aplicavel": True,
                "status": "Tributável (Exterior/Offshore)",
                "aliquota": 15.0,
                "valor_devido": lucro * 0.15
            }
        else:
            # Ações Brasil: Isento se vendas < 20k no mês. (Mock de Isenção para lucros pequenos)
            if lucro > 200:
                return {
                    "aplicavel": True,
                    "status": "Tributável (Ações > 20k)",
                    "aliquota": 15.0,
                    "valor_devido": lucro * 0.15
                }
            return {
                "aplicavel": False,
                "status": "Isento (Ações BR < 20k)",
                "aliquota": 0.0,
                "valor_devido": 0.0
            }
            
    elif "renda fixa" in tipo:
        # Simplificando a tabela regressiva de renda fixa
        return {
            "aplicavel": True,
            "status": "Retido na Fonte (Tabela Regressiva)",
            "aliquota": 17.5, # Tabela média
            "valor_devido": lucro * 0.175
        }
    
    elif "fii" in tipo:
        return {
            "aplicavel": True,
            "status": "Tributável (FII)",
            "aliquota": 20.0,
            "valor_devido": lucro * 0.20
        }

    return {
        "aplicavel": False,
        "status": "Não se aplica/Desconhecido",
        "aliquota": 0.0,
        "valor_devido": 0.0
    }
