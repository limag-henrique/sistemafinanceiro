import json
import pandas as pd

with open('c:/Users/Henrique Lima/Desktop/PDS/TP/sistemafinanceiro/src/data/usuarios_dados/rick/investimentos.json', 'r') as f:
    investimentos = json.load(f)

# Mock _total_brl_conversoes
_total_brl_conversoes = 0.0
_total_usd_conversoes = 0.0
for inv in investimentos:
    if (inv.get("operacao_usd") and 
            (inv.get("tipo", "").lower() == "moeda" or inv.get("nome", "") == "USD")):
        vi = float(inv.get("valor_investido", 0) or 0)
        qtd_usd = float(inv.get("quantidade", 0) or 0)
        _total_brl_conversoes += vi
        _total_usd_conversoes += qtd_usd

cotacao_original_media = (_total_brl_conversoes / _total_usd_conversoes) if _total_usd_conversoes > 0 else 5.0
print("Cotacao Media:", cotacao_original_media)

total_inv_brl = 0
df_inv = pd.DataFrame(investimentos)

def _valor_investido_em_brl(row):
    is_usd = row.get("operacao_usd", False)
    tipo = row.get("tipo", "").lower()
    nome = row.get("nome", "")
    vi = row.get("valor_investido", 0)
    if is_usd and tipo != "moeda" and nome != "USD":
        return vi * cotacao_original_media
    return vi

df_inv["valor_investido_brl"] = df_inv.apply(_valor_investido_em_brl, axis=1)

mascara_investimentos = ~((df_inv["tipo"].str.lower() == "moeda") | ((df_inv["nome"] == "USD") & (df_inv["operacao_usd"] == True)))
df_investimentos = df_inv[mascara_investimentos]

print("Total Investido sem moeda:", df_investimentos["valor_investido_brl"].sum())

print("Total de cada um:")
print(df_investimentos[["nome", "valor_investido_brl"]])
