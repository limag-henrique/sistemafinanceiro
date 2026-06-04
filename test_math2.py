import json
import pandas as pd

with open('c:/Users/Henrique Lima/Desktop/PDS/TP/sistemafinanceiro/src/data/usuarios_dados/rick/investimentos.json', 'r') as f:
    investimentos = json.load(f)

for inv in investimentos:
    print(inv['nome'], inv.get('operacao_usd', False))

df_inv = pd.DataFrame(investimentos)
print("DF is_usd:")
print(df_inv['operacao_usd'])
