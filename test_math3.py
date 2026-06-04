import json
import pandas as pd

with open('c:/Users/Henrique Lima/Desktop/PDS/TP/sistemafinanceiro/src/data/usuarios_dados/rick/investimentos.json', 'r') as f:
    investimentos = json.load(f)

def normalizar_investimento(item) -> dict:
    dados = item.to_dict() if hasattr(item, "to_dict") else dict(item)
    dados.setdefault("nome", dados.get("ticker", "Ativo"))
    dados.setdefault("tipo", "Outro")
    dados.setdefault("quantidade", 0.0)
    dados.setdefault("preco_compra", 0.0)
    dados.setdefault("valor_investido", float(dados.get("quantidade", 0) or 0) * float(dados.get("preco_compra", 0) or 0))
    dados.setdefault("data_compra", "")
    dados.setdefault("plataforma", "Não informada")
    dados.setdefault("status", "Ativo")
    dados.setdefault("operacao_usd", False)
    dados.setdefault("is_custom", False)
    return dados

investimentos_dicts = [normalizar_investimento(inv) for inv in investimentos]
df_inv = pd.DataFrame(investimentos_dicts)

_total_brl_conversoes = 0.0
_total_usd_conversoes = 0.0
for inv in investimentos_dicts:
    if (inv.get("operacao_usd") and 
            (inv.get("tipo", "").lower() == "moeda" or inv.get("nome", "") == "USD")):
        vi = float(inv.get("valor_investido", 0) or 0)
        qtd_usd = float(inv.get("quantidade", 0) or 0)
        _total_brl_conversoes += vi
        _total_usd_conversoes += qtd_usd

cotacao_original_media = (_total_brl_conversoes / _total_usd_conversoes) if _total_usd_conversoes > 0 else 5.0
print("cotacao_original_media:", cotacao_original_media)

def _valor_investido_em_brl(row):
    is_usd = row.get("operacao_usd", False)
    tipo = row.get("tipo", "").lower()
    nome = row.get("nome", "")
    vi = row.get("valor_investido", 0)
    if pd.isna(vi):
        vi = 0
    if is_usd and tipo != "moeda" and nome != "USD":
        return vi * cotacao_original_media
    return vi

df_inv["valor_investido_brl"] = df_inv.apply(_valor_investido_em_brl, axis=1)

mascara_investimentos = ~((df_inv["tipo"].str.lower() == "moeda") | ((df_inv["nome"] == "USD") & (df_inv["operacao_usd"] == True)))
df_investimentos = df_inv[mascara_investimentos]

total_investido = df_investimentos["valor_investido_brl"].sum()
print("total_investido:", total_investido)
