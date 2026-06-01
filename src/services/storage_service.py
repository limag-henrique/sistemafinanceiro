import json
import os
from pathlib import Path
from src.models.ativos import Acao, FII, RendaFixa

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"

# Garantir que o diretório data exista
os.makedirs(DATA_DIR, exist_ok=True)

def salvar_dados(chave: str, dados: list):
    """Salva uma lista de dicionários num arquivo json."""
    caminho = DATA_DIR / f"{chave}.json"
    
    dados_para_salvar = []
    for item in dados:
        if hasattr(item, "to_dict"):
            dados_para_salvar.append(item.to_dict())
        else:
            dados_para_salvar.append(item)
            
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados_para_salvar, f, indent=4, ensure_ascii=False)

def carregar_dados(chave: str) -> list:
    """Carrega dados de um arquivo json e converte para objetos se necessário."""
    caminho = DATA_DIR / f"{chave}.json"
    if not caminho.exists():
        return []
        
    with open(caminho, "r", encoding="utf-8") as f:
        try:
            dados = json.load(f)
        except json.JSONDecodeError:
            return []
            
    # Reconstrução de objetos se for investimentos
    if chave == "investimentos":
        objetos = []
        for d in dados:
            if "tipo" in d:
                t = d["tipo"].lower()
                if t == "ação" or t == "acao":
                    objetos.append(Acao.from_dict(d))
                elif t == "fii":
                    objetos.append(FII.from_dict(d))
                elif t == "renda fixa":
                    objetos.append(RendaFixa.from_dict(d))
                else:
                    # Pode ser dicionário normal (ex: moedas/USD que estavam salvos como dict no mock)
                    objetos.append(d)
            else:
                objetos.append(d)
        return objetos
        
    return dados
