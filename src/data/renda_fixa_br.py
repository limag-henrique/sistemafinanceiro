"""
Base de dados local de investimentos de renda fixa brasileiros.
Usada para autocomplete instantâneo na busca inteligente de ativos.
"""

from typing import Any

RENDA_FIXA_BR: list[dict[str, Any]] = [
    # Poupança
    {"nome": "Poupança", "categoria": "Poupança", "indexador": "TR + 6,17% a.a. (ou 70% Selic)", "solicita_percentual": False, "taxa_padrao": 0.0617},

    # Tesouro Direto
    {"nome": "Tesouro Selic", "categoria": "Tesouro Direto", "indexador": "Selic", "solicita_percentual": False, "taxa_padrao": 0.1375},
    {"nome": "Tesouro IPCA+", "categoria": "Tesouro Direto", "indexador": "IPCA + taxa fixa", "solicita_percentual": True, "taxa_padrao": 0.06},
    {"nome": "Tesouro Prefixado", "categoria": "Tesouro Direto", "indexador": "Prefixado", "solicita_percentual": True, "taxa_padrao": 0.12},
    {"nome": "Tesouro RendA+", "categoria": "Tesouro Direto", "indexador": "IPCA + taxa fixa", "solicita_percentual": True, "taxa_padrao": 0.06},
    {"nome": "Tesouro Educa+", "categoria": "Tesouro Direto", "indexador": "IPCA + taxa fixa", "solicita_percentual": True, "taxa_padrao": 0.06},

    # CDB
    {"nome": "CDB Pós-fixado (% do CDI)", "categoria": "CDB", "indexador": "CDI", "solicita_percentual": True, "taxa_padrao": 0.10},
    {"nome": "CDB Prefixado", "categoria": "CDB", "indexador": "Prefixado", "solicita_percentual": True, "taxa_padrao": 0.12},
    {"nome": "CDB IPCA+", "categoria": "CDB", "indexador": "IPCA + taxa fixa", "solicita_percentual": True, "taxa_padrao": 0.06},

    # LCI / LCA
    {"nome": "LCI (% do CDI)", "categoria": "LCI", "indexador": "CDI", "solicita_percentual": True, "taxa_padrao": 0.09},
    {"nome": "LCI Prefixada", "categoria": "LCI", "indexador": "Prefixado", "solicita_percentual": True, "taxa_padrao": 0.10},
    {"nome": "LCA (% do CDI)", "categoria": "LCA", "indexador": "CDI", "solicita_percentual": True, "taxa_padrao": 0.09},
    {"nome": "LCA Prefixada", "categoria": "LCA", "indexador": "Prefixado", "solicita_percentual": True, "taxa_padrao": 0.10},

    # CRI / CRA
    {"nome": "CRI", "categoria": "CRI", "indexador": "IPCA + taxa ou Prefixado", "solicita_percentual": True, "taxa_padrao": 0.08},
    {"nome": "CRA", "categoria": "CRA", "indexador": "IPCA + taxa ou Prefixado", "solicita_percentual": True, "taxa_padrao": 0.08},

    # Debêntures
    {"nome": "Debênture", "categoria": "Debênture", "indexador": "CDI + spread ou IPCA + taxa", "solicita_percentual": True, "taxa_padrao": 0.10},
    {"nome": "Debênture Incentivada", "categoria": "Debênture", "indexador": "IPCA + taxa (isenta IR)", "solicita_percentual": True, "taxa_padrao": 0.08},

    # Letra de Câmbio
    {"nome": "LC (Letra de Câmbio)", "categoria": "LC", "indexador": "CDI", "solicita_percentual": True, "taxa_padrao": 0.10},

    # CDI direto (referência)
    {"nome": "CDI", "categoria": "CDI", "indexador": "CDI (100%)", "solicita_percentual": False, "taxa_padrao": 0.1375},

    # Fundos de Renda Fixa
    {"nome": "Fundo DI", "categoria": "Fundo RF", "indexador": "CDI", "solicita_percentual": False, "taxa_padrao": 0.1375},
    {"nome": "Fundo de Renda Fixa", "categoria": "Fundo RF", "indexador": "CDI ou IPCA", "solicita_percentual": True, "taxa_padrao": 0.10},
]


def buscar_renda_fixa_local(termo: str) -> list[dict[str, Any]]:
    """Busca na base local de renda fixa por substring (case-insensitive).
    
    Args:
        termo: Texto digitado pelo usuário.
        
    Returns:
        Lista de dicts com os investimentos correspondentes.
    """
    if not termo or len(termo) < 2:
        return []
    
    termo_lower = termo.lower().strip()
    resultados = []
    
    for item in RENDA_FIXA_BR:
        # Busca por nome ou categoria
        if (termo_lower in str(item.get("nome", "")).lower() or 
            termo_lower in str(item.get("categoria", "")).lower() or
            termo_lower in str(item.get("indexador", "")).lower()):
            resultados.append(item)
    
    return resultados
